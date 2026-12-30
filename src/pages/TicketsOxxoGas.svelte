<script>
	import BlurFade from '$lib/components/BlurFade.svelte';
	import Button from '$lib/components/Button.svelte';
	import { User, Building2, Car, Receipt, Ticket, Plus, ArrowLeft, Clock, Fuel, AlertTriangle, X, FileText, Wallet } from 'lucide-svelte';

	import { onMount } from 'svelte';
	import { navigate } from '$lib/router.js';
	import { auth } from '$lib/stores/auth.js';
	import { api } from '$lib/api.js';
	import Paginacion from '$lib/components/Paginacion.svelte';
	import EmptyState from '$lib/components/EmptyState.svelte';
	import LoadingState from '$lib/components/LoadingState.svelte';
	import ErrorState from '$lib/components/ErrorState.svelte';
	import Input from '$lib/components/Input.svelte';
	import { logError, ERROR_CODES } from '$lib/audit.js';
	import { getAutoImage, autoImageExists } from '$lib/autoImage.js';

	// Tickets de OxxoGas: lectura de HUB_OxxoGasTickets (captura en Field/HUB)
	// con factura CFDI enlazada y estación. Orden: más reciente arriba.
	// Identificador principal: folio del ticket impreso (FolioTicket).

	let tickets = $state([]);
	let pagina = $state(1);
	let loading = $state(true);
	let error = $state('');
	// Aviso parcial: la base no respondió y la lista se pintó incompleta.
	// No es un error de la pantalla: hay datos, solo faltan las facturas.
	let aviso = $state('');
	// Vale pendiente abierto en el detalle: una tarjeta pendiente no tiene
	// ticket que mostrar, pero sí todo lo que ya sabemos del vale.
	let pendienteSel = $state(null);
	let busqueda = $state('');

	// Saldo Go Vale (HUB_Config): lo refresca el worker del HUB cada ~5 min.
	// Mismo estilo/umbral que la vista "Vales OxxoGas" del HUB: rojo si < $2,000.
	let saldo = $state(null);       // number | null (null = sin dato/oculto)
	let saldoFecha = $state('');
	let valesRestantes = $state(null);   // number | null (null = sin dato)
	let montoVale = $state(500);   // monto por vale que reporta el API
	const UMBRAL_SALDO = 2000;

	function fmtSaldo(v) {
		return v.toLocaleString('es-MX', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
	}

	function tieneAcceso() {
		try {
			const u = JSON.parse(localStorage.getItem('admon_user') || 'null');
			return !!(u && u.acceso_vales_oxxogas);
		} catch {
			return false;
		}
	}

	// Las imágenes solo se muestran en la página de detalle (/tickets_oxxogas/:id).

	function fmtFecha(iso) {
		if (!iso) return '—';
		const d = new Date(iso);
		const p = (n) => String(n).padStart(2, '0');
		return `${p(d.getDate())}/${p(d.getMonth() + 1)}/${d.getFullYear()} ${p(d.getHours())}:${p(d.getMinutes())}`;
	}

	// Búsqueda por folio, cliente, estación, vehículo, capturó, descripción y
	// factura; "pendiente" encuentra tickets sin factura o sin estación.
	let filtrados = $derived.by(() => {
		const q = busqueda.trim().toLowerCase();
		if (!q) return tickets;
		return tickets.filter((t) => {
			const texto = [t.folio, t.cliente, t.estacion, t.marca_modelo, t.placas, t.capturo, t.descripcion, t.factura, t.concepto]
				.filter(Boolean)
				.join(' ')
				.toLowerCase();
			if (texto.includes(q)) return true;
			if (q.includes('pendiente')) return !t.factura || !t.estacion;
			return false;
		});
	});

	const POR_PAGINA = 100;
	const pagActual = $derived(filtrados.slice((pagina - 1) * POR_PAGINA, pagina * POR_PAGINA));

	// Cada búsqueda arranca en la primera página: si no, el usuario puede
	// quedarse en una página vacía con el listado ya filtrado.
	$effect(() => {
		busqueda;
		pagina = 1;
	});

	async function cargar() {
		loading = true;
		error = '';
		try {
			// Saldo y tickets en paralelo: si el saldo falla solo se oculta la card.
			const [lista, s] = await Promise.all([
				api.get('/tickets-oxxogas'),
				api.get('/tickets-oxxogas/saldo').catch(() => null)
			]);
			tickets = Array.isArray(lista) ? lista : (lista.items || []);
			aviso = (!Array.isArray(lista) && lista && lista.aviso) ? String(lista.aviso) : '';
			if (s && typeof s.saldo === 'number') {
				saldo = s.saldo;
				saldoFecha = s.fecha || 'Nunca';
			}
			if (s && typeof s.vales_restantes === 'number') {
				valesRestantes = s.vales_restantes;
				if (typeof s.monto_por_vale === 'number') montoVale = s.monto_por_vale;
			}
		} catch (e) {
			try { logError(ERROR_CODES.API_ERROR, 'tickets-oxxogas', 'Error al cargar tickets OxxoGas', { error: String(e && e.message || e) }); } catch {}
			error = e.message === 'Sesión expirada' ? e.message : e.message || 'No se pudo cargar.';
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
</script>

<BlurFade>
<div class="page">
	<div class="header">
		<Button variant="secondary" size="sm" onclick={() => navigate('/dashboard')} title="Volver"><ArrowLeft size={16} /> Volver</Button>
		<h1><Fuel size={20} /> Tickets de OxxoGas</h1>
		<div style="flex:1"></div>
		<Button variant="primary" size="sm" onclick={() => navigate('/tickets_oxxogas/capturar')} title="Capturar ticket manualmente"><Plus size={16} /> Capturar</Button>
		<span class="count">{filtrados.length} ticket{filtrados.length === 1 ? '' : 's'}</span>
	</div>

	{#if saldo !== null}
		{@const bajo = saldo < UMBRAL_SALDO}
		{@const sinVales = valesRestantes !== null && valesRestantes < 1}
		<div class="saldo-card" class:bajo>
			<div class="saldo-label">💰 Saldo Go Vale</div>
			<div class="saldo-num" class:rojo={bajo} class:verde={!bajo}>${fmtSaldo(saldo)}</div>
			<div class="saldo-alerta" class:rojo={bajo} class:verde={!bajo}>
				{bajo ? '⚠️ Saldo bajo — recarga pronto' : '✅ Saldo disponible para generar vales'}
			</div>
			{#if valesRestantes !== null}
				<div class="vales-estimado" class:sin-vales={sinVales}>
					<span class="vales-num">
						{#if sinVales}
							⚠️ No alcanza para 1 vale
						{:else}
							<Ticket size={16} /> ~{valesRestantes} vale{valesRestantes === 1 ? '' : 's'}
						{/if}
					</span>
					<span class="vales-nota">aprox. a ${fmtSaldo(montoVale)} c/u</span>
				</div>
			{/if}
			<div class="saldo-meta">
				<span>🔄 Revisado: {saldoFecha}</span>
				<span>Umbral alerta: ${UMBRAL_SALDO.toLocaleString('es-MX')}</span>
			</div>
		</div>
	{/if}

	<div class="field">
		<Input placeholder="Buscar por folio, cliente, estación, vehículo, factura…" bind:value={busqueda} />
	</div>

	<p class="hint">Tickets capturados desde Field/HUB · orden por fecha y hora de captura (más reciente arriba) · escribe <strong>pendiente</strong> para filtrar los que faltan</p>

	{#if aviso && !loading && !error}
		<div class="aviso-base"><AlertTriangle size={15} /> {aviso}</div>
	{/if}

	{#if loading}
		<LoadingState message="Cargando tickets..." />
	{:else if error}
		<ErrorState message={error} onRetry={cargar} />
		<div class="state err"><AlertTriangle size={15} /> {error}</div>
	{:else if filtrados.length === 0}
		<div class="state"><Ticket size={16} /> No hay tickets{busqueda.trim() ? ` que coincidan con “${busqueda.trim()}”` : ''}.</div>
	{:else}
		<div class="grid">
			{#each pagActual as t (t.id)}
				<button class="card-ticket" class:pendiente={t.pendiente_ticket} onclick={() => t.pendiente_ticket ? (pendienteSel = t) : navigate(`/tickets_oxxogas/${t.id}`)} title={t.pendiente_ticket ? 'Ver todo lo que sabemos del vale' : 'Ver detalle completo'}>
					<div class="body">
						{#if t.pendiente_ticket}
							<div class="pendiente-badge"><Clock size={16} /> Ticket pendiente</div>
						{/if}
						{#if t.marca_modelo && autoImageExists(t.marca_modelo)}
							<div class="auto-thumb">
								<img src={getAutoImage(t.marca_modelo)} alt={t.marca_modelo} onerror={(e) => { e.target.style.display = 'none'; }} loading="lazy" />
							</div>
						{/if}
						<div class="folio">
							{#if t.pendiente_ticket}
								<Ticket size={16} /> {t.vale}
							{:else}
								#{t.folio}
							{/if}
						</div>
						<div class="fecha"><Receipt size={16} /> Ticket: {fmtFecha(t.fecha)}</div>
						{#if t.fecha_vale}
							<div class="fecha"><Ticket size={16} /> Vale: {fmtFecha(t.fecha_vale)}</div>
						{/if}
						{#if t.fecha_uso}
							<div class="fecha"><Clock size={16} /> Uso: {fmtFecha(t.fecha_uso)}</div>
						{/if}
						<div class="chips">
							{#if t.factura}
								<span class="chip ok" title="Factura enlazada"><Receipt size={16} /> {t.factura}</span>
							{:else}
								<span class="chip pend" title="Sin factura"><Clock size={16} /> Factura: Pendiente</span>
							{/if}
							{#if t.tiene_pdf}
								<span class="chip ok" title="Factura PDF disponible"><FileText size={16} /> PDF</span>
							{/if}
							{#if t.estacion}
								<span class="chip ok" title="Estación capturada"><Fuel size={16} /> {t.estacion}</span>
							{:else}
								<span class="chip pend" title="Sin estación"><Clock size={16} /> Estación: Pendiente</span>
							{/if}
						</div>
						{#if t.descripcion}<div class="row"><FileText size={16} /> {t.descripcion}</div>{/if}
						{#if t.cliente}<div class="row"><Building2 size={16} /> {t.cliente}</div>{/if}
						{#if t.pendiente_ticket && t.monto != null}
							<div class="row"><Wallet size={16} /> ${Number(t.monto).toLocaleString('es-MX', { minimumFractionDigits: 2 })}</div>
						{/if}
						{#if t.marca_modelo || t.placas}
							<div class="row"><Car size={16} /> {[t.marca_modelo, t.placas].filter(Boolean).join(' · ')}</div>
						{/if}
						{#if t.capturo}<div class="row"><User size={16} /> Capturó: {t.capturo}</div>{/if}
					</div>
				</button>
			{/each}
		</div>
		<!-- La rejilla es CSS grid; la paginación va debajo para que no ocupe una celda. -->
		<Paginacion total={filtrados.length} bind:pagina porPagina={POR_PAGINA} etiqueta="tickets" />
	{/if}

	{#if pendienteSel}
		<!-- Detalle de un vale pendiente: toda la información que existe hoy,
		     con una nota clara de lo que falta (la foto del ticket). -->
		<div class="overlay" role="presentation" onclick={() => (pendienteSel = null)}>
			<div class="sheet" role="dialog" aria-modal="true" aria-label="Vale pendiente de ticket" onclick={(e) => e.stopPropagation()}>
				<div class="sheet-hd">
					<span class="sheet-tit"><Clock size={18} /> Ticket pendiente</span>
					<button class="sheet-x" onclick={() => (pendienteSel = null)} aria-label="Cerrar"><X size={18} /></button>
				</div>

				<div class="sheet-vale">
					<div class="sheet-folio">{pendienteSel.vale}</div>
					<div class="sheet-sub">Emitido el {fmtFecha(pendienteSel.fecha_vale)} · aún sin ticket capturado</div>
				</div>

				<div class="sheet-monto">
					<div class="monto-n">${(pendienteSel.monto_emitido ?? pendienteSel.monto ?? 0).toLocaleString('es-MX', { minimumFractionDigits: 2 })}</div>
					<div class="monto-l">
						{pendienteSel.monto_emitido != null ? 'Emitido' : 'Solicitado'}
						{#if pendienteSel.monto_emitido != null && pendienteSel.monto != null && pendienteSel.monto_emitido !== pendienteSel.monto}
							· se pidieron ${pendienteSel.monto}
						{/if}
					</div>
				</div>

				<dl class="sheet-dl">
					<dt>Folio en Go Vale</dt><dd>{pendienteSel.codigo_qr || '—'}</dd>
					<dt>Estatus del vale</dt><dd>{pendienteSel.estatus_vale || '—'}</dd>
					<dt>Cantidad</dt><dd>{pendienteSel.cantidad} vale{pendienteSel.cantidad === 1 ? '' : 's'}</dd>
					<dt>Solicitante</dt><dd>{pendienteSel.capturo || '—'}</dd>
					<dt>Vehículo</dt><dd>{[pendienteSel.marca_modelo, pendienteSel.placas].filter(Boolean).join(' · ') || '—'}</dd>
					<dt>Cliente</dt><dd>{pendienteSel.cliente || '—'}</dd>
					<dt>Concepto</dt><dd>{pendienteSel.descripcion || '—'}</dd>
					<dt>Kilómetros</dt><dd>{pendienteSel.kilometros ?? '—'}</dd>
					<dt>Aprobado</dt><dd>{pendienteSel.fecha_aprobado ? fmtFecha(pendienteSel.fecha_aprobado) : '—'}</dd>
					<dt>Generado en Oxxo</dt><dd>{pendienteSel.fecha_generacion ? fmtFecha(pendienteSel.fecha_generacion) : '—'}</dd>
					<dt>Usado en estación</dt><dd>{pendienteSel.fecha_uso ? fmtFecha(pendienteSel.fecha_uso) : 'Pendiente'}</dd>
					{#if pendienteSel.motivo}
						<dt>Nota</dt><dd>{pendienteSel.motivo}</dd>
					{/if}
				</dl>

				<div class="sheet-falta">
					<AlertTriangle size={16} />
					<span>Falta la foto del ticket. Sin ella este vale no se puede cerrar ni comprobar el consumo.</span>
				</div>
			</div>
		</div>
	{/if}
</div>
</BlurFade>

<style>
	.page { max-width: 1200px; margin: 0 auto; padding: 1rem; }
	.header { display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1rem; }
	.header h1 { font-size: var(--font-size-xl); margin: 0; color: var(--color-text-strong); }
	.count { font-size: var(--font-size-xs); color: var(--color-text-muted); background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 999px; padding: 0.25rem 0.7rem; }
	.hint { font-size: var(--font-size-xs); color: var(--color-text-dim); margin: 0 0 0.9rem; }
	.hint strong { color: var(--color-primary-light); }
	.state { text-align: center; color: var(--color-text-muted); padding: 3rem 1rem; font-size: var(--font-size-sm); }
	.state.err { color: var(--color-danger-light); }
	/* Aviso parcial (la base no respondió): no es un error, hay lista. */
	.aviso-base { display: flex; align-items: center; gap: 0.4rem; margin: 0 0 0.9rem; padding: 0.6rem 0.8rem; border-radius: var(--radius-sm); font-size: var(--font-size-xs); color: var(--color-warning-light); background: rgba(251, 191, 36, 0.10); border: 1px solid rgba(251, 191, 36, 0.35); }

	.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(270px, 1fr)); gap: 0.9rem; }

	.card-ticket { text-align: left; background: var(--color-surface); border: 1px solid rgba(255, 255, 255, 0.07); border-radius: 14px; overflow: hidden; padding: 0; cursor: pointer; transition: transform 0.15s, border-color 0.15s; color: inherit; font: inherit; }
	.card-ticket.pendiente { border-color: rgba(251, 191, 36, 0.4); cursor: default; }
	.card-ticket.pendiente:hover { transform: none; }
	.pendiente-badge { font-size: var(--font-size-2xs); font-weight: 700; color: var(--color-warning-light); background: rgba(251, 191, 36, 0.1); border: 1px solid rgba(251, 191, 36, 0.3); border-radius: 999px; padding: 0.2rem 0.6rem; display: inline-block; margin-bottom: 0.4rem; }
	.auto-thumb { width: 60px; height: 40px; display: flex; align-items: center; justify-content: center; margin-bottom: 0.4rem; background: rgba(255, 255, 255, 0.03); border-radius: 6px; overflow: hidden; }
	.auto-thumb img { max-width: 100%; max-height: 100%; object-fit: contain; }
	.card-ticket:hover { transform: translateY(-3px); border-color: rgba(255, 107, 0, 0.5); }

	.body { padding: 0.75rem 0.85rem 0.9rem; }
	.folio { font-family: ui-monospace, 'Cascadia Mono', monospace; font-weight: 800; font-size: var(--font-size-base); color: var(--color-primary-light); letter-spacing: 0.5px; }
	.fecha { font-size: var(--font-size-xs); color: var(--color-text-muted); margin-top: 0.15rem; }
	.chips { display: flex; flex-wrap: wrap; gap: 0.35rem; margin-top: 0.55rem; }
	.chip { font-size: var(--font-size-2xs); font-weight: 700; border-radius: 999px; padding: 0.22rem 0.6rem; border: 1px solid transparent; }
	.chip.ok { color: var(--color-success-light); background: rgba(74, 222, 128, 0.1); border-color: rgba(74, 222, 128, 0.25); }
	.chip.pend { color: var(--color-warning-light); background: rgba(251, 191, 36, 0.1); border-color: rgba(251, 191, 36, 0.3); }
	.row { font-size: var(--font-size-xs); color: var(--color-line-strong); margin-top: 0.4rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

	/* Saldo Go Vale — mismo look que la vista Vales OxxoGas del HUB.
	   Bloque apilado: etiqueta → monto → alerta → meta (revisado/umbral)
	   al pie de la tarjeta, para que quede cuadrado con el texto principal. */
	.saldo-card { border-radius: 14px; padding: 16px 24px; margin: 0 0 14px; box-shadow: 0 4px 18px rgba(0,0,0,.35); background: linear-gradient(135deg, #052E16 0%, #022C22 100%); border: 2px solid #16A34A; }
	.saldo-card.bajo { background: linear-gradient(135deg, #7F1D1D 0%, #450A0A 100%); border-color: var(--color-danger); }
	.saldo-label { color: var(--color-text-muted); font-size: .85rem; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; }
	.saldo-num { font-size: 2.4rem; font-weight: 800; line-height: 1.15; margin-top: 2px; color: var(--color-success-soft); }
	.saldo-num.rojo { color: var(--color-danger); }
	.saldo-num.verde { color: var(--color-success); }
	.saldo-alerta { font-size: .95rem; font-weight: 600; margin-top: 2px; color: var(--color-danger-soft); }
	.saldo-alerta.verde { color: var(--color-success-soft); }
	.saldo-meta { display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-top: 10px; padding-top: 8px; border-top: 1px solid rgba(255,255,255,.12); color: var(--color-text-muted); font-size: .78rem; }

	/* Estimado de vales = saldo // monto por vale. Va con su propia línea para
	   que se lea rápido ("¿cuántos vales me alcanza?") sin mezclarlo con el
	   saldo, que es el dato real. */
	.vales-estimado { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; flex-wrap: wrap; margin-top: 8px; padding: 8px 10px; border-radius: 10px; background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.12); }
	.vales-num { font-size: var(--font-size-base); font-weight: 700; color: #FDE68A; }
	.vales-estimado.sin-vales { background: rgba(239,68,68,.16); border-color: rgba(239,68,68,.5); }
	.vales-estimado.sin-vales .vales-num { color: #FCA5A5; }
	.vales-nota { font-size: .74rem; color: var(--color-text-muted); }
	/* Detalle del vale pendiente */
	.overlay {
		position: fixed; inset: 0; z-index: calc(var(--z-toast, 300) - 1);
		display: flex; align-items: flex-end; justify-content: center;
		background: rgba(2, 6, 23, 0.72); -webkit-backdrop-filter: blur(4px);
		backdrop-filter: blur(4px); padding: 0;
	}
	.sheet {
		width: 100%; max-width: 30rem; max-height: 88dvh; overflow-y: auto;
		-webkit-overflow-scrolling: touch;
		background: var(--color-surface); color: var(--color-text);
		border: 1px solid var(--color-line); border-bottom: none;
		border-radius: var(--radius) var(--radius) 0 0;
		padding: 1rem 1.1rem calc(1.1rem + env(safe-area-inset-bottom));
	}
	@media (min-width: 640px) {
		.overlay { align-items: center; }
		.sheet { border-radius: var(--radius); border-bottom: 1px solid var(--color-line); }
	}
	.sheet-hd { display: flex; align-items: center; gap: .5rem; margin-bottom: .8rem; }
	.sheet-tit { display: inline-flex; align-items: center; gap: .4rem; font-weight: 700; color: var(--color-warning); }
	.sheet-x { margin-left: auto; background: none; border: none; color: var(--color-text-muted); cursor: pointer; min-width: 40px; min-height: 40px; display: inline-flex; align-items: center; justify-content: center; }
	.sheet-vale { margin-bottom: .9rem; }
	.sheet-folio { font-family: ui-monospace, Consolas, monospace; font-size: 1.4rem; font-weight: 800; letter-spacing: 1px; }
	.sheet-sub { font-size: var(--font-size-xs); color: var(--color-text-dim); margin-top: .2rem; }
	.sheet-monto { padding: .7rem .9rem; border-radius: var(--radius-sm); background: rgba(251, 191, 36, .10); border: 1px solid rgba(251, 191, 36, .35); margin-bottom: .9rem; }
	.monto-n { font-size: 1.7rem; font-weight: 800; color: var(--color-warning); }
	.monto-l { font-size: var(--font-size-xs); color: var(--color-text-dim); }
	.sheet-dl { display: grid; grid-template-columns: 9.5rem 1fr; gap: .35rem .8rem; margin: 0 0 .9rem; font-size: var(--font-size-sm); }
	.sheet-dl dt { color: var(--color-text-muted); }
	.sheet-dl dd { margin: 0; font-weight: 600; overflow-wrap: anywhere; }
	.sheet-falta { display: flex; gap: .5rem; align-items: flex-start; padding: .7rem .8rem; border-radius: var(--radius-sm); background: rgba(239, 68, 68, .10); border: 1px solid rgba(239, 68, 68, .35); color: var(--color-danger-light); font-size: var(--font-size-xs); line-height: 1.4; }
</style>
