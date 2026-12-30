<!-- Asistencia semanal por red de la oficina (todos los usuarios activos). -->
<script>
	import { onMount } from 'svelte';
	import { api } from '$lib/api';
	import { ChevronLeft, ChevronRight, CalendarDays } from 'lucide-svelte';
	import LoadingState from '$lib/components/LoadingState.svelte';
	import ErrorState from '$lib/components/ErrorState.svelte';

	let cargando = $state(true);
	let datos = $state(null);
	let semana = $state('');
	let error = $state('');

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

	function rangoSemana() {
		if (!datos?.semana || !datos?.semana_fin) return semana;
		return `${diaCorto(datos.semana)} – ${diaCorto(datos.semana_fin)}`;
	}

	async function cargar() {
		cargando = true;
		error = '';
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

	onMount(() => {
		semana = lunesActual();
		cargar();
	});
</script>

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
		<button type="button" class="btn btn-sm btn-secondary" onclick={irHoy}>Semana actual</button>
	</div>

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
									{:else}
										<span class="vacio">—</span>
									{/if}
								</td>
							{/each}
							<td class="col-total">{u.dias_con_registro}/7</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
		<p class="nota-semana">
			La asistencia se arma con los eventos de entrada y salida que detecta el
			escáner de la red de la oficina. <b>—</b> significa que ese día no hubo
			registro. Los usuarios sin dispositivo asignado no pueden detectarse.
		</p>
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
	.vacio { color: var(--color-text-muted); opacity: 0.55; }
	.col-total {
		width: 54px;
		min-width: 54px;
		font-weight: 700;
		color: var(--color-text-muted);
		font-variant-numeric: tabular-nums;
	}
	.nota-semana {
		margin: 0;
		font-size: var(--font-size-xs);
		line-height: 1.45;
		color: var(--color-text-muted);
	}
	@media (max-width: 640px) {
		.rango-titulo { font-size: var(--font-size-sm); white-space: normal; }
		.col-usuario { width: 150px; min-width: 150px; max-width: 150px; }
		.tabla-semana th, .tabla-semana td { padding: 0.5rem 0.4rem; }
		.col-dia { min-width: 66px; }
	}
</style>
