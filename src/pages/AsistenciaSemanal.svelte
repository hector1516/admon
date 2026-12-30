<!-- Reporte semanal de asistencia automatica (MAC address) -->
<script>
	import BlurFade from '$lib/components/BlurFade.svelte';
	import { onMount } from 'svelte';
	import { api } from '$lib/api';
	import { navigate } from '$lib/router.js';
	import { Loader2, Calendar, ChevronLeft, ChevronRight, Download } from 'lucide-svelte';

	let cargando = $state(true);
	let datos = $state(null);
	let semana = $state('');
	let error = $state('');

	function lunesActual() {
		const hoy = new Date();
		const lunes = new Date(hoy);
		lunes.setDate(hoy.getDate() - hoy.getDay() + (hoy.getDay() === 0 ? -6 : 1));
		return lunes.toISOString().slice(0, 10);
	}

	async function cargar() {
		cargando = true; error = '';
		try {
			const s = semana || lunesActual();
			datos = await api.get('/asistencia/semanal?semana=' + s);
		} catch (e) { error = e?.message || 'Error al cargar'; }
		finally { cargando = false; }
	}

	onMount(() => { semana = lunesActual(); cargar(); });

	function semanaAnterior() {
		const d = new Date(semana + 'T00:00:00');
		d.setDate(d.getDate() - 7);
		semana = d.toISOString().slice(0, 10);
		cargar();
	}

	function semanaSiguiente() {
		const d = new Date(semana + 'T00:00:00');
		d.setDate(d.getDate() + 7);
		semana = d.toISOString().slice(0, 10);
		cargar();
	}

	function fmtFecha(f) {
		if (!f) return '-';
		const d = new Date(f + 'T00:00:00');
		return d.toLocaleDateString('es-MX', { weekday: 'short', day: 'numeric', month: 'short' });
	}
</script>

<div class="page">
	<div class="header">
		<button class="btn btn-sm btn-secondary" onclick={() => navigate('/admin')}>
			<ChevronLeft size={16} /> Volver
		</button>
		<h1><Calendar size={20} /> Asistencia semanal (WiFi)</h1>
	</div>

	{#if error}<p class="error">{error}</p>{/if}

	<div class="mes-nav">
		<button onclick={semanaAnterior}><ChevronLeft size={16} /></button>
		<span>{datos?.semana || semana} - {datos?.semana_fin || ''}</span>
		<button onclick={semanaSiguiente}><ChevronRight size={16} /></button>
	</div>

	{#if cargando}
		<p>Cargando...</p>
	{:else if datos}
		{#each datos.usuarios as u}
			<div class="card" style="margin-bottom: 1rem;">
				<h3>{u.nombre}</h3>
				<table class="tabla">
					<thead><tr><th>Dia</th><th>Entrada</th><th>Salida</th><th>Eventos</th></tr></thead>
					<tbody>
						{#each u.dias as d}
							<tr>
								<td>{d.fecha}</td>
								<td>{d.primera_entrada || '-'}</td>
								<td>{d.ultima_salida || '-'}</td>
								<td>{d.eventos}</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/each}
		{#if datos.usuarios.length === 0}
			<p>Sin registros esta semana.</p>
		{/if}
	{/if}
</div>

<style>
	.page { padding: 1rem; }
	.header { display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1rem; }
	.mes-nav { display: flex; align-items: center; gap: 1rem; margin: 1rem 0; }
	.mes-nav button { background: none; border: 1px solid #ccc; border-radius: 4px; padding: 0.3rem 0.6rem; cursor: pointer; }
	.tabla { width: 100%; border-collapse: collapse; }
	.tabla th, .tabla td { padding: 0.5rem; border: 1px solid #ddd; text-align: left; }
	.error { color: red; }
	.card { margin-bottom: 1rem; }
	@media (max-width: 640px) {
		.tabla { font-size: 0.8rem; }
		.tabla th, .tabla td { padding: 0.3rem; }
	}
</style>
