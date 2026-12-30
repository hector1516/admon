<script>
	import BlurFade from '$lib/components/BlurFade.svelte';
	import SpotlightInput from '$lib/components/SpotlightInput.svelte';
	import CoolButton from '$lib/components/CoolButton.svelte';
	import Button from '$lib/components/Button.svelte';
	import Card from '$lib/components/Card.svelte';
	import { Save, ArrowLeft, Plus, CheckCircle, XCircle } from 'lucide-svelte';

	import { onMount } from 'svelte';
	import { navigate } from '$lib/router.js';
	import { auth } from '$lib/stores/auth.js';
	import { crear, clienteNombre, clienteContactos } from '$lib/cotizacionesApi.js';
	import { logError, ERROR_CODES } from '$lib/audit.js';
	import { logClick } from '$lib/audit.js';

	let idCliente = $state('');
	let nombreCliente = $state(null);
	let buscando = $state(false);
	let contactos = $state([]);
	let modoContacto = $state('existe'); // existe | nuevo
	let contactoSel = $state('');
	let contactoNuevo = $state('');
	let descripcion = $state('');
	let error = $state('');
	let msg = $state('');
	let busy = $state(false);
	let timer = null;

	function tieneAcceso() {
		try {
			const u = JSON.parse(localStorage.getItem('admon_user') || 'null');
			return !!(u && u.acceso_cotizaciones);
		} catch {
			return false;
		}
	}

	onMount(() => {
		if (!auth.isLoggedIn()) navigate('/login', { replace: true });
		else if (!tieneAcceso()) navigate('/dashboard', { replace: true });
	});

	async function lookup() {
		const idc = idCliente.trim().toUpperCase();
		nombreCliente = null;
		contactos = [];
		if (!idc) return;
		buscando = true;
		try {
			nombreCliente = await clienteNombre(idc);
			if (nombreCliente) contactos = await clienteContactos(idc);
			if (contactos.length === 0) {
				modoContacto = 'nuevo';
			} else {
				modoContacto = 'existe';
			}
			contactoSel = '';
		} catch (e) {
			logError(ERROR_CODES.COT_CREATE, 'Error al crear cotizacion', { error: e.message });
			error = e.message === 'Sesión expirada' ? e.message : '';
		} finally {
			buscando = false;
		}
	}

	function onIdInput() {
		idCliente = idCliente.toUpperCase().slice(0, 4);
		clearTimeout(timer);
		timer = setTimeout(lookup, 500);
	}

	let contactoFinal = $derived(
		(contactos.length === 0 || modoContacto === 'nuevo') ? contactoNuevo.trim() :
		(contactoSel === 'nuevo' ? contactoNuevo.trim() : contactoSel)
	);

	let listo = $derived(
		idCliente.trim() && nombreCliente && (contactoFinal || contactoNuevo.trim()) && descripcion.trim() && !busy
	);

	async function onCrear() {
		error = '';
		msg = '';
		busy = true;
		try {
			const contacto = contactoFinal || contactoNuevo.trim();
		const r = await crear({ id_cliente: idCliente, contacto: contacto, descripcion: descripcion.trim() });
			if (r.pendiente) msg = '⏳ Guardada offline. Se sincronizará al volver la red.';
			navigate(`/cotizaciones/${r.folio ?? r.folioKey}`);
		} catch (e) {
			error = e.message || 'No se pudo crear.';
			busy = false;
		}
	}
</script>

<BlurFade>
<div class="page">
	<div class="header">
		<Button variant="secondary" size="sm" on:click={() => navigate('/cotizaciones_materiales')} title="Volver"><ArrowLeft size={16} /></Button>
		<h1><Plus size={20} /> Nueva cotización</h1>
	</div>

	<Card>
		<div class="field">
			<label for="nc-id">ID de cliente (máximo 4 letras):</label>
			<SpotlightInput
				id="nc-id"
				name="nc-id"
				placeholder="Ej: HUSA, JCEC…"
				bind:value={idCliente}
				on:input={onIdInput}
			/>
		</div>

		{#if buscando}
			<p class="hint">Buscando cliente…</p>
		{:else if idCliente.trim() && nombreCliente === null}
			<div class="msg err"><XCircle size={15} /> El ID de cliente no existe en la base de datos.</div>
		{:else if nombreCliente}
			<div class="msg ok"><CheckCircle size={15} /> Cliente: <strong>{nombreCliente}</strong></div>
		{/if}

		{#if nombreCliente}
			{#if contactos.length > 0}
				<div class="field">
					<label for="nc-contacto">Contacto (historial del cliente):</label>
					<select
						id="nc-contacto"
						class="input"
						bind:value={contactoSel}
						on:change={() => (modoContacto = contactoSel === 'nuevo' ? 'nuevo' : 'existe')}
					>
						<option value="">-- Seleccionar contacto --</option>
						{#each contactos as c}
							<option value={c}>{c}</option>
						{/each}
						<option value="nuevo">[+] Registrar nuevo contacto…</option>
					</select>
				</div>
			{/if}
			{#if contactos.length === 0 || modoContacto === 'nuevo'}
				<div class="field">
					<label for="nc-contacto-nuevo">Nombre del contacto:</label>
					<SpotlightInput
						id="nc-contacto-nuevo"
						name="nc-contacto-nuevo"
						placeholder="Nombre completo del contacto…"
						bind:value={contactoNuevo}
					/>
				</div>
			{/if}
		{/if}

		<div class="field">
			<label for="nc-desc">Descripción breve:</label>
			<textarea
				id="nc-desc"
				class="input"
				rows="3"
				placeholder="Objeto o descripción general de la cotización…"
				bind:value={descripcion}
			></textarea>
		</div>

		{#if error}
			<div class="msg err">{error}</div>
		{/if}
		{#if msg}
			<div class="msg ok">{msg}</div>
		{/if}

		<CoolButton label="Crear cotización" onClick={onCrear} disabled={!listo} loading={busy} />
	</Card>
</div>
</BlurFade>

<style>
	.msg { padding: 0.6rem 0.75rem; border-radius: 8px; font-size: var(--font-size-sm); margin-bottom: 0.75rem; }
	.msg.err { background: rgba(239,68,68,0.1); color: var(--color-danger); }
	.msg.ok { background: rgba(34,197,94,0.1); color: var(--color-success); }
	.hint { font-size: var(--font-size-xs); color: var(--color-text-muted); }
	.card { margin-bottom: 0.75rem; }
	select.input { appearance: auto; }
</style>
