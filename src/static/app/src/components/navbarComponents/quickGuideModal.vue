<script setup>
import LocaleText from "@/components/text/localeText.vue";
import {ref} from "vue";
const emit = defineEmits(['close', 'openAssistant'])
const open = ref(0)
const sections = [
	{
		icon: "bi-diagram-3",
		title: "¿Qué es cada cosa?",
		items: [
			["Red VPN", "Es un servidor WireGuard (por ejemplo wg0). Tiene un puerto y un rango de IPs propio. Normalmente alcanza con una sola."],
			["Dispositivo", "Cada celular, computadora o router que se conecta a la VPN. Cada uno tiene sus propias claves y su propia IP dentro de la red."],
			["Usuario", "Una cuenta para que otra persona entre a un portal y vea o descargue solo los dispositivos que le asignaste. Es opcional."],
			["Encendida / Apagada", "Si la red está apagada nadie se puede conectar. Se enciende con el interruptor de la tarjeta de la red."],
		]
	},
	{
		icon: "bi-phone",
		title: "Conectar un celular o una computadora",
		items: [
			["1. Agregá el dispositivo", "Entrá a la red (por ejemplo wg0) y tocá «Agregar dispositivo». Poné un nombre que lo identifique, como «Celular de Ana»."],
			["2. Instalá la app", "En el equipo instalá la app oficial WireGuard (Android, iPhone, Windows, Mac o Linux)."],
			["3. Importá la configuración", "En el celular: abrí el dispositivo en el panel y escaneá el código QR con la app. En la computadora: descargá el archivo .conf e importalo en la app."],
			["4. Activá el túnel", "En la app activá la conexión. En el panel el punto del dispositivo se pone verde cuando está conectado."],
		]
	},
	{
		icon: "bi-shield-lock",
		title: "Controlar el acceso",
		items: [
			["Bloquear un dispositivo", "Desde el menú del dispositivo elegí «Bloquear acceso». Deja de poder conectarse pero no se borra; lo podés desbloquear cuando quieras."],
			["Límite de datos o vencimiento", "En el dispositivo, «Tareas programadas»: por ejemplo «si el consumo total supera 50 GB, bloquear» o «en tal fecha, bloquear». Sirve para planes o accesos temporales."],
			["Compartir por enlace", "Generá un enlace temporal para que la persona descargue su configuración sin entrar al panel."],
		]
	},
	{
		icon: "bi-life-preserver",
		title: "Si algo no funciona",
		items: [
			["El dispositivo no conecta", "Revisá que la red esté encendida, que el puerto UDP de la red (por defecto 51820) esté abierto en el firewall y que la hora del equipo sea correcta."],
			["Conecta pero no navega", "Revisá el DNS del dispositivo y que la red tenga salida a Internet (reglas de NAT en «Ajustes de la red»)."],
			["Copias de seguridad", "El servidor guarda copias automáticas de las redes. Para volver atrás usá «Restaurar copia» en Inicio."],
		]
	},
]
</script>

<template>
	<div class="peerSettingContainer w-100 h-100 position-absolute top-0 start-0 overflow-y-scroll">
		<div class="container d-flex h-100 w-100">
			<div class="m-auto modal-dialog-centered dashboardModal" style="max-width: 760px; width: 100%">
				<div class="card rounded-3 shadow flex-grow-1">
					<div class="card-header bg-transparent d-flex align-items-center gap-2 border-0 p-4 pb-2">
						<h4 class="mb-0">
							<i class="bi bi-question-circle me-2"></i>Guía rápida
						</h4>
						<button type="button" class="btn-close ms-auto" @click="emit('close')"></button>
					</div>
					<div class="card-body px-4 pb-4 d-flex flex-column gap-2">
						<p class="text-muted mb-2">Todo lo necesario para usar el panel, explicado en simple.</p>
						<div class="card rounded-3" v-for="(s, i) in sections" :key="i">
							<a role="button" class="card-header bg-transparent d-flex align-items-center text-decoration-none text-body py-3"
							   @click="open = open === i ? -1 : i">
								<i class="bi me-2" :class="s.icon"></i>
								<strong>{{ s.title }}</strong>
								<i class="bi ms-auto" :class="open === i ? 'bi-chevron-up' : 'bi-chevron-down'"></i>
							</a>
							<div class="card-body" v-if="open === i">
								<dl class="mb-0">
									<template v-for="(it, j) in s.items" :key="j">
										<dt class="small">{{ it[0] }}</dt>
										<dd class="small text-muted" :class="{'mb-0': j === s.items.length - 1}">{{ it[1] }}</dd>
									</template>
								</dl>
							</div>
						</div>
						<div class="d-flex flex-wrap gap-3 small mt-2">
							<a href="https://www.wireguard.com/install/" target="_blank" class="link-primary">
								<i class="bi bi-download me-1"></i>Descargar la app WireGuard
							</a>
							<a href="https://docs.wgdashboard.dev/" target="_blank" class="link-secondary">
								<i class="bi bi-book me-1"></i>Documentación completa (en inglés)
							</a>
						</div>
					</div>
				</div>
			</div>
		</div>
	</div>
</template>
