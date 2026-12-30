<script>
	import BlurFade from '$lib/components/BlurFade.svelte';
	import { onMount } from 'svelte';
import { ArrowLeft, Plus, Clock, Minus, Scale, ClipboardList } from 'lucide-svelte';
	import { navigate } from '$lib/router.js';
	import { auth } from '$lib/stores/auth.js';
	import { online } from '$lib/stores/online.js';
	import { listar } from '$lib/cotizacionesApi.js';
	import { mapEstatus, fmtMXN, folioFmt } from '$lib/cotizaciones.js';
	import Paginacion from '$lib/components/Paginacion.svelte';
	import EmptyState from '$lib/components/EmptyState.svelte';
	import LoadingState from '$lib/components/LoadingState.svelte';
	import ErrorState from '$lib/components/ErrorState.svelte';
	import Button from '$lib/components/Button.svelte';
	import Card from '$lib/components/Card.svelte';
	import Input from '$lib/components/Input.svelte';
	import { logError, logClick, ERROR_CODES } from '$lib/audit.js';
	import { logAction } from '$lib/audit.js';
	import { cacheGet, cacheSet, TTL } from '$lib/cache.js';

	let cotizaciones = $state([]);
	let pagina = $state(1);
	let total = $state(0);
	let loading = $state(true);
	let error = $state('');
	let busqueda = $state('');

	function tieneAcceso() {
		try {
			const u = JSON.parse(localStorage.getItem('admon_user') || 'null');
			return !!(u && u.acceso_cotizaciones);
		} catch {
			return false;
		}
	}

	function estatusBadge(est) {
		const e = mapEstatus(est);
		if (e.includes('FACTURADA')) return 'badge-success';
		if (e.includes('LISTA')) return 'badge-warning';
		return 'badge-info';
	}

	let filtradas = $derived(
		!busqueda.trim()
			? cotizaciones
			: cotizaciones.filter((c) => {
					const q = busqueda.trim().toLowerCase();
					return [c.folio_fmt || folioFmt(c.folio), c.id_cliente, c.cliente, c.contacto, c.autor, c.descripcion, String(c.total ?? '')]
						.map((v) => String(v || '').toLowerCase())
						.some((v) => v.includes(q));
				})
	);

	const POR_PAGINA = 100;
	const pagActual = $derived(filtradas);

	async function cargar() {
		loading = true;
		error = '';
		try {
			const r = await listar({ pagina, porPagina: POR_PAGINA, q: busqueda.trim() });
			cotizaciones = r.rows;
			total = r.total;
		} catch (e) {
			console.error('Error cargando cotizaciones:', e);
			try { logError(ERROR_CODES.API_ERROR, 'cotizaciones', 'Error al cargar cotizaciones', { error: String(e?.message || e) }); } catch {}
			error = e.message === 'Sesión expirada' ? e.message : 'No se pudo cargar. Revisa tu conexión.';
		} finally {
			loading = false;
		}
	}

	$effect(() => {
		pagina;
		if (cargar) cargar();
	});

	let temporizador;
	$effect(() => {
		const q = busqueda.trim();
		clearTimeout(temporizador);
		if (!q) return;
		temporizador = setTimeout(() => {
			pagina = 1;
			cargar();
		}, 450);
	});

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
</script>

<BlurFade>
<div class="page">
	<div class="header">
		<Button variant="secondary" size="sm" on:click={() => navigate('/dashboard')} title="Volver"><ArrowLeft size={16} /></Button>
		<h1><ClipboardList size={20} /> Cotizaciones</h1>
		<div style="flex:1"></div>
		<Button variant="secondary" size="sm" on:click={() => navigate('/cotizaciones/comparar')} title="Comparar cotizaciones"><Scale size={16} /></Button>
		<Button variant="primary" size="sm" on:click={() => navigate('/cotizaciones/nueva')} title="Nueva cotización"><Plus size={16} /></Button>
	</div>

	<div class="field">
		<Input
			placeholder="folio, cliente, contacto, autor, descripción o monto"
			bind:value={busqueda}
		/>
	</div>

	{#if !$online}
		<Card style="margin-bottom: 0.75rem; border-color: rgba(239,68,68,0.4);">
			<p style="margin: 0; font-size: var(--font-size-sm);">📡 Sin conexión — mostrando datos guardados.</p>
		</Card>
	{/if}

	<p style="color: var(--color-text-muted); font-size: var(--font-size-xs);">
		{#if busqueda.trim()}
			{filtradas.length} resultado{filtradas.length === 1 ? '' : 's'} para "{busqueda.trim()}"
		{:else}
			Mostrando {cotizaciones.length} de <b>{total || cotizaciones.length}</b> cotizaciones
		{/if}
	</p>

	{#if loading}
		<LoadingState message="Cargando cotizaciones..." />
	{:else if error}
		<ErrorState message={error} onRetry={cargar} />
	{:else if filtradas.length === 0}
		<EmptyState
			title="No hay cotizaciones registradas"
			description="Crea tu primera cotizacion para empezar"
			actionLabel="Nueva cotizacion"
			action={() => navigate('/cotizaciones/nueva')}
		/>
	{:else}
		<div class="grid">
			{#each pagActual as c (c.idLocal)}
				<button
					class="card-cotizacion"
					on:click={() => navigate(`/cotizaciones/${c.folio ?? c.idLocal}`)}
					title="Ver detalle"
				>
					<div class="body">
						<div class="folio-row">
							<span class="folio">{c.folio != null ? folioFmt(c.folio) : '<AlertTriangle size={16} /> Sin folio'}</span>
							<span class="badge {estatusBadge(c.estatus)}" style="font-size: var(--font-size-2xs);">{mapEstatus(c.estatus)}</span>
							{#if c.folio == null || !c.synced}
								<span class="badge badge-warning" style="font-size: var(--font-size-2xs);"><Clock size={16} /> pendiente</span>
							{/if}
							{#if c.pdf_en_smb}
								<span style="font-size: var(--font-size-2xs); font-weight: 700; border-radius: 999px; padding: 0.15rem 0.5rem; background: rgba(74, 222, 128, 0.15); color: var(--color-success-light); border: 1px solid rgba(74, 222, 128, 0.3);">PDF</span>
							{/if}
						</div>
						<div class="cliente">{c.cliente || c.id_cliente || 'N/A'}</div>
						<div class="meta">{c.contacto || '<Minus size={16} />'} · {c.fecha || ''}</div>
						{#if c.descripcion}
							<div class="desc">{c.descripcion}</div>
						{/if}
						<div class="total">{fmtMXN(c.total)}</div>
						{#if c.autor}
							<div class="autor">por {c.autor}</div>
						{/if}
					</div>
				</button>
			{/each}
		</div>
		<Paginacion total={busqueda.trim() ? filtradas.length : total} bind:pagina
			porPagina={POR_PAGINA} etiqueta="cotizaciones" />
	{/if}
</div>
</BlurFade>

<style>
	.page { max-width: 1400px; margin: 0 auto; padding: 1rem; }
	.header { display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1rem; }
	.header h1 { font-size: var(--font-size-xl); margin: 0; color: var(--color-text-strong); }
	.field { margin-bottom: 0.75rem; }
	.empty { text-align: center; color: var(--color-text-muted); padding: 3rem 1rem; font-size: var(--font-size-sm); }

	.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 0.75rem; }

	.card-cotizacion {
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
	.card-cotizacion:hover {
		transform: translateY(-3px);
		border-color: rgba(255, 107, 0, 0.5);
	}

	.body { padding: 0.65rem 0.75rem 0.75rem; }
	.folio-row { display: flex; align-items: center; gap: 0.4rem; flex-wrap: wrap; margin-bottom: 0.35rem; }
	.folio { font-family: ui-monospace, 'Cascadia Mono', monospace; font-weight: 800; font-size: var(--font-size-base); color: var(--color-primary-light); letter-spacing: 0.5px; }
	.cliente { font-size: var(--font-size-sm); font-weight: 600; color: var(--color-text-soft); margin-bottom: 0.2rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
	.meta { font-size: var(--font-size-2xs); color: var(--color-text-muted); margin-bottom: 0.3rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
	.desc { font-size: var(--font-size-xs); color: var(--color-line-strong); margin-bottom: 0.35rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
	.total { font-size: var(--font-size-lg); font-weight: 800; color: var(--color-primary-light, var(--color-primary-light)); margin-top: 0.25rem; }
	.autor { font-size: var(--font-size-2xs); color: var(--color-text-dim); margin-top: 0.15rem; }
</style>
