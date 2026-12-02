<script setup lang="ts">
import {computed, ref} from "vue";
import {axiosPost, requestURl} from "@/utilities/request.js";
const email = ref("")
const loading = ref(false)
const verifyCode = ref(false)
import {clientStore} from "@/stores/clientStore.js";
import {useRouter} from "vue-router";
const store = clientStore()
const resendInterval = ref(undefined)
const resendCountdown = ref(120)
const requestToken = async (e) => {
	if (e) e.preventDefault()
	loading.value = true
	const result = await axiosPost("/api/resetPassword/generateResetToken", {
		Email: email.value
	})
	loading.value = false
	if (result.status){
		verifyCode.value = true
		resendCountdown.value = 120;
		resendInterval.value = setInterval(() => {
			resendCountdown.value --;
			if (resendCountdown.value === 0) clearInterval(resendInterval.value)
		}, 1000)
	}else{
		store.newNotification(result.message, "danger")
	}
}

const code = ref("")
const parseCode = () => {
	code.value = code.value.replace(/\D/i, "")
	code.value = code.value.slice(0, 6)
}
const codeReady = computed(() => {
	return /^[0-9]{6}$/.test(code.value)
})
const codeValidated = ref(false)
const validateCode = async (e) => {
	if (e) e.preventDefault()
	loading.value = true
	let codeValidation = await axiosPost("/api/resetPassword/validateResetToken", {
		Email: email.value,
		Token: code.value
	})
	loading.value = false
	if (codeValidation.status){
		codeValidated.value = true
	}else{
		store.newNotification("El código de verificación no es válido o ya venció", "danger")
	}
}

const password = ref("")
const confirmPassword = ref("")
const passwordReady = computed(() => {
	return password.value && confirmPassword.value && password.value === confirmPassword.value
})
const router = useRouter()
const resetPassword = async (e) => {
	if (e) e.preventDefault()
	loading.value = true;
	let reset = await axiosPost("/api/resetPassword", {
		Email: email.value,
		Token: code.value,
		Password: password.value,
		ConfirmPassword: confirmPassword.value
	})
	if (reset.status){
		store.newNotification("¡Listo! Ya podés iniciar sesión con tu contraseña nueva", "success")

		await router.push('/signin')
	}
}
</script>

<template>
<div class="p-3 p-sm-5">
	<Transition name="app" mode="out-in">
		<div v-if="!verifyCode">
			<RouterLink to="signin"
			            role="button"
			            class="btn btn-outline-body btn-sm rounded-3">
				<i class="me-2 bi bi-chevron-left"></i> Volver
			</RouterLink>
			<div class="text-center">
				<h1 class="display-4">No te preocupes</h1>
				<p class="text-muted">Ingresá el correo electrónico de tu cuenta de <strong>WireguardServer · Portal</strong> y te mandamos un código de verificación</p>
			</div>
			<form class="mt-4 d-flex flex-column gap-3" @submit="e => requestToken(e)">
				<div class="form-floating">
					<input type="text"
					       required
					       :disabled="loading"
					       v-model="email"
					       name="email"
					       autocomplete="email"
					       autofocus
					       class="form-control rounded-3 border-0" id="email" placeholder="Correo electrónico">
					<label for="email" class="d-flex">
						<i class="bi bi-person-circle me-2"></i>
						Correo electrónico
					</label>
				</div>
				<button
					:disabled="!email || loading"
					type="submit"
					class="btn btn-primary rounded-3 btn-body px-3 py-2 fw-bold">
				<span v-if="!loading" class="d-block">
					Continuar <i class="bi bi-arrow-right ms-2"></i>
				</span>
					<span v-else class="d-block">
					Cargando...<i class="ms-2 spinner-border spinner-border-sm"></i>
				</span>
				</button>
			</form>
		</div>
		<div v-else-if="verifyCode && !codeValidated">
			<a role="button" class="text-decoration-none text-body" @click="verifyCode = false; code = ''">
				<i class="me-2 bi bi-chevron-left"></i> Volver
			</a>
			<div class="text-center">
				<h1 class="display-4">Ya casi</h1>
				<p class="text-muted">Ingresá el código que te llegó por correo para cambiar tu contraseña</p>
				<p class="text-muted" v-if="resendCountdown > 0">¿No te llegó? Revisá la carpeta de spam o correo no deseado. Podés pedir otro código en {{ resendCountdown }} segundos.</p>
				<a role="button"
				   :class="{disabled: loading}"
				   @click="requestToken()" v-else-if="resendCountdown === 0 && !loading">Reenviar código</a>
			</div>
			<form class="mt-4 d-flex flex-column gap-3" @submit="e => validateCode(e)">
				<div class="form-floating">
					<input type="text"
					       inputmode="numeric"
					       required
					       :disabled="loading"
					       v-model="code"
					       @keyup="parseCode()"
					       autocomplete="one-time-code"
					       autofocus
					       class="form-control rounded-3 border-0" id="token" placeholder="Código de verificación">
					<label for="email" class="d-flex">
						<i class="bi bi-person-circle me-2"></i>
						Código de verificación de 6 dígitos
					</label>
				</div>
				<button
					:disabled="!codeReady || loading"
					type="submit"
					class="btn btn-primary rounded-3 btn-body px-3 py-2 fw-bold">
				<span v-if="!loading" class="d-block">
					Continuar <i class="bi bi-arrow-right ms-2"></i>
				</span>
					<span v-else class="d-block">
					Cargando...<i class="ms-2 spinner-border spinner-border-sm"></i>
				</span>
				</button>
			</form>
		</div>
		<div v-else-if="verifyCode && codeValidated">
			<a role="button" class="text-decoration-none text-body" @click="verifyCode = false; code = ''; codeValidated = false">
				<i class="me-2 bi bi-chevron-left"></i> Volver
			</a>
			<div class="text-center">
				<h1 class="display-4">Último paso</h1>
				<p class="text-muted">Ingresá tu contraseña nueva</p>
			</div>
			<form class="mt-4 d-flex flex-column gap-3" @submit="(e) => resetPassword(e)">
				<div class="form-floating">
					<input type="password"
					       required
					       :disabled="loading"
					       v-model="password"
					       name="password"
					       autocomplete="new-password"
					       autofocus
					       class="form-control rounded-3" id="password" placeholder="Contraseña nueva">
					<label for="password" class="d-flex">
						<i class="bi bi-key me-2"></i>
						Contraseña nueva
					</label>
				</div>
				<div class="form-floating">
					<input type="password"
					       required
					       :disabled="loading"
					       v-model="confirmPassword"
					       name="confirm_password"
					       autocomplete="new-password"
					       autofocus
					       class="form-control rounded-3" id="confirm_password" placeholder="Repetí la contraseña">
					<label for="confirm_password" class="d-flex">
						<i class="bi bi-key me-2"></i>
						Repetí la contraseña
					</label>
					<div id="validationServer03Feedback" class="invalid-feedback">
						Las contraseñas no coinciden
					</div>
				</div>
				<button
					:disabled="!passwordReady || loading"
					type="submit"
					class="btn btn-primary rounded-3 btn-body px-3 py-2 fw-bold">
					<span v-if="!loading" class="d-block">
						Continuar <i class="bi bi-arrow-right ms-2"></i>
					</span>
					<span v-else class="d-block">
						Cargando...<i class="ms-2 spinner-border spinner-border-sm"></i>
					</span>
				</button>
			</form>
		</div>
	</Transition>
	<div>
		<hr class="my-4">
		<div class="d-flex align-items-center">
					<span class="text-muted">
						¿Todavía no tenés cuenta?
					</span>
			<RouterLink  to="/signup"
			             class="text-body text-decoration-none ms-auto fw-bold btn btn-sm btn-outline-body rounded-3">
				Crear cuenta
			</RouterLink>
		</div>
	</div>
</div>
</template>

<style scoped>

</style>