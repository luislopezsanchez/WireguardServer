<script setup lang="ts">
import {DashboardClientAssignmentStore} from "@/stores/DashboardClientAssignmentStore.js";
import LocaleText from "@/components/text/localeText.vue";
import {computed, ref} from "vue";
const assignmentStore = DashboardClientAssignmentStore()
import {GetLocale} from "@/utilities/locale.js";
import ClientGroup from "@/components/clientComponents/clientGroup.vue";
import { fetchGet } from "@/utilities/fetch.js"
import {useRoute} from "vue-router";
import ClientSettings from "@/components/clientComponents/clientSettings.vue";
import { fetchPost } from "@/utilities/fetch.js"
import {DashboardConfigurationStore} from "@/stores/DashboardConfigurationStore.js";

await assignmentStore.getClients();
assignmentStore.getAllConfigurationsPeers();

const searchString = ref("")
const route = useRoute()
const settings = ref(false)
const oidc = computed(() => {
	return Object.fromEntries(
		Object.entries(assignmentStore.clients).filter(
			([key, _])=>Object.keys(assignmentStore.clients).filter(x => x !== 'Local').includes(key)
		)
	)
})

const dashboardStore = DashboardConfigurationStore()
const portalUrl = window.location.origin + window.location.pathname.replace(/\/$/, '') + "/client"
const showCreate = ref(route.query.create === '1')
const deviceName = route.query.name ? String(route.query.name) : ""
const creating = ref(false)
const copied = ref(false)
const newUser = ref({
	Name: "",
	Email: "",
	Password: "",
	ConfigurationName: route.query.config ? String(route.query.config) : "",
	Peer: route.query.peer ? String(route.query.peer) : ""
})
const genPassword = () => {
	const chars = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789"
	let p = ""
	for (let i = 0; i < 8; i++) p += chars[Math.floor(Math.random() * chars.length)]
	newUser.value.Password = p.slice(0, 4) + "-" + p.slice(4) + "7aK"
}
if (!newUser.value.Password) genPassword()
const createUser = async () => {
	creating.value = true
	await fetchPost("/api/clients/createClient", newUser.value, async (res) => {
		creating.value = false
		if (res.status){
			dashboardStore.newMessage("WireguardServer", "Usuario creado. Pasale la dirección del portal, su correo y su contraseña.", "success")
			await assignmentStore.getClients()
			showCreate.value = false
		}else{
			dashboardStore.newMessage("WireguardServer", res.message, "danger")
		}
	})
}
const copyAccess = () => {
	const t = `Portal VPN: ${portalUrl}\nCorreo: ${newUser.value.Email}\nContraseña: ${newUser.value.Password}`
	navigator.clipboard?.writeText(t).then(() => { copied.value = true; setTimeout(() => copied.value = false, 1800) })
}
const totalClients = computed(() => Object.values(assignmentStore.clients || {}).reduce((a, g) => a + (g?.length || 0), 0))

const deleteSuccess = async () => {
	await assignmentStore.getClients();
}
</script>

<template>
<div class="d-flex flex-column h-100">
	<div class="text-body mb-3">
		<div class="d-flex align-items-start gap-3 flex-wrap mb-2">
			<div style="max-width: 760px">
				<h2 class="mb-1">Portal de usuarios</h2>
				<p class="text-muted mb-0">
					Es una página aparte donde cada persona entra con <strong>su correo y contraseña</strong> y descarga
					sólo la configuración de los dispositivos que le asignaste. Es opcional: si preferís, podés entregar el acceso directamente
					desde cada dispositivo con <strong>Entregar acceso</strong> (QR, archivo o enlace).
				</p>
			</div>
			<button class="btn btn-primary rounded-3 ms-md-auto" v-if="!showCreate" @click="showCreate = true">
				<i class="bi bi-person-plus me-2"></i>Crear usuario
			</button>
		</div>
		<div class="input-group input-group-sm" style="max-width: 560px">
			<span class="input-group-text">Dirección del portal</span>
			<input class="form-control" :value="portalUrl" readonly>
			<a class="btn btn-outline-secondary" :href="portalUrl" target="_blank" title="Abrir"><i class="bi bi-box-arrow-up-right"></i></a>
		</div>
	</div>
	<div class="card rounded-3 mb-3 border-primary-subtle" v-if="showCreate">
		<div class="card-body">
			<h5 class="mb-3"><i class="bi bi-person-plus me-2"></i>Nuevo usuario del portal</h5>
			<div class="row g-3">
				<div class="col-md-4">
					<label class="form-label small">Nombre de la persona</label>
					<input class="form-control form-control-sm rounded-3" v-model="newUser.Name" placeholder="Nombre de la persona, ej: Ana Pérez">
				</div>
				<div class="col-md-4">
					<label class="form-label small">Correo electrónico (lo usa para entrar)</label>
					<input class="form-control form-control-sm rounded-3" type="email" v-model="newUser.Email" placeholder="ana@ejemplo.com">
				</div>
				<div class="col-md-4">
					<label class="form-label small">Contraseña</label>
					<div class="input-group input-group-sm">
						<input class="form-control rounded-start-3" v-model="newUser.Password">
						<button class="btn btn-outline-secondary" @click="genPassword()" title="Generar otra"><i class="bi bi-arrow-repeat"></i></button>
					</div>
					<small class="text-muted">Mínimo 8 caracteres con mayúscula, minúscula, número y símbolo.</small>
				</div>
				<div class="col-12" v-if="newUser.Peer">
					<div class="alert alert-info small py-2 mb-0 rounded-3">
						<i class="bi bi-link me-1"></i>Al crearlo, se le asigna el dispositivo <strong>{{ deviceName || newUser.Peer.slice(0, 8) }}</strong>
						de la red <samp>{{ newUser.ConfigurationName }}</samp>.
					</div>
				</div>
			</div>
			<div class="d-flex gap-2 mt-3 flex-wrap">
				<button class="btn btn-primary btn-sm rounded-3" :disabled="creating || !newUser.Email || !newUser.Password" @click="createUser()">
					<span v-if="creating" class="spinner-border spinner-border-sm me-2"></span>Crear usuario
				</button>
				<button class="btn btn-outline-secondary btn-sm rounded-3" :disabled="!newUser.Email" @click="copyAccess()">
					<i class="bi me-1" :class="copied ? 'bi-check2' : 'bi-clipboard'"></i>{{ copied ? 'Copiado' : 'Copiar datos para mandarle' }}
				</button>
				<button class="btn btn-link btn-sm text-muted ms-auto" @click="showCreate = false">Cancelar</button>
			</div>
		</div>
	</div>
	<div class="card rounded-3 mb-3" v-if="totalClients === 0 && !showCreate">
		<div class="card-body text-muted small">
			<i class="bi bi-people me-2"></i>Todavía no hay usuarios en el portal.
			Creá uno con <strong>Crear usuario</strong>; después asignale dispositivos desde su ficha o desde
			<strong>Entregar acceso → Portal de usuarios</strong> en cada dispositivo.
		</div>
	</div>
	<div class="text-body w-100 pb-2 position-relative" style="flex: 1 0 auto; min-height: 420px" v-show="totalClients > 0">

		<div class="w-100 h-100 card rounded-3">
			<Transition name="zoom">
				<ClientSettings v-if="settings" @close="settings = false" class="z-5"></ClientSettings>
			</Transition>
			<div class="border-bottom z-0">
				<div class="d-flex text-body align-items-center sticky-top p-3 bg-body-tertiary rounded-top-3" style="border-top-right-radius: 0 !important;">
					<label for="searchClient"><i class="bi bi-search me-2"></i></label>
					<input
						v-model="searchString"
						id="searchClient"
						class="form-control rounded-3 form-control-sm"
						:placeholder="GetLocale('Search Clients...')"
						type="email" style="width: auto;">
					<button class="btn btn-body ms-auto bg-body-secondary rounded-3 btn-sm" @click="settings = !settings">
						<i class="bi bi-gear-fill me-2"></i>
						<LocaleText t="Settings"></LocaleText>
					</button>
				</div>
			</div>
			<div class="row h-100 g-0">
				<div
					:class="{'hide': route.params.id}"
					class="col-sm-4 border-end d-flex flex-column clientListContainer">
					<div class="d-flex flex-column overflow-y-scroll" style="flex: 1 0 0">
						<ClientGroup :searchString="searchString"
									 v-if="Object.keys(assignmentStore.clients).includes('Local')"
									 :clients="assignmentStore.clients.Local" groupName="Local"></ClientGroup>
						<ClientGroup v-for="(clients, groupName) in oidc"
						             :searchString="searchString"
						             :clients="clients" :groupName="groupName"></ClientGroup>
					</div>
				</div>
				<div
					:class="{'hide': !route.params.id}"
					class="col-sm-8 clientViewerContainer z-0">
					<RouterView></RouterView>
					<div v-if="!route.params.id" class="h-100 d-flex align-items-center justify-content-center text-center text-muted p-4">
						<div>
							<i class="bi bi-person-lines-fill display-6 d-block mb-2"></i>
							Elegí un usuario de la lista para ver sus datos y<br>asignarle o quitarle dispositivos.
						</div>
					</div>
				</div>
			</div>
		</div>
	</div>
</div>
</template>

<style scoped>
@media screen and (max-width: 576px){
	.clientListContainer.hide, .clientViewerContainer.hide{
		display: none !important;
	}

	.clientListContainer{
		border-right: none !important;
		animation: blurIn 0.2s ease-in-out forwards;
	}

	.clientViewerContainer{
		animation: blurIn 0.2s ease-in-out forwards;
	}
}

@keyframes blurIn {
	from{
		filter: blur(8px);
	}
	to{
		filter: blur(0px);
	}
}
</style>