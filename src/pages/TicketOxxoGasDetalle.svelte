<script>
	import BlurFade from '$lib/components/BlurFade.svelte';
	import { Search, X, ArrowLeft, Minus, Plus, RefreshCw, Ticket, AlertTriangle, Receipt, Printer, Clock3, CheckCircle2, Circle, Fuel, FileText, Mail } from 'lucide-svelte';

	import { onMount } from 'svelte';
	import { navigate } from '$lib/router.js';
	import { auth } from '$lib/stores/auth.js';
	import { api } from '$lib/api.js';
import { getAutoImage, autoImageExists } from '$lib/autoImage.js';
import EmptyState from '$lib/components/EmptyState.svelte';
import LoadingState from '$lib/components/LoadingState.svelte';
import ErrorState from '$lib/components/ErrorState.svelte';
import Button from '$lib/components/Button.svelte';

	// Detalle de un ticket de OxxoGas como PÁGINA COMPLETA
	// (ruta /tickets_oxxogas/:id, deep-link soportado por el fallback SPA).
	// Los datos vienen del índice (GET /api/tickets-oxxogas) y se filtran por id.

	let { id } = $props();

	let t = $state(null);
	let loading = $state(true);
	let error = $state('');
	let imgError = $state(false); // offline o imagen no disponible

	function tieneAcceso() {
		try {
			const u = JSON.parse(localStorage.getItem('admon_user') || 'null');
			return !!(u && u.acceso_vales_oxxogas);
		} catch {
			return false;
		}
	}

	function token() {
		return localStorage.getItem('admon_token') || '';
	}

	// w=0 => imagen original (el backend solo hace thumbnail si w>0)
	function imgUrl(ticket, w) {
		return `/api/tickets-oxxogas/${ticket.id}/imagen?w=${w}&token=${encodeURIComponent(token())}`;
	}

	function facturaUrl(ticket) {
		return `/api/tickets-oxxogas/${ticket.id}/factura?token=${encodeURIComponent(token())}`;
	}

	function cronologia(ticket) {
		return [
			{ label: 'Vale solicitado', fecha: ticket?.fecha_vale, fuente: 'Field', icon: Ticket },
			{ label: 'Vale aprobado', fecha: ticket?.fecha_aprobado, fuente: 'Field', icon: CheckCircle2 },
			{ label: 'Vale generado en Oxxo', fecha: ticket?.fecha_generacion, fuente: 'Go Vale', icon: Fuel },
			{ label: 'Vale usado en estación', fecha: ticket?.fecha_uso, fuente: 'Go Vale', icon: Fuel },
			{ label: 'Ticket capturado', fecha: ticket?.fecha, fuente: 'Field', icon: Receipt },
			{ label: 'Factura emitida', fecha: ticket?.fecha_factura, fuente: 'CFDI', icon: FileText },
			{ label: 'Factura recibida', fecha: ticket?.fecha_correo, fuente: 'Mailbox', icon: Mail },
			{ label: 'Vale cerrado', fecha: ticket?.fecha_cierre, fuente: 'Field', icon: CheckCircle2 }
		];
	}

	function estadoCronologia(ticket) {
		if (!ticket) return 'Sin datos';
		if (ticket.fecha_uso && ticket.tiene_pdf) return 'Completo';
		if (ticket.fecha_uso) return 'Vale usado';
		return 'En proceso';
	}

	function fmtFecha(iso) {
		if (!iso) return '—';
		const d = new Date(iso);
		const p = (n) => String(n).padStart(2, '0');
		return `${p(d.getDate())}/${p(d.getMonth() + 1)}/${d.getFullYear()} ${p(d.getHours())}:${p(d.getMinutes())}`;
	}

	function fmtMonto(m) {
		return m != null ? `$${Number(m).toFixed(2)}` : null;
	}

	// ── Fechas ───────────────────────────────────────────────────────────────
	// Se muestran las DOS por separado: cuándo se PIDIÓ el vale y cuándo se
	// CAPTURÓ el ticket (el vale se pide antes de cargar y el ticket se captura
	// después, a veces días después). `fecha_vale` viene null si el ticket no
	// tiene vale enlazado.

	// ── Zoom de la foto del ticket ──────────────────────────────────────────
	// El recuadro de la imagen es pequeño en móvil y el folio del vale no se
	// lee. Un lightbox a pantalla completa con zoom + arrastre lo resuelve
	// sin sacar al usuario de la página. La imagen ya está en caché (se pide
	// con w=0, la misma URL que usa el recuadro), así que abre al instante.
	let zoomOpen = $state(false);
	let zoom = $state(1); // escala 1..6
	let panX = $state(0);
	let panY = $state(0);
	let dragging = $state(false);
	let stageEl = $state(null);

	// Niveles discretos para los botones: evita acumular decimales con +
	// y − repetidos (1.4 * 1/1.4 no vuelve exactamente a 1).
	const NIVELES = [1, 1.4, 2, 2.8, 4, 6];

	// Origen del arrastre (solo se usa mientras dragging = true).
	let dragSX = 0;
	let dragSY = 0;
	let dragOX = 0;
	let dragOY = 0;

	function abrirZoom() {
		if (!t?.tiene_foto || imgError) return;
		resetZoom();
		zoomOpen = true;
	}

	function cerrarZoom() {
		zoomOpen = false;
		resetZoom();
	}

	function resetZoom() {
		zoom = 1;
		panX = 0;
		panY = 0;
		dragging = false;
	}

	// zoom siempre sale de NIVELES, así que indexOf localiza la posición real.
	function zoomStep(dir) {
		let i = NIVELES.indexOf(zoom);
		if (i === -1) i = 0;
		i = Math.max(0, Math.min(NIVELES.length - 1, i + (dir > 0 ? 1 : -1)));
		zoom = NIVELES[i];
		// Al volver a 1x el desplazamiento no tiene sentido: se limpia para
		// que la próxima apertura no arranque en una esquina.
		if (zoom === 1) {
			panX = 0;
			panY = 0;
		}
	}

	function limitarPan() {
		// No dejar que la foto se "pierda" fuera del encuadre: el desplazamiento
		// máximo es la mitad del sobrante al escalar, con un pequeño margen.
		const r = stageEl?.getBoundingClientRect?.();
		if (!r) return;
		const mx = (r.width * (zoom - 1)) / 2 + 48;
		const my = (r.height * (zoom - 1)) / 2 + 48;
		panX = Math.max(-mx, Math.min(mx, panX));
		panY = Math.max(-my, Math.min(my, panY));
	}

	function onDown(e) {
		if (zoom <= 1) return; // sin zoom no hay nada que mover
		dragging = true;
		dragSX = e.clientX;
		dragSY = e.clientY;
		dragOX = panX;
		dragOY = panY;
		try {
			e.currentTarget.setPointerCapture(e.pointerId);
		} catch {
			/* navegador viejo: el move sigue funcionando por bubbling */
		}
	}

	function onMove(e) {
		if (!dragging) return;
		panX = dragOX + (e.clientX - dragSX);
		panY = dragOY + (e.clientY - dragSY);
		limitarPan();
	}

	function onUp() {
		// Cierre por gesto: un toque SIN arrastre a 1x cierra el lightbox (la
		// señal natural de "ya la vi"). Con zoom el mismo toque sirve para
		// acomodar la foto, así que ahí no se cierra.
		// Va aquí y no como onclick del encuadre: evita el aviso a11y de
		// "click sobre un <div> sin rol/teclado".
		const huboArrastre = dragging;
		dragging = false;
		if (!huboArrastre && zoom === 1) cerrarZoom();
	}

	function onKey(e) {
		if (!zoomOpen) return;
		if (e.key === 'Escape') cerrarZoom();
		else if (e.key === '+' || e.key === 'ArrowUp') zoomStep(1);
		else if (e.key === '-' || e.key === 'ArrowDown') zoomStep(-1);
		else if (e.key === '0') resetZoom();
		else return;
		e.preventDefault();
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
			const res = await api.get('/tickets-oxxogas');
			const lista = Array.isArray(res) ? res : (res.items || []);
			t = (lista || []).find((x) => String(x.id) === String(id)) || null;
			if (!t) error = 'No se encontró el ticket.';
		} catch (e) {
			error = e.message === 'Sesión expirada' ? e.message : e.message || 'No se pudo cargar el ticket.';
		} finally {
			loading = false;
		}
	});
</script>

<!-- Teclado: Esc cierra, +/− ajustan, 0 restablece. Inofensivo en móvil. -->
<svelte:window onkeydown={onKey} />

<BlurFade>
<div class="page">
	<div class="header">
		<Button variant="secondary" size="sm" onclick={() => navigate('/tickets_oxxogas')} title="Volver al listado"><ArrowLeft size={16} /> Volver</Button>
		<h1><Ticket size={20} /> Ticket {t ? `#${t.folio}` : ''}</h1>
		<div style="flex:1"></div>
		{#if t}
			<span class="fecha-head"><Ticket size={14} /> Vale: {t.fecha_vale ? fmtFecha(t.fecha_vale) : '—'}</span>
			<span class="fecha-head"><Receipt size={14} /> Ticket: {fmtFecha(t.fecha)}</span>
			{#if t.tiene_pdf}
				<a class="btn btn-sm btn-primary" href={facturaUrl(t)} target="_blank" rel="noopener" title="Abrir PDF de la factura para imprimir">
					<Printer size={16} /> Imprimir factura
				</a>
			{:else}
				<Button variant="secondary" size="sm" type="button" disabled title="Este ticket no tiene factura PDF enlazada">
					<Printer size={16} /> Sin factura PDF
				</Button>
			{/if}
		{/if}
	</div>

	{#if loading}
		<LoadingState message="Cargando..." />
	{:else if error}
		<ErrorState message={error} onRetry={cargar} />
	{:else if error}
		<div class="state err"><AlertTriangle size={15} /> {error}</div>
	{:else if t}
		<section class="cronologia" aria-label="Cronología del vale">
			<div class="cron-header">
				<div>
					<div class="cron-eyebrow">COTEJO CONTABLE</div>
					<h2><Clock3 size={20} /> Cronología del vale</h2>
					<p>Fechas de Field, Go Vale, CFDI y Mailbox para cotejar vale, ticket y factura.</p>
				</div>
				<span class="cron-estado" class:completo={estadoCronologia(t) === 'Completo'} class:usado={estadoCronologia(t) === 'Vale usado'}>
					{estadoCronologia(t)}
				</span>
			</div>

			<ol class="cron-lista">
				{#each cronologia(t) as hito}
					{@const Icono = hito.icon}
					<li class="cron-item" class:pendiente={!hito.fecha}>
						<span class="cron-dot"><Icono size={16} /></span>
						<div class="cron-info">
							<span class="cron-label">{hito.label}</span>
							<strong>{hito.fecha ? fmtFecha(hito.fecha) : 'Pendiente'}</strong>
							<span class="cron-fuente">{hito.fuente}</span>
						</div>
					</li>
				{/each}
			</ol>
		</section>

		<div class="grid">
			<div class="img-box" class:has-zoom={t.tiene_foto && !imgError}>
				{#if t.tiene_foto && !imgError}
					<!--
					  La foto va DENTRO de un <button>: da área táctil completa,
					  resuelve el teclado (Enter/Espacio) y evita el aviso a11y de
					  "click sobre <img loading="lazy">". El <Search size={16} /> pasa a span para no anidar botones.
					-->
					<button class="img-zoom-trigger" type="button" onclick={abrirZoom} aria-label="Ampliar la foto del ticket {t.folio}">
						<img
							src={imgUrl(t, 0)}
							alt="Ticket {t.folio}"
							onerror={() => (imgError = true)} loading="lazy"
						/>
						<span class="zoom-fab" aria-hidden="true"><Search size={16} /></span>
						<span class="zoom-hint">Toca para ampliar</span>
					</button>
				{:else if t.tiene_foto}
					<div class="no-photo">📴<span>Foto no disponible sin conexión</span></div>
				{:else}
					<div class="no-photo"><Ticket size={14} /><span>Sin foto registrada</span></div>
				{/if}
			</div>

			<div class="col">
				<!--
				  Orden fijo pedido: Registro del vale → Registro del ticket →
				  Nombre → Cantidad → Folio → Vale → Auto → Empresa →
				  Proyecto/Servicio. Van SIEMPRE visibles (con "—" o "Pendiente")
				  para que el orden no se corra cuando falta algún dato.
				  · registro del vale  = HUB_SolicitudVales.FechaSolicitud (null
				    si el ticket no tiene vale enlazado)
				  · registro del ticket = HUB_OxxoGasTickets.FechaRegistro
				  · nombre = usuario que lo capturó
				  · cantidad = Monto del vale enlazado en MXN; si aún no hay
				    factura enlazada, queda "Pendiente"
				-->
				<div class="info-box">
					<div class="info-label"><Ticket size={14} /> Datos del ticket</div>
					<div class="info-line">
						<span>🕐 Registro del vale</span>
						<strong>{t.fecha_vale ? fmtFecha(t.fecha_vale) : '—'}{#if !t.fecha_vale}<i class="tag-ticket">sin vale</i>{/if}</strong>
					</div>
					<div class="info-line">
						<span>🕐 Registro del ticket</span>
						<strong>{fmtFecha(t.fecha)}</strong>
					</div>
					<div class="info-line"><span>👤 Nombre</span><strong>{t.capturo || '—'}</strong></div>
					<div class="info-line">
						<span>💰 Cantidad</span>
						{#if t.monto != null}
							<strong>{fmtMonto(t.monto)}</strong>
						{:else}
							<span class="pend-inline">⏳ Pendiente</span>
						{/if}
					</div>
					<div class="info-line"><span>🎫 Folio</span><strong class="folio-inline">#{t.folio}</strong></div>
					{#if t.vale}
						<div class="info-line"><span>🎫 Vale</span><strong class="folio-inline">{t.vale}</strong></div>
					{/if}
					{#if t.marca_modelo && autoImageExists(t.marca_modelo)}
					<div class="auto-detail-img">
						<img src={getAutoImage(t.marca_modelo)} alt={t.marca_modelo} onerror={(e) => { e.target.style.display = 'none'; }} loading="lazy" />
					</div>
				{/if}
				<div class="info-line"><span>🚗 Auto</span><strong>{[t.marca_modelo, t.placas].filter(Boolean).join(' · ') || '—'}</strong></div>
					<div class="info-line"><span>🏢 Empresa</span><strong>{t.cliente || '—'}</strong></div>
					<div class="info-line"><span>📝 Proyecto / Servicio</span><strong>{t.descripcion || '—'}</strong></div>
				</div>

				<div class="info-box">
					<div class="info-label">Relación factura ↔ estación</div>
					{#if t.factura}
						<div class="info-line"><span>🧾 Factura</span><strong>{t.factura}</strong></div>
						{#if t.litros != null}<div class="info-line"><span>⛽ Litros</span><strong>{Number(t.litros).toFixed(2)} L</strong></div>{/if}
						{#if t.concepto}<div class="info-line"><span>🛒 Concepto</span><strong>{t.concepto}</strong></div>{/if}
					{:else}
						<div class="pend-row">⏳ Factura: <strong>Pendiente</strong></div>
					{/if}
					{#if t.estacion}
						<div class="info-line"><span>⛽ Estación</span><strong>{t.estacion}</strong></div>
					{:else}
						<div class="pend-row">⏳ Estación: <strong>Pendiente</strong></div>
					{/if}
				</div>

				<Button variant="secondary" class="btn-back" onclick={() => navigate('/tickets_oxxogas')}><ArrowLeft size={16} /> Volver al listado de tickets</Button>
			</div>
		</div>
	{/if}
</div>

{#if zoomOpen && t}
	<!-- Lightbox de la foto: escala 1x–6x, arrastre con el dedo/ratón,
	     cierra con Esc, con ✕ o tocando el encuadre a 1x. -->
	<div class="lightbox" role="dialog" aria-modal="true" aria-label="Foto ampliada del ticket">
		<div class="lb-bar">
			<Button variant="secondary" size="sm" onclick={cerrarZoom}><X size={16} /></Button>
			<span class="lb-folio">🎫 #{t.folio}</span>
			<div class="lb-spacer"></div>
			<button class="lb-btn" onclick={() => zoomStep(-1)} disabled={zoom <= 1} aria-label="Alejar"><Minus size={16} /></button>
			<span class="lb-pct">{Math.round(zoom * 100)}%</span>
			<button class="lb-btn" onclick={() => zoomStep(1)} disabled={zoom >= 6} aria-label="Acercar"><Plus size={16} /></button>
			<button class="lb-btn lb-reset" onclick={resetZoom} disabled={zoom === 1 && panX === 0 && panY === 0} aria-label="Restablecer"><RefreshCw size={16} /></button>
		</div>

		<div
			class="lb-stage"
			class:is-zoomed={zoom > 1}
			class:is-drag={dragging}
			role="img"
			aria-label="Foto ampliada del ticket {t.folio}; usa − y ＋ para cambiar el tamaño"
			bind:this={stageEl}
			onpointerdown={onDown}
			onpointermove={onMove}
			onpointerup={onUp}
			onpointercancel={onUp}
		>
			<img
				class:is-drag={dragging}
				src={imgUrl(t, 0)}
				alt=""
				style="transform: translate({panX}px, {panY}px) scale({zoom})"
				draggable="false"
			loading="lazy" />
		</div>

		<div class="lb-foot">Arrastra para mover · − / ＋ para el tamaño · toca la foto o pulsa ✕ para cerrar</div>
	</div>
{/if}
</BlurFade>

<style>
	.page { max-width: 1200px; margin: 0 auto; padding: 1rem; }
	.header { display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1rem; }
	.header h1 { font-size: var(--font-size-xl); margin: 0; color: var(--color-text-strong); }
	.fecha-head { font-size: var(--font-size-xs); color: var(--color-text-muted); background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 999px; padding: 0.25rem 0.7rem; }
	.state { text-align: center; color: var(--color-text-muted); padding: 3rem 1rem; font-size: var(--font-size-sm); }
	.state.err { color: var(--color-danger-light); }

	.cronologia {
		position: relative;
		margin: 0 0 1.15rem;
		padding: 1.15rem 1.25rem 1.2rem;
		border: 1px solid rgba(255, 174, 0, 0.38);
		border-radius: 18px;
		background:
			radial-gradient(circle at 0% 0%, rgba(255, 174, 0, 0.16), transparent 34%),
			linear-gradient(135deg, rgba(255, 174, 0, 0.08), rgba(10, 132, 255, 0.04) 55%, transparent);
		box-shadow: 0 18px 50px -30px rgba(255, 174, 0, 0.55);
		overflow: hidden;
	}
	.cronologia::before {
		content: "";
		position: absolute;
		inset: 0 auto 0 0;
		width: 4px;
		background: linear-gradient(180deg, var(--color-primary-light), #0a84ff);
	}
	.cron-header {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 1rem;
		margin-bottom: 1rem;
	}
	.cron-eyebrow {
		font-size: 0.68rem;
		font-weight: 800;
		letter-spacing: 0.16em;
		color: var(--color-primary-light);
	}
	.cron-header h2 {
		display: flex;
		align-items: center;
		gap: 0.45rem;
		margin: 0.2rem 0 0.25rem;
		font-size: var(--font-size-lg);
		color: var(--color-text-strong);
	}
	.cron-header p {
		margin: 0;
		max-width: 58ch;
		font-size: var(--font-size-sm);
		color: var(--color-text-muted);
	}
	.cron-estado {
		flex: 0 0 auto;
		padding: 0.3rem 0.7rem;
		border: 1px solid rgba(255, 255, 255, 0.14);
		border-radius: 999px;
		font-size: var(--font-size-xs);
		font-weight: 700;
		color: var(--color-text-muted);
		background: rgba(255, 255, 255, 0.05);
	}
	.cron-estado.completo { color: #34c759; border-color: rgba(52, 199, 89, 0.4); background: rgba(52, 199, 89, 0.1); }
	.cron-estado.usado { color: var(--color-primary-light); border-color: rgba(255, 174, 0, 0.4); background: rgba(255, 174, 0, 0.1); }

	.cron-lista {
		display: grid;
		grid-template-columns: repeat(4, minmax(0, 1fr));
		gap: 0.7rem;
		margin: 0;
		padding: 0;
		list-style: none;
	}
	.cron-item {
		display: flex;
		align-items: flex-start;
		gap: 0.6rem;
		min-width: 0;
		padding: 0.7rem;
		border: 1px solid rgba(255, 255, 255, 0.08);
		border-radius: 12px;
		background: rgba(255, 255, 255, 0.035);
	}
	.cron-dot {
		display: grid;
		place-items: center;
		flex: 0 0 30px;
		width: 30px;
		height: 30px;
		border-radius: 50%;
		color: var(--color-primary-light);
		background: rgba(255, 174, 0, 0.14);
	}
	.cron-info { display: flex; flex-direction: column; min-width: 0; gap: 0.12rem; }
	.cron-label { font-size: var(--font-size-xs); color: var(--color-text-muted); }
	.cron-info strong { font-size: var(--font-size-sm); color: var(--color-text-strong); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
	.cron-fuente { font-size: 0.68rem; font-weight: 700; letter-spacing: 0.05em; color: #0a84ff; text-transform: uppercase; }
	.cron-item.pendiente { opacity: 0.55; }
	.cron-item.pendiente .cron-dot { color: var(--color-text-muted); background: rgba(255, 255, 255, 0.06); }
	.cron-item.pendiente .cron-fuente { color: var(--color-text-muted); }

	@media (max-width: 1080px) {
		.cron-lista { grid-template-columns: repeat(2, minmax(0, 1fr)); }
	}
	@media (max-width: 560px) {
		.cronologia { padding: 1rem; }
		.cron-header { flex-direction: column; }
		.cron-lista { grid-template-columns: 1fr; }
	}

	.grid { display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); gap: 1.1rem; align-items: start; }
	@media (max-width: 860px) { .grid { grid-template-columns: 1fr; } }

	.auto-detail-img { width: 100%; height: 120px; display: flex; align-items: center; justify-content: center; margin-bottom: 0.8rem; background: rgba(255, 255, 255, 0.03); border-radius: 8px; overflow: hidden; }
	.auto-detail-img img { max-width: 100%; max-height: 100%; object-fit: contain; }
	.img-box { position: relative; background: var(--color-bg); border: 1px solid rgba(255, 255, 255, 0.07); border-radius: 14px; overflow: hidden; display: flex; align-items: center; justify-content: center; }
	.img-box img { width: 100%; max-height: 82vh; object-fit: contain; display: block; }
	.img-box.has-zoom img { cursor: zoom-in; }

	/* Toda la foto es el área de toque. Reset del <button> para que no
	   traiga estilos de agente de usuario ni encoge la imagen. */
	.img-zoom-trigger { display: block; width: 100%; padding: 0; margin: 0; border: 0; background: none; position: relative; cursor: zoom-in; font: inherit; color: inherit; -webkit-appearance: none; appearance: none; }
	.img-zoom-trigger:focus-visible { outline: 2px solid var(--color-primary); outline-offset: -2px; }

	/* Disparador visual del zoom: 44px de área táctil (mínimo de diseño). */
	.zoom-fab { position: absolute; top: 0.55rem; right: 0.55rem; width: 44px; height: 44px; padding: 0; border-radius: 12px; border: 1px solid rgba(255, 255, 255, 0.14); background: rgba(2, 6, 23, 0.72); -webkit-backdrop-filter: blur(6px); backdrop-filter: blur(6px); font-size: var(--font-size-base); display: flex; align-items: center; justify-content: center; cursor: pointer; z-index: 2; transition: background 0.15s, border-color 0.15s; }
	.zoom-fab:hover, .zoom-fab:focus-visible { background: rgba(255, 107, 0, 0.3); border-color: rgba(255, 107, 0, 0.65); outline: none; }
	.zoom-hint { position: absolute; left: 0.55rem; bottom: 0.55rem; font-size: var(--font-size-2xs); color: var(--color-text-muted); background: rgba(2, 6, 23, 0.72); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 999px; padding: 0.2rem 0.6rem; pointer-events: none; }

	/* ── Lightbox ───────────────────────────────────────────────────────── */
	.lightbox { position: fixed; inset: 0; z-index: 1000; background: rgba(2, 6, 23, 0.96); display: flex; flex-direction: column; }
	.lb-bar { display: flex; align-items: center; gap: 0.35rem; padding: 0.55rem 0.65rem; background: rgba(15, 23, 42, 0.9); border-bottom: 1px solid rgba(255, 255, 255, 0.08); flex-wrap: wrap; }
	.lb-folio { font-family: ui-monospace, 'Cascadia Mono', monospace; color: var(--color-primary-light); font-size: var(--font-size-sm); font-weight: 700; letter-spacing: 0.5px; }
	.lb-spacer { flex: 1; }
	.lb-btn { min-width: 44px; min-height: 44px; padding: 0; border-radius: 10px; border: 1px solid rgba(255, 255, 255, 0.12); background: rgba(255, 255, 255, 0.06); color: var(--color-text); font-size: var(--font-size-lg); line-height: 1; cursor: pointer; transition: background 0.15s, border-color 0.15s; }
	.lb-btn:not(:disabled):hover, .lb-btn:not(:disabled):focus-visible { background: rgba(255, 107, 0, 0.22); border-color: rgba(255, 107, 0, 0.6); outline: none; }
	.lb-btn:disabled { opacity: 0.3; cursor: default; }
	.lb-reset { background: rgba(255, 174, 0, 0.12); border-color: rgba(255, 174, 0, 0.4); }
	.lb-pct { min-width: 3.1rem; text-align: center; font-size: var(--font-size-xs); color: var(--color-text-muted); font-variant-numeric: tabular-nums; }

	.lb-stage { position: relative; flex: 1; overflow: hidden; display: flex; align-items: center; justify-content: center; touch-action: none; user-select: none; -webkit-user-select: none; cursor: pointer; }
	.lb-stage.is-zoomed { cursor: grab; }
	.lb-stage.is-zoomed.is-drag { cursor: grabbing; }
	.lb-stage img { max-width: 100%; max-height: 100%; object-fit: contain; transform-origin: center center; transition: transform 0.12s ease-out; will-change: transform; pointer-events: none; }
	.lb-stage img.is-drag { transition: none; }

	.lb-foot { padding: 0.5rem 0.8rem calc(0.5rem + env(safe-area-inset-bottom, 0px)); font-size: var(--font-size-2xs); color: var(--color-text-dim); text-align: center; background: rgba(15, 23, 42, 0.85); border-top: 1px solid rgba(255, 255, 255, 0.06); }

	.no-photo { display: flex; flex-direction: column; align-items: center; gap: 0.4rem; color: var(--color-border); font-size: 3.5rem; padding: 4rem 0; }
	.no-photo span { font-size: var(--font-size-xs); }

	.col { display: flex; flex-direction: column; gap: 0.8rem; }

	.info-box { background: rgba(255, 255, 255, 0.03); border: 1px solid rgba(255, 255, 255, 0.07); border-radius: 12px; padding: 0.8rem 0.95rem; }
	.info-label { font-size: var(--font-size-2xs); font-weight: 800; text-transform: uppercase; letter-spacing: 0.6px; color: var(--color-primary-light); margin-bottom: 0.5rem; }
	.info-line { display: flex; justify-content: space-between; gap: 1rem; font-size: var(--font-size-sm); padding: 0.3rem 0; border-bottom: 1px dashed rgba(255, 255, 255, 0.05); }
	.info-line:last-child { border-bottom: none; }
	.info-line span { color: var(--color-text-muted); flex-shrink: 0; }
	.info-line strong { color: var(--color-text-strong); text-align: right; font-weight: 600; overflow-wrap: anywhere; }

	/* Folio en la lista ordenada: mono y acento, sin ser el héroe de la página.
	   Specificity >= `.info-line strong` para ganar sin !important. */
	.info-line .folio-inline { font-family: ui-monospace, 'Cascadia Mono', monospace; color: var(--color-primary-light); letter-spacing: 0.5px; }

	/* Cantidad sin vale enlazado todavía. Idem: gana a `.info-line span`. */
	.info-line .pend-inline { color: var(--color-warning-light); font-size: var(--font-size-sm); flex-shrink: 0; }

	/* Etiqueta de apoyo en la fila de fechas (p. ej. "sin vale"). Se pone como
	   <i> para no heredar el estilo del <strong> ni del <span> del label. */
	i.tag-ticket {
		font-style: normal;
		font-size: var(--font-size-2xs);
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.4px;
		margin-left: 0.45rem;
		padding: 0.1rem 0.4rem;
		border-radius: 999px;
		white-space: nowrap;
		vertical-align: middle;
		color: var(--color-text-muted);
		background: rgba(148, 163, 184, 0.12);
		border: 1px solid rgba(148, 163, 184, 0.28);
	}

	.pend-row { font-size: var(--font-size-sm); color: var(--color-warning-light); background: rgba(251, 191, 36, 0.08); border: 1px dashed rgba(251, 191, 36, 0.35); border-radius: 8px; padding: 0.5rem 0.65rem; margin: 0.3rem 0; }
	.btn-back { width: 100%; }
</style>
