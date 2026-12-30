<script lang="ts">
	import BlurFade from '$lib/components/BlurFade.svelte';
	import { onMount } from 'svelte';
	import { navigate } from '$lib/router.js';
	import { auth } from '$lib/stores/auth.js';
	import { ArrowLeft, Package, Truck, CheckCircle, Clock, ChevronRight } from 'lucide-svelte';
	import EmptyState from '$lib/components/EmptyState.svelte';
	import LoadingState from '$lib/components/LoadingState.svelte';
	import ErrorState from '$lib/components/ErrorState.svelte';
import Button from '$lib/components/Button.svelte';
import Card from '$lib/components/Card.svelte';
import Input from '$lib/components/Input.svelte';

	interface Compra {
		Id: number;
		Plataforma: string;
		Descripcion: string;
		FechaPedido: string | null;
		FechaEnviado: string | null;
		FechaEnReparto: string | null;
		FechaEntregado: string | null;
		Estado: string;
		IdCorreoPedido: number | null;
		IdCorreoEnviado: number | null;
		IdCorreoEnReparto: number | null;
		IdCorreoEntregado: number | null;
		Activo: boolean;
		FechaCreacion: string | null;
	}

	let compras: Compra[] = [];
	let loading = true;
	let errorMsg = '';
	let busqueda = '';

	function plataformaColor(p: string) {
		const pl = (p || '').toLowerCase();
		if (pl.includes('amazon')) return '#FF9900';
		if (pl.includes('mercado')) return '#FFE600';
		if (pl.includes('ebay')) return '#E53238';
		return '#6B7280';
	}

	function plataformaIcono(p: string) {
		const pl = (p || '').toLowerCase();
		if (pl.includes('amazon')) return Package;
		if (pl.includes('mercado')) return Truck;
		if (pl.includes('ebay')) return Clock;
		return Package;
	}

	function estadoTexto(e: string) {
		switch (e) {
			case 'pedido': return 'Pedido';
			case 'enviado': return 'Enviado';
			case 'en_reparto': return 'En reparto';
			case 'entregado': return 'Entregado';
			default: return e;
		}
	}

	function estadoBadge(e: string) {
		switch (e) {
			case 'pedido': return 'badge-info';
			case 'enviado': return 'badge-warning';
			case 'en_reparto': return 'badge-primary';
			case 'entregado': return 'badge-success';
			default: return 'badge-info';
		}
	}

	function fmtFecha(iso: string | null): string {
		if (!iso) return '—';
		const d = new Date(iso + 'T00:00:00');
		return d.toLocaleDateString('es-MX', { day: '2-digit', month: '2-digit', year: 'numeric' });
	}

	function diasRestantes(fecha: string | null): string {
		if (!fecha) return '';
		const hoy = new Date();
		hoy.setHours(0, 0, 0, 0);
		const f = new Date(fecha + 'T00:00:00');
		const diff = Math.ceil((f.getTime() - hoy.getTime()) / (1000 * 60 * 60 * 24));
		if (diff < 0) return 'Atrasado';
		if (diff === 0) return 'Hoy';
		if (diff === 1) return 'Mañana';
		return `En ${diff} días`;
	}

	function comprasFiltradas() {
		// Deduplicate by description - keep latest record for each unique description
		const seen = new Map();
		for (const c of compras) {
			const key = (c.Descripcion || '').trim().toLowerCase();
			if (!key) continue;
			const existing = seen.get(key);
			if (!existing || (c.Id > existing.Id)) {
				seen.set(key, c);
			}
		}
		const deduped = Array.from(seen.values());
		
		return deduped.filter(c => {
			if (busqueda.trim()) {
				const q = busqueda.trim().toLowerCase();
				return (c.Descripcion || '').toLowerCase().includes(q) ||
					c.Plataforma.toLowerCase().includes(q) ||
					c.Estado.toLowerCase().includes(q);
			}
			return true;
		});
	}

	async function cargar() {
		loading = true;
		errorMsg = '';
		try {
			const token = auth.getToken();
			if (!token) throw new Error('No hay sesión');
			const res = await fetch('/api/compras', { headers: { Authorization: `Bearer ${token}` } });
			if (!res.ok) throw new Error(`Error ${res.status}`);
			const data = await res.json();
			compras = data.compras || [];
		} catch (e) {
			errorMsg = e instanceof Error ? e.message : 'Error cargando compras';
			console.error('Error cargando compras:', e);
		} finally {
			loading = false;
		}
	}

	onMount(async () => {
		if (!auth.isLoggedIn()) {
			navigate('/login', { replace: true });
			return;
		}
		await cargar();
	});
</script>

<BlurFade>
<div class="page">
	<div class="header">
		<Button variant="secondary" size="sm" onclick={() => navigate('/dashboard')} title="Volver"><ArrowLeft size={16} /></Button>
		<h1><Package size={24} /> Compras en Línea</h1>
		<div style="flex:1"></div>
		<span class="badge badge-primary" style="font-size: var(--font-size-xs);">{comprasFiltradas().length} paquetes</span>
	</div>

	<div class="field">
		<Input type="search" bind:value={busqueda} placeholder="Buscar por descripción, plataforma o estado..." style="width: 100%; max-width: 400px;" />
	</div>

	{#if loading}
		<LoadingState message="Cargando compras..." />
	{:else if errorMsg}
		<ErrorState message={errorMsg} onRetry={cargar} />
	{:else if comprasFiltradas().length === 0}
		<EmptyState
			title="No hay compras registradas"
			description="Los paquetes se sincronizan automáticamente desde los correos cada 5 minutos"
			icon={Package}
		/>
	{:else}
		<div class="grid">
			{#each comprasFiltradas() as c (c.Id)}
				<button
					class="card-compra"
					on:click={() => navigate(`/compras/${c.Id}`)}
					style="--plataforma-color: {plataformaColor(c.Plataforma)}"
				>
					<div class="body">
						<div class="header-row">
							<div class="plataforma" style="color: {plataformaColor(c.Plataforma)};">
								<svelte:component this={plataformaIcono(c.Plataforma)} size={18} />
								<span class="plataforma-nombre">{c.Plataforma}</span>
							</div>
							<span class="badge {estadoBadge(c.Estado)}">{estadoTexto(c.Estado)}</span>
						</div>
						<div class="descripcion">{c.Descripcion || 'Sin descripción'}</div>
						<div class="meta">
							<Clock size={14} /> Pedido: {fmtFecha(c.FechaPedido)}
							{#if c.FechaEnviado} · 📤 {fmtFecha(c.FechaEnviado)}{/if}
							{#if c.FechaEnReparto} · 🚚 {fmtFecha(c.FechaEnReparto)}{/if}
						</div>
						{#if c.Estado !== 'entregado' && c.FechaEnReparto}
							<div class="eta">
								<ChevronRight size={14} /> Llega {diasRestantes(c.FechaEnReparto)} ({fmtFecha(c.FechaEnReparto)})
							</div>
						{:else if c.Estado !== 'entregado' && c.FechaEnviado}
							<div class="eta">
								<ChevronRight size={14} /> En tránsito desde {fmtFecha(c.FechaEnviado)}
							</div>
						{:else if c.Estado !== 'entregado' && c.FechaPedido}
							<div class="eta">
								<ChevronRight size={14} /> Pedido {fmtFecha(c.FechaPedido)}
							</div>
						{/if}
						{#if c.Estado === 'entregado'}
							<div class="entregado">
								<CheckCircle size={14} /> Entregado {fmtFecha(c.FechaEntregado)}
							</div>
						{/if}
					</div>
				</button>
			{/each}
		</div>
	{/if}
</div>
</BlurFade>

<style>
	.page { max-width: 1400px; margin: 0 auto; padding: 1rem; }
	.header { display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1rem; }
	.header h1 { font-size: var(--font-size-xl); margin: 0; color: var(--color-text-strong); }
	.field { margin-bottom: 0.75rem; }
	.input { padding: 0.5rem 0.75rem; border: 1px solid var(--color-border); border-radius: 8px; background: var(--color-surface); color: var(--color-text); font-size: var(--font-size-sm); }

	.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 0.75rem; }

	.card-compra {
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
	.card-compra:hover {
		transform: translateY(-3px);
		border-color: var(--plataforma-color);
	}

	.body { padding: 0.75rem 0.85rem 0.85rem; }

	.header-row { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; margin-bottom: 0.5rem; flex-wrap: wrap; }
	.plataforma { display: flex; align-items: center; gap: 0.35rem; font-weight: 700; font-size: var(--font-size-sm); }
	.plataforma-nombre { text-transform: capitalize; }

	.descripcion { font-size: var(--font-size-base); font-weight: 600; color: var(--color-text-strong); margin-bottom: 0.35rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

	.meta { font-size: var(--font-size-2xs); color: var(--color-text-muted); margin-bottom: 0.3rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; display: flex; gap: 0.5rem; flex-wrap: wrap; align-items: center; }

	.eta { font-size: var(--font-size-xs); color: var(--color-primary-light); font-weight: 600; margin-top: 0.35rem; padding-top: 0.35rem; border-top: 1px solid rgba(255, 255, 255, 0.05); display: flex; align-items: center; gap: 0.25rem; }

	.entregado { font-size: var(--font-size-xs); color: var(--color-success); font-weight: 600; margin-top: 0.35rem; padding-top: 0.35rem; border-top: 1px solid rgba(255, 255, 255, 0.05); display: flex; align-items: center; gap: 0.25rem; }

	@media (prefers-reduced-motion: reduce) {
		.card-compra { transition: none; }
		.card-compra:hover { transform: none; }
	}
</style>