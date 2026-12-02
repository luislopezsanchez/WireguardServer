import {createWebHashHistory, createRouter} from "vue-router";
import Index from "@/views/index.vue";
import SignIn from "@/views/signin.vue";
import SignUp from "@/views/signup.vue";
import axios from "axios";
import {axiosGet, requestURl} from "@/utilities/request.js";
import {clientStore} from "@/stores/clientStore.js";
import Settings from "@/views/settings.vue";
import ForgotPassword from "@/views/forgotPassword.vue";

const router = createRouter({
	history: createWebHashHistory(),
	routes: [
		{
			path: '/',
			component: Index,
			meta: {
				auth: true,
				title: "Mis conexiones VPN"
			},
			name: "Home"
		},
		{
			path: '/settings',
			component: Settings,
			meta: {
				auth: true,
				title: "Ajustes"
			},
			name: "Settings"
		},
		{
			path: '/signin',
			component: SignIn,
			name: "Sign In",
			meta: { title: "Iniciar sesión" }
		},
		{
			path: '/signup',
			component: SignUp,
			name: "Sign Up",
			meta: { title: "Crear cuenta" }
		},
		{
			path: '/signout',
			name: "Sign Out",
			meta: { title: "Cerrar sesión" }
		},
		{
			path: '/forgotPassword',
			name: "Forgot Password",
			meta: { title: "Recuperar contraseña" },
			component: ForgotPassword
		}
	]
})
router.beforeEach(async (to, from, next) => {
	const store = clientStore()
	if (to.path === "/signup" && !store.serverInformation.SignUp.enable){
		next('/signin')
		store.newNotification("La creación de cuentas está desactivada. Pedile acceso al administrador.", "warning")
	}

	if (to.path === '/signout'){
		await axios.get(requestURl('/api/signout')).then(() => {
			next('/signin')
		}).catch(() => {
			next('/signin')
		});
		store.newNotification("Tu sesión terminó. Iniciá sesión de nuevo.", "warning")
	}else{
		if (to.meta.auth){
			const status = await axiosGet('/api/validateAuthentication')
			if (status){
				next()
			}else{
				store.newNotification("Tu sesión terminó. Iniciá sesión de nuevo.", "warning")
				next('/signin')
			}
		}else{
			next()
		}
	}
})

router.afterEach((to, from, next) => {
	document.title = (to.meta && to.meta.title ? to.meta.title + ' | ' : '') + 'WireguardServer · Portal'
})

export default router