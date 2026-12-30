<script>
	import BlurFade from '$lib/components/BlurFade.svelte';
	import Button from '$lib/components/Button.svelte';
	import Card from '$lib/components/Card.svelte';
	import Input from '$lib/components/Input.svelte';
	import SpotlightInput from '$lib/components/SpotlightInput.svelte';
	import CoolButton from '$lib/components/CoolButton.svelte';
	import { Save, X, ArrowLeft, FilePen } from 'lucide-svelte';
	import { fechaLocal } from '$lib/fechas';

	import { onMount } from 'svelte';
	import { navigate } from '$lib/router.js';
	import { auth } from '$lib/stores/auth.js';
import EmptyState from '$lib/components/EmptyState.svelte';
import LoadingState from '$lib/components/LoadingState.svelte';
import ErrorState from '$lib/components/ErrorState.svelte';

	// Crear reporte como el HUB: datos generales + técnicos adicionales.

	let loading = $state(true);
	let error = $state('');
	let msg = $state('');
	let busy = $state(false);

	let form = $state({
		cliente: '',
		contacto: '',
		correo_contacto: '',
		fecha: fechaLocal(),
		tecnico: '',
		descripcion: '',
		notas: '',
		fecha_inicio: '08:00',
		fecha_fin: '17:00',
		tiempo_traslado: 0.0,
		tiempo_comida: 0,
		maquina_linea: '',
		tecnicos_adicionales: ''
	});

	let tecnicosHub = $state([]);

	function tieneAcceso() {
		try {
			const u = JSON.parse(localStorage.getItem('admon_user') || 'null');
			return !!(u && (u.acceso_reportes || u.acceso_registro_reportes));
		} catch {
			return false;
		}
	}

	function apiHeaders() {
		return { 'Content-Type': 'application/json', ...auth.authHeader() };
	}

	async function cargarTecnicos() {
		try {
			const res = await fetch('/api/usuarios', { headers: auth.authHeader() });
			const data = await res.json().catch(() => []);
			if (res.ok) tecnicosHub = data.filter(u => u.Activo === 1).map(u => u.Nombre);
		} catch {}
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
		await cargarTecnicos();
		loading = false;
	});

	async function guardar() {
		if (!form.cliente.trim()) { error = 'Cliente obligatorio.'; return; }
		if (!form.tecnico.trim()) { error = 'Ingeniero obligatorio.'; return; }
		if (!form.fecha_inicio || !form.fecha_fin) { error = 'Hora inicio y fin obligatorias.'; return; }

		error = '';
		msg = '';
		busy = true;
		try {
			const tecnicosAdic = form.tecnicos_adicionales
				.split(',')
				.map(s => s.trim())
				.filter(Boolean);
			const res = await fetch('/api/reportes', {
				method: 'POST',
				headers: apiHeaders(),
				body: JSON.stringify({
					cliente: form.cliente.trim(),
					contacto: form.contacto.trim(),
					correo_contacto: form.correo_contacto.trim(),
					fecha: form.fecha,
					tecnico: form.tecnico.trim(),
					descripcion: form.descripcion.trim(),
					notas: form.notas.trim(),
					fecha_inicio: form.fecha_inicio,
					fecha_fin: form.fecha_fin,
					tiempo_traslado: parseFloat(form.tiempo_traslado) || 0,
					tiempo_comida: form.tiempo_comida ? 1 : 0,
					maquina_linea: form.maquina_linea.trim(),
					tecnicos_adicionales: tecnicosAdic
				})
			});
			const data = await res.json().catch(() => ({}));
			if (!res.ok) throw new Error(data.detail || 'Error al crear.');
			msg = `✅ Reporte creado: ${data.folio}`;
			setTimeout(() => navigate('/reportes', { replace: true }), 1000);
		} catch (e) {
			error = e.message || 'Error al crear.';
		} finally {
			busy = false;
		}
	}
</script>

<BlurFade>
<div class="page">
	<div class="header">
		<Button variant="secondary" size="sm" onclick={() => navigate('/reportes')} title="Volver"><ArrowLeft size={16} /></Button>
		<h1><FilePen size={20} /> Nuevo Reporte</h1>
	</div>

	{#if loading}
		<LoadingState message="Cargando..." />
	{:else if error}
		<ErrorState message={error} onRetry={cargar} />
	{:else}
		<Card>
			<div class="card-title">Datos del reporte</div>

			<div class="grid-2">
				<div class="field">
					<label for="cliente">Cliente *</label>
					<SpotlightInput id="cliente" name="cliente" bind:value={form.cliente} placeholder="Razón social" />
				</div>
				<div class="field">
					<label for="fecha">Fecha *</label>
					<SpotlightInput id="fecha" name="fecha" type="date" bind:value={form.fecha} />
				</div>
			</div>

			<div class="grid-2">
				<div class="field">
					<label for="contacto">Contacto</label>
					<SpotlightInput id="contacto" name="contacto" bind:value={form.contacto} placeholder="Nombre contacto" />
				</div>
				<div class="field">
					<label for="correo">Correo contacto</label>
					<SpotlightInput id="correo" name="correo" type="email" bind:value={form.correo_contacto} placeholder="email@dominio.com" />
				</div>
			</div>

			<div class="field">
				<label for="tecnico">Ingeniero responsable *</label>
				<select id="tecnico" class="input" bind:value={form.tecnico}>
					<option value="">Selecciona…</option>
					{#each tecnicosHub as t}
						<option value={t}>{t}</option>
					{/each}
				</select>
			</div>

			<div class="field">
				<label for="maquina">Máquina / Línea</label>
				<SpotlightInput id="maquina" name="maquina" bind:value={form.maquina_linea} placeholder="Ej: Línea 3, Inyector 5…" />
			</div>

			<div class="field">
				<label for="descripcion">Descripción del servicio *</label>
				<textarea id="descripcion" class="input" bind:value={form.descripcion} rows="4" placeholder="Detalle del trabajo realizado…"></textarea>
			</div>

			<div class="field">
				<label for="notas">Notas internas</label>
				<textarea id="notas" class="input" bind:value={form.notas} rows="2" placeholder="Solo visible en admon…"></textarea>
			</div>

			<div class="grid-4">
				<div class="field">
					<label for="ini">Hora inicio *</label>
					<SpotlightInput id="ini" name="ini" type="time" bind:value={form.fecha_inicio} />
				</div>
				<div class="field">
					<label for="fin">Hora fin *</label>
					<SpotlightInput id="fin" name="fin" type="time" bind:value={form.fecha_fin} />
				</div>
				<div class="field">
					<label for="traslado">Traslado (h)</label>
					<Input id="traslado" type="number" step="0.5" min="0" bind:value={form.tiempo_traslado} />
				</div>
				<div class="field">
					<label for="comida">Comida</label>
					<select id="comida" class="input" bind:value={form.tiempo_comida}>
						<option value="0">No</option>
						<option value="1">Sí (1h)</option>
					</select>
				</div>
			</div>

			<div class="field">
				<label for="tecnicos_ad">Ingenieros adicionales (separados por coma)</label>
				<SpotlightInput id="tecnicos_ad" name="tecnicos_ad" bind:value={form.tecnicos_adicionales} placeholder="Juan Pérez, María López…" />
				<p class="hint">Deben existir como usuarios activos en HUB.</p>
			</div>

			{#if error}
				<div class="msg err">{error}</div>
			{/if}
			{#if msg}
				<div class="msg ok">{msg}</div>
			{/if}

			<div class="grid-2" style="margin-top: 0.5rem;">
				<Button variant="secondary" fullWidth onclick={() => navigate('/reportes')}><X size={16} /> Cancelar</Button>
				<CoolButton label="Crear reporte" onClick={guardar} disabled={busy} loading={busy} />
			</div>
		</Card>
	{/if}
</div>
</BlurFade>

<style>
	.card-title { font-weight: 700; font-size: var(--font-size-base); margin-bottom: 0.25rem; }
	.hint { font-size: var(--font-size-xs); color: var(--color-text-muted); margin-top: 0.15rem; }
	.msg { padding: 0.6rem 0.75rem; border-radius: 8px; font-size: var(--font-size-sm); margin-bottom: 0.75rem; }
	.msg.err { background: rgba(239,68,68,0.1); color: var(--color-danger); }
	.msg.ok { background: rgba(34,197,94,0.1); color: var(--color-success); }
	.card { margin-bottom: 0.75rem; }
</style>