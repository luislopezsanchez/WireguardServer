<script setup lang="ts">
import { ref, reactive } from "vue"
import LocaleText from "@/components/text/localeText.vue";
import OidcSettings from "@/components/clientComponents/clientSettingComponents/oidcSettings.vue";
import { fetchGet, fetchPost } from "@/utilities/fetch.js"
const emits = defineEmits(['close'])
import { DashboardConfigurationStore } from "@/stores/DashboardConfigurationStore"
const dashboardConfigurationStore = DashboardConfigurationStore()
const loading = ref(false)
const values = reactive({
	enableClients: dashboardConfigurationStore.Configuration.Clients.enable
})

const toggling = ref(false)
const updateSettings = async (key: string) => {
	toggling.value = true
	await fetchPost("/api/updateDashboardConfigurationItem", {
		section: "Clients",
		key: key,
		value: dashboardConfigurationStore.Configuration.Clients[key]
	}, async (res) => {
		await dashboardConfigurationStore.getConfiguration()
		toggling.value = false
	})
}
</script>

<template>
<div class="position-absolute w-100 h-100 top-0 start-0 z-1 rounded-3 d-flex p-2" style="background-color: #00000070; z-index: 9999">
	<div class="card m-auto rounded-3" style="width: 700px">
		<div class="card-header bg-transparent d-flex align-items-center gap-2 border-0 p-4 pb-2">
			<h4 class="mb-0">
				Ajustes del portal de usuarios
			</h4>
			<button type="button" class="btn-close ms-auto" @click="emits('close')"></button>
		</div>
		<div class="card-body px-4 d-flex gap-3 flex-column">
			<div class="d-flex align-items-center">
				<h6 class="mb-0">
					Portal de usuarios activo
				</h6>
				<div class="form-check form-switch ms-auto">
					<label class="form-check-label" for="oidc_switch">
						<LocaleText :t="dashboardConfigurationStore.Configuration.Clients.enable ? 'Enabled':'Disabled'"></LocaleText>
					</label>
					<input
						:disabled="toggling"
						v-model="dashboardConfigurationStore.Configuration.Clients.enable"
						@change="updateSettings('enable')"
						class="form-check-input" type="checkbox" role="switch" id="oidc_switch">
				</div>
			</div>
			<hr>
			<div>
				<div class="d-flex align-items-center">
					<h6 class="mb-0">
						Permitir que cualquiera se registre solo
					</h6>
					<div class="form-check form-switch ms-auto">
						<label class="form-check-label" for="sign_up_switch">
							<LocaleText :t="dashboardConfigurationStore.Configuration.Clients.sign_up ? 'Enabled':'Disabled'"></LocaleText>
						</label>
						<input
							:disabled="toggling"
							v-model="dashboardConfigurationStore.Configuration.Clients.sign_up"
							@change="updateSettings('sign_up')"
							class="form-check-input" type="checkbox" role="switch" id="sign_up_switch">
					</div>
				</div>
				<small class="text-muted mb-0">
					Si está activado, cualquier persona que conozca la dirección del portal puede crearse una cuenta (no recibe dispositivos hasta que se los asignes). Recomendado: desactivado; creá los usuarios vos.
				</small>
			</div>
			<div>
				<div class="d-flex align-items-center">
					<h6 class="mb-0">Pedir verificación en dos pasos</h6>
					<div class="form-check form-switch ms-auto">
						<label class="form-check-label" for="totp_required_switch">
							{{ dashboardConfigurationStore.Configuration.Clients.totp_required ? 'Obligatoria' : 'Desactivada' }}
						</label>
						<input
							:disabled="toggling"
							v-model="dashboardConfigurationStore.Configuration.Clients.totp_required"
							@change="updateSettings('totp_required')"
							class="form-check-input" type="checkbox" role="switch" id="totp_required_switch">
					</div>
				</div>
				<small class="text-muted mb-0">
					Si la activás, cada persona tiene que configurar una app de códigos (Google Authenticator, Microsoft Authenticator…)
					la primera vez que entra al portal y escribir un código en cada ingreso. Más seguro, pero más difícil para gente no técnica.
				</small>
			</div>
			<hr>
			<div>
				<OidcSettings mode="Client"></OidcSettings>
				<small class="text-muted mb-0">
					<LocaleText t="Allow clients to access with OpenID"></LocaleText>
				</small>
			</div>

		</div>
	</div>
</div>
</template>

<style scoped>

</style>