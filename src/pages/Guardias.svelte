<!-- Guardias de fin de semana -->
<script>
	import BlurFade from '$lib/components/BlurFade.svelte';
	import { onMount } from 'svelte';
	import { api } from '$lib/api';
	import { Loader2, Plus, Trash2, Calendar, ChevronLeft, ChevronRight, Shield } from 'lucide-svelte';

	let cargando = $state(true);
	let guardias = $state([]);
	let usuarios = $state([]);
	let error = $state('');
	let aviso = $state('');
	let mes = $state(new Date().getMonth() + 1);
	let anio = $state(new Date().getFullYear());
	let nuevo = $state({ fecha_inicio: '', fecha_fin: '', id_usuario: '', tipo: 'fin_semana', notas: '' });
	let generando = $state(false);
	let idsRotacion = $state('');


	async function cargar() {
		cargando = true; error = '';
		try {
			const [g, u] = await Promise.all([
				api.get(`/guardias?mes=${mes}&anio=${anio}`),
				api.get('/usuarios'),
			]);
			guardias = g?.guardias || [];
			let listaU = [];
			if (u && u.usuarios) listaU = u.usuarios;
			else if (Array.isArray(u)) listaU = u;
			usuarios = listaU.filter(function(x) { return x.Activo !== 0 && x.Activo !== false; });
		} catch (e) { error = e?.message || 'Error al cargar guardias'; }
		finally { cargando = false; }
	}

	onMount(cargar);

	async function crearNueva() {
		if (!nuevo.fecha_inicio || !nuevo.fecha_fin || !nuevo.id_usuario) {
			error = 'Completa fecha inicio, fin e ingeniero';
			return;
		}
		try {
			await api.post('/guardias', {
				fecha_inicio: nuevo.fecha_inicio,
				fecha_fin: nuevo.fecha_fin,
				id_usuario: parseInt(nuevo.id_usuario),
				tipo: nuevo.tipo,
				notas: nuevo.notas || null,
			});
			aviso = 'Guardia creada';
			nuevo = { fecha_inicio: '', fecha_fin: '', id_usuario: '', tipo: 'fin_semana', notas: '' };
			await cargar();
		} catch (e) { error = e?.message || 'Error al crear'; }
	}

	async function eliminar(id) {
		if (!confirm('¿Eliminar esta guardia?')) return;
		try {
			await api.delete(`/guardias/${id}`);
			aviso = 'Eliminada';
			await cargar();
		} catch (e) { error = e?.message || 'Error al eliminar'; }
	}

	async function generarRotacion() {
		if (!idsRotacion.trim()) { error = 'Ingresa IDs de usuarios separados por coma'; return; }
		generando = true; error = ''; aviso = '';
		try {
			const r = await api.post(`/guardias/generar-rotacion?anio=${anio}&mes_inicio=${mes}&mes_fin=${mes}&ids_usuarios=${encodeURIComponent(idsRotacion)}`, {});
			aviso = `Rotación generada: ${r?.creados || 0} guardias creadas`;
			await cargar();
		} catch (e) { error = e?.message || 'Error al generar'; }
		finally { generando = false; }
	}

	function mesAnterior() { if (mes === 1) { mes = 12; anio--; } else mes--; cargar(); }
	function mesSiguiente() { if (mes === 12) { mes = 1; anio++; } else mes++; cargar(); }

</script>

<div class="page">
	<div class="header">
		<h1><Shield size={20} /> Guardias de fin de semana</h1>
	</div>

	{#if error}<p class="error">{error}</p>{/if}
	{#if aviso}<p class="ok">{aviso}</p>{/if}

	<div class="mes-nav">
		<button onclick={mesAnterior}><ChevronLeft size={16} /></button>
		<span>{['Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre'][mes-1]} {anio}</span>
		<button onclick={mesSiguiente}><ChevronRight size={16} /></button>
	</div>

	{#if cargando}
		<p>Cargando...</p>
	{:else}
		<table class="tabla">
			<thead><tr><th>Inicio</th><th>Fin</th><th>Ingeniero</th><th>Tipo</th><th>Notas</th><th></th></tr></thead>
			<tbody>
				{#each guardias as g}
					<tr>
						<td>{g.fecha_inicio}</td>
						<td>{g.fecha_fin}</td>
						<td>{g.nombre}</td>
						<td>{g.tipo}</td>
						<td>{g.notas || '—'}</td>
						<td><button onclick={() => eliminar(g.id)}><Trash2 size={14} /></button></td>
					</tr>
				{/each}
				{#if guardias.length === 0}
					<tr><td colspan="6">Sin guardias este mes</td></tr>
				{/if}
			</tbody>
		</table>
	{/if}

	<div class="nueva">
		<h3>Nueva guardia</h3>
		<div class="form-row">
			<input type="date" bind:value={nuevo.fecha_inicio} placeholder="Sábado" />
			<input type="date" bind:value={nuevo.fecha_fin} placeholder="Domingo" />
			<select bind:value={nuevo.id_usuario}>
				<option value="">Ingeniero</option>
				{#each usuarios as u}<option value={u.Id}>{u.Nombre}</option>{/each}
			</select>
			<input type="text" bind:value={nuevo.notas} placeholder="Notas" />
			<button onclick={crearNueva}><Plus size={14} /> Crear</button>
		</div>
	</div>

	<div class="rotacion">
		<h3>Generar rotación automática</h3>
		<div class="form-row">
			<input type="text" bind:value={idsRotacion} placeholder="IDs de usuarios (ej: 7,8,9,10,11)" />
			<button onclick={generarRotacion} disabled={generando}>
				{generando ? 'Generando...' : 'Generar'}
			</button>
		</div>
	</div>
</div>

<style>
	.page { padding: 1rem; }
	.mes-nav { display: flex; align-items: center; gap: 1rem; margin: 1rem 0; }
	.mes-nav button { background: none; border: 1px solid #ccc; border-radius: 4px; padding: 0.3rem 0.6rem; cursor: pointer; }
	.tabla { width: 100%; border-collapse: collapse; }
	.tabla th, .tabla td { padding: 0.5rem; border: 1px solid #ddd; text-align: left; }
	@media (max-width: 640px) {
		.tabla { font-size: 0.8rem; }
		.tabla th, .tabla td { padding: 0.3rem; }
		.form-row { flex-direction: column; }
		.form-row input, .form-row select { width: 100%; }
	}
	.form-row { display: flex; gap: 0.5rem; flex-wrap: wrap; align-items: center; margin-top: 0.5rem; }
	.form-row input, .form-row select { padding: 0.4rem; border: 1px solid #ccc; border-radius: 4px; }
	.error { color: red; }
	.ok { color: green; }
	.nueva, .rotacion { margin-top: 2rem; padding: 1rem; border: 1px solid #ddd; border-radius: 8px; }
</style>
