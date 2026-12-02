<script>
import { ref } from 'vue'
import { onClickOutside } from '@vueuse/core'
import "animate.css"
import PeerSettingsDropdown from "@/components/configurationComponents/peerSettingsDropdown.vue";
import LocaleText from "@/components/text/localeText.vue";
import {DashboardConfigurationStore} from "@/stores/DashboardConfigurationStore.js";
import {GetLocale} from "@/utilities/locale.js";
import PeerTagBadge from "@/components/configurationComponents/peerTagBadge.vue";
import {WireguardConfigurationsStore} from "@/stores/WireguardConfigurationsStore.js";

export default {
	name: "peer",
	methods: {
		GetLocale,
		fmt(gb){
			if (!gb || gb <= 0) return "0 MB"
			if (gb < 1) return (gb * 1024).toFixed(1) + " MB"
			return gb.toFixed(2) + " GB"
		}
	},
	components: {
		PeerTagBadge, LocaleText, PeerSettingsDropdown
	},
	props: {
		Peer: Object, ConfigurationInfo: Object, order: Number, searchPeersLength: Number
	},
	setup(){
		const target = ref(null);
		const subMenuOpened = ref(false)
		const dashboardStore = DashboardConfigurationStore()
		const wgStore = WireguardConfigurationsStore()
		onClickOutside(target, event => {
			subMenuOpened.value = false;
		});
		return {target, subMenuOpened, dashboardStore, wgStore}
	},
	computed: {
		securityAlerts(){
			const s = this.wgStore.SecuritySummary?.peers?.[this.$route.params.id]
			return s ? (s[this.Peer.id] || 0) : 0
		},
		neverConnected(){
			const h = this.Peer.latest_handshake
			return !h || h === 'No Handshake' || h === 'N/A'
		},
		getLatestHandshake(){
			// Formatos de wg: "0:01:23", "2 days, 3:04:05"
			const h = this.Peer.latest_handshake || ""
			const m = h.match(/(?:(\d+) days?, )?(\d+):(\d+):(\d+)/)
			if (!m) return h
			const d = parseInt(m[1] || 0), hh = parseInt(m[2]), mm = parseInt(m[3]), ss = parseInt(m[4])
			if (d > 0) return d === 1 ? "1 día" : d + " días"
			if (hh > 0) return hh === 1 ? "1 hora" : hh + " horas"
			if (mm > 0) return mm === 1 ? "1 minuto" : mm + " minutos"
			return ss + " segundos"
		},
		getDropup(){
			return this.searchPeersLength - this.order <= 3
		}
	}
}
</script>

<template>
	<div class="card shadow-sm rounded-3 peerCard"
		 :id="'peer_'+Peer.id"
		:class="{'border-warning': Peer.restricted}">
		<div>
			<div v-if="!Peer.restricted" class="card-header bg-transparent d-flex align-items-center gap-2 border-0 flex-wrap">
				<div class="dot ms-0" :class="{active: Peer.status === 'running'}"></div>
				<small v-if="Peer.status === 'running'" class="text-success fw-semibold">Conectado</small>
				<small v-else-if="neverConnected" class="text-muted">Nunca se conectó</small>
				<small v-else class="text-muted">Desconectado</small>
				<small class="text-muted" v-if="!neverConnected">
					· última actividad hace {{ getLatestHandshake }}
				</small>
				<div style="font-size: 0.8rem" class="ms-auto d-flex gap-2">
					<span class="text-primary" title="Descargado por el dispositivo">
						<i class="bi bi-arrow-down"></i> {{ fmt(Peer.cumu_receive + Peer.total_receive) }}
					</span>
					<span class="text-success" title="Subido por el dispositivo">
						<i class="bi bi-arrow-up"></i> {{ fmt(Peer.cumu_sent + Peer.total_sent) }}
					</span>
				</div>
			</div>
			<div v-else class="border-0 card-header bg-transparent text-warning fw-bold"
			     style="font-size: 0.8rem">
				<i class="bi-lock-fill me-2"></i>
				Bloqueado: este dispositivo no se puede conectar
			</div>
		</div>
		<div class="card-body pt-1" style="font-size: 0.9rem">
			<div class="d-flex align-items-center gap-2 mb-1">
				<h6 class="mb-0">
					<i class="bi bi-phone me-1 text-muted"></i>
					{{Peer.name ? Peer.name : GetLocale('Untitled Peer')}}
				</h6>
				<RouterLink v-if="securityAlerts > 0"
				            :to="{path: '/security', query: {config: $route.params.id, peer: Peer.id, name: Peer.name}}"
				            class="badge rounded-pill text-bg-danger text-decoration-none"
				            title="Hay alertas de seguridad sin revisar para este dispositivo">
					<i class="bi bi-shield-exclamation me-1"></i>{{ securityAlerts }} {{ securityAlerts === 1 ? 'alerta' : 'alertas' }}
				</RouterLink>
				<PeerTagBadge :BackgroundColor="group.BackgroundColor" :GroupName="group.GroupName" :Icon="'bi-' + group.Icon"
					v-for="group in Object.values(ConfigurationInfo.Info.PeerGroups).filter(x => x.Peers.includes(Peer.id))"
				></PeerTagBadge>
			</div>
			<small class="text-muted d-block mb-3">
				IP en la VPN: <samp>{{Peer.allowed_ip}}</samp>
			</small>
			<div class="d-flex align-items-center gap-2">
				<button v-if="!Peer.restricted" class="btn btn-sm btn-primary rounded-3" @click="$emit('deliver')"
				        title="Ver el QR, descargar el archivo o mandar un enlace a la persona">
					<i class="bi bi-send me-1"></i> Entregar acceso
				</button>
				<button v-if="!Peer.restricted" class="btn btn-sm btn-outline-secondary rounded-3" @click="$emit('details')">
					<i class="bi bi-graph-up me-1"></i> Detalles
				</button>
				<RouterLink class="btn btn-sm btn-outline-secondary rounded-3"
				            :to="{path: '/security', query: {config: $route.params.id, peer: Peer.id, name: Peer.name}}"
				            title="Desde qué lugares e IPs se conectó este dispositivo">
					<i class="bi bi-geo-alt"></i>
				</RouterLink>
				<div class="ms-auto px-2 rounded-3 subMenuBtn position-relative"
				     :class="{active: this.subMenuOpened}"
				     title="Más opciones"
				>
					<a role="button" class="text-body"
					   @click="this.subMenuOpened = true">
						<h5 class="mb-0"><i class="bi bi-three-dots"></i></h5>
					</a>
					<Transition name="slide-fade">
						<PeerSettingsDropdown
							:dropup="getDropup"
							@qrcode="this.$emit('qrcode')"
							@configurationFile="this.$emit('configurationFile')"
							@setting="this.$emit('setting')"
							@jobs="this.$emit('jobs')"
							@refresh="this.$emit('refresh')"
							@share="this.$emit('share')"
							@assign="this.$emit('assign')"
							@deliver="this.$emit('deliver')"
							:Peer="Peer"
							:ConfigurationInfo="ConfigurationInfo"
							v-if="this.subMenuOpened"
							ref="target"
						></PeerSettingsDropdown>
					</Transition>
				</div>
			</div>
		</div>
	</div>
</template>

<style scoped>



.subMenuBtn.active{
	background-color: #ffffff20;
}

.peerCard{
	transition: box-shadow 0.1s cubic-bezier(0.82, 0.58, 0.17, 0.9);
}

.peerCard:hover{
	box-shadow: var(--bs-box-shadow) !important;
}
</style>