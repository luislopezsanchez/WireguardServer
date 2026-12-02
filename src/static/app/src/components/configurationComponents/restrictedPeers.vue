<script>
import LocaleText from "@/components/text/localeText.vue";
export default {
	name: "restrictedPeers",
	components: {LocaleText}
}
</script>

<template>
<div class="container">
	<div class="mb-4">
		<RouterLink to="peers" is="div" class="d-flex align-items-center gap-4 text-decoration-none">
			<h3 class="mb-0 text-body">
				<i class="bi bi-chevron-left"></i>
			</h3>
			<h3 class="text-body mb-0"><LocaleText t="Restricted Peers"></LocaleText></h3>
		</RouterLink>

	</div>
</div>
</template>

<style scoped>

</style>