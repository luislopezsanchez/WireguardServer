<script setup>
import {computed, ref} from "vue";
import {useRouter} from "vue-router";
const emit = defineEmits(['close'])
const router = useRouter()
const query = ref("")
const open = ref(0)

const go = (path) => { emit('close'); router.push(path) }

// Cada tema: título, ícono, ítems [pregunta/paso, explicación] y un atajo opcional a la pantalla
const sections = [
	{
		icon: "bi-diagram-3", title: "¿Qué es cada cosa?",
		items: [
			["Red VPN", "Es el servidor WireGuard (por ejemplo «wg0»): tiene un puerto y un rango de direcciones propio. Normalmente alcanza con una sola red para todos."],
			["Dispositivo", "Cada celular, computadora o router que se conecta. Cada uno tiene su propio acceso (claves e IP). Usá un dispositivo distinto por equipo: si dos equipos usan el mismo acceso, se desconectan entre sí."],
			["Entregar acceso", "El botón de cada dispositivo para pasarle la configuración a la persona: código QR, archivo, enlace temporal o portal."],
			["Portal de usuarios", "Una página aparte (dirección del panel + «/client») donde cada persona entra con su correo y contraseña y descarga sólo los dispositivos que le asignaste. Es opcional."],
			["Alertas de seguridad", "Avisos automáticos cuando un acceso parece compartido o se usa desde lugares raros."],
			["Encendida / Apagada", "Si la red está apagada nadie se puede conectar. Se enciende con el interruptor de la tarjeta de la red en Inicio, o dentro de la red."],
		]
	},
	{
		icon: "bi-rocket-takeoff", title: "Primeros pasos",
		link: ["Ir a Inicio", "/"],
		items: [
			["1. Encendé la red", "En Inicio, en la tarjeta de la red (por ejemplo «wg0»), mové el interruptor a «Encendida»."],
			["2. Agregá un dispositivo", "Entrá a la red y tocá «Agregar dispositivo». Sólo hace falta un nombre que lo identifique, como «Celular de Ana». La IP y las claves se generan solas."],
			["3. Entregá el acceso", "Al crearlo se abre «Entregar acceso». Elegí cómo pasárselo a la persona (ver la sección siguiente)."],
			["4. Comprobá que conecta", "Cuando la persona activa la VPN en su equipo, el dispositivo aparece como «Conectado» con el punto verde."],
		]
	},
	{
		icon: "bi-send", title: "Pasarle el acceso a una persona",
		items: [
			["Está con vos y tiene celular", "«Entregar acceso» → «Celular». La persona instala la app WireGuard, toca + → «Escanear desde código QR», escanea y activa el túnel."],
			["Es una computadora", "«Entregar acceso» → «Computadora» → «Descargar archivo». En la app WireGuard: «Importar túnel(es) desde archivo» y después «Activar»."],
			["Está lejos", "«Entregar acceso» → «A distancia» → elegí cuántos días dura y «Crear enlace». Mandalo por WhatsApp (botón directo) o copiá el enlace. Si lo abre en otro equipo, escanea el QR con el celular; si lo abre en el mismo celular, toca «Descargar» y lo importa en la app."],
			["Prefiere una cuenta propia", "«Entregar acceso» → «Portal»: asigná el dispositivo a un usuario existente o creá uno nuevo. La persona entra al portal con su correo y contraseña."],
			["Cuidado", "El QR, el archivo y el enlace dan acceso a la VPN: compartilos sólo con quien va a usar ese dispositivo. Un enlace se puede revocar antes de que venza."],
		]
	},
	{
		icon: "bi-person-badge", title: "Portal de usuarios",
		link: ["Ir al Portal de usuarios", "/clients"],
		items: [
			["Crear un usuario", "Portal de usuarios → «Crear usuario»: nombre, correo y contraseña (podés generar una). Con «Copiar datos para mandarle» tenés el texto listo para enviar."],
			["Asignar dispositivos", "Elegí el usuario en la lista y asignale los dispositivos que puede ver. También se hace desde «Entregar acceso» → «Portal»."],
			["Verificación en dos pasos", "Por defecto está desactivada para que entrar sea simple. Si la activás (Portal de usuarios → Ajustes), cada persona tiene que configurar una app de códigos la primera vez."],
			["Registro libre", "Desactivado por defecto: sólo vos creás cuentas. Si lo activás, cualquiera que conozca la dirección del portal puede registrarse (no ve nada hasta que le asignes un dispositivo)."],
			["Olvidó su contraseña", "Desde el portal puede pedir un código por correo, si configuraste el servidor de correo (SMTP) en Ajustes. Si no, creale una cuenta nueva o cambiásela desde su ficha."],
		]
	},
	{
		icon: "bi-shield-lock", title: "Seguridad y control de accesos",
		link: ["Ir a Alertas de seguridad", "/security"],
		items: [
			["Bloquear o desbloquear un dispositivo", "En el dispositivo, menú «⋯» → «Bloquear acceso». Deja de poder conectarse pero no se borra. Para volver a habilitarlo: «⋯» → «Desbloquear acceso»."],
			["Detectar accesos compartidos", "Alertas de seguridad avisa si un acceso se usa en dos equipos a la vez, si cambia de país en minutos, si se conecta desde un país no permitido o desde un lugar nuevo. Podés elegir «Solo avisar» o «Avisar y bloquear»."],
			["Limitar a ciertos países", "En Alertas de seguridad → «Países permitidos», escribí los códigos separados por coma (por ejemplo «UY, AR»). Vacío = todos."],
			["Ver desde dónde se conectó", "En el dispositivo, botón con el ícono de ubicación: muestra ciudad, país, proveedor e IP de cada conexión."],
			["Si un acceso se compartió", "Bloquealo, borrá ese dispositivo y creá uno nuevo para la persona: las copias del acceso viejo dejan de servir. Entregale el nuevo, mejor con el QR en persona."],
			["Límite de datos o vencimiento", "En el dispositivo, «⋯» → «Tareas programadas»: por ejemplo «si el consumo total supera 50 GB, bloquear» o «en tal fecha, bloquear». Sirve para accesos temporales o por plan."],
		]
	},
	{
		icon: "bi-gear", title: "Ajustes útiles",
		link: ["Ir a Ajustes", "/settings"],
		items: [
			["Avisos por Telegram", "Ajustes → «Avisos por Telegram»: pegá el token de tu bot y tu chat ID, activá y tocá «Enviar prueba». Te llegan las alertas de seguridad, bloqueos y copias de seguridad."],
			["Copias de seguridad", "Ajustes → «Copias de seguridad automáticas»: cada cuántas horas y cuántas guardar. Se guardan las redes, sus dispositivos y el panel."],
			["Volver atrás una red", "En Inicio → «Restaurar copia»: elegí la red y la fecha de la copia."],
			["Tu contraseña y verificación en dos pasos", "Ajustes → «Ajustes de la cuenta»: cambiá usuario y contraseña, y activá la verificación en dos pasos para el panel."],
			["Correo (SMTP)", "Ajustes → servidor de correo: necesario para mandar accesos por correo y para que la gente recupere su contraseña del portal."],
		]
	},
	{
		icon: "bi-life-preserver", title: "Si algo no funciona",
		items: [
			["El dispositivo no conecta", "Revisá que la red esté encendida y que el dispositivo no esté bloqueado. El puerto UDP de la red (por defecto 51820) tiene que estar abierto en el firewall del servidor. Verificá también que la hora del equipo sea correcta."],
			["Conecta pero no navega", "Probá desconectar y volver a conectar. Si sigue igual, revisá el DNS del dispositivo («⋯» → «Ajustes del dispositivo») y que la red tenga salida a Internet (Ajustes de la red VPN)."],
			["Dice «Conectado» pero la persona no lo usa", "«Conectado» significa que hubo actividad en los últimos minutos. Si sospechás que otro está usando el acceso, mirá Alertas de seguridad y la lista de ubicaciones del dispositivo."],
			["El panel anda lento", "El servidor está lejos y la red puede ser inestable. Recargá con Ctrl+F5; si no responde, esperá un minuto y volvé a entrar."],
			["La persona perdió el celular", "Bloqueá o borrá ese dispositivo enseguida y creale uno nuevo en el equipo nuevo."],
		]
	},
]

const norm = (s) => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "")
const filtered = computed(() => {
	const q = norm(query.value.trim())
	if (!q) return sections
	return sections
		.map(s => ({...s, items: s.items.filter(it => norm(it[0] + " " + it[1]).includes(q) || norm(s.title).includes(q))}))
		.filter(s => s.items.length)
})
const isOpen = (i) => query.value.trim() ? true : open.value === i
</script>

<template>
	<div class="peerSettingContainer w-100 h-100 position-fixed top-0 start-0 overflow-y-scroll" style="background-color: rgba(0,0,0,.72); z-index: 1055">
		<div class="container d-flex h-100 w-100 py-4">
			<div class="m-auto" style="max-width: 760px; width: 100%">
				<div class="card rounded-3 shadow flex-grow-1">
					<div class="card-header bg-transparent d-flex align-items-center gap-2 border-0 p-4 pb-2">
						<h4 class="mb-0"><i class="bi bi-question-circle me-2"></i>Ayuda</h4>
						<button type="button" class="btn-close ms-auto" @click="emit('close')" title="Cerrar"></button>
					</div>
					<div class="card-body px-4 pb-4 d-flex flex-column gap-2" style="max-height: calc(85vh - 90px); overflow-y: auto">
						<div class="input-group mb-3 position-sticky top-0" style="z-index: 2">
							<span class="input-group-text rounded-start-3"><i class="bi bi-search"></i></span>
							<input class="form-control rounded-end-3" v-model="query" autofocus id="helpSearch"
							       placeholder="Buscá una duda: «QR», «bloquear», «portal», «no conecta»…">
						</div>
						<div v-if="filtered.length === 0" class="text-muted small p-3 text-center">
							No encontré nada con «{{ query }}». Probá con otra palabra.
						</div>
						<div class="card rounded-3" v-for="(s, i) in filtered" :key="s.title">
							<a role="button" class="card-header bg-transparent d-flex align-items-center text-decoration-none text-body py-3"
							   @click="open = open === i ? -1 : i">
								<i class="bi me-2" :class="s.icon"></i>
								<strong>{{ s.title }}</strong>
								<i class="bi ms-auto" :class="isOpen(i) ? 'bi-chevron-up' : 'bi-chevron-down'"></i>
							</a>
							<div class="card-body" v-if="isOpen(i)">
								<dl class="mb-0">
									<template v-for="(it, j) in s.items" :key="j">
										<dt class="small">{{ it[0] }}</dt>
										<dd class="small text-muted" style="max-width: 62ch" :class="{'mb-0': j === s.items.length - 1 && !s.link}">{{ it[1] }}</dd>
									</template>
								</dl>
								<button v-if="s.link" class="btn btn-sm btn-outline-primary rounded-3 mt-2" @click="go(s.link[1])">
									<i class="bi bi-arrow-right me-1"></i>{{ s.link[0] }}
								</button>
							</div>
						</div>
						<div class="d-flex flex-wrap gap-3 small mt-2">
							<a href="https://www.wireguard.com/install/" target="_blank" class="link-primary">
								<i class="bi bi-download me-1"></i>Descargar la app WireGuard
							</a>
							<a href="https://github.com/luislopezsanchez/WireguardServer" target="_blank" class="link-secondary">
								<i class="bi bi-github me-1"></i>Código y novedades de WireguardServer
							</a>
						</div>
					</div>
				</div>
			</div>
		</div>
	</div>
</template>
