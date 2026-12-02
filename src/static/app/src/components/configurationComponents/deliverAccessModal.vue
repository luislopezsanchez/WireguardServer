<script setup>
import {computed, nextTick, onMounted, ref} from "vue";
import {useRoute, useRouter} from "vue-router";
import QRCode from "qrcode";
import dayjs from "dayjs";
import {fetchGet, fetchPost} from "@/utilities/fetch.js";
import {DashboardConfigurationStore} from "@/stores/DashboardConfigurationStore.js";

const props = defineProps({selectedPeer: Object})
const emit = defineEmits(['close', 'assign', 'email'])
const route = useRoute()
const router = useRouter()
const store = DashboardConfigurationStore()

const tab = ref('phone')
const loading = ref(true)
const error = ref("")
const conf = ref({file: "", fileName: ""})
const qrCanvas = ref(null)
const copiedWhat = ref("")
const linkLoading = ref(false)
const linkDays = ref(7)
const emailReady = ref(false)
const bigQR = ref(false)

const configName = computed(() => route.params.id)
const peerName = computed(() => props.selectedPeer?.name || "Dispositivo sin nombre")
const hasKey = computed(() => !!props.selectedPeer?.private_key)
const activeLink = computed(() => {
	const l = (props.selectedPeer?.ShareLink || [])[0]
	return l
})
const linkUrl = computed(() => {
	if (!activeLink.value) return ""
	const cross = store.getActiveCrossServer()
	const href = router.resolve({path: "/share", query: {ShareID: activeLink.value.ShareID}}).href
	if (cross) return `${cross.host}/${href}`
	return window.location.origin + window.location.pathname + href
})
const portalUrl = computed(() => window.location.origin + window.location.pathname.replace(/\/$/, '') + "/client")
const whatsappText = computed(() => encodeURIComponent(
	`Hola! Te paso el acceso a la VPN (${peerName.value}).\n` +
	`1) Instalá la app WireGuard: https://www.wireguard.com/install/\n` +
	`2) Abrí este enlace y seguí los pasos (vence el ${fmtDate(activeLink.value?.ExpireDate)}):\n${linkUrl.value}`
))

const drawQR = async () => {
	await nextTick()
	if (qrCanvas.value && conf.value.file){
		QRCode.toCanvas(qrCanvas.value, conf.value.file, {width: bigQR.value ? 420 : 280, margin: 2}, (e) => { if (e) console.error(e) })
	}
}

onMounted(async () => {
	fetchGet("/api/email/ready", {}, (res) => { emailReady.value = !!res.status })
	if (!hasKey.value){ loading.value = false; return }
	await fetchGet("/api/downloadPeer/" + configName.value, {id: props.selectedPeer.id}, (res) => {
		loading.value = false
		if (res.status){
			conf.value = res.data
			drawQR()
		}else{
			error.value = res.message
		}
	})
})

const setTab = (t) => { tab.value = t; if (t === 'phone') drawQR() }

const download = () => {
	const blob = new Blob([conf.value.file], {type: "text/conf"})
	const a = document.createElement("a")
	a.href = URL.createObjectURL(blob)
	a.download = `${conf.value.fileName || 'wireguard'}.conf`
	a.click()
	store.newMessage("WireguardServer", "Se descargó el archivo de configuración", "success")
}

const copy = (text, what) => {
	navigator.clipboard?.writeText(text).then(() => {
		copiedWhat.value = what
		setTimeout(() => copiedWhat.value = "", 1800)
	})
}

const createLink = () => {
	linkLoading.value = true
	fetchPost("/api/sharePeer/create", {
		Configuration: configName.value,
		Peer: props.selectedPeer.id,
		ExpireDate: dayjs().add(linkDays.value, 'd').format("YYYY-MM-DD HH:mm:ss")
	}, (res) => {
		linkLoading.value = false
		if (res.status){
			props.selectedPeer.ShareLink = Array.isArray(res.data) ? res.data : [res.data]
		}else{
			store.newMessage("WireguardServer", "No se pudo crear el enlace: " + res.message, "danger")
		}
	})
}

const stopLink = () => {
	if (!activeLink.value) return
	if (!confirm('¿Revocar el enlace? La persona ya no va a poder abrirlo.')) return
	linkLoading.value = true
	fetchPost("/api/sharePeer/update", {
		ShareID: activeLink.value.ShareID,
		ExpireDate: dayjs().format("YYYY-MM-DD HH:mm:ss")
	}, (res) => {
		linkLoading.value = false
		if (res.status){
			props.selectedPeer.ShareLink = []
			store.newMessage("WireguardServer", "El enlace quedó desactivado", "success")
		}else{
			store.newMessage("WireguardServer", res.message, "danger")
		}
	})
}

const meses = ['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre']
const fmtDate = (d) => { const x = dayjs(d); return `${x.date()} de ${meses[x.month()]} de ${x.year()}, ${x.format('HH:mm')} h` }

const tabs = [
	{key: 'phone', icon: 'bi-phone', label: 'Celular', hint: 'Escaneá el QR'},
	{key: 'computer', icon: 'bi-laptop', label: 'Computadora', hint: 'Descargá el archivo'},
	{key: 'link', icon: 'bi-link-45deg', label: 'A distancia', hint: 'Enlace por WhatsApp o correo'},
	{key: 'portal', icon: 'bi-person-badge', label: 'Portal', hint: 'Cuenta propia del usuario'},
]
</script>

<template>
	<div class="peerSettingContainer w-100 h-100 position-absolute top-0 start-0 overflow-y-scroll">
		<div class="container d-flex h-100 w-100">
			<div class="m-auto modal-dialog-centered dashboardModal" style="width: 760px; max-width: 100%">
				<div class="card rounded-3 shadow flex-grow-1">
					<div class="card-header bg-transparent d-flex align-items-start gap-2 border-0 p-4 pb-2">
						<div>
							<h4 class="mb-1"><i class="bi bi-send me-2"></i>Entregar acceso</h4>
							<div class="text-muted small">
								Dispositivo: <strong>{{ peerName }}</strong> · Red <samp>{{ configName }}</samp>
							</div>
						</div>
						<button type="button" class="btn-close ms-auto" @click="emit('close')"></button>
					</div>

					<div class="card-body px-4 pb-4">
						<div v-if="!hasKey" class="alert alert-warning rounded-3 small">
							Este dispositivo se creó sin clave privada, así que el panel no puede generar su configuración.
							Creá un dispositivo nuevo dejando que el panel genere las claves.
						</div>
						<template v-else>
							<p class="text-muted small mb-3">
								Elegí cómo le pasás el acceso a la persona. Todas las opciones entregan la configuración de
								<strong>este</strong> dispositivo. Usá un dispositivo distinto para cada equipo: si dos equipos
								usan el mismo acceso, se desconectan entre sí.
							</p>
							<div class="row g-2 mb-4">
								<div class="col-6 col-md-3" v-for="t in tabs" :key="t.key">
									<button class="btn w-100 h-100 rounded-3 text-start p-2 border"
									        :class="tab === t.key ? 'btn-primary' : 'bg-body-tertiary'"
									        @click="setTab(t.key)">
										<i class="bi d-block fs-4 mb-1" :class="tab === t.key ? 'bi-check-circle-fill' : t.icon"></i>
										<strong class="d-block small">{{ t.label }}</strong>
										<span class="small opacity-75">{{ t.hint }}</span>
									</button>
								</div>
							</div>

							<div v-if="loading" class="text-center py-4"><span class="spinner-border"></span></div>
							<div v-else-if="error" class="alert alert-danger rounded-3 small">{{ error }}</div>

							<!-- CELULAR -->
							<div v-show="!loading && !error && tab === 'phone'">
								<div class="row g-4 align-items-center">
									<div class="col-md-5 text-center">
										<div class="bg-white rounded-3 d-inline-block p-3 shadow-sm">
											<canvas ref="qrCanvas" style="max-width: 100%; display: block"></canvas>
										</div>
										<div><a role="button" class="small link-secondary" @click="bigQR = !bigQR; drawQR()">
											<i class="bi me-1" :class="bigQR ? 'bi-zoom-out' : 'bi-zoom-in'"></i>{{ bigQR ? 'Achicar' : 'Ampliar' }} código
										</a></div>
									</div>
									<div class="col-md-7">
										<h6>Pasos en el celular</h6>
										<ol class="small mb-3">
											<li>Instalá la app <strong>WireGuard</strong>
												(<a href="https://play.google.com/store/apps/details?id=com.wireguard.android" target="_blank">Android</a> ·
												<a href="https://apps.apple.com/app/wireguard/id1441195209" target="_blank">iPhone</a>).</li>
											<li>Abrila y tocá <strong>+</strong> → <strong>Escanear desde código QR</strong>.</li>
											<li>Apuntá la cámara a este código y poné un nombre al túnel.</li>
											<li>Activá el interruptor. ¡Listo!</li>
										</ol>
										<div class="small text-muted">
											<i class="bi bi-info-circle me-1"></i>
											¿La persona no está con vos? Usá <a role="button" class="link-primary" @click="setTab('link')">A distancia</a>
											para mandarle un enlace.
										</div>
									</div>
								</div>
							</div>

							<!-- COMPUTADORA -->
							<div v-show="!loading && !error && tab === 'computer'">
								<h6>Pasos en la computadora</h6>
								<ol class="small">
									<li>Instalá WireGuard desde <a href="https://www.wireguard.com/install/" target="_blank">wireguard.com/install</a> (Windows, Mac o Linux).</li>
									<li>Descargá el archivo de configuración con el botón de abajo.</li>
									<li>En la app: <strong>Importar túnel(es) desde archivo</strong> y elegí el archivo.</li>
									<li>Tocá <strong>Activar</strong>.</li>
								</ol>
								<div class="d-flex flex-wrap gap-2">
									<button class="btn btn-primary rounded-3" @click="download()">
										<i class="bi bi-download me-2"></i>Descargar {{ conf.fileName || 'configuración' }}.conf
									</button>
									<button class="btn btn-outline-secondary rounded-3" @click="copy(conf.file, 'conf')">
										<i class="bi me-2" :class="copiedWhat === 'conf' ? 'bi-check2' : 'bi-clipboard'"></i>
										{{ copiedWhat === 'conf' ? 'Copiado' : 'Copiar texto de la configuración' }}
									</button>
								</div>
								<div class="small text-muted mt-3">
									<i class="bi bi-shield-exclamation me-1"></i>
									El archivo contiene la clave privada del dispositivo: mandalo sólo a la persona que lo va a usar.
								</div>
							</div>

							<!-- ENLACE -->
							<div v-show="!loading && !error && tab === 'link'">
								<p class="small text-muted mb-2">
									Se crea una página temporal con el QR y el archivo de este dispositivo para que se la mandes a la persona.
									Cuando vence, deja de funcionar. En esa página la persona tiene dos caminos:
								</p>
								<ul class="small text-muted">
									<li>Si la abre en <strong>otro equipo</strong> (por ejemplo, la computadora): que escanee el QR con el celular.</li>
									<li>Si la abre en <strong>el mismo celular</strong> que va a usar la VPN: que toque <strong>Descargar</strong> y, en la app WireGuard, <strong>+ → Importar desde archivo</strong>.</li>
								</ul>
								<div v-if="!activeLink" class="d-flex flex-wrap align-items-center gap-2">
									<label class="small">Vence en</label>
									<select class="form-select form-select-sm rounded-3" style="width: auto" v-model.number="linkDays">
										<option :value="1">1 día</option>
										<option :value="3">3 días</option>
										<option :value="7">7 días</option>
										<option :value="30">30 días</option>
									</select>
									<button class="btn btn-primary rounded-3" :disabled="linkLoading" @click="createLink()">
										<span v-if="linkLoading" class="spinner-border spinner-border-sm me-2"></span>
										<i v-else class="bi bi-link-45deg me-2"></i>Crear enlace
									</button>
								</div>
								<div v-else>
									<div class="small fw-semibold mb-1 text-success"><i class="bi bi-check-circle-fill me-1"></i>Enlace activo, listo para compartir</div>
									<div class="input-group mb-2">
										<input class="form-control form-control-sm rounded-start-3" :value="linkUrl" readonly aria-label="Enlace para compartir">
										<button class="btn btn-sm btn-outline-secondary" @click="copy(linkUrl, 'link')">
											<i class="bi" :class="copiedWhat === 'link' ? 'bi-check2' : 'bi-clipboard'"></i>
											{{ copiedWhat === 'link' ? 'Copiado' : 'Copiar' }}
										</button>
									</div>
									<div class="small mb-3">
										<i class="bi bi-calendar-event me-1"></i>Vence el <strong>{{ fmtDate(activeLink.ExpireDate) }}</strong>
									</div>
									<div class="d-flex flex-wrap gap-2">
										<a class="btn btn-success rounded-3" target="_blank" :href="'https://wa.me/?text=' + whatsappText">
											<i class="bi bi-whatsapp me-2"></i>Enviar por WhatsApp
										</a>
										<button class="btn btn-outline-primary rounded-3" v-if="emailReady" @click="emit('email')">
											<i class="bi bi-envelope me-2"></i>Enviar por correo
										</button>
										<button class="btn btn-link text-danger btn-sm ms-auto" :disabled="linkLoading" @click="stopLink()"
										        title="El enlace deja de funcionar inmediatamente">
											<i class="bi bi-slash-circle me-1"></i>Revocar enlace
										</button>
									</div>
									<div class="small text-muted mt-2" v-if="!emailReady">
										<i class="bi bi-envelope me-1"></i>¿Querés mandarlo por correo? Configurá el servidor de correo (SMTP) en
										<RouterLink to="/settings" @click="emit('close')">Ajustes</RouterLink>, o copiá el enlace y pegalo en tu correo.
									</div>
								</div>
							</div>

							<!-- PORTAL -->
							<div v-show="!loading && !error && tab === 'portal'">
								<p class="small text-muted">
									Útil para clientes que van a usar la VPN por mucho tiempo: la persona tiene <strong>su propia cuenta</strong>
									(correo y contraseña) en el portal y desde ahí descarga sus dispositivos cuando quiera,
									sin que tengas que volver a mandarle nada.
								</p>
								<ol class="small">
									<li>Creá el usuario (o elegí uno existente) y asignale este dispositivo.</li>
									<li>Pasale la dirección del portal y su correo y contraseña.</li>
								</ol>
								<div class="input-group mb-3">
									<span class="input-group-text small">Portal</span>
									<input class="form-control form-control-sm" :value="portalUrl" readonly>
									<button class="btn btn-sm btn-outline-secondary" @click="copy(portalUrl, 'portal')">
										<i class="bi" :class="copiedWhat === 'portal' ? 'bi-check2' : 'bi-clipboard'"></i>
									</button>
								</div>
								<div class="d-flex flex-wrap gap-2">
									<button class="btn btn-primary rounded-3" @click="emit('assign')">
										<i class="bi bi-person-check me-2"></i>Asignar a un usuario existente
									</button>
									<RouterLink :to="{path: '/clients', query: {create: '1', config: configName, peer: selectedPeer.id, name: peerName}}"
									            class="btn btn-outline-primary rounded-3" @click="emit('close')">
										<i class="bi bi-person-plus me-2"></i>Crear usuario nuevo con este dispositivo
									</RouterLink>
								</div>
							</div>
							<div class="d-flex align-items-center gap-2 mt-4 pt-3 border-top">
								<small class="text-muted"><i class="bi bi-shield-lock me-1"></i>
									El QR, el archivo y el enlace dan acceso a la VPN: compartilos sólo con la persona que va a usar este dispositivo.
								</small>
								<button class="btn btn-secondary rounded-3 ms-auto" @click="emit('close')">Cerrar</button>
							</div>
						</template>
					</div>
				</div>
			</div>
		</div>
	</div>
</template>
