<script setup>
import {computed, ref} from "vue";
import {WireguardConfigurationsStore} from "@/stores/WireguardConfigurationsStore.js";
import {DashboardConfigurationStore} from "@/stores/DashboardConfigurationStore.js";
import {fetchGet} from "@/utilities/fetch.js";
import LocaleText from "@/components/text/localeText.vue";
import {GetLocale} from "@/utilities/locale.js";

const store = WireguardConfigurationsStore()
const dashboardStore = DashboardConfigurationStore()
const hidden = ref(localStorage.getItem("wgs_getting_started_hidden") === "1")
const toggling = ref(false)

const configs = computed(() => store.Configurations || [])
const first = computed(() => configs.value[0])
const anyOn = computed(() => configs.value.some(c => c.Status))
const anyPeer = computed(() => configs.value.some(c => (c.TotalPeers || 0) > 0))
const anyConnected = computed(() => configs.value.some(c => (c.ConnectedPeers || 0) > 0))
const targetConfig = computed(() => configs.value.find(c => c.Status) || first.value)

const steps = computed(() => [
	{key: 1, done: configs.value.length > 0 && anyOn.value},
	{key: 2, done: anyPeer.value},
	{key: 3, done: anyConnected.value},
])
const doneCount = computed(() => steps.value.filter(s => s.done).length)
const allDone = computed(() => doneCount.value === 3)

const turnOn = () => {
	if (!first.value) return
	toggling.value = true
	fetchGet("/api/toggleWireguardConfiguration", {configurationName: first.value.Name}, (res) => {
		toggling.value = false
		if (res.status){
			dashboardStore.newMessage("WireguardServer", GetLocale("The VPN network is now on"), "success")
			store.getConfigurations()
		}else{
			dashboardStore.newMessage("WireguardServer", res.message, "danger")
		}
	})
}
const hide = () => {
	hidden.value = true
	localStorage.setItem("wgs_getting_started_hidden", "1")
}
const show = () => {
	hidden.value = false
	localStorage.removeItem("wgs_getting_started_hidden")
}
</script>

<template>
	<div class="mb-4" v-if="store.ConfigurationLoaded">
		<div class="card rounded-3 shadow-sm border-primary-subtle" v-if="!hidden && !allDone">
			<div class="card-body p-4">
				<div class="d-flex align-items-start gap-3 mb-3">
					<div>
						<h4 class="mb-1">
							<i class="bi bi-rocket-takeoff me-2"></i>
							<LocaleText t="Getting started"></LocaleText>
						</h4>
						<p class="text-muted mb-0">
							<LocaleText t="Follow these 3 steps to connect your first device to the VPN."></LocaleText>
						</p>
					</div>
					<div class="ms-auto d-flex align-items-center gap-2">
						<span class="small text-muted">{{ doneCount }} de 3 completados</span>
						<button class="btn btn-sm btn-outline-secondary rounded-3" @click="hide()">
							<LocaleText t="Hide guide"></LocaleText>
						</button>
					</div>
				</div>

				<div class="row g-3">
					<!-- Paso 1 -->
					<div class="col-12 col-lg-4">
						<div class="step h-100 p-3 rounded-3 border" :class="{'step-done': steps[0].done}">
							<div class="d-flex align-items-center gap-2 mb-2">
								<span class="step-num" :class="{done: steps[0].done}">
									<i class="bi bi-check-lg" v-if="steps[0].done"></i><span v-else>1</span>
								</span>
								<strong><LocaleText t="Turn on the VPN network"></LocaleText></strong>
							</div>
							<p class="small text-muted mb-3">
								<LocaleText t="The VPN network is the server your devices connect to. While it is off, nobody can connect."></LocaleText>
							</p>
							<span class="small text-success" v-if="steps[0].done">
								<i class="bi bi-check-circle-fill me-1"></i><LocaleText t="Done: the network is running"></LocaleText>
							</span>
							<button v-else-if="first" class="btn btn-sm btn-primary rounded-3" :disabled="toggling" @click="turnOn()">
								<span v-if="toggling" class="spinner-border spinner-border-sm me-2"></span>
								<i v-else class="bi bi-power me-2"></i>
								<LocaleText t="Turn on"></LocaleText> <samp>{{ first.Name }}</samp>
							</button>
							<RouterLink v-else to="/new_configuration" class="btn btn-sm btn-primary rounded-3">
								<i class="bi bi-plus-circle me-2"></i><LocaleText t="Create VPN network"></LocaleText>
							</RouterLink>
						</div>
					</div>
					<!-- Paso 2 -->
					<div class="col-12 col-lg-4">
						<div class="step h-100 p-3 rounded-3 border" :class="{'step-done': steps[1].done, 'step-locked': !steps[0].done}">
							<div class="d-flex align-items-center gap-2 mb-2">
								<span class="step-num" :class="{done: steps[1].done}">
									<i class="bi bi-check-lg" v-if="steps[1].done"></i><span v-else>2</span>
								</span>
								<strong><LocaleText t="Add a device"></LocaleText></strong>
							</div>
							<p class="small text-muted mb-3">
								<LocaleText t="Each phone or computer that will use the VPN is a device. Give it a name (for example: Luis phone) and it is created with its own keys."></LocaleText>
							</p>
							<span class="small text-success" v-if="steps[1].done">
								<i class="bi bi-check-circle-fill me-1"></i><LocaleText t="Done: you already have devices"></LocaleText>
							</span>
							<span v-else-if="!steps[0].done" class="small text-muted"><i class="bi bi-lock me-1"></i>Primero encendé la red</span>
							<RouterLink v-else-if="targetConfig"
							            :to="'/configuration/' + targetConfig.Name + '/peers?add=1'"
							            class="btn btn-sm btn-primary rounded-3">
								<i class="bi bi-phone me-2"></i><LocaleText t="Add Device"></LocaleText>
							</RouterLink>
						</div>
					</div>
					<!-- Paso 3 -->
					<div class="col-12 col-lg-4">
						<div class="step h-100 p-3 rounded-3 border" :class="{'step-done': steps[2].done, 'step-locked': !steps[1].done}">
							<div class="d-flex align-items-center gap-2 mb-2">
								<span class="step-num" :class="{done: steps[2].done}">
									<i class="bi bi-check-lg" v-if="steps[2].done"></i><span v-else>3</span>
								</span>
								<strong><LocaleText t="Connect the device"></LocaleText></strong>
							</div>
							<p class="small text-muted mb-2">
								En la red, tocá <strong>Entregar acceso</strong> en el dispositivo: ahí está el código QR para el celular, el archivo para la computadora o un enlace para mandarle a la persona.
							</p>
							<div class="d-flex flex-wrap gap-2 small mb-1" v-if="!steps[2].done">
								<span class="text-muted">App WireGuard:</span>
								<a href="https://play.google.com/store/apps/details?id=com.wireguard.android" target="_blank" class="badge rounded-pill text-bg-secondary text-decoration-none"><i class="bi bi-android2 me-1"></i>Android</a>
								<a href="https://apps.apple.com/app/wireguard/id1441195209" target="_blank" class="badge rounded-pill text-bg-secondary text-decoration-none"><i class="bi bi-apple me-1"></i>iPhone</a>
								<a href="https://www.wireguard.com/install/" target="_blank" class="badge rounded-pill text-bg-secondary text-decoration-none"><i class="bi bi-laptop me-1"></i>Windows / Mac / Linux</a>
							</div>
							<RouterLink v-if="steps[1].done && !steps[2].done && targetConfig"
							            :to="'/configuration/' + targetConfig.Name + '/peers'"
							            class="btn btn-sm btn-primary rounded-3 mt-2">
								<i class="bi bi-send me-2"></i>Ir a «Entregar acceso»
							</RouterLink>
							<span class="small text-success d-block mt-2" v-if="steps[2].done">
								<i class="bi bi-check-circle-fill me-1"></i><LocaleText t="Done: there is a device connected"></LocaleText>
							</span>
						</div>
					</div>
				</div>
			</div>
		</div>
		<div v-else-if="hidden && !allDone" class="text-end">
			<a role="button" class="small link-secondary" @click="show()">
				<i class="bi bi-rocket-takeoff me-1"></i><LocaleText t="Show getting started guide"></LocaleText>
			</a>
		</div>
	</div>
</template>

<style scoped>
.step-num{
	width: 28px; height: 28px; border-radius: 50%;
	display: inline-flex; align-items: center; justify-content: center;
	background: var(--bs-primary-bg-subtle); color: var(--bs-primary-text-emphasis);
	font-weight: 600; font-size: 0.9rem; flex-shrink: 0;
}
.step-num.done{ background: var(--bs-success); color: #fff; }
.step-locked{ opacity: .55; }
.step-done{ border-color: var(--bs-success-border-subtle) !important; background: var(--bs-success-bg-subtle); }
</style>
