<script setup>
import Qrcode from "@/components/SignIn/qrcode.vue";
import {computed} from "vue";

const props = defineProps([
	'qrcodeData', 'protocol'
])

const emits = defineEmits([
	'back'
])

const amneziaVPN = computed(() => {
	if (props.qrcodeData.amneziaVPN){
		return btoa(props.qrcodeData.amneziaVPN)
	}
	return undefined
})

const download = computed(() => {
	return URL.createObjectURL(new Blob([props.qrcodeData.file], {
		type: 'text/conf'
	}))
})
</script>

<template>
<div class="p-2 position-fixed top-0 start-0 vw-100 vh-100 d-flex qrcodeContainer p-3 overflow-scroll flex-column">
	<div>
		<a role="button" @click="emits('back')" class="btn btn-outline-body rounded-3 btn-sm">
			<i class="me-2 bi bi-chevron-left"></i> Volver
		</a>
	</div>
	<div class="m-auto d-flex gap-3 flex-column p-3" style="max-width: 400px">

		<div class="d-flex flex-column gap-2 align-items-center">
			<Qrcode :content="props.qrcodeData.file"></Qrcode>
			<small class="text-center">
				<i class="bi bi-phone me-1"></i>En el celular: instalá la app {{ protocol === "wg" ? 'WireGuard':'AmneziaWG'}}, tocá + y escaneá este código QR.
			</small>

			<div v-if="amneziaVPN" class="d-flex flex-column gap-2 align-items-center">
				<Qrcode :content="amneziaVPN"></Qrcode>
				<small>
					En el celular: escaneá este código QR con la app AmneziaVPN.
				</small>
			</div>

			<hr class="border-white w-100 my-2">
			<a
				:download="props.qrcodeData.fileName + '.conf'"
				:href="download"
				class="btn bg-primary-subtle border-primary-subtle rounded-3">
				<i class="bi bi-download me-2"></i>Descargar archivo
			</a>
			<small class="text-center text-muted">
				<i class="bi bi-laptop me-1"></i>En la computadora: descargá el archivo e importalo en la app {{ protocol === "wg" ? 'WireGuard':'AmneziaWG'}}.
			</small>

		</div>
	</div>

</div>
</template>

<style scoped>

.qrcodeContainer{
	background-color: #00000050;
	backdrop-filter: blur(8px) brightness(0.7);
	z-index: 9999;
}
</style>