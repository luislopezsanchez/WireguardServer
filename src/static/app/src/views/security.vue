<script setup>
import {computed, onMounted, onBeforeUnmount, reactive, ref, watch} from "vue";
import {useRoute, useRouter} from "vue-router";
import {fetchGet, fetchPost} from "@/utilities/fetch.js";
import {DashboardConfigurationStore} from "@/stores/DashboardConfigurationStore.js";
import dayjs from "dayjs";

const store = DashboardConfigurationStore()
const route = useRoute()
const router = useRouter()

const alerts = ref([])
const loading = ref(true)
const onlyOpen = ref(true)
const savingSetting = ref(false)

const sec = computed(() => store.Configuration?.Security || {})
const form = reactive({
	abuse_detection: true,
	abuse_action: 'alert',
	allowed_countries: '',
	simultaneous_window_min: '10'
})
const syncForm = () => {
	const s = sec.value
	form.abuse_detection = s.abuse_detection !== false
	form.abuse_action = s.abuse_action === 'block' ? 'block' : 'alert'
	form.allowed_countries = typeof s.allowed_countries === 'string' ? s.allowed_countries : ''
	form.simultaneous_window_min = String(s.simultaneous_window_min ?? '10')
}
syncForm()
watch(sec, syncForm)

const saveSetting = async (key, value) => {
	savingSetting.value = true
	await fetchPost("/api/updateDashboardConfigurationItem", {section: "Security", key, value}, async (res) => {
		if (res.status) {
			await store.getConfiguration()
			store.newMessage("WireguardServer", "Ajuste guardado", "success")
		} else {
			store.newMessage("WireguardServer", res.message || "No se pudo guardar", "danger")
		}
		savingSetting.value = false
	})
}
const saveCountries = () => {
	const v = form.allowed_countries.toUpperCase().split(/[,; ]+/).filter(x => /^[A-Z]{2}$/.test(x)).join(', ')
	form.allowed_countries = v
	saveSetting('allowed_countries', v)
}

const load = async () => {
	await fetchGet("/api/security/alerts", {open: onlyOpen.value ? '1' : '0', limit: 300}, (res) => {
		alerts.value = res.data || []
		loading.value = false
	})
	await fetchGet("/api/security/blocked", {}, (res) => {
		blockedPeers.value = new Set((res.data || []).map(x => x.config + '|' + x.peer))
	})
}
watch(onlyOpen, load)

const blockedPeers = ref(new Set())
const isBlocked = (a) => blockedPeers.value.has(a.config + '|' + a.peer)
const ack = async (a) => {
	await fetchPost("/api/security/acknowledge", {id: a.id}, () => load())
}
const ackAll = async () => {
	if (!confirm('¿Marcar todas las alertas como revisadas?')) return
	await fetchPost("/api/security/acknowledge", {all: true}, () => load())
}
const block = async (a) => {
	if (!confirm(`¿Bloquear "${a.peer_name || 'este dispositivo'}"? Deja de poder conectarse hasta que lo desbloquees.`)) return
	await fetchPost(`/api/restrictPeers/${a.config}`, {peers: [a.peer]}, (res) => {
		store.newMessage("WireguardServer", res.status ? "Dispositivo bloqueado" : (res.message || "No se pudo bloquear"), res.status ? "success" : "danger")
		load()
	})
}
const unblock = async (a) => {
	if (!confirm(`¿Desbloquear "${a.peer_name || 'este dispositivo'}"? Si el acceso se compartió, conviene crear uno nuevo en vez de desbloquearlo.`)) return
	await fetchPost(`/api/allowAccessPeers/${a.config}`, {peers: [a.peer]}, (res) => {
		store.newMessage("WireguardServer", res.status ? "Dispositivo desbloqueado" : (res.message || "No se pudo desbloquear"), res.status ? "success" : "danger")
		load()
	})
}

// Lugares de un dispositivo
const locPeer = ref(null)
const locations = ref([])
const locLoading = ref(false)
const openLocations = async (config, peer, name) => {
	locPeer.value = {config, peer, name}
	locLoading.value = true
	await fetchGet("/api/security/locations", {config, peer}, (res) => {
		locations.value = res.data || []
		locLoading.value = false
	})
}
const forget = async () => {
	if (!confirm('¿Borrar el historial de lugares de este dispositivo? Se toma como nueva referencia el próximo lugar desde donde se conecte.')) return
	await fetchPost("/api/security/forget", {config: locPeer.value.config, peer: locPeer.value.peer}, () => {
		openLocations(locPeer.value.config, locPeer.value.peer, locPeer.value.name)
	})
}

const meses = ['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic']
const fmt = (ts) => { const d = dayjs.unix(ts); return `${d.date()} ${meses[d.month()]} ${d.format('HH:mm')}` }
const ago = (ts) => {
	const s = Math.floor(Date.now() / 1000) - ts
	if (s < 60) return 'hace instantes'
	if (s < 3600) return `hace ${Math.floor(s / 60)} min`
	if (s < 86400) return `hace ${Math.floor(s / 3600)} h`
	const d = Math.floor(s / 86400)
	return d === 1 ? 'hace 1 día' : `hace ${d} días`
}
const showReviewed = ref(false)
watch(showReviewed, (v) => { onlyOpen.value = !v })
const kindIcon = {
	simultaneous: 'bi-people-fill',
	impossible_travel: 'bi-airplane-fill',
	country_blocked: 'bi-globe2',
	new_location: 'bi-geo-alt-fill'
}

const scrollTop = () => document.querySelector('main, .overflow-y-scroll')?.scrollTo?.({top: 0, behavior: 'smooth'})
let timer
onMounted(async () => {
	await load()
	if (route.query.config && route.query.peer) openLocations(String(route.query.config), String(route.query.peer), route.query.name ? String(route.query.name) : '')
	timer = setInterval(() => { if (document.visibilityState === 'visible') load() }, 20000)
})
onBeforeUnmount(() => clearInterval(timer))
</script>

<template>
	<div class="mt-md-5 mt-3 text-body mb-5">
		<div class="container-md">
			<div class="d-flex flex-column flex-md-row gap-2 align-items-md-center mb-2">
				<h2 class="mb-0"><i class="bi bi-shield-exclamation me-2"></i>Alertas de seguridad</h2>
			</div>
			<ul class="text-muted mb-4 small" style="max-width: 820px">
				<li>Vigila desde dónde se conecta cada dispositivo y avisa si un acceso parece <strong>compartido o mal usado</strong>.</li>
				<li>Detecta: <strong>dos equipos a la vez</strong>, <strong>cambio de país imposible</strong>, <strong>país no permitido</strong> y <strong>lugar nuevo</strong>.</li>
				<li>No puede impedir que alguien copie un acceso, pero sí descubrirlo y bloquearlo.</li>
			</ul>

			<!-- Ajustes -->
			<div class="card rounded-3 mb-4">
				<div class="card-body">
					<div class="row g-4">
						<div class="col-md-4">
							<div class="form-check form-switch">
								<input class="form-check-input" type="checkbox" role="switch" id="sec_enable"
								       v-model="form.abuse_detection" :disabled="savingSetting"
								       @change="saveSetting('abuse_detection', form.abuse_detection)">
								<label class="form-check-label fw-semibold" for="sec_enable">Vigilancia activada</label>
							</div>
							<small class="text-muted">Revisa las conexiones cada 10 segundos.</small>
						</div>
						<div class="col-md-4">
							<label class="fw-semibold small d-block mb-1">Cuando detecta algo grave</label>
							<div class="btn-group w-100" role="group">
								<input type="radio" class="btn-check" id="act_alert" value="alert" v-model="form.abuse_action"
								       :disabled="savingSetting" @change="saveSetting('abuse_action', 'alert')">
								<label class="btn btn-sm btn-outline-secondary" for="act_alert"><i class="bi bi-bell me-1"></i>Solo avisar</label>
								<input type="radio" class="btn-check" id="act_block" value="block" v-model="form.abuse_action"
								       :disabled="savingSetting" @change="saveSetting('abuse_action', 'block')">
								<label class="btn btn-sm btn-outline-danger" for="act_block"><i class="bi bi-slash-circle me-1"></i>Avisar y bloquear</label>
							</div>
							<small class="text-muted">"Grave" = uso simultáneo, cambio de país imposible o país no permitido. Un lugar nuevo sólo avisa.</small>
						</div>
						<div class="col-md-4">
							<label class="fw-semibold small d-block mb-1" for="sec_countries">Países permitidos</label>
							<div class="input-group input-group-sm">
								<input id="sec_countries" class="form-control rounded-start-3" placeholder="Vacío = todos. Ej: UY, AR"
								       v-model="form.allowed_countries" @keyup.enter="saveCountries">
								<button class="btn btn-outline-secondary rounded-end-3" :disabled="savingSetting" @click="saveCountries">Guardar</button>
							</div>
							<small class="text-muted">Códigos de 2 letras (UY Uruguay, AR Argentina, BR Brasil, CU Cuba, US Estados Unidos, ES España).</small>
						</div>
					</div>
					<div class="small text-muted mt-3">
						<i class="bi bi-telegram me-1"></i>Para recibir cada alerta en Telegram, configuralo en
						<RouterLink to="/settings">Ajustes → Avisos por Telegram</RouterLink>.
					</div>
				</div>
			</div>

			<!-- Lugares de un dispositivo -->
			<div class="card rounded-3 mb-4 border-primary-subtle" v-if="locPeer">
				<div class="card-header bg-transparent d-flex align-items-center">
					<h6 class="mb-0"><i class="bi bi-geo-alt me-2"></i>Lugares desde donde se conectó
						<strong>{{ locPeer.name || locPeer.peer.slice(0, 10) + '…' }}</strong>
						<small class="text-muted">· red {{ locPeer.config }}</small></h6>
					<button class="btn-close ms-auto" @click="locPeer = null; router.replace('/security')" title="Cerrar"></button>
				</div>
				<div class="card-body p-0">
					<div v-if="locLoading" class="p-3 text-muted small"><span class="spinner-border spinner-border-sm me-2"></span>Cargando…</div>
					<div v-else-if="locations.length === 0" class="p-3 text-muted small">Todavía no hay conexiones registradas para este dispositivo.</div>
					<div class="table-responsive" v-else>
						<table class="table table-sm mb-0 align-middle small">
							<thead><tr><th class="ps-3">Lugar</th><th>Proveedor de internet</th><th>Dirección IP</th><th>Primera conexión</th><th>Última conexión</th></tr></thead>
							<tbody>
							<tr v-for="l in locations" :key="l.ip">
								<td class="ps-3"><span class="badge text-bg-secondary me-1" v-if="l.cc">{{ l.cc }}</span>{{ l.city ? l.city + ', ' : '' }}{{ l.country || 'Buscando ubicación…' }}</td>
								<td>{{ l.isp || '—' }}</td>
								<td><samp>{{ l.ip }}</samp></td>
								<td>{{ fmt(l.first_seen) }}</td>
								<td>{{ fmt(l.last_seen) }} <small class="text-muted">({{ ago(l.last_seen) }})</small></td>
							</tr>
							</tbody>
						</table>
					</div>
					<div class="p-2 px-3 border-top d-flex" v-if="locations.length">
						<small class="text-muted">Cada fila es una dirección IP distinta; un mismo lugar puede aparecer varias veces.</small>
						<button class="btn btn-sm btn-outline-danger rounded-3 ms-auto" @click="forget"><i class="bi bi-eraser me-1"></i>Borrar historial</button>
					</div>
				</div>
			</div>

			<!-- Alertas -->
			<div class="d-flex align-items-center gap-3 mb-2">
				<h5 class="mb-0">{{ onlyOpen ? 'Alertas sin revisar' : 'Todas las alertas' }}
					<small class="text-muted">({{ alerts.length }})</small></h5>
				<div class="form-check form-switch mb-0 small">
					<input class="form-check-input" type="checkbox" id="show_rev" v-model="showReviewed">
					<label class="form-check-label" for="show_rev">Mostrar también las revisadas</label>
				</div>
				<button class="btn btn-sm btn-outline-secondary rounded-3 ms-auto" v-if="onlyOpen && alerts.length" @click="ackAll">
					<i class="bi bi-check2-all me-1"></i>Marcar todas como revisadas
				</button>
			</div>

			<div v-if="loading" class="text-muted small"><span class="spinner-border spinner-border-sm me-2"></span>Cargando…</div>
			<div v-else-if="alerts.length === 0" class="card rounded-3">
				<div class="card-body text-center py-5 text-muted">
					<i class="bi bi-shield-check display-6 d-block mb-2 text-success"></i>
					<template v-if="onlyOpen">No hay alertas pendientes. Todo en orden.</template>
					<template v-else>Todavía no se registró ninguna alerta.</template>
				</div>
			</div>
			<div v-else class="d-flex flex-column gap-2">
				<div class="card rounded-3" v-for="a in alerts" :key="a.id" :class="{'opacity-75': a.acknowledged}">
					<div class="card-body py-3 d-flex flex-column flex-lg-row gap-3 align-items-lg-center">
						<div class="d-flex gap-3 align-items-start flex-grow-1">
							<i class="bi fs-4" :class="[kindIcon[a.kind] || 'bi-exclamation-triangle', a.severe ? 'text-danger' : 'text-warning']"></i>
							<div>
								<div class="fw-semibold">
									{{ a.kind_label }}
									<span class="badge rounded-pill text-bg-danger ms-1" v-if="a.action === 'blocked'">Bloqueado automáticamente</span>
									<span class="badge rounded-pill text-bg-warning ms-1" v-else-if="isBlocked(a)">Dispositivo bloqueado</span>
									<span class="badge rounded-pill text-bg-secondary ms-1" v-if="a.acknowledged">Revisada</span>
								</div>
								<div class="small">
									<i class="bi bi-phone me-1"></i><strong>{{ a.peer_name || a.peer.slice(0, 10) + '…' }}</strong>
									<span class="text-muted"> · red {{ a.config }} · {{ fmt(a.ts) }} ({{ ago(a.ts) }})</span>
								</div>
								<div class="small text-muted">{{ a.detail }}
									<span v-if="a.ips && a.ips.length"> — IPs: <samp>{{ a.ips.join(', ') }}</samp></span>
								</div>
							</div>
						</div>
						<div class="d-flex flex-wrap gap-2 justify-content-lg-end">
							<button class="btn btn-sm btn-outline-secondary rounded-3" @click="openLocations(a.config, a.peer, a.peer_name); scrollTop()">
								<i class="bi bi-geo-alt me-1"></i>Ver ubicaciones
							</button>
							<button class="btn btn-sm btn-outline-danger rounded-3" v-if="!isBlocked(a)" @click="block(a)">
								<i class="bi bi-slash-circle me-1"></i>Bloquear
							</button>
							<button class="btn btn-sm btn-outline-secondary rounded-3" v-else @click="unblock(a)">
								<i class="bi bi-unlock me-1"></i>Desbloquear
							</button>
							<button class="btn btn-sm btn-outline-secondary rounded-3" v-if="!a.acknowledged" @click="ack(a)"
							        title="Saca la alerta de la lista de pendientes; no desbloquea ni cambia nada">
								<i class="bi bi-check2 me-1"></i>Marcar revisada
							</button>
						</div>
					</div>
				</div>
			</div>

			<div class="card rounded-3 mt-4">
				<div class="card-body small text-muted">
					<h6 class="text-body"><i class="bi bi-lightbulb me-1"></i>¿Qué hacer si un acceso se está compartiendo?</h6>
					<ol class="mb-0">
						<li><strong>Bloquealo</strong> desde acá: deja de funcionar en todos los equipos que lo tengan.</li>
						<li>En la red, <strong>borrá ese dispositivo y creá uno nuevo</strong> para la persona. Las copias del acceso viejo ya no sirven.</li>
						<li>Entregale el acceso nuevo con <strong>Entregar acceso</strong>, preferentemente con el QR en persona.</li>
					</ol>
					<p class="mt-2 mb-0">
						Nota: un celular que alterna seguido entre Wi-Fi y datos puede generar alguna alerta de "uso simultáneo" aislada.
						Si se repite muchas veces en el mismo día, es muy probable que el acceso esté en dos equipos.
					</p>
				</div>
			</div>
		</div>
	</div>
</template>
