<script>
	import { Key, Lock, ArrowLeft, AlertTriangle } from 'lucide-svelte';

	import { onMount } from 'svelte';
	import { navigate } from '$lib/router.js';
	import { auth } from '$lib/stores/auth.js';
	import { theme } from '$lib/stores/theme.js';
	import {
		passkeySupported,
		hasPasskeyFlag,
		loginWithPasskey,
		registerPasskey,
		randomDeviceName
	} from '$lib/passkey.js';
	import SpotlightInput from '$lib/components/SpotlightInput.svelte';
	import Button from '$lib/components/Button.svelte';
	import CoolButton from '$lib/components/CoolButton.svelte';
	import BlurFade from '$lib/components/BlurFade.svelte';
	import TextGenerate from '$lib/components/effects/TextGenerate.svelte';

	let email = $state('');
	let password = $state('');
	let error = $state('');
	let loading = $state(false);
	let privateMode = $state(false);
	let mode = $state('password');
	let pkSupported = $state(false);
	let suggestLoading = $state(false);
	let suggestName = $state('');

	try {
		localStorage.setItem('__t', '1');
		if (localStorage.getItem('__t') !== '1') privateMode = true;
		localStorage.removeItem('__t');
	} catch {
		privateMode = true;
	}

	onMount(async () => {
		pkSupported = passkeySupported();
		if (pkSupported && hasPasskeyFlag() && !privateMode) {
			mode = 'auto';
			try {
				await loginWithPasskey();
				navigate('/dashboard', { replace: true });
				return;
			} catch {
				mode = 'password';
			}
		}
	});

	function afterPasswordLogin() {
		if (pkSupported && !hasPasskeyFlag() && !privateMode) {
			let nick = '';
			try {
				const u = JSON.parse(localStorage.getItem('admon_user') || 'null');
				nick = (u?.nickname || '').trim();
			} catch {
				nick = '';
			}
			suggestName = nick || randomDeviceName();
			mode = 'suggest';
		} else {
			navigate('/dashboard', { replace: true });
		}
	}

	async function createPasskey() {
		suggestLoading = true;
		error = '';
		try {
			await registerPasskey(suggestName || randomDeviceName());
			navigate('/dashboard', { replace: true });
		} catch (e) {
			error = e.message || 'No se pudo crear la passkey.';
		} finally {
			suggestLoading = false;
		}
	}

	async function usePasskey() {
		loading = true;
		error = '';
		try {
			await loginWithPasskey();
			navigate('/dashboard', { replace: true });
		} catch (e) {
			error = e.message || 'Passkey cancelada o no válida. Usa tu contraseña.';
		} finally {
			loading = false;
		}
	}

	async function login() {
		if (!email || !password) {
			error = 'Por favor, complete todos los campos.';
			return;
		}
		loading = true;
		error = '';
		try {
			await auth.login(email, password);
			afterPasswordLogin();
		} catch (e) {
			error = e.message || 'Usuario o contraseña incorrectos.';
		} finally {
			loading = false;
		}
	}

	function limpiar() {
		email = '';
		password = '';
		error = '';
	}
</script>

<div class="login-page">
	<div class="login-bg" aria-hidden="true"></div>
	<BlurFade delay={0.05}>
		<div class="login-card">
			<img class="logo-img" src="/admon_logo.png" alt="Admon ECCSA" loading="lazy" />
			<h1><TextGenerate text="ADMON" /></h1>
			<p class="subtitle">ECCSA AUTOMATION</p>

			{#if privateMode}
				<div class="error"><AlertTriangle size={15} /> Estás en navegación privada: la sesión NO se guardará al cerrar el navegador. Abre en una pestaña normal para mantener la sesión.</div>
			{/if}

			{#if mode === 'auto'}
				<p class="auto-wait">🔐 Esperando tu huella / Face ID...</p>
				<Button variant="secondary" fullWidth type="button" onclick={() => { mode = 'password'; }}>
					Usar contraseña
				</Button>
			{:else if mode === 'suggest'}
				<div class="suggest">
					<div style="font-size: var(--font-size-3xl)">🔐</div>
					<p><strong>Entra más rápido la próxima vez.</strong><br />Crea tu passkey y usa tu huella o Face ID en este equipo.<br />Se llamará: <strong>“{suggestName}”</strong></p>
					{#if error}
						<div class="error">{error}</div>
					{/if}
					<Button variant="primary" fullWidth type="button" onclick={createPasskey} disabled={suggestLoading}>
						{suggestLoading ? 'Creando...' : 'Crear mi passkey'}
					</Button>
					<Button variant="secondary" fullWidth type="button" style="margin-top:0.5rem" onclick={() => navigate('/dashboard', { replace: true })}>
						Ahora no
					</Button>
				</div>
			{:else}
				{#if pkSupported && !privateMode}
					<Button variant="primary" fullWidth type="button" style="margin-bottom:1rem" onclick={usePasskey} disabled={loading}>
						<Lock size={16} /> Entrar con passkey
					</Button>
					<p class="divider">o con contraseña</p>
				{/if}

				<form onsubmit={(e) => { e.preventDefault(); login(); }}>
					<div class="field">
						<SpotlightInput
							label="Usuario o Correo:"
							type="email"
							id="email"
							name="email"
							placeholder="usuario@ecc-ssa.com.mx o usuario@ecc-sa.com.mx"
							autocomplete="username"
							bind:value={email}
						/>
					</div>

					<div class="field">
						<SpotlightInput
							label="Contraseña:"
							type="password"
							id="password"
							name="password"
							placeholder="Ingrese su contraseña"
							autocomplete="current-password"
							bind:value={password}
						/>
					</div>

					{#if error}
						<div class="error" style="margin-top:1rem;">
							{error}
						</div>
					{/if}

					<div class="field" style="margin-top:1rem;">
						<CoolButton label={loading ? 'Verificando…' : 'Ingresar'} onClick={() => {}} disabled={loading} loading={loading} />
					</div>
					<Button variant="secondary" fullWidth type="button" style="margin-top:0.5rem" onclick={limpiar}>
						<ArrowLeft size={16} /> Limpiar
					</Button>
				</form>
			{/if}
		</div>
	</BlurFade>
</div>

<style>
	.login-page {
		min-height: 100dvh;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 1.5rem;
		position: relative;
		overflow: hidden;
		background: var(--color-bg);
	}
	.login-bg {
		position: absolute;
		inset: 0;
		background: radial-gradient(ellipse at top, var(--color-accent-muted), transparent 60%);
		pointer-events: none;
	}
	.login-card {
		width: 100%;
		max-width: 360px;
		text-align: center;
		background: var(--color-surface);
		border: 1px solid var(--color-border);
		border-radius: 16px;
		padding: 2rem 1.5rem;
		box-shadow: var(--shadow-md);
		position: relative;
		z-index: 1;
	}
	.logo-img {
		width: 120px;
		height: 120px;
		object-fit: cover;
		border-radius: 24px;
		margin-bottom: 0.5rem;
	}
	h1 {
		font-size: var(--font-size-2xl);
		font-weight: 700;
		margin: 0 0 0.15rem;
		letter-spacing: 1px;
		color: var(--color-text);
	}
	.subtitle {
		color: var(--color-text-muted);
		margin: 0 0 2rem;
		font-size: var(--font-size-xs);
		text-transform: uppercase;
		letter-spacing: 2px;
	}
	.field {
		text-align: left;
		margin-bottom: 1rem;
	}
	.auto-wait {
		color: var(--color-text-muted);
		padding: 1.5rem 0;
	}
	.suggest {
		background: var(--color-accent-muted);
		border: 1px solid var(--color-border);
		border-radius: 12px;
		padding: 1.25rem 1rem;
	}
	.suggest p { font-size: var(--font-size-sm); margin: 0.5rem 0 1rem; }
	.divider {
		color: var(--color-text-muted);
		font-size: var(--font-size-xs);
		margin: 0 0 1rem;
	}
	.error {
		background: rgba(234, 67, 53, 0.1);
		color: var(--color-danger);
		padding: 0.75rem;
		border-radius: 8px;
		font-size: var(--font-size-sm);
		margin-bottom: 1rem;
		text-align: left;
	}
</style>