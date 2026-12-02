<script>
import {fetchGet} from "@/utilities/fetch.js";
import {DashboardConfigurationStore} from "@/stores/DashboardConfigurationStore.js";
import LocaleText from "@/components/text/localeText.vue";
import ProtocolBadge from "@/components/protocolBadge.vue";
import {GetLocale} from "@/utilities/locale.js";

export default {
	name: "configurationCard",
	components: {ProtocolBadge, LocaleText},
	props: {
		c: {
			Name: String,
			Status: Boolean,
			PublicKey: String,
			PrivateKey: String
		},
		delay: String,
		display: String
	},
	data(){
		return{
			configurationToggling: false,
			copied: false
		}
	},
	setup(){
		const dashboardConfigurationStore = DashboardConfigurationStore();
		return {dashboardConfigurationStore}
	},
	methods: {
		GetLocale,
		fmt(gb){
			if (!gb || gb <= 0) return "0 MB"
			if (gb < 1) return (gb * 1024).toFixed(1) + " MB"
			return gb.toFixed(2) + " GB"
		},
		copyKey(){
			navigator.clipboard?.writeText(this.c.PublicKey).then(() => {
				this.copied = true
				setTimeout(() => this.copied = false, 1500)
			})
		},
		toggle(){
			this.configurationToggling = true;
			fetchGet("/api/toggleWireguardConfiguration", {
				configurationName: this.c.Name
			}, (res) => {
				if (res.status){
					this.dashboardConfigurationStore.newMessage("Server",
						`${this.c.Name} ${res.data ? 'is on':'is off'}`)
				}else{
					this.dashboardConfigurationStore.newMessage("Server",
						res.message, 'danger')
				}
				this.c.Status = res.data
				this.configurationToggling = false;
			})
		}
	}
}
</script>

<template>
	<div class="col-12" :class="{'col-lg-6 col-xl-4': this.display === 'Grid'}">
		<div class="card conf_card rounded-3 shadow text-decoration-none">
			<RouterLink :to="'/configuration/' + c.Name + '/peers'" class="card-body d-flex align-items-center gap-3 flex-wrap text-decoration-none">
				<h6 class="mb-0"><span class="dot" :class="{active: c.Status}"></span></h6>
				<h6 class="card-title mb-0 d-flex align-items-center gap-2">
					<samp>{{c.Name}}</samp>
					<small>
						<ProtocolBadge :protocol="c.Protocol" :mini="true"></ProtocolBadge>
					</small>
					<small v-if="c.Info.Description">
						<span class="badge text-bg-info rounded-3 shadow">
							<i class="bi bi-pencil-fill me-2"></i>
							{{ c.Info.Description }}
						</span>
					</small>
				</h6>
				<h6 class="mb-0 ms-auto">
					<i class="bi bi-chevron-right"></i>
				</h6>
			</RouterLink>
			<div class="card-footer d-flex gap-2 flex-column">
				<div class="row">
					<small class="col-6" :class="{'col-md-3': this.display === 'List'}" :title="GetLocale('Total data used by this network')">
						<i class="bi bi-arrow-down-up me-2"></i><LocaleText t="Total"></LocaleText>: {{ fmt(c.DataUsage.Total) }}
					</small>
					<small class="text-primary-emphasis col-6" :class="{'col-md-3': this.display === 'List'}" :title="GetLocale('Data received from devices')">
						<i class="bi bi-arrow-down me-2"></i><LocaleText t="Received"></LocaleText>: {{ fmt(c.DataUsage.Receive) }}
					</small>
					<small class="text-success-emphasis col-6" :class="{'col-md-3': this.display === 'List'}" :title="GetLocale('Data sent to devices')">
						<i class="bi bi-arrow-up me-2"></i><LocaleText t="Sent"></LocaleText>: {{ fmt(c.DataUsage.Sent) }}
					</small>
					<small class="col-6" :class="{'col-md-3 text-md-end ': this.display === 'List'}">
						<span class="dot me-2" :class="{active: c.ConnectedPeers > 0}"></span>
						{{c.TotalPeers}} {{ c.TotalPeers === 1 ? 'dispositivo' : 'dispositivos' }} · {{c.ConnectedPeers}} {{ c.ConnectedPeers === 1 ? 'conectado' : 'conectados' }}
					</small>
				</div>
				<div class="small d-flex flex-column gap-1" v-if="!c.Status || c.TotalPeers === 0">
					<span class="text-warning-emphasis" v-if="!c.Status">
						<i class="bi bi-exclamation-triangle me-1"></i>
						Apagada: nadie se puede conectar. Encendela con el interruptor <strong>Apagada / Encendida</strong> de abajo.
					</span>
					<RouterLink v-if="c.TotalPeers === 0" :to="'/configuration/' + c.Name + '/peers?add=1'" class="link-primary">
						<i class="bi bi-plus-circle me-1"></i><LocaleText t="No devices yet. Add the first one"></LocaleText>
					</RouterLink>
				</div>
				<div class="d-flex gap-2 " :class="[this.display === 'Grid' ? 'flex-column': 'gap-lg-3 flex-column flex-lg-row']">
					<div class="d-flex gap-2 align-items-center">
						<small class="text-muted text-nowrap">
							<strong>
								<LocaleText t="Server public key"></LocaleText>
							</strong>
						</small>
						<small class="mb-0 d-block d-lg-inline-block text-muted">
							<samp style="line-break: anywhere">{{c.PublicKey}}</samp>
						</small>
						<a role="button" class="text-muted" @click.prevent="copyKey()" :title="GetLocale('Copy')">
							<i class="bi" :class="copied ? 'bi-check2 text-success' : 'bi-clipboard'"></i>
						</a>
					</div>
					<div class="form-check form-switch ms-auto">
						<label class="form-check-label" style="cursor: pointer" :for="'switch' + c.PrivateKey">
							<LocaleText t="Turning Off..." v-if="!c.Status && this.configurationToggling"></LocaleText>
							<LocaleText t="Turning On..." v-else-if="c.Status && this.configurationToggling"></LocaleText>
							<LocaleText t="On" v-else-if="c.Status && !this.configurationToggling"></LocaleText>
							<LocaleText t="Off" v-else-if="!c.Status && !this.configurationToggling"></LocaleText>


							<span v-if="this.configurationToggling"
							      class="spinner-border spinner-border-sm ms-2" aria-hidden="true"></span>
						</label>
						<input class="form-check-input"
						       style="cursor: pointer"
						       :disabled="this.configurationToggling"
						       type="checkbox" role="switch" :id="'switch' + c.PrivateKey"
						       @change="this.toggle()"
						       v-model="c.Status"
						>
					</div>
				</div>
			</div>
		</div>
	</div>
</template>

<style scoped>
.fade-enter-active{
	transition-delay: v-bind(delay) !important;
}
</style>