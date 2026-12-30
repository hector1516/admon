<script>
	import BlurFade from '$lib/components/BlurFade.svelte';
	import SpotlightInput from '$lib/components/SpotlightInput.svelte';
	import CoolButton from '$lib/components/CoolButton.svelte';
	import { Calendar, Save, ArrowLeft, ArrowRight, Plus, X, Building2 } from 'lucide-svelte';

	import { onMount } from 'svelte';
	import { navigate } from '$lib/router.js';
	import { auth } from '$lib/stores/auth.js';
	import { clientes } from '$lib/cotizacionesApi.js';
	import OfflineNotice from '$lib/components/OfflineNotice.svelte';
	import HoldButton from '$lib/components/HoldButton.svelte';
	import EmptyState from '$lib/components/EmptyState.svelte';
	import LoadingState from '$lib/components/LoadingState.svelte';
	import ErrorState from '$lib/components/ErrorState.svelte';
import Button from '$lib/components/Button.svelte';
import Card from '$lib/components/Card.svelte';
import Input from '$lib/components/Input.svelte';
	import { logError, ERROR_CODES } from '$lib/audit.js';
	import { logClick } from '$lib/audit.js';

	let lista = $state([]);
	let totalClientes = $state(0);
	let paginaActual = $state(1);
	let porPagina = $state(100);
	let loading = $state(true);
	let error = $state('');
	let msg = $state('');
	let busqueda = $state('');
	let busy = $state(false);

	let selId = $state(null);
	let editNombre = $state('');
	let editDias = $state(30);

	let mostrandoNuevo = $state(false);
	let newId = $state('');
	let newNombre = $state('');
	let newDias = $state(30);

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

	let filtrados = $derived(
		!busqueda.trim()
			? lista
			: lista.filter((c) => {
					const q = busqueda.trim().toLowerCase();
					return String(c.id_cliente || '').toLowerCase().includes(q) || String(c.nombre || '').toLowerCase().includes(q);
				})
	);

	async function cargar() {
		loading = true;
		error = '';
		try {
			const res = await clientes({ limit: porPagina, offset: (paginaActual - 1) * porPagina, q: busqueda });
			lista = Array.isArray(res) ? res : (res.items || []);
			totalClientes = Array.isArray(res) ? res.length : (res.total || 0);
		} catch (e) {
			try { logError(ERROR_CODES.API_ERROR, 'clientes', 'Error al cargar clientes', { error: String(e?.message || e) }); } catch {}
			error = e.message === 'Sesión expirada' ? e.message : 'No se pudo cargar. Revisa tu conexión.';
		} finally {
			loading = false;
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
		await cargar();
	});

	function seleccionar(c) {
		msg = '';
		error = '';
		mostrandoNuevo = false;
		if (selId === c.id_cliente) {
			selId = null;
			return;
		}
		selId = c.id_cliente;
		editNombre = c.nombre || '';
		editDias = c.dias_pago ?? 30;
	}

	async function guardarEdicion() {
		if (!editNombre.trim()) {
			error = 'La razón social no puede estar vacía.';
			return;
		}
		error = '';
		msg = '';
		busy = true;
		try {
			const res = await fetch(`/api/clientes/${selId}`, {
				method: 'PUT',
				headers: apiHeaders(),
				body: JSON.stringify({ nombre: editNombre.trim(), dias_pago: parseInt(editDias, 10) || 0 })
			});
			const data = await res.json().catch(() => ({}));
			if (!res.ok) throw new Error(data.detail || 'Error al actualizar.');
			msg = '✅ Cliente actualizado.';
			selId = null;
			await cargar();
		} catch (e) {
			try { logError(ERROR_CODES.API_ERROR, 'clientes', 'Error al actualizar cliente', { error: String(e?.message || e) }); } catch {}
			error = e.message || 'Error al actualizar.';
		} finally {
			busy = false;
		}
	}

	async function eliminar() {
		if (!selId) return;
		if (!confirm(`¿Eliminar al cliente ${selId}? Si tiene cotizaciones asociadas no se podrá.`)) return;
		error = '';
		msg = '';
		busy = true;
		try {
			const res = await fetch(`/api/clientes/${selId}`, { method: 'DELETE', headers: auth.authHeader() });
			const data = await res.json().catch(() => ({}));
			if (!res.ok) throw new Error(data.detail || 'Error al eliminar.');
			msg = '✅ Cliente eliminado.';
			selId = null;
			await cargar();
		} catch (e) {
			try { logError(ERROR_CODES.API_ERROR, 'clientes', 'Error al eliminar cliente', { error: String(e?.message || e) }); } catch {}
			error = e.message || 'Error al eliminar.';
		} finally {
			busy = false;
		}
	}

	async function crear() {
		const idc = newId.trim().toUpperCase();
		if (!idc || !newNombre.trim()) {
			error = 'ID y razón social son obligatorios.';
			return;
		}
		error = '';
		msg = '';
		busy = true;
		try {
			const res = await fetch('/api/clientes', {
				method: 'POST',
				headers: apiHeaders(),
				body: JSON.stringify({ id_cliente: idc, nombre: newNombre.trim(), dias_pago: parseInt(newDias, 10) || 0 })
			});
			const data = await res.json().catch(() => ({}));
			if (!res.ok) throw new Error(data.detail || 'Error al registrar.');
			msg = '🎉 ¡Cliente registrado!';
			mostrandoNuevo = false;
			newId = '';
			newNombre = '';
			newDias = 30;
			await cargar();
		} catch (e) {
			try { logError(ERROR_CODES.API_ERROR, 'clientes', 'Error al registrar cliente', { error: String(e?.message || e) }); } catch {}
			error = e.message || 'Error al registrar.';
		} finally {
			busy = false;
		}
	}
</script>

<BlurFade>
<div class="page">
	<div class="header">
		<Button variant="secondary" size="sm" onclick={() => navigate('/dashboard')} title="Volver"><ArrowLeft size={16} /></Button>
		<h1><Building2 size={20} /> Clientes</h1>
		<div style="flex:1"></div>
		<Button
			variant="primary"
			size="sm"
			onclick={() => {
				mostrandoNuevo = !mostrandoNuevo;
				selId = null;
				error = '';
				msg = '';
			}}
			title="Nuevo cliente"
		>
			<Plus size={16} />
		</Button>
	</div>

	<div class="field">
		<SpotlightInput placeholder="Buscar por ID o razón social…" bind:value={busqueda} on:input={() => { paginaActual = 1; cargar(); }} />
	</div>

	<OfflineNotice />

	{#if mostrandoNuevo}
		<Card style="margin-bottom: 0.75rem; border-color: rgba(255,107,0,0.35);">
			<div class="card-title"><Plus size={16} /> Registrar nuevo cliente</div>
			<div class="field">
				<label for="nc-id">ID (máximo 4 letras):</label>
				<SpotlightInput id="nc-id" name="nc-id" placeholder="Ej: HUSA" bind:value={newId} on:input={() => (newId = newId.toUpperCase().slice(0, 4))} />
			</div>
			<div class="field">
				<label for="nc-nombre">Razón social:</label>
				<SpotlightInput id="nc-nombre" name="nc-nombre" placeholder="Ej: Hussmann América…" bind:value={newNombre} />
			</div>
			<div class="field">
				<label for="nc-dias">Días de pago:</label>
				<Input id="nc-dias" type="number" bind:value={newDias} />
			</div>
			<CoolButton label="Guardar cliente" onClick={crear} disabled={busy} loading={busy} />
		</Card>
	{/if}

	{#if selId}
		<Card style="margin-bottom: 0.75rem; border-color: rgba(255,107,0,0.35);">
			<div class="card-title">✏️ Editar: {selId}</div>
			<div class="field">
				<label for="ec-nombre">Razón social:</label>
				<SpotlightInput id="ec-nombre" name="ec-nombre" bind:value={editNombre} />
			</div>
			<div class="field">
				<label for="ec-dias">Días de pago:</label>
				<Input id="ec-dias" type="number" bind:value={editDias} />
			</div>
			<div class="grid-2" style="margin-bottom: 0.5rem;">
				<Button variant="secondary" fullWidth onclick={() => (selId = null)}><X size={16} /> Cancelar</Button>
				<CoolButton label="Guardar" onClick={guardarEdicion} disabled={busy} loading={busy} />
			</div>
			<HoldButton label="Eliminar cliente" onConfirm={eliminar} disabled={busy} size="md" block={true} />
		</Card>
	{/if}

	{#if error}
		<div class="msg err">{error}</div>
	{/if}
	{#if msg}
		<div class="msg ok">{msg}</div>
	{/if}

	<p style="color: var(--color-text-muted); font-size: var(--font-size-xs);">Mostrando {filtrados.length} de {totalClientes} clientes (página {paginaActual} de {Math.max(1, Math.ceil(totalClientes / porPagina))}).</p>
	{#if totalClientes > porPagina}
		<div style="display: flex; gap: 0.5rem; align-items: center; margin-bottom: 1rem;">
			<Button variant="secondary" disabled={paginaActual <= 1} onclick={() => { paginaActual--; cargar(); }}><ArrowLeft size={16} /> Anterior</Button>
			<Button variant="secondary" disabled={paginaActual >= Math.ceil(totalClientes / porPagina)} onclick={() => { paginaActual++; cargar(); }}>Siguiente <ArrowRight size={16} /></Button>
		</div>
	{/if}

	{#if loading}
		<LoadingState message="Cargando clientes..." />
	{:else if error}
		<ErrorState message={error} onRetry={cargar} />
	{:else if filtrados.length === 0}
		<EmptyState
			title="No hay clientes registrados"
			description="Los clientes se agregan desde el panel de administracion"
		/>
		<div class="empty">No hay clientes registrados.</div>
	{:else}
		<div class="grid">
			{#each filtrados as c (c.id_cliente)}
				<button class="card-cliente" class:selected={selId === c.id_cliente} on:click={() => seleccionar(c)} title="Seleccionar para editar">
					<div class="body">
						<div class="id">{c.id_cliente}</div>
						<div class="nombre">{c.nombre}</div>
						<div class="dias"><Calendar size={16} /> {c.dias_pago ?? 30} días de pago</div>
					</div>
				</button>
			{/each}
		</div>
	{/if}
</div>
</BlurFade>

<style>
	.card-title { font-weight: 700; font-size: var(--font-size-base); margin-bottom: 0.25rem; }
	.msg { padding: 0.6rem 0.75rem; border-radius: 8px; font-size: var(--font-size-sm); margin-bottom: 0.75rem; }
	.msg.err { background: rgba(239,68,68,0.1); color: var(--color-danger); }
	.msg.ok { background: rgba(34,197,94,0.1); color: var(--color-success); }
	.card { margin-bottom: 0.75rem; }
	.empty { text-align: center; color: var(--color-text-muted); padding: 3rem 1rem; font-size: var(--font-size-sm); }

	.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 0.75rem; }

	.card-cliente {
		text-align: left;
		background: var(--color-surface);
		border: 1px solid rgba(255, 255, 255, 0.07);
		border-radius: 12px;
		overflow: hidden;
		padding: 0;
		cursor: pointer;
		transition: transform 0.15s, border-color 0.15s;
		color: inherit;
		font: inherit;
		width: 100%;
	}
	.card-cliente:hover {
		transform: translateY(-3px);
		border-color: rgba(255, 107, 0, 0.5);
	}
	.card-cliente.selected {
		border-color: var(--color-primary, var(--color-primary-light));
		background: rgba(255, 107, 0, 0.08);
	}

	.body { padding: 0.65rem 0.75rem 0.75rem; }
	.id { font-family: ui-monospace, 'Cascadia Mono', monospace; font-weight: 800; font-size: var(--font-size-lg); color: var(--color-primary-light); letter-spacing: 0.5px; margin-bottom: 0.2rem; }
	.nombre { font-size: var(--font-size-sm); font-weight: 600; color: var(--color-text-soft); margin-bottom: 0.25rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
	.dias { font-size: var(--font-size-2xs); color: var(--color-text-muted); }
</style>
