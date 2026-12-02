<script setup async>
import {computed, onMounted, ref, watch} from "vue";
import {DashboardConfigurationStore} from "@/stores/DashboardConfigurationStore.js";
import {fetchGet, fetchPost} from "@/utilities/fetch.js";
import {useRoute} from "vue-router";
import LocaleText from "@/components/text/localeText.vue";
import EndpointAllowedIps from "@/components/configurationComponents/newPeersComponents/endpointAllowedIps.vue";
import AllowedIPsInput from "@/components/configurationComponents/newPeersComponents/allowedIPsInput.vue";
import DnsInput from "@/components/configurationComponents/newPeersComponents/dnsInput.vue";
import NameInput from "@/components/configurationComponents/newPeersComponents/nameInput.vue";
import PrivatePublicKeyInput from "@/components/configurationComponents/newPeersComponents/privatePublicKeyInput.vue";
import BulkAdd from "@/components/configurationComponents/newPeersComponents/bulkAdd.vue";
import PresharedKeyInput from "@/components/configurationComponents/newPeersComponents/presharedKeyInput.vue";
import MtuInput from "@/components/configurationComponents/newPeersComponents/mtuInput.vue";
import PersistentKeepAliveInput
	from "@/components/configurationComponents/newPeersComponents/persistentKeepAliveInput.vue";
import {WireguardConfigurationsStore} from "@/stores/WireguardConfigurationsStore.js";
import NotesInput from "./newPeersComponents/notesInput.vue";

const dashboardStore = DashboardConfigurationStore()
const wireguardStore = WireguardConfigurationsStore()
const peerData = ref({
	bulkAdd: false,
	bulkAddAmount: 0,
	name: "",
	allowed_ips: [],
	private_key: "",
	public_key: "",
	DNS: dashboardStore.Configuration.Peers.peer_global_dns,
	endpoint_allowed_ip: dashboardStore.Configuration.Peers.peer_endpoint_allowed_ip,
	notes: "",
	keepalive: parseInt(dashboardStore.Configuration.Peers.peer_keep_alive),
	mtu: parseInt(dashboardStore.Configuration.Peers.peer_mtu),
	preshared_key: "",
	preshared_key_bulkAdd: Boolean(dashboardStore.Configuration.Peers.peer_preshared_key_default),
	allowed_ips_validation: true,
})
const availableIp = ref([])
const saving = ref(false)

const route = useRoute()
await fetchGet("/api/getAvailableIPs/" + route.params.id, {}, (res) => {
	if (res.status){
		availableIp.value = res.data;
	}
})

const emits = defineEmits(['close', 'addedPeers'])

const getProtocol = computed(() => {
	return wireguardStore.Configurations.find(x => x.Name === route.params.id).Protocol;
})

const allRequireFieldsFilled = computed(() => {
	let status = true;
	if (peerData.value.bulkAdd){
		if(peerData.value.bulkAddAmount.length === 0 || peerData.value.bulkAddAmount > availableIp.value.length){
			status = false;
		}
	}else{
		let requireFields =
			["allowed_ips", "private_key", "public_key", "endpoint_allowed_ip", "keepalive", "mtu"]
		requireFields.forEach(x => {
			if (peerData.value[x].length === 0) status = false;
		});
	}
	return status;
})

const peerCreate = () => {
	saving.value = true
	fetchPost("/api/addPeers/" + route.params.id, peerData.value, (res) => {
		if (res.status){
			dashboardStore.newMessage("WireguardServer", "Dispositivo creado", "success")
			emits('addedPeers')
		}else{
			dashboardStore.newMessage("Server", res.message, "danger")
		}
		saving.value = false;
	})
}

watch(() => {
	return peerData.value.bulkAddAmount
}, () => {
	if (peerData.value.bulkAddAmount > availableIp.value.length){
		peerData.value.bulkAddAmount = availableIp.value.length
	}
})
</script>

<template>
	<div class="peerSettingContainer w-100 h-100 position-absolute top-0 start-0 overflow-y-scroll" ref="editConfigurationContainer">
		<div class="container d-flex h-100 w-100">
			<div class="m-auto modal-dialog-centered dashboardModal" style="width: 720px; max-width: 100%">
				<div class="card rounded-3 shadow flex-grow-1">
					<div class="card-header bg-transparent d-flex align-items-start gap-2 border-0 p-4 pb-2">
						<div>
							<h4 class="mb-1"><i class="bi bi-phone me-2"></i>Agregar dispositivo</h4>
							<p class="text-muted small mb-0">
								Un dispositivo es cada celular, computadora o router que se va a conectar a la red
								<samp>{{ route.params.id }}</samp>. Sólo necesitás ponerle un nombre.
							</p>
						</div>
						<button type="button" class="btn-close ms-auto" @click="emits('close')" title="Cerrar"></button>
					</div>
					<div class="card-body px-4 pb-4">
						<div class="d-flex flex-column gap-2" v-if="!peerData.bulkAdd">
							<NameInput :saving="saving" :data="peerData"></NameInput>
							<div class="small text-muted">
								<i class="bi bi-magic me-1"></i>
								El panel le asigna una dirección dentro de la VPN y genera sus claves automáticamente.
								Al terminar te mostramos cómo pasarle el acceso.
							</div>
						</div>
						<div class="alert alert-info small rounded-3 mb-0" v-else>
							<i class="bi bi-collection me-1"></i>
							Modo <strong>varios a la vez</strong>: indicá la cantidad en Opciones avanzadas. Los nombres e IPs se generan solos.
						</div>
						<div class="accordion my-3" id="peerAddModalAccordion">
							<div class="accordion-item">
								<h2 class="accordion-header">
									<button class="accordion-button collapsed rounded-3" type="button"
									        data-bs-toggle="collapse" data-bs-target="#peerAddModalAccordionAdvancedOptions">
										<i class="bi bi-sliders me-2"></i>Opciones avanzadas
										<small class="text-muted ms-2">(crear varios, cambiar IP, claves o DNS)</small>
									</button>
								</h2>
								<div id="peerAddModalAccordionAdvancedOptions"
								     class="accordion-collapse collapse collapsed" data-bs-parent="#peerAddModalAccordion">
									<div class="accordion-body rounded-bottom-3">
										<div class="d-flex flex-column gap-3">
											<BulkAdd :saving="saving" :data="peerData" :availableIp="availableIp"></BulkAdd>
											<template v-if="!peerData.bulkAdd">
												<NotesInput :saving="saving" :data="peerData"></NotesInput>
												<PrivatePublicKeyInput :saving="saving" :data="peerData"></PrivatePublicKeyInput>
												<AllowedIPsInput :availableIp="availableIp" :saving="saving" :data="peerData"></AllowedIPsInput>
											</template>
											<DnsInput :saving="saving" :data="peerData"></DnsInput>
											<EndpointAllowedIps :saving="saving" :data="peerData"></EndpointAllowedIps>
											<div class="row gy-3">
												<div class="col-sm" v-if="!peerData.bulkAdd">
													<PresharedKeyInput :saving="saving" :data="peerData" :bulk="peerData.bulkAdd" :defaultEnabled="Boolean(dashboardStore.Configuration.Peers.peer_preshared_key_default)"></PresharedKeyInput>
												</div>
												<div class="col-sm">
													<MtuInput :saving="saving" :data="peerData"></MtuInput>
												</div>
												<div class="col-sm">
													<PersistentKeepAliveInput :saving="saving" :data="peerData"></PersistentKeepAliveInput>
												</div>
												<div class="col-12" v-if="peerData.bulkAdd">
													<div class="form-check form-switch">
														<input class="form-check-input" type="checkbox" role="switch"
														       v-model="peerData.preshared_key_bulkAdd"
														       id="bullAdd_PresharedKey_Switch" checked>
														<label class="form-check-label" for="bullAdd_PresharedKey_Switch">
															<small class="fw-bold">
																<LocaleText t="Pre-Shared Key"></LocaleText> <LocaleText t="Enabled" v-if="peerData.preshared_key_bulkAdd"></LocaleText><LocaleText t="Disabled" v-else></LocaleText>
															</small>
														</label>
													</div>
												</div>
											</div>
										</div>
									</div>
								</div>
							</div>
						</div>
						<div class="d-flex gap-2 mt-2">
							<button class="ms-auto btn btn-outline-secondary rounded-3" @click="emits('close')">Cancelar</button>
							<button class="btn btn-primary rounded-3 px-3"
							        :disabled="!allRequireFieldsFilled || saving"
							        @click="peerCreate()"
							>
								<span v-if="saving" class="spinner-border spinner-border-sm me-2"></span>
								<i class="bi bi-plus-circle me-2" v-else></i>
								{{ saving ? 'Agregando…' : (peerData.bulkAdd ? 'Agregar dispositivos' : 'Agregar dispositivo') }}
							</button>
						</div>
					</div>
				</div>
			</div>
		</div>
	</div>
</template>

<style scoped>

</style>
