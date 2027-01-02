<script lang="ts">
	import BlurFade from '$lib/components/BlurFade.svelte';
	import { onMount } from 'svelte';
	import { auth } from '$lib/stores/auth';
		import { ArrowLeft, Clock, Download, FileText } from 'lucide-svelte';
	import LoadingState from '$lib/components/LoadingState.svelte';
	import ErrorState from '$lib/components/ErrorState.svelte';
	import Button from '$lib/components/Button.svelte';

	interface Usuario { id: number; nombre: string; }
	interface Fila { fecha: string; hora_entrada: string | null; hora_salida: string | null; horas_comida: number; horas_traslado: number; hora_extra: number; descripcion: string; cliente: string; calificacion: number | null; nota: string; hora_acc: number; }
	interface Reporte { Id: number; Folio: string; FechaGeneracion: string; TotalHorasExtras: number; Estatus: string; }

	let loading = $state(true);
	let errorMsg = $state('');
	let usuarios = $state<Usuario[]>([]);
	let selectedUserId = $state<number | null>(null);
	let filas = $state<Fila[]>([]);
	let reportes = $state<Reporte[]>([]);
	let totalHoras = $derived(filas.reduce((s, f) => s + (f.hora_extra || 0), 0));

	async function cargarUsuarios() {
		try {
			const token = auth.getToken() || '';
			const res = await fetch('/api/horas-extras/usuarios', { headers: { Authorization: `Bearer ${token}` } });
			if (!res.ok) throw new Error(`Error ${res.status}`);
			const data = await res.json();
			usuarios = data.usuarios || [];
		} catch (e) {
			errorMsg = e instanceof Error ? e.message : 'Error cargando usuarios';
		}
	}

	async function cargarHoras(userId: number) {
		loading = true;
		errorMsg = '';
		try {
			const token = auth.getToken() || '';
			const res = await fetch(`/api/horas-extras/borrador?user_id=${userId}`, { headers: { Authorization: `Bearer ${token}` } });
			if (!res.ok) throw new Error(`Error ${res.status}`);
			const data = await res.json();
			const rawFilas = data.filas || [];
			let acc = 0;
			filas = rawFilas.map((f: any) => {
				acc += (f.hora_extra || 0);
				return { ...f, hora_acc: Math.round(acc * 100) / 100 };
			});
			// Load reports
			const res2 = await fetch(`/api/horas-extras/reportes?user_id=${userId}`, { headers: { Authorization: `Bearer ${token}` } });
			if (res2.ok) {
				const d2 = await res2.json();
				reportes = d2.reportes || [];
			}
		} catch (e) {
			errorMsg = e instanceof Error ? e.message : 'Error cargando horas';
		} finally {
			loading = false;
		}
	}

	function onUserChange(e: Event) {
		const target = e.target as HTMLSelectElement;
		const id = parseInt(target.value);
		if (id) {
			selectedUserId = id;
			cargarHoras(id);
		}
	}

	async function verPDF(id: number) {
		try {
			const token = auth.getToken() || '';
			const res = await fetch(`/api/horas-extras/reporte/${id}/pdf`, { headers: { Authorization: `Bearer ${token}` } });
			if (!res.ok) throw new Error(`Error ${res.status}`);
			const blob = await res.blob();
			const url = URL.createObjectURL(blob);
			window.open(url, '_blank');
		} catch (e) {
			alert(e instanceof Error ? e.message : 'Error abriendo PDF');
		}
	}

	onMount(async () => {
		await cargarUsuarios();
		loading = false;
	});
</script>

<BlurFade>
<div class="page">
	<div class="header">
		<h1><Clock size={24} /> Horas Extras — Vista Admin</h1>
	</div>

	<div class="filtro">
		<label>Usuario:</label>
		<select on:change={onUserChange} class="select-user">
			<option value="">-- Seleccionar --</option>
			{#each usuarios as u}
				<option value={u.id}>{u.nombre}</option>
			{/each}
		</select>
	</div>

	{#if loading}
		<LoadingState message="Cargando..." />
	{:else if errorMsg}
		<ErrorState message={errorMsg} />
	{:else if selectedUserId}
		<div class="resumen">
			<span>Total horas extras pendientes: <strong>{totalHoras.toFixed(2)}</strong></span>
			<span>{filas.length} registros</span>
		</div>

		<div class="table-wrap">
			<table class="tabla-he">
				<thead>
					<tr>
						<th>Fecha</th>
						<th>H. Extra</th>
						<th>H. Acc</th>
						<th>Descripción</th>
						<th>Entrada</th>
						<th>Salida</th>
						<th>Cliente</th>
					</tr>
				</thead>
				<tbody>
					{#each filas as f (f.fecha)}
						<tr>
							<td>{f.fecha}</td>
							<td style="text-align:center;font-weight:600;">{f.hora_extra.toFixed(2)}</td>
							<td style="text-align:center;">{f.hora_acc.toFixed(2)}</td>
							<td>{f.descripcion || '—'}</td>
							<td>{f.hora_entrada || '—'}</td>
							<td>{f.hora_salida || '—'}</td>
							<td>{f.cliente || '—'}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>

		{#if reportes.length > 0}
			<h2>Reportes cerrados</h2>
			<div class="reportes-list">
				{#each reportes as r}
					<div class="reporte-item">
						<span>{r.Folio}</span>
						<span>{r.FechaGeneracion?.slice(0,10)}</span>
						<span>{r.TotalHorasExtras}h</span>
						<button class="btn-pdf" on:click={() => verPDF(r.Id)}><Download size={14} /> PDF</button>
					</div>
				{/each}
			</div>
		{/if}
	{/if}
</div>
</BlurFade>

<style>
	.page { max-width: 1400px; margin: 0 auto; padding: 1rem; }
	.header { display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1rem; }
	.header h1 { font-size: var(--font-size-xl); margin: 0; color: var(--color-text-strong); }
	.filtro { margin-bottom: 1rem; display: flex; align-items: center; gap: 0.5rem; }
	.filtro label { font-size: var(--font-size-sm); color: var(--color-text-muted); }
	.select-user { padding: 0.5rem; border: 1px solid var(--color-border); border-radius: 8px; background: var(--color-surface); color: var(--color-text); font-size: var(--font-size-sm); }
	.resumen { display: flex; gap: 1rem; margin-bottom: 1rem; font-size: var(--font-size-sm); color: var(--color-text-muted); }
	.resumen strong { color: var(--color-text-strong); }
	.table-wrap { overflow-x: auto; margin-bottom: 1rem; }
	.tabla-he { width: 100%; border-collapse: collapse; font-size: var(--font-size-xs); }
	.tabla-he th, .tabla-he td { padding: 0.35rem 0.4rem; border: 1px solid var(--color-border); text-align: left; }
	.tabla-he th { background: var(--color-surface); font-weight: 700; color: var(--color-text-muted); text-transform: uppercase; font-size: 0.65rem; }
	.reportes-list { display: flex; flex-direction: column; gap: 0.5rem; margin-top: 1rem; }
	.reporte-item { display: flex; align-items: center; gap: 1rem; padding: 0.5rem 0.75rem; background: var(--color-surface); border: 1px solid var(--color-border); border-radius: 8px; font-size: var(--font-size-sm); }
	.btn-pdf { background: var(--color-primary); color: white; border: none; border-radius: 6px; padding: 0.3rem 0.6rem; cursor: pointer; display: flex; align-items: center; gap: 0.25rem; font-size: var(--font-size-xs); }
	h2 { font-size: var(--font-size-base); color: var(--color-text-strong); margin: 1rem 0 0.5rem; }
</style>
