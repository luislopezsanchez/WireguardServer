<script setup>
import LocaleText from "@/components/text/localeText.vue";
import {onMounted, ref} from "vue";

const props = defineProps({
	protocol: String,
	mini: false
})
</script>

<template>
<div class="position-relative">
	<span class="badge wireguardBg rounded-3 shadow z-1"
		  v-if="protocol === 'wg'">
		WireGuard
	</span>
	<span class="badge amneziawgBg rounded-3 shadow"
		  v-else-if="protocol === 'awg'">
		AmneziaWG
	</span>
</div>
</template>

<style scoped>
</style>