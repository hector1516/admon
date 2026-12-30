<!-- Asistencia semanal por red de la oficina (todos los usuarios activos). -->
<script>
	import { onMount } from 'svelte';
	import { api } from '$lib/api';
	import { auth } from '$lib/stores/auth.js';
	import { ChevronLeft, ChevronRight, CalendarDays, FileText, Download, User, X } from 'lucide-svelte';
	import Button from '$lib/components/Button.svelte';
	import LoadingState from '$lib/components/LoadingState.svelte';
	import ErrorState from '$lib/components/ErrorState.svelte';

	let cargando = $state(true);
	let datos = $state(null);
	let semana = $state('');
	let error = $state('');
	let errorPdf = $state('');
	let bajandoSemana = $state(false);
	let bajandoMes = $state(false);
	let modalMesAbierto = $state(false);
	let usuarioMes = $state('');
	let mesSeleccionado = $state('');

	const DIAS = ['Dom', 'Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb'];
	const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];

	function fechaISO(d) {
		const y = d.getFullYear();
		const m = String(d.getMonth() + 1).padStart(2, '0');
		const dia = String(d.getDate()).padStart(2, '0');
		return `${y}-${m}-${dia}`;
	}

	function parseFecha(f) {
		return new Date(`${f}T12:00:00`);
	}

	function lunesActual() {
		const d = new Date();
		d.setHours(12, 0, 0, 0);
		d.setDate(d.getDate() - ((d.getDay() + 6) % 7));
		return fechaISO(d);
	}

	function nombreDia(f) {
		return DIAS[parseFecha(f).getDay()];
	}

	function diaCorto(f) {
		const d = parseFecha(f);
		return `${d.getDate()} ${MESES[d.getMonth()]}`;
	}

	function formatHoras(valor) {
		const h = Number(valor || 0);
		if (!Number.isFinite(h) || h <= 0) return '0 h';
		return `${h.toFixed(2).replace(/\.?0+$/, '')} h`;
	}

	function rangoSemana() {
		if (!datos?.semana || !datos?.semana_fin) return semana;
		return `${diaCorto(datos.semana)} – ${diaCorto(datos.semana_fin)}`;
	}

	async function cargar() {
		cargando = true;
		error = '';
		errorPdf = '';
		try {
			const s = semana || lunesActual();
			const r = await api.get('/asistencia/semanal?semana=' + encodeURIComponent(s));
			datos = r;
			if (r?.semana) semana = r.semana;
		} catch (e) {
			error = e?.message || 'No se pudo cargar la asistencia semanal.';
		} finally {
			cargando = false;
		}
	}

	function cambiarSemana(delta) {
		const base = parseFecha(datos?.semana || semana || lunesActual());
		base.setDate(base.getDate() + delta * 7);
		semana = fechaISO(base);
		cargar();
	}

	function irHoy() {
		semana = lunesActual();
		cargar();
	}

	function mesActual() {
		const d = new Date();
		return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
	}

	function abrirModalMes() {
		if (!datos?.usuarios?.length) return;
		if (!datos.usuarios.some((u) => String(u.id_usuario) === String(usuarioMes))) {
			usuarioMes = String(datos.usuarios[0].id_usuario);
		}
		if (!mesSeleccionado) mesSeleccionado = mesActual();
		errorPdf = '';
		modalMesAbierto = true;
	}

	function cerrarModalMes() {
		if (bajandoMes) return;
		modalMesAbierto = false;
		errorPdf = '';
	}

	async function descargarPdf(url, nombre) {
		const res = await fetch(url, { headers: auth.authHeader() });
		if (!res.ok) {
			const data = await res.json().catch(() => ({}));
			throw new Error(data.detail || 'No se pudo generar el PDF');
		}
		const blob = await res.blob();
		const objectUrl = URL.createObjectURL(blob);
		const a = document.createElement('a');
		a.href = objectUrl;
		a.download = nombre;
		document.body.appendChild(a);
		a.click();
		document.body.removeChild(a);
		setTimeout(() => URL.revokeObjectURL(objectUrl), 10000);
	}

	async function descargarSemana() {
		if (!datos?.semana || bajandoSemana) return;
		bajandoSemana = true;
		errorPdf = '';
		try {
			const q = new URLSearchParams({ semana: datos.semana });
			await descargarPdf(
				`/api/asistencia/semanal/pdf?${q}`,
				`asistencia_semanal_${datos.semana}_${datos.semana_fin}.pdf`
			);
		} catch (e) {
			errorPdf = e?.message || 'No se pudo generar el PDF semanal';
		} finally {
			bajandoSemana = false;
		}
	}

	async function descargarMes() {
		if (bajandoMes) return;
		if (!usuarioMes || !mesSeleccionado) {
			errorPdf = 'Selecciona un usuario y un mes.';
			return;
		}
		bajandoMes = true;
		errorPdf = '';
		try {
			const q = new URLSearchParams({
				mes: mesSeleccionado,
				id_usuario: String(usuarioMes)
			});
			await descargarPdf(
				`/api/asistencia/mensual/pdf?${q}`,
				`asistencia_mensual_${mesSeleccionado}_u${usuarioMes}.pdf`
			);
			modalMesAbierto = false;
		} catch (e) {
			errorPdf = e?.message || 'No se pudo generar el PDF mensual';
		} finally {
			bajandoMes = false;
		}
	}

	onMount(() => {
		semana = lunesActual();
		cargar();
	});
</script>

<svelte:window onkeydown={(e) => { if (e.key === 'Escape' && modalMesAbierto) cerrarModalMes(); }} />

<div class="semanal">
	<div class="barra">
		<div class="nav-semana">
			<button type="button" class="nav-btn" onclick={() => cambiarSemana(-1)} aria-label="Semana anterior" title="Semana anterior">
				<ChevronLeft size={16} />
			</button>
			<div class="rango">
				<span class="rango-titulo"><CalendarDays size={16} /> Semana del {rangoSemana()}</span>
				{#if datos}
					<span class="rango-sub">{datos.total_usuarios} usuarios · {datos.con_registro} con registro</span>
				{/if}
			</div>
			<button type="button" class="nav-btn" onclick={() => cambiarSemana(1)} aria-label="Semana siguiente" title="Semana siguiente">
				<ChevronRight size={16} />
			</button>
		</div>
		<div class="acciones-semana">
			<button type="button" class="btn btn-sm btn-secondary" onclick={irHoy}>Semana actual</button>
			<Button
				variant="secondary"
				size="sm"
				onclick={abrirModalMes}
				disabled={!datos?.usuarios?.length || cargando}
			>
				<User size={15} /> PDF mensual
			</Button>
			<Button
				variant="primary"
				size="sm"
				onclick={descargarSemana}
				loading={bajandoSemana}
				disabled={!datos || cargando || bajandoSemana}
			>
				{#if !bajandoSemana}<FileText size={15} />{/if}
				PDF semanal (todos)
			</Button>
		</div>
	</div>

	{#if errorPdf && !modalMesAbierto}
		<p class="pdf-error" role="alert">{errorPdf}</p>
	{/if}

	{#if cargando}
		<LoadingState message="Cargando asistencia semanal..." />
	{:else if error}
		<ErrorState message={error} onRetry={cargar} />
	{:else if datos}
		<div class="tabla-wrap">
			<table class="tabla-semana">
				<thead>
					<tr>
						<th class="col-usuario">Usuario</th>
						{#each datos.dias as d (d)}
							<th class="col-dia" class:hoy={d === datos.hoy}>
								<span class="dia-nombre">{nombreDia(d)}</span>
								<span class="dia-fecha">{diaCorto(d)}</span>
							</th>
						{/each}
						<th class="col-total">Días</th>
						<th class="col-horas">Horas</th>
					</tr>
				</thead>
				<tbody>
					{#each datos.usuarios as u (u.id_usuario)}
						<tr>
							<td class="col-usuario">
								<div class="usuario-nombre">{u.nombre}</div>
								<div class="usuario-mac">
									{#if u.macs?.length}
										{u.macs[0]}
									{:else}
										Sin dispositivo asignado
									{/if}
								</div>
							</td>
							{#each u.dias as d (d.fecha)}
								{@const conRegistro = d.eventos > 0}
								<td
									class="col-dia celda-dia"
									class:con-registro={conRegistro}
									class:en-sitio={d.estado === 'EN_SITIO'}
									class:solo-reporte={!conRegistro && (d.horas || 0) > 0}
									class:hoy={d.fecha === datos.hoy}
								>
									{#if conRegistro}
										<span class="hora-entrada">{d.entrada || '—'}</span>
										{#if d.salida}
											<span class="hora-salida">{d.salida}</span>
										{:else if d.estado === 'EN_SITIO'}
											<span class="hora-salida en-sitio-txt">En sitio</span>
										{:else}
											<span class="hora-salida sin-salida">Sin salida</span>
										{/if}
										{#if d.tiene_reporte}
											<span class="reporte-tag">Reporte</span>
										{/if}
									{:else if d.tiene_reporte || (d.horas || 0) > 0}
										<span class="hora-entrada">Reporte</span>
										<span class="hora-salida">{formatHoras(d.horas)}</span>
									{:else}
										<span class="vacio">—</span>
									{/if}
								</td>
							{/each}
							<td class="col-total">{u.dias_con_registro}/7</td>
							<td class="col-horas">{formatHoras(u.horas_totales)}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
		<p class="nota-semana">
			Las horas salen de la red de la oficina más los reportes de servicio firmados,
			considerando traslados y descontando una comida por día cuando aplica.
			<b>Reporte</b> marca un día con horas solo por reportes. <b>—</b> significa
			que ese día no hubo registro.
		</p>
	{/if}

	{#if modalMesAbierto}
		<div class="modal-fondo">
			<button type="button" class="modal-velo" aria-label="Cerrar" tabindex="-1" onclick={cerrarModalMes}></button>
			<div class="modal-card" role="dialog" aria-modal="true" aria-labelledby="pdf-mes-titulo">
				<div class="modal-cabeza">
					<div>
						<h3 id="pdf-mes-titulo"><FileText size={18} /> PDF mensual por usuario</h3>
						<p>Elige al colaborador y el mes. Se descargará el reporte con el formato ECCSA.</p>
					</div>
					<button type="button" class="modal-x" onclick={cerrarModalMes} aria-label="Cerrar" disabled={bajandoMes}>
						<X size={18} />
					</button>
				</div>
				<div class="modal-campos">
					<label class="campo">
						<span>Usuario</span>
						<select bind:value={usuarioMes} disabled={bajandoMes}>
							{#each datos?.usuarios ?? [] as u (u.id_usuario)}
								<option value={String(u.id_usuario)}>{u.nombre}</option>
							{/each}
						</select>
					</label>
					<label class="campo">
						<span>Mes</span>
						<input type="month" bind:value={mesSeleccionado} max={mesActual()} disabled={bajandoMes} />
					</label>
				</div>
				{#if errorPdf}
					<p class="pdf-error" role="alert">{errorPdf}</p>
				{/if}
				<div class="modal-pie">
					<Button variant="secondary" size="sm" onclick={cerrarModalMes} disabled={bajandoMes}>Cancelar</Button>
					<Button variant="primary" size="sm" onclick={descargarMes} loading={bajandoMes} disabled={bajandoMes || !usuarioMes || !mesSeleccionado}>
						{#if !bajandoMes}<Download size={15} />{/if}
						Generar PDF
					</Button>
				</div>
			</div>
		</div>
	{/if}
</div>

<style>
	.semanal { display: flex; flex-direction: column; gap: 0.75rem; }
	.barra {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 0.75rem;
		flex-wrap: wrap;
	}
	.nav-semana { display: flex; align-items: center; gap: 0.5rem; min-width: 0; }
	.acciones-semana {
		display: flex;
		align-items: center;
		justify-content: flex-end;
		gap: 0.5rem;
		flex-wrap: wrap;
	}
	.pdf-error {
		margin: 0;
		padding: 0.55rem 0.75rem;
		border: 1px solid rgba(239, 68, 68, 0.35);
		border-radius: 10px;
		background: rgba(239, 68, 68, 0.1);
		color: var(--color-danger-light);
		font-size: var(--font-size-xs);
		line-height: 1.4;
	}
	.nav-btn {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		width: 36px;
		height: 36px;
		flex-shrink: 0;
		border-radius: 8px;
		border: 1px solid var(--color-border);
		background: var(--color-surface);
		color: var(--color-text);
		cursor: pointer;
	}
	.nav-btn:hover { background: var(--color-surface-2); }
	.rango { display: flex; flex-direction: column; gap: 0.15rem; min-width: 0; }
	.rango-titulo {
		display: inline-flex;
		align-items: center;
		gap: 0.4rem;
		font-size: var(--font-size-base);
		font-weight: 700;
		color: var(--color-text);
		white-space: nowrap;
	}
	.rango-sub { font-size: var(--font-size-xs); color: var(--color-text-muted); }

	.tabla-wrap {
		width: 100%;
		overflow-x: auto;
		-webkit-overflow-scrolling: touch;
		border: 1px solid var(--color-border);
		border-radius: 12px;
		background: var(--color-surface);
	}
	.tabla-semana {
		width: 100%;
		min-width: 760px;
		border-collapse: separate;
		border-spacing: 0;
		font-size: var(--font-size-sm);
	}
	.tabla-semana th,
	.tabla-semana td {
		padding: 0.6rem 0.55rem;
		border-bottom: 1px solid rgba(255, 255, 255, 0.07);
		text-align: center;
		vertical-align: middle;
	}
	.tabla-semana thead th {
		background: var(--color-surface-2);
		color: var(--color-text-muted);
		font-size: var(--font-size-xs);
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.04em;
		white-space: nowrap;
	}
	.tabla-semana tbody tr:last-child td { border-bottom: none; }
	.col-usuario {
		position: sticky;
		left: 0;
		z-index: 1;
		width: 210px;
		min-width: 190px;
		max-width: 230px;
		text-align: left !important;
		background: var(--color-surface);
		border-right: 1px solid rgba(255, 255, 255, 0.08);
	}
	.tabla-semana thead .col-usuario {
		background: var(--color-surface-2);
		z-index: 2;
	}
	.usuario-nombre {
		font-weight: 700;
		color: var(--color-text);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.usuario-mac {
		margin-top: 0.12rem;
		font-size: var(--font-size-2xs);
		color: var(--color-text-muted);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.celda-dia.solo-reporte { background: rgba(255, 107, 0, 0.09); }
	.col-dia { min-width: 74px; }
	.col-dia.hoy { background: rgba(255, 107, 0, 0.08); }
	.dia-nombre, .dia-fecha { display: block; }
	.dia-fecha { margin-top: 0.1rem; font-size: var(--font-size-2xs); font-weight: 500; text-transform: none; letter-spacing: 0; opacity: 0.8; }
	.celda-dia { background: rgba(255, 255, 255, 0.015); }
	.celda-dia.con-registro { background: rgba(34, 197, 94, 0.12); }
	.celda-dia.en-sitio { background: rgba(34, 197, 94, 0.24); box-shadow: inset 0 0 0 1px rgba(74, 222, 128, 0.45); }
	.hora-entrada {
		display: block;
		font-weight: 700;
		font-variant-numeric: tabular-nums;
		color: var(--color-text);
	}
	.hora-salida {
		display: block;
		margin-top: 0.12rem;
		font-size: var(--font-size-xs);
		font-variant-numeric: tabular-nums;
		color: var(--color-text-muted);
	}
	.en-sitio-txt { color: var(--color-success-light); font-weight: 700; }
	.sin-salida { color: var(--color-warning); }
	.reporte-tag {
		display: block;
		margin-top: 0.18rem;
		font-size: 0.62rem;
		font-weight: 700;
		color: var(--color-primary-light);
	}
	.vacio { color: var(--color-text-muted); opacity: 0.55; }
	.col-total {
		width: 54px;
		min-width: 54px;
		font-weight: 700;
		color: var(--color-text-muted);
		font-variant-numeric: tabular-nums;
	}
	.col-horas {
		width: 68px;
		min-width: 68px;
		font-weight: 700;
		color: var(--color-text-strong);
		font-variant-numeric: tabular-nums;
		white-space: nowrap;
	}
	.nota-semana {
		margin: 0;
		font-size: var(--font-size-xs);
		line-height: 1.45;
		color: var(--color-text-muted);
	}
	/* Modal de PDF mensual */
	.modal-fondo {
		position: fixed;
		inset: 0;
		z-index: 1000;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 1rem;
	}
	.modal-velo {
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
		border: 0;
		background: rgba(2, 6, 23, 0.72);
		backdrop-filter: blur(4px);
		cursor: default;
	}
	.modal-card {
		position: relative;
		z-index: 1;
		width: min(100%, 440px);
		max-height: calc(100dvh - 2rem);
		overflow-y: auto;
		padding: 1.1rem;
		border: 1px solid var(--color-border);
		border-radius: 16px;
		background: var(--color-surface);
		box-shadow: 0 24px 70px rgba(0, 0, 0, 0.5);
	}
	.modal-cabeza {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 0.75rem;
		margin-bottom: 0.95rem;
	}
	.modal-cabeza h3 {
		display: flex;
		align-items: center;
		gap: 0.45rem;
		margin: 0;
		font-size: var(--font-size-lg);
		font-weight: 700;
		color: var(--color-text-strong);
	}
	.modal-cabeza p {
		margin: 0.35rem 0 0;
		font-size: var(--font-size-xs);
		line-height: 1.45;
		color: var(--color-text-muted);
	}
	.modal-x {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		width: 32px;
		height: 32px;
		flex-shrink: 0;
		border: 1px solid transparent;
		border-radius: 8px;
		background: transparent;
		color: var(--color-text-muted);
		cursor: pointer;
	}
	.modal-x:hover:not(:disabled) {
		color: var(--color-text);
		background: rgba(255, 255, 255, 0.06);
	}
	.modal-x:disabled { opacity: 0.5; cursor: not-allowed; }
	.modal-campos {
		display: grid;
		grid-template-columns: 1fr;
		gap: 0.75rem;
	}
	.campo {
		display: flex;
		flex-direction: column;
		gap: 0.3rem;
		font-size: var(--font-size-xs);
		font-weight: 600;
		color: var(--color-text-muted);
	}
	.campo select,
	.campo input {
		width: 100%;
		min-height: 38px;
		padding: 0.45rem 0.6rem;
		border: 1px solid var(--color-border);
		border-radius: 8px;
		background: var(--color-bg);
		color: var(--color-text);
		font: inherit;
		font-size: var(--font-size-sm);
		font-weight: 500;
		color-scheme: dark;
	}
	.campo select:focus,
	.campo input:focus {
		outline: none;
		border-color: var(--color-primary);
		box-shadow: 0 0 0 2px rgba(255, 107, 0, 0.15);
	}
	.modal-card .pdf-error { margin-top: 0.8rem; }
	.modal-pie {
		display: flex;
		align-items: center;
		justify-content: flex-end;
		gap: 0.5rem;
		margin-top: 1rem;
	}
	.modal-x:focus-visible,
	.campo select:focus-visible,
	.campo input:focus-visible {
		outline: 2px solid var(--color-primary-light);
		outline-offset: 2px;
	}

	@media (max-width: 640px) {
		.barra { align-items: stretch; }
		.acciones-semana { justify-content: flex-start; }
		.rango-titulo { font-size: var(--font-size-sm); white-space: normal; }
		.col-usuario { width: 150px; min-width: 150px; max-width: 150px; }
		.tabla-semana th, .tabla-semana td { padding: 0.5rem 0.4rem; }
		.col-dia { min-width: 66px; }
		.col-horas { width: 60px; min-width: 60px; }
	}
</style>
