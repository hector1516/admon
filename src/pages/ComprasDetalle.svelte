<script lang="ts">
	import BlurFade from '$lib/components/BlurFade.svelte';
	import { onMount } from 'svelte';
	import { navigate } from '$lib/router.js';
	import { auth } from '$lib/stores/auth.js';
	import { ArrowLeft, Package, Truck, CheckCircle, Clock, Mail, Calendar, MapPin, AlertCircle } from 'lucide-svelte';
	import LoadingState from '$lib/components/LoadingState.svelte';
	import ErrorState from '$lib/components/ErrorState.svelte';
	import Button from '$lib/components/Button.svelte';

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

	let { id } = $props();

	let compra = $state<Compra | null>(null);
	let loading = $state(true);
	let errorMsg = $state('');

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
		const d = new Date(iso.includes('T') ? iso : iso.replace(' ', 'T'));
		if (Number.isNaN(d.getTime())) return iso.slice(0, 10);
		return d.toLocaleDateString('es-MX', { day: '2-digit', month: 'long', year: 'numeric' });
	}

	function fmtFechaCorta(iso: string | null): string {
		if (!iso) return '—';
		const d = new Date(iso.includes('T') ? iso : iso.replace(' ', 'T'));
		if (Number.isNaN(d.getTime())) return iso.slice(0, 10);
		return d.toLocaleDateString('es-MX', { day: '2-digit', month: '2-digit', year: 'numeric' });
	}

	async function cargar() {
		loading = true;
		errorMsg = '';
		try {
			const token = auth.getToken();
			if (!token) throw new Error('No hay sesión');
			const res = await fetch(`/api/compras/${id}`, { headers: { Authorization: `Bearer ${token}` } });
			if (!res.ok) throw new Error(`Error ${res.status}`);
			compra = await res.json();
		} catch (e) {
			errorMsg = e instanceof Error ? e.message : 'Error cargando compra';
			console.error('Error cargando compra:', e);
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

		<div class="header-info">
			<h1>📦 Compra #{id}</h1>
			{#if compra}
				<span class="badge {estadoBadge(compra.Estado)}" style="font-size: var(--font-size-sm);">{estadoTexto(compra.Estado)}</span>
			{/if}
		</div>
	</div>

	{#if loading}
		<LoadingState message="Cargando detalle..." />
	{:else if errorMsg}
		<ErrorState message={errorMsg} onRetry={cargar} />
	{:else if compra}
		<div class="grid">
			<div class="card-main">
				<div class="section">
					<h2><Package size={18} /> Información del Paquete</h2>
					<div class="info-grid">
						<div class="info-item">
							<label>Plataforma</label>
							<div class="value">
								<svelte:component this={plataformaIcono(compra.Plataforma)} size={18} class="icono" style="color: {plataformaColor(compra.Plataforma)};" />
								<span>{compra.Plataforma}</span>
							</div>
						</div>
						<div class="info-item">
							<label>Descripción</label>
							<div class="value desc">{compra.Descripcion || 'Sin descripción'}</div>
						</div>
						<div class="info-item">
							<label>Estado</label>
							<div class="value">
								<span class="badge {estadoBadge(compra.Estado)}">{estadoTexto(compra.Estado)}</span>
							</div>
						</div>
					</div>
				</div>

				<div class="section">
					<h2><Calendar size={18} /> Línea de Tiempo</h2>
					<div class="timeline">
						{#if compra.FechaPedido}
							<div class="timeline-item">
								<div class="dot dot-pedido"></div>
								<div class="content">
									<strong>Pedido confirmado</strong>
									<span>{fmtFecha(compra.FechaPedido)}</span>
								</div>
							</div>
						{/if}
						{#if compra.FechaEnviado}
							<div class="timeline-item">
								<div class="dot dot-enviado"></div>
								<div class="content">
									<strong>Enviado</strong>
									<span>{fmtFecha(compra.FechaEnviado)}</span>
								</div>
							</div>
						{/if}
						{#if compra.FechaEnReparto}
							<div class="timeline-item">
								<div class="dot dot-reparto"></div>
								<div class="content">
									<strong>En reparto</strong>
									<span>{fmtFecha(compra.FechaEnReparto)}</span>
								</div>
							</div>
						{/if}
						{#if compra.FechaEntregado}
							<div class="timeline-item">
								<div class="dot dot-entregado"></div>
								<div class="content">
									<strong>Entregado</strong>
									<span>{fmtFecha(compra.FechaEntregado)}</span>
								</div>
							</div>
						{/if}
					</div>
				</div>

				<div class="section">
					<h2><Mail size={18} /> Correos Relacionados</h2>
					<div class="correos-grid">
						{#if compra.IdCorreoPedido}
							<div class="correo-item">
								<Mail size={16} />
								<span>Pedido: #{compra.IdCorreoPedido}</span>
							</div>
						{/if}
						{#if compra.IdCorreoEnviado}
							<div class="correo-item">
								<Mail size={16} />
								<span>Enviado: #{compra.IdCorreoEnviado}</span>
							</div>
						{/if}
						{#if compra.IdCorreoEnReparto}
							<div class="correo-item">
								<Mail size={16} />
								<span>En reparto: #{compra.IdCorreoEnReparto}</span>
							</div>
						{/if}
						{#if compra.IdCorreoEntregado}
							<div class="correo-item">
								<Mail size={16} />
								<span>Entregado: #{compra.IdCorreoEntregado}</span>
							</div>
						{/if}
						{#if !compra.IdCorreoPedido && !compra.IdCorreoEnviado && !compra.IdCorreoEnReparto && !compra.IdCorreoEntregado}
							<p class="empty">Sin correos vinculados</p>
						{/if}
					</div>
				</div>

				<div class="section">
					<h2><MapPin size={18} /> Seguimiento</h2>
					{#if compra.Estado === 'entregado'}
						<div class="status-entregado">
							<CheckCircle size={24} />
							<p>El paquete fue entregado el <strong>{fmtFecha(compra.FechaEntregado)}</strong></p>
						</div>
					{:else if compra.Estado === 'en_reparto'}
						<div class="status-reparto">
							<Truck size={24} />
							<p>El paquete está en reparto. Fecha estimada: <strong>{fmtFecha(compra.FechaEnReparto)}</strong></p>
						</div>
					{:else if compra.Estado === 'enviado'}
						<div class="status-enviado">
							<Package size={24} />
							<p>El paquete fue enviado el <strong>{fmtFecha(compra.FechaEnviado)}</strong>. En tránsito.</p>
						</div>
					{:else}
						<div class="status-pedido">
							<Clock size={24} />
							<p>Pedido confirmado el <strong>{fmtFecha(compra.FechaPedido)}</strong>. Esperando envío.</p>
						</div>
					{/if}
				</div>
			</div>

			<div class="card-side">
				<div class="card-summary">
					<h3>Resumen</h3>
					<div class="summary-row">
						<span>Plataforma</span>
						<strong style="color: {plataformaColor(compra.Plataforma)};">{compra.Plataforma}</strong>
					</div>
					<div class="summary-row">
						<span>Estado</span>
						<strong><span class="badge {estadoBadge(compra.Estado)}">{estadoTexto(compra.Estado)}</span></strong>
					</div>
					<div class="summary-row">
						<span>Pedido</span>
						<strong>{fmtFechaCorta(compra.FechaPedido)}</strong>
					</div>
					{#if compra.FechaEnviado}
						<div class="summary-row">
							<span>Enviado</span>
							<strong>{fmtFechaCorta(compra.FechaEnviado)}</strong>
						</div>
					{/if}
					{#if compra.FechaEnReparto}
						<div class="summary-row">
							<span>En reparto</span>
							<strong>{fmtFechaCorta(compra.FechaEnReparto)}</strong>
						</div>
					{/if}
					{#if compra.FechaEntregado}
						<div class="summary-row">
							<span>Entregado</span>
							<strong>{fmtFechaCorta(compra.FechaEntregado)}</strong>
						</div>
					{/if}
					<div class="summary-row">
						<span>Creado</span>
						<strong>{fmtFechaCorta(compra.FechaCreacion)}</strong>
					</div>
				</div>
			</div>
		</div>
	{/if}
</div>
</BlurFade>

<style>
	.page { max-width: 1400px; margin: 0 auto; padding: 1rem; }
	.header { display: flex; align-items: flex-start; gap: 0.75rem; margin-bottom: 1rem; }
	.header-info { flex: 1; }
	.header h1 { font-size: var(--font-size-xl); margin: 0 0 0.25rem; color: var(--color-text-strong); }
	.header h2 { font-size: var(--font-size-lg); margin: 0; color: var(--color-text-strong); }

	.grid { display: grid; grid-template-columns: 1fr 320px; gap: 1rem; }

	.card-main { display: flex; flex-direction: column; gap: 1rem; }
	.card-side { position: sticky; top: 1rem; align-self: start; }

	.section { background: var(--color-surface); border: 1px solid rgba(255,255,255,0.07); border-radius: 12px; padding: 1rem; }
	.section h2 { font-size: var(--font-size-base); margin: 0 0 0.75rem; color: var(--color-text-strong); display: flex; align-items: center; gap: 0.5rem; }

	.info-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 0.75rem; }
	.info-item { display: flex; flex-direction: column; gap: 0.25rem; }
	.info-item label { font-size: var(--font-size-xs); color: var(--color-text-muted); text-transform: uppercase; letter-spacing: 0.5px; }
	.info-item .value { font-size: var(--font-size-base); color: var(--color-text-strong); }
	.info-item .value.desc { white-space: normal; word-break: break-word; }

	.timeline { display: flex; flex-direction: column; gap: 0.75rem; }
	.timeline-item { display: flex; gap: 0.75rem; position: relative; }
	.timeline-item:not(:last-child)::before { content: ''; position: absolute; left: 10px; top: 28px; bottom: -0.75rem; width: 2px; background: rgba(255,255,255,0.07); }
	.dot { width: 20px; height: 20px; border-radius: 50%; flex-shrink: 0; border: 3px solid var(--color-surface); box-shadow: 0 0 0 2px var(--color-border); }
	.dot-pedido { background: var(--color-info); }
	.dot-enviado { background: var(--color-warning); }
	.dot-reparto { background: #8B5CF6; }
	.dot-entregado { background: #10B981; }
	.content { flex: 1; }
	.content strong { display: block; font-size: var(--font-size-sm); color: var(--color-text-strong); }
	.content span { font-size: var(--font-size-xs); color: var(--color-text-muted); }

	.correos-grid { display: flex; flex-direction: column; gap: 0.5rem; }
	.correo-item { display: flex; align-items: center; gap: 0.5rem; font-size: var(--font-size-sm); color: var(--color-text-soft); padding: 0.5rem; background: rgba(255,255,255,0.03); border-radius: 8px; }

	.status-entregado, .status-reparto, .status-enviado, .status-pedido {
		display: flex; align-items: flex-start; gap: 0.75rem; padding: 1rem; border-radius: 10px;
	}
	.status-entregado { background: rgba(16, 185, 129, 0.1); border: 1px solid rgba(16, 185, 129, 0.2); color: #10B981; }
	.status-reparto { background: rgba(139, 92, 246, 0.1); border: 1px solid rgba(139, 92, 246, 0.2); color: #8B5CF6; }
	.status-enviado { background: rgba(245, 158, 11, 0.1); border: 1px solid rgba(245, 158, 11, 0.2); color: var(--color-warning); }
	.status-pedido { background: rgba(59, 130, 246, 0.1); border: 1px solid rgba(59, 130, 246, 0.2); color: var(--color-info); }

	.card-summary { background: var(--color-surface); border: 1px solid rgba(255,255,255,0.07); border-radius: 12px; padding: 1rem; }
	.card-summary h3 { font-size: var(--font-size-sm); margin: 0 0 0.75rem; color: var(--color-text-muted); text-transform: uppercase; letter-spacing: 0.5px; }
	.summary-row { display: flex; justify-content: space-between; align-items: center; padding: 0.5rem 0; border-bottom: 1px solid rgba(255,255,255,0.05); }
	.summary-row:last-child { border-bottom: none; }
	.summary-row span { font-size: var(--font-size-sm); color: var(--color-text-muted); }
	.summary-row strong { font-size: var(--font-size-sm); }

	@media (max-width: 900px) {
		.grid { grid-template-columns: 1fr; }
		.card-side { position: static; }
	}
</style>