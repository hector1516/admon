<script>
	import BlurFade from '$lib/components/BlurFade.svelte';
	import { Save, Siren, Trash2, X, ArrowLeft, Pencil, Contact, FileText, Folder, Users } from 'lucide-svelte';

	import { onMount } from 'svelte';
	import { navigate } from '$lib/router.js';
	import { auth } from '$lib/stores/auth.js';
	import { clientes } from '$lib/cotizacionesApi.js';
	import { api } from '$lib/api.js';
	import OfflineNotice from '$lib/components/OfflineNotice.svelte';
import EmptyState from '$lib/components/EmptyState.svelte';
import LoadingState from '$lib/components/LoadingState.svelte';
import ErrorState from '$lib/components/ErrorState.svelte';
import Button from '$lib/components/Button.svelte';
import Card from '$lib/components/Card.svelte';
import Input from '$lib/components/Input.svelte';

	// Detalle de cliente como el HUB + administración de sus contactos.
	// Los contactos se muestran con su origen: catálogo (HUB_ContactosClientes,
	// borrable) e historial de cotizaciones (renombrable en todas). Borrar solo
	// quita del catálogo: las cotizaciones conservan su campo Contacto.

	let { id } = $props();
	const idCliente = String(id || '').toUpperCase();

	let loading = $state(true);
	let error = $state('');
	let msg = $state('');
	let busy = $state(false);

	let nombre = $state('');
	let dias = $state(30);
	let contactos = $state([]); // [{contacto, en_catalogo, n_cotizaciones}]
	let editandoContacto = $state(null);
	let nuevoNombreContacto = $state('');

	function tieneAcceso() {
		try {
			const u = JSON.parse(localStorage.getItem('admon_user') || 'null');
			return !!(u && u.acceso_cotizaciones);
		} catch {
			return false;
		}
	}

	function apiHeaders() {
		return { 'Content-Type': 'application/json', ...auth.authHeader() };
	}

	async function cargarContactos() {
		try {
			// api.get: red -> IndexedDB -> copia local. El prefetch de arranque
			// guarda '/clientes/{id}/contactos/detalle' de los 10 primeros
			// clientes, así que sin red se listan los ya consultados.
			contactos = (await api.get(`/clientes/${idCliente}/contactos/detalle`)) || [];
		} catch (e) {
			if (String(e.message || '').includes('Sesión expirada')) throw e;
			// offline sin copia: lista vacía (consistente con el resto del módulo)
			contactos = [];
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
			const lista = await clientes();
			const c = lista.find((x) => String(x.id_cliente || '').toUpperCase() === idCliente);
			if (!c) throw new Error('Cliente no encontrado.');
			nombre = c.nombre || '';
			dias = c.dias_pago ?? 30;
			await cargarContactos();
		} catch (e) {
			error = e.message === 'Sesión expirada' ? e.message : `No se pudo cargar (${e.message || 'sin conexión'}).`;
		} finally {
			loading = false;
		}
	});

	async function guardar() {
		if (!nombre.trim()) {
			error = 'La razón social no puede estar vacía.';
			return;
		}
		error = '';
		msg = '';
		busy = true;
		try {
			const res = await fetch(`/api/clientes/${idCliente}`, {
				method: 'PUT',
				headers: apiHeaders(),
				body: JSON.stringify({ nombre: nombre.trim(), dias_pago: parseInt(dias, 10) || 0 })
			});
			const data = await res.json().catch(() => ({}));
			if (!res.ok) throw new Error(data.detail || 'Error al actualizar.');
			msg = '✅ Cliente actualizado.';
		} catch (e) {
			error = e.message || 'Error al actualizar.';
		} finally {
			busy = false;
		}
	}

	async function eliminar() {
		if (!confirm(`¿Eliminar al cliente ${idCliente}? Si tiene cotizaciones asociadas no se podrá.`)) return;
		error = '';
		msg = '';
		busy = true;
		try {
			const res = await fetch(`/api/clientes/${idCliente}`, { method: 'DELETE', headers: auth.authHeader() });
			const data = await res.json().catch(() => ({}));
			if (!res.ok) throw new Error(data.detail || 'Error al eliminar.');
			navigate('/clientes', { replace: true });
		} catch (e) {
			error = e.message || 'Error al eliminar.';
			busy = false;
		}
	}

	function empezarRenombre(c) {
		msg = '';
		error = '';
		editandoContacto = c;
		nuevoNombreContacto = c;
	}

	// Borrar contacto: SOLO del catálogo HUB_ContactosClientes. Las cotizaciones
	// no se modifican, por eso el backend regresa en_cotizaciones para avisar
	// si seguirá visible en el historial.
	async function borrarContacto(c) {
		const extra = c.n_cotizaciones > 0
			? `\n\nSe quita del catálogo. ${c.n_cotizaciones} cotización(es) lo usan → NO se modifican y seguirá en la lista por el historial.`
			: '\n\nNo pertenece a ninguna cotización: desaparecerá de la lista.';
		if (!confirm(`¿Quitar "${c.contacto}" del catálogo de contactos?${extra}`)) return;
		error = '';
		msg = '';
		busy = true;
		try {
			const res = await fetch(`/api/clientes/${idCliente}/contactos`, {
				method: 'DELETE',
				headers: apiHeaders(),
				body: JSON.stringify({ contacto: c.contacto })
			});
			const data = await res.json().catch(() => ({}));
			if (!res.ok) throw new Error(data.detail || 'Error al quitar el contacto.');
			if (data.borrados > 0 && data.en_cotizaciones > 0) {
				msg = `✅ "${c.contacto}" quitado del catálogo. Seguirá visible por ${data.en_cotizaciones} cotización(es).`;
			} else if (data.borrados > 0) {
				msg = `✅ "${c.contacto}" quitado del catálogo.`;
			} else {
				msg = `ℹ️ "${c.contacto}" no estaba en el catálogo (solo existe en el historial de cotizaciones).`;
			}
			await cargarContactos();
		} catch (e) {
			error = e.message || 'Error al quitar el contacto.';
		} finally {
			busy = false;
		}
	}

	async function guardarRenombre() {
		const nuevo = nuevoNombreContacto.trim();
		if (!nuevo) {
			error = 'El nombre no puede estar vacío.';
			return;
		}
		if (nuevo === editandoContacto) {
			editandoContacto = null;
			return;
		}
		error = '';
		msg = '';
		busy = true;
		try {
			const res = await fetch(`/api/clientes/${idCliente}/contactos`, {
				method: 'PUT',
				headers: apiHeaders(),
				body: JSON.stringify({ anterior: editandoContacto, nuevo })
			});
			const data = await res.json().catch(() => ({}));
			if (!res.ok) throw new Error(data.detail || 'Error al renombrar.');
			msg = `✅ Contacto actualizado en ${data.actualizados ?? 0} cotización(es).`;
			editandoContacto = null;
			await cargarContactos();
		} catch (e) {
			error = e.message || 'Error al renombrar. Revisa tu conexión (requiere red).';
		} finally {
			busy = false;
		}
	}
</script>

<BlurFade>
<div class="page">
	<div class="header">
		<Button variant="secondary" size="sm" onclick={() => navigate('/clientes')} title="Volver"><ArrowLeft size={16} /></Button>
		<h1><Contact size={20} /> {idCliente}</h1>
	</div>

	{#if loading}
		<LoadingState message="Cargando..." />
	{:else if error}
		<ErrorState message={error} onRetry={cargar} />
	{:else}
		<OfflineNotice compacto />
		<Card style="margin-bottom: 0.75rem;">
			<div class="card-title">✏️ Datos del cliente</div>
			<div class="field">
				<label for="cd-nombre">Razón social:</label>
				<Input id="cd-nombre" bind:value={nombre} />
			</div>
			<div class="field">
				<label for="cd-dias">Días de pago:</label>
				<Input id="cd-dias" type="number" bind:value={dias} />
			</div>
			<div class="grid-2" style="margin-bottom: 0.5rem;">
				<Button variant="secondary" fullWidth onclick={() => navigate('/clientes')}><X size={16} /> Cancelar</Button>
				<Button variant="primary" fullWidth onclick={guardar} disabled={busy}><Save size={16} /> Guardar</Button>
			</div>
			<Button variant="danger" fullWidth onclick={eliminar} disabled={busy}><Siren size={16} /> Eliminar cliente</Button>
		</Card>

		<Card>
			<div class="card-title"><Users size={16} /> Contactos del cliente ({contactos.length})</div>
			<p class="hint">
				Catálogo + historial de cotizaciones. ✏️ renombra el contacto en todas sus cotizaciones;
				🗑️ lo quita solo del catálogo (las cotizaciones no cambian).
			</p>
			{#if contactos.length === 0}
				<p style="font-size: var(--font-size-sm); color: var(--color-text-muted);">Sin contactos registrados.</p>
			{:else}
				<div class="list">
					{#each contactos as c}
						<div class="list-card" style="cursor: default;">
							{#if editandoContacto === c.contacto}
								<Input
									bind:value={nuevoNombreContacto}
									placeholder="Nuevo nombre…"
									class="flex-1"
								/>
								<div style="display: flex; gap: 0.4rem; flex-shrink: 0;">
									<Button variant="secondary" size="sm" onclick={() => (editandoContacto = null)}><X size={16} /></Button>
									<Button variant="primary" size="sm" onclick={guardarRenombre} disabled={busy}><Save size={16} /></Button>
								</div>
							{:else}
								<span style="flex: 1; min-width: 0;">
									{c.contacto}
									{#if c.en_catalogo}<span class="tag" title="En el catálogo de contactos"><Folder size={13} /></span>{/if}
									{#if c.n_cotizaciones > 0}
										<span class="tag" title="Usado en {c.n_cotizaciones} cotización(es)"><FileText size={13} /> {c.n_cotizaciones}</span>
									{/if}
								</span>
								{#if c.en_catalogo}
									<Button
										variant="danger"
										size="sm"
										onclick={() => borrarContacto(c)}
										disabled={busy}
										title="Quitar del catálogo (no borra cotizaciones)"
									><Trash2 size={16} /></Button>
								{/if}
								<Button variant="secondary" size="sm" onclick={() => empezarRenombre(c.contacto)} title="Renombrar en todas las cotizaciones"><Pencil size={16} /></Button>
							{/if}
						</div>
					{/each}
				</div>
			{/if}
		</Card>

		{#if error}
			<div class="msg err" style="margin-top: 0.75rem;">{error}</div>
		{/if}
		{#if msg}
			<div class="msg ok" style="margin-top: 0.75rem;">{msg}</div>
		{/if}
	{/if}
</div>
</BlurFade>

<style>
	.card-title { font-weight: 700; font-size: var(--font-size-base); margin-bottom: 0.25rem; }
	.hint { font-size: var(--font-size-xs); color: var(--color-text-muted); }
	.tag {
		font-size: 0.66rem;
		color: var(--color-text-muted);
		background: rgba(148, 163, 184, 0.12);
		border-radius: 999px;
		padding: 0.05rem 0.4rem;
		margin-left: 0.35rem;
		vertical-align: middle;
		white-space: nowrap;
	}
	.msg { padding: 0.6rem 0.75rem; border-radius: 8px; font-size: var(--font-size-sm); margin-bottom: 0.75rem; }
	.msg.err { background: rgba(239,68,68,0.1); color: var(--color-danger); }
	.msg.ok { background: rgba(34,197,94,0.1); color: var(--color-success); }
	.card { margin-bottom: 0.75rem; }
</style>
