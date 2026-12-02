<script setup>
import {reactive, ref, watch} from "vue";
import {DashboardConfigurationStore} from "@/stores/DashboardConfigurationStore.js";
import {fetchGet, fetchPost} from "@/utilities/fetch.js";

const store = DashboardConfigurationStore()
const tg = reactive({enabled: false, bot_token: '', chat_id: ''})
const bk = reactive({enabled: false, interval_hours: '24', keep: '7'})
const saving = ref(false)
const testing = ref(false)

const sync = () => {
	const t = store.Configuration?.Telegram || {}
	tg.enabled = t.enabled === true
	tg.bot_token = typeof t.bot_token === 'string' ? t.bot_token : ''
	tg.chat_id = t.chat_id === undefined || t.chat_id === null ? '' : String(t.chat_id)
	const b = store.Configuration?.Backup || {}
	bk.enabled = b.enabled === true
	bk.interval_hours = String(b.interval_hours ?? '24')
	bk.keep = String(b.keep ?? '7')
}
sync()
watch(() => store.Configuration, sync)

const set = (section, key, value) => new Promise((resolve) => {
	fetchPost("/api/updateDashboardConfigurationItem", {section, key, value}, (res) => resolve(res.status))
})

const saveTelegram = async () => {
	saving.value = true
	const ok = (await set('Telegram', 'bot_token', tg.bot_token.trim()))
		&& (await set('Telegram', 'chat_id', tg.chat_id.trim()))
		&& (await set('Telegram', 'enabled', tg.enabled))
	await store.getConfiguration()
	store.newMessage("WireguardServer", ok ? "Telegram guardado" : "No se pudo guardar", ok ? "success" : "danger")
	saving.value = false
}
const testTelegram = async () => {
	testing.value = true
	await fetchGet("/api/telegram/test", {}, (res) => {
		store.newMessage("WireguardServer", res.status ? "Mensaje de prueba enviado. Revisá Telegram." : (res.message || "No se pudo enviar"), res.status ? "success" : "danger")
		testing.value = false
	})
}
const saveBackup = async () => {
	saving.value = true
	const h = Math.max(1, parseInt(bk.interval_hours) || 24)
	const k = Math.max(1, parseInt(bk.keep) || 7)
	const ok = (await set('Backup', 'interval_hours', String(h)))
		&& (await set('Backup', 'keep', String(k)))
		&& (await set('Backup', 'enabled', bk.enabled))
	await store.getConfiguration()
	store.newMessage("WireguardServer", ok ? "Copias automáticas guardadas" : "No se pudo guardar", ok ? "success" : "danger")
	saving.value = false
}
</script>

<template>
	<div class="card rounded-3" id="telegram">
		<div class="card-header">
			<h6 class="my-2"><i class="bi bi-telegram me-2"></i>Avisos por Telegram</h6>
		</div>
		<div class="card-body d-flex flex-column gap-3">
			<p class="small text-muted mb-0">
				Te llega un mensaje cuando hay una <strong>alerta de seguridad</strong>, un dispositivo se bloquea o desbloquea,
				se bloquea un inicio de sesión por reintentos o se crea una copia de seguridad.
			</p>
			<details class="small">
				<summary class="text-primary" role="button">¿Cómo consigo el token y el chat ID?</summary>
				<ol class="mt-2 mb-0 text-muted">
					<li>En Telegram abrí <strong>@BotFather</strong>, mandá <samp>/newbot</samp> y seguí los pasos. Te da el <strong>token</strong> (algo como <samp>123456:ABC-…</samp>).</li>
					<li>Abrí el chat con tu bot nuevo y mandale cualquier mensaje.</li>
					<li>Abrí <strong>@userinfobot</strong> (o <samp>@RawDataBot</samp>) y te muestra tu <strong>ID</strong>: ese número es el chat ID. Para un grupo, agregá el bot al grupo y usá el ID del grupo (empieza con <samp>-</samp>).</li>
				</ol>
			</details>
			<div class="row g-2">
				<div class="col-md-7">
					<label class="form-label small mb-1" for="tg_token">Token del bot</label>
					<input id="tg_token" type="password" class="form-control form-control-sm rounded-3" autocomplete="off"
					       v-model="tg.bot_token" placeholder="123456789:AA…">
				</div>
				<div class="col-md-5">
					<label class="form-label small mb-1" for="tg_chat">Chat ID</label>
					<input id="tg_chat" class="form-control form-control-sm rounded-3" v-model="tg.chat_id" placeholder="Ej: 123456789">
				</div>
			</div>
			<div class="d-flex flex-wrap align-items-center gap-2">
				<div class="form-check form-switch mb-0">
					<input class="form-check-input" type="checkbox" role="switch" id="tg_enabled" v-model="tg.enabled">
					<label class="form-check-label small" for="tg_enabled">Avisos activados</label>
				</div>
				<button class="btn btn-sm btn-primary rounded-3 ms-auto" :disabled="saving" @click="saveTelegram">
					<i class="bi bi-save me-1"></i>Guardar
				</button>
				<button class="btn btn-sm btn-outline-secondary rounded-3" :disabled="testing || !store.Configuration?.Telegram?.enabled" @click="testTelegram"
				        title="Guardá y activá los avisos antes de probar">
					<span v-if="testing" class="spinner-border spinner-border-sm me-1"></span><i v-else class="bi bi-send me-1"></i>Enviar prueba
				</button>
			</div>
		</div>
	</div>

	<div class="card rounded-3" id="backups">
		<div class="card-header">
			<h6 class="my-2"><i class="bi bi-archive me-2"></i>Copias de seguridad automáticas</h6>
		</div>
		<div class="card-body d-flex flex-column gap-3">
			<p class="small text-muted mb-0">
				Guarda periódicamente las redes VPN, sus dispositivos y la base de datos del panel. Para volver atrás usá
				<strong>Restaurar copia</strong> en Inicio.
			</p>
			<div class="row g-2 align-items-end">
				<div class="col-sm-4">
					<div class="form-check form-switch mb-1">
						<input class="form-check-input" type="checkbox" role="switch" id="bk_enabled" v-model="bk.enabled">
						<label class="form-check-label small" for="bk_enabled">Copias automáticas</label>
					</div>
				</div>
				<div class="col-sm-3">
					<label class="form-label small mb-1" for="bk_h">Cada cuántas horas</label>
					<input id="bk_h" type="number" min="1" class="form-control form-control-sm rounded-3" v-model="bk.interval_hours">
				</div>
				<div class="col-sm-3">
					<label class="form-label small mb-1" for="bk_k">Cuántas guardar</label>
					<input id="bk_k" type="number" min="1" class="form-control form-control-sm rounded-3" v-model="bk.keep">
				</div>
				<div class="col-sm-2 d-flex">
					<button class="btn btn-sm btn-primary rounded-3 ms-auto w-100" :disabled="saving" @click="saveBackup">
						<i class="bi bi-save me-1"></i>Guardar
					</button>
				</div>
			</div>
		</div>
	</div>
</template>
