<script>
	import BlurFade from '$lib/components/BlurFade.svelte';
	import { Save, ArrowLeft, FilePen } from 'lucide-svelte';

	import { onMount } from 'svelte';
	import { navigate } from '$lib/router.js';
	import { auth } from '$lib/stores/auth.js';
	import { header, guardarNota } from '$lib/cotizacionesApi.js';
	import { folioFmt } from '$lib/cotizaciones.js';
import EmptyState from '$lib/components/EmptyState.svelte';
import LoadingState from '$lib/components/LoadingState.svelte';
import ErrorState from '$lib/components/ErrorState.svelte';
import Button from '$lib/components/Button.svelte';
import Card from '$lib/components/Card.svelte';

	let { clave } = $props();

	let nota = $state('');
	let folio = $state(null);
	let loading = $state(true);
	let error = $state('');
	let msg = $state('');
	let busy = $state(false);

	function tieneAcceso() {
		try {
			const u = JSON.parse(localStorage.getItem('admon_user') || 'null');
			return !!(u && u.acceso_cotizaciones);
		} catch {
			return false;
		}
	}

	onMount(async () => {
		if (!auth.isLoggedIn()) {
			navigate('/login', { replace: true });
			return;
		}
		if (!tieneAcceso()) {
			navigate('/dashboard', { replace: true });
			return;
		}
		try {
			const h = await header(clave);
			nota = h.nota || '';
			folio = h.folio ?? h.idLocal;
		} catch (e) {
			error = e.message === 'Sesión expirada' ? e.message : `No se pudo cargar (${e.message || 'sin conexión'}).`;
		} finally {
			loading = false;
		}
	});

	async function onGuardar() {
		error = '';
		msg = '';
		busy = true;
		try {
			const r = await guardarNota(clave, nota);
			msg = r.pendiente ? '⏳ Nota guardada offline. Se sincronizará.' : '✅ Nota guardada.';
		} catch (e) {
			error = e.message || 'No se pudo guardar.';
		} finally {
			busy = false;
		}
	}
</script>

<BlurFade>
<div class="page">
	<div class="header">
		<Button variant="secondary" size="sm" on:click={() => navigate(`/cotizaciones/${clave}`)} title="Volver"><ArrowLeft size={16} /></Button>
		<h1><FilePen size={20} /> Nota interna {folio != null ? folioFmt(folio) : ''}</h1>
	</div>

	{#if loading}
		<LoadingState message="Cargando nota..." />
	{:else if error}
		<ErrorState message={error} onRetry={cargar} />
	{:else}
		<Card>
			<div class="field">
				<label for="nt-text">Nota / comentarios:</label>
				<textarea
					id="nt-text"
					class="input"
					rows="8"
					placeholder="Comentarios, detalles adicionales o notas…"
					bind:value={nota}
				></textarea>
			</div>

			{#if error}
				<div class="msg err">{error}</div>
			{/if}
			{#if msg}
				<div class="msg ok">{msg}</div>
			{/if}

			<Button variant="primary btn-block" on:click={onGuardar} disabled={busy}>
				{busy ? 'Guardando…' : '<Save size={16} /> Guardar nota'}
			</Button>
		</Card>
	{/if}
</div>
</BlurFade>

<style>
	.msg { padding: 0.6rem 0.75rem; border-radius: 8px; font-size: var(--font-size-sm); margin-bottom: 0.75rem; }
	.msg.err { background: rgba(239,68,68,0.1); color: var(--color-danger); }
	.msg.ok { background: rgba(34,197,94,0.1); color: var(--color-success); }
	.card { margin-bottom: 0.75rem; }
</style>
