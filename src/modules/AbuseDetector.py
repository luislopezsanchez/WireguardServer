"""
WireguardServer - Detector de uso indebido de accesos VPN.

Observa cada pocos segundos desde que IP publica se conecta cada dispositivo
(`wg show all dump`) y genera alertas cuando:

  * simultaneous      : el mismo acceso alterna entre 2+ IPs varias veces en pocos
                        minutos (dos equipos usando la misma configuracion a la vez).
  * impossible_travel : aparece en dos paises distintos en menos de 30 minutos.
  * country_blocked   : se conecta desde un pais que no esta en la lista permitida.
  * new_location      : se conecta desde un pais / proveedor nunca visto para ese
                        dispositivo (aviso informativo).

Guarda todo en db/wgserver_security.db (sqlite, independiente del resto).
La geolocalizacion usa ip-api.com (lote, con cache permanente por IP); si no
hay internet, las reglas por pais simplemente se postergan.
"""
from __future__ import annotations

import ipaddress
import json
import os
import sqlite3
import subprocess
import threading
import time
import urllib.request
from collections import defaultdict, deque

DB_PATH = os.path.join("db", "wgserver_security.db")

KIND_LABEL = {
    "simultaneous": "Uso simultáneo desde varios lugares",
    "impossible_travel": "Cambio de país imposible",
    "country_blocked": "Conexión desde un país no permitido",
    "new_location": "Conexión desde un lugar nuevo",
}
# Reglas graves: son las que se bloquean automáticamente si action == block
SEVERE = {"simultaneous", "impossible_travel", "country_blocked"}


def _now() -> int:
    return int(time.time())


def _is_public(ip: str) -> bool:
    try:
        a = ipaddress.ip_address(ip)
        return not (a.is_private or a.is_loopback or a.is_link_local or a.is_reserved or a.is_multicast)
    except ValueError:
        return False


def _split_endpoint(ep: str) -> str | None:
    if not ep or ep == "(none)":
        return None
    if ep.startswith("["):  # [v6]:port
        return ep[1:ep.index("]")]
    return ep.rsplit(":", 1)[0]


class AbuseDetector:
    def __init__(self, dashboardConfig, telegram=None, restrict_cb=None, peer_name_cb=None, logger=None):
        self.cfg = dashboardConfig
        self.telegram = telegram
        self.restrict_cb = restrict_cb        # (config, peer_id) -> (bool, str)
        self.peer_name_cb = peer_name_cb      # (config, peer_id) -> str | None
        self.log = logger
        self.lock = threading.Lock()
        self.last_ip: dict[tuple, str] = {}
        self.switches: dict[tuple, deque] = defaultdict(lambda: deque(maxlen=50))
        self.pending_geo: dict[str, int] = {}
        self._loc_queue: list = []
        self._init_db()

    # ------------------------------------------------------------------ db
    def _conn(self):
        c = sqlite3.connect(DB_PATH, timeout=10)
        c.row_factory = sqlite3.Row
        return c

    def _init_db(self):
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        with self._conn() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS endpoints (
                config TEXT, peer TEXT, ip TEXT,
                first_seen INTEGER, last_seen INTEGER, hits INTEGER DEFAULT 1,
                PRIMARY KEY (config, peer, ip));
            CREATE TABLE IF NOT EXISTS geo (
                ip TEXT PRIMARY KEY, country TEXT, cc TEXT, city TEXT, isp TEXT, ts INTEGER);
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, config TEXT, peer TEXT,
                peer_name TEXT, kind TEXT, detail TEXT, ips TEXT, action TEXT,
                acknowledged INTEGER DEFAULT 0);
            CREATE INDEX IF NOT EXISTS alerts_ts ON alerts(ts);
            CREATE INDEX IF NOT EXISTS alerts_peer ON alerts(config, peer);
            """)

    # -------------------------------------------------------------- config
    def _get(self, key, default=None):
        ok, v = self.cfg.GetConfig("Security", key)
        return v if ok else default

    def enabled(self) -> bool:
        return self._get("abuse_detection", True) is True

    def action(self) -> str:
        v = self._get("abuse_action", "alert")
        return v if v in ("alert", "block") else "alert"

    def allowed_countries(self) -> set[str]:
        v = self._get("allowed_countries", "") or ""
        if not isinstance(v, str):
            return set()
        return {x.strip().upper() for x in v.replace(";", ",").split(",") if x.strip()}

    def window_min(self) -> int:
        try:
            return max(2, int(self._get("simultaneous_window_min", "10")))
        except (TypeError, ValueError):
            return 10

    # ------------------------------------------------------------ polling
    def poll(self):
        """Una pasada: lee endpoints de todas las interfaces WireGuard activas."""
        if not self.enabled():
            return
        try:
            out = subprocess.check_output(["wg", "show", "all", "dump"], stderr=subprocess.DEVNULL, timeout=10).decode()
        except Exception:
            return
        now = _now()
        seen = []
        for line in out.splitlines():
            f = line.split("\t")
            if len(f) != 9:   # lineas de interfaz tienen 5 campos
                continue
            config, peer, endpoint, handshake = f[0], f[1], f[3], f[5]
            ip = _split_endpoint(endpoint)
            if not ip:
                continue
            try:
                hs = int(handshake)
            except ValueError:
                hs = 0
            # solo cuenta si hubo actividad reciente (handshake en los ultimos 3 min)
            if hs == 0 or now - hs > 180:
                continue
            seen.append((config, peer, ip))
        with self.lock:
            with self._conn() as c:
                for config, peer, ip in seen:
                    c.execute("""INSERT INTO endpoints(config, peer, ip, first_seen, last_seen) VALUES(?,?,?,?,?)
                                 ON CONFLICT(config, peer, ip) DO UPDATE SET last_seen=excluded.last_seen, hits=hits+1""",
                              (config, peer, ip, now, now))
                    key = (config, peer)
                    prev = self.last_ip.get(key)
                    if prev is not None and prev != ip:
                        self.switches[key].append((now, prev, ip))
                        self._check_simultaneous(c, config, peer)
                    if prev != ip and _is_public(ip):
                        self.pending_geo[ip] = now
                        self._queue_location_check(config, peer, ip, now)
                    self.last_ip[key] = ip
            self._resolve_geo()
            self._run_location_checks()

    # -------------------------------------------------------- simultaneous
    def _check_simultaneous(self, c, config, peer):
        win = self.window_min() * 60
        now = _now()
        recent = [s for s in self.switches[(config, peer)] if now - s[0] <= win]
        ips = {s[1] for s in recent} | {s[2] for s in recent}
        # Cambiar de red una vez (wifi -> datos) es normal. Ir y volver varias veces
        # entre las mismas IPs en pocos minutos indica dos equipos a la vez.
        if len(recent) >= 4 and len(ips) >= 2:
            self._alert(c, config, peer, "simultaneous",
                        f"{len(recent)} cambios de IP en {self.window_min()} min entre {len(ips)} direcciones",
                        sorted(ips))

    # ------------------------------------------------------------ geo/location
    def _queue_location_check(self, config, peer, ip, ts):
        self._loc_queue.append((config, peer, ip, ts))

    def _resolve_geo(self):
        if not self.pending_geo:
            return
        with self._conn() as c:
            known = {r["ip"] for r in c.execute(
                f"SELECT ip FROM geo WHERE ip IN ({','.join('?' * len(self.pending_geo))})", list(self.pending_geo))}
        todo = [ip for ip in self.pending_geo if ip not in known][:100]
        for ip in known:
            self.pending_geo.pop(ip, None)
        if not todo:
            return
        try:
            req = urllib.request.Request(
                "http://ip-api.com/batch?fields=status,country,countryCode,city,isp,query",
                data=json.dumps(todo).encode(), headers={"Content-Type": "application/json"})
            res = json.loads(urllib.request.urlopen(req, timeout=8).read().decode())
        except Exception:
            return  # sin internet: se reintenta en la proxima pasada
        with self._conn() as c:
            for r in res:
                if r.get("status") != "success":
                    c.execute("INSERT OR REPLACE INTO geo VALUES(?,?,?,?,?,?)", (r.get("query"), None, None, None, None, _now()))
                else:
                    c.execute("INSERT OR REPLACE INTO geo VALUES(?,?,?,?,?,?)",
                              (r["query"], r.get("country"), r.get("countryCode"), r.get("city"), r.get("isp"), _now()))
                self.pending_geo.pop(r.get("query"), None)

    def _run_location_checks(self):
        if not self._loc_queue:
            return
        keep = []
        with self._conn() as c:
            for config, peer, ip, ts in self._loc_queue:
                g = c.execute("SELECT * FROM geo WHERE ip=?", (ip,)).fetchone()
                if g is None:
                    if _now() - ts < 3600:
                        keep.append((config, peer, ip, ts))
                    continue
                cc = g["cc"]
                if not cc:
                    continue
                place = f'{g["city"] or "?"}, {g["country"]} ({g["isp"] or "?"})'
                allowed = self.allowed_countries()
                if allowed and cc.upper() not in allowed:
                    self._alert(c, config, peer, "country_blocked", f"Conexión desde {place}", [ip])
                    continue
                # paises / proveedores vistos antes para este dispositivo (sin contar esta IP)
                rows = c.execute("""SELECT e.ip, e.last_seen, g.cc, g.country, g.isp FROM endpoints e JOIN geo g ON g.ip=e.ip
                                    WHERE e.config=? AND e.peer=? AND e.ip<>? AND g.cc IS NOT NULL""",
                                 (config, peer, ip)).fetchall()
                if not rows:
                    continue  # primer lugar conocido: es la referencia
                other_recent = [r for r in rows if r["cc"] != cc and ts - r["last_seen"] <= 1800]
                if other_recent:
                    self._alert(c, config, peer, "impossible_travel",
                                f"Se conectó desde {g['country']} y desde {other_recent[0]['country']} con menos de 30 minutos de diferencia",
                                [ip, other_recent[0]["ip"]])
                elif cc not in {r["cc"] for r in rows}:
                    self._alert(c, config, peer, "new_location", f"Primera conexión desde {place}", [ip])
        self._loc_queue = keep

    # --------------------------------------------------------------- alerts
    def _alert(self, c, config, peer, kind, detail, ips):
        # no repetir la misma alerta del mismo dispositivo en 1 hora
        dup = c.execute("SELECT 1 FROM alerts WHERE config=? AND peer=? AND kind=? AND ts>?",
                        (config, peer, kind, _now() - 3600)).fetchone()
        if dup:
            return
        name = None
        try:
            name = self.peer_name_cb(config, peer) if self.peer_name_cb else None
        except Exception:
            pass
        action = "alert"
        already = c.execute("SELECT 1 FROM alerts WHERE config=? AND peer=? AND action='blocked' AND ts>?",
                            (config, peer, _now() - 3600)).fetchone()
        if self.action() == "block" and kind in SEVERE and self.restrict_cb and not already:
            try:
                ok, _ = self.restrict_cb(config, peer)
                action = "blocked" if ok else "block_failed"
            except Exception:
                action = "block_failed"
        c.execute("INSERT INTO alerts(ts, config, peer, peer_name, kind, detail, ips, action) VALUES(?,?,?,?,?,?,?,?)",
                  (_now(), config, peer, name, kind, detail, json.dumps(ips), action))
        if self.log:
            self.log.warning(f"[Seguridad] {config}/{name or peer[:8]}: {KIND_LABEL.get(kind, kind)} - {detail} ({action})")
        if self.telegram:
            try:
                self.telegram.notify("Alerta de seguridad",
                                     Dispositivo=name or peer[:12], Red=config,
                                     Motivo=KIND_LABEL.get(kind, kind), Detalle=detail,
                                     IPs=", ".join(ips),
                                     Acción="Dispositivo bloqueado" if action == "blocked" else "Solo aviso")
            except Exception:
                pass

    # ----------------------------------------------------------------- API
    def list_alerts(self, limit=200, only_open=False, config=None, peer=None):
        q, a = "SELECT * FROM alerts WHERE 1=1", []
        if only_open:
            q += " AND acknowledged=0"
        if config:
            q += " AND config=?"; a.append(config)
        if peer:
            q += " AND peer=?"; a.append(peer)
        q += " ORDER BY ts DESC LIMIT ?"; a.append(int(limit))
        with self._conn() as c:
            out = []
            for r in c.execute(q, a):
                d = dict(r)
                d["ips"] = json.loads(d["ips"] or "[]")
                d["kind_label"] = KIND_LABEL.get(d["kind"], d["kind"])
                d["severe"] = d["kind"] in SEVERE
                out.append(d)
            return out

    def acknowledge(self, alert_id=None, all_=False):
        with self._conn() as c:
            if all_:
                c.execute("UPDATE alerts SET acknowledged=1 WHERE acknowledged=0")
            elif alert_id is not None:
                c.execute("UPDATE alerts SET acknowledged=1 WHERE id=?", (int(alert_id),))

    def summary(self):
        """{config: {peer: open_alert_count}} + total abiertas."""
        with self._conn() as c:
            res, total = {}, 0
            for r in c.execute("SELECT config, peer, COUNT(*) n FROM alerts WHERE acknowledged=0 GROUP BY config, peer"):
                res.setdefault(r["config"], {})[r["peer"]] = r["n"]
                total += r["n"]
            return {"total": total, "peers": res}

    def locations(self, config, peer):
        with self._conn() as c:
            rows = c.execute("""SELECT e.ip, e.first_seen, e.last_seen, e.hits, g.country, g.cc, g.city, g.isp
                                FROM endpoints e LEFT JOIN geo g ON g.ip=e.ip
                                WHERE e.config=? AND e.peer=? ORDER BY e.last_seen DESC LIMIT 100""",
                             (config, peer)).fetchall()
            return [dict(r) for r in rows]

    def forget_peer(self, config, peer):
        with self._conn() as c:
            c.execute("DELETE FROM endpoints WHERE config=? AND peer=?", (config, peer))
        self.switches.pop((config, peer), None)
        self.last_ip.pop((config, peer), None)
