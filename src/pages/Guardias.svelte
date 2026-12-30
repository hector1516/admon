<!-- Guardias de fin de semana -->
<script>
	import { onMount } from 'svelte';
	import { api } from '$lib/api';
	import {
		AlertTriangle, CalendarDays, CheckCircle2, ChevronLeft, ChevronRight,
		Plus, RefreshCw, Shield, Trash2, X
	} from 'lucide-svelte';
	import Button from '$lib/components/Button.svelte';
	import LoadingState from '$lib/components/LoadingState.svelte';

	const MESES = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];
	const MESES_CORTOS = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
	const DIAS_CORTOS = ['Dom', 'Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb'];

	let cargando = $state(true);
	let guardias = $state([]);
	let usuarios = $state([]);
	let error = $state('');
	let aviso = $state('');
	let mes = $state(new Date().getMonth() + 1);
	let anio = $state(new Date().getFullYear());
	let nuevo = $state({ fecha_inicio: '', fecha_fin: '', id_usuario: '', tipo: 'fin_semana', notas: '' });
	let creando = $state(false);
	let generando = $state(false);
	let seleccionadosRotacion = $state([]);
	let modal = $state(''); // '' | 'nueva' | 'rotacion'

	const guardiasCount = $derived(guardias.length);
	const ingenierosCount = $derived(new Set(guardias.map((g) => g.id_usuario)).size);

	function parseFecha(f) {
		return new Date(`${f}T12:00:00`);
	}

	function diaCorto(f) {
		const d = parseFecha(f);
		return `${DIAS_CORTOS[d.getDay()]} ${d.getDate()} ${MESES_CORTOS[d.getMonth()]}`;
	}

	function rangoGuardia(g) {
		const a = parseFecha(g.fecha_inicio);
		const b = parseFecha(g.fecha_fin);
		if (a.toDateString() === b.toDateString()) {
			return `${diaCorto(g.fecha_inicio)} ${a.getFullYear()}`;
		}
		const year = a.getFullYear() === b.getFullYear() ? a.getFullYear() : `${a.getFullYear()}–${b.getFullYear()}`;
		return `${diaCorto(g.fecha_inicio)} – ${diaCorto(g.fecha_fin)} ${year}`;
	}

	function diasGuardia(g) {
		const a = parseFecha(g.fecha_inicio);
		const b = parseFecha(g.fecha_fin);
		return Math.max(1, Math.round((b - a) / 86400000) + 1);
	}

	function tipoTexto(tipo) {
		if (tipo === 'fin_semana') return 'Fin de semana';
		return String(tipo || 'Guardia').replaceAll('_', ' ');
	}

	function iniciales(nombre) {
		const partes = String(nombre || '').trim().split(/\s+/).filter(Boolean);
		if (!partes.length) return '?';
		if (partes.length === 1) return partes[0].slice(0, 2).toUpperCase();
		return (partes[0][0] + partes[1][0]).toUpperCase();
	}

	async function cargar() {
		cargando = true;
		error = '';
		try {
			const [g, u] = await Promise.all([
				api.get(`/guardias?mes=${mes}&anio=${anio}`),
				api.get('/usuarios'),
			]);
			guardias = g?.guardias || [];
			let listaU = [];
			if (u && u.usuarios) listaU = u.usuarios;
			else if (Array.isArray(u)) listaU = u;
			usuarios = listaU.filter((x) => x.Activo !== 0 && x.Activo !== false);
		} catch (e) {
			error = e?.message || 'Error al cargar guardias';
		} finally {
			cargando = false;
		}
	}

	onMount(cargar);

	function abrirModal(tipo) {
		error = '';
		aviso = '';
		if (tipo === 'nueva') {
			nuevo = { fecha_inicio: '', fecha_fin: '', id_usuario: '', tipo: 'fin_semana', notas: '' };
		}
		if (tipo === 'rotacion') {
			seleccionadosRotacion = [];
		}
		modal = tipo;
	}

	function cerrarModal() {
		if (creando || generando) return;
		modal = '';
		error = '';
	}

	async function crearNueva() {
		if (!nuevo.fecha_inicio || !nuevo.fecha_fin || !nuevo.id_usuario) {
			error = 'Completa fecha inicio, fin e ingeniero.';
			return;
		}
		if (nuevo.fecha_fin < nuevo.fecha_inicio) {
			error = 'La fecha fin no puede ser anterior a la fecha inicio.';
			return;
		}
		creando = true;
		error = '';
		try {
			await api.post('/guardias', {
				fecha_inicio: nuevo.fecha_inicio,
				fecha_fin: nuevo.fecha_fin,
				id_usuario: parseInt(nuevo.id_usuario),
				tipo: nuevo.tipo,
				notas: nuevo.notas || null,
			});
			aviso = 'Guardia creada';
			modal = '';
			nuevo = { fecha_inicio: '', fecha_fin: '', id_usuario: '', tipo: 'fin_semana', notas: '' };
			await cargar();
		} catch (e) {
			error = e?.message || 'Error al crear la guardia';
		} finally {
			creando = false;
		}
	}

	async function eliminar(g) {
		if (!confirm(`¿Eliminar la guardia de ${g.nombre} (${rangoGuardia(g)})?`)) return;
		error = '';
		aviso = '';
		try {
			await api.delete(`/guardias/${g.id}`);
			aviso = 'Guardia eliminada';
			await cargar();
		} catch (e) {
			error = e?.message || 'Error al eliminar la guardia';
		}
	}

	function toggleRotacion(id) {
		const key = String(id);
		if (seleccionadosRotacion.includes(key)) {
			seleccionadosRotacion = seleccionadosRotacion.filter((x) => x !== key);
		} else {
			seleccionadosRotacion = [...seleccionadosRotacion, key];
		}
	}

	async function generarRotacion() {
		if (!seleccionadosRotacion.length) {
			error = 'Selecciona al menos un ingeniero para la rotación.';
			return;
		}
		generando = true;
		error = '';
		aviso = '';
		try {
			const ids = seleccionadosRotacion.join(',');
			const r = await api.post(
				`/guardias/generar-rotacion?anio=${anio}&mes_inicio=${mes}&mes_fin=${mes}&ids_usuarios=${encodeURIComponent(ids)}`,
				{}
			);
			aviso = `Rotación generada: ${r?.creados || 0} guardias creadas`;
			modal = '';
			seleccionadosRotacion = [];
			await cargar();
		} catch (e) {
			error = e?.message || 'Error al generar la rotación';
		} finally {
			generando = false;
		}
	}

	function mesAnterior() {
		if (mes === 1) { mes = 12; anio -= 1; } else mes -= 1;
		cargar();
	}

	function mesSiguiente() {
		if (mes === 12) { mes = 1; anio += 1; } else mes += 1;
		cargar();
	}

	function irMesActual() {
		const hoy = new Date();
		mes = hoy.getMonth() + 1;
		anio = hoy.getFullYear();
		cargar();
	}
</script>

<svelte:window onkeydown={(e) => { if (e.key === 'Escape' && modal) cerrarModal(); }} />

<div class="page guardias-page">
	{#if aviso}
		<div class="aviso ok" role="status"><CheckCircle2 size={16} />{aviso}</div>
	{/if}
	{#if error && !modal}
		<div class="aviso error" role="alert"><AlertTriangle size={16} />{error}</div>
	{/if}

	<div class="barra">
		<div class="nav-mes">
			<button type="button" class="nav-btn" onclick={mesAnterior} aria-label="Mes anterior" title="Mes anterior">
				<ChevronLeft size={16} />
			</button>
			<div class="rango">
				<span class="rango-titulo"><CalendarDays size={16} /> {MESES[mes - 1]} {anio}</span>
				<span class="rango-sub">{guardiasCount} guardia{guardiasCount === 1 ? '' : 's'} · {ingenierosCount} ingeniero{ingenierosCount === 1 ? '' : 's'}</span>
			</div>
			<button type="button" class="nav-btn" onclick={mesSiguiente} aria-label="Mes siguiente" title="Mes siguiente">
				<ChevronRight size={16} />
			</button>
		</div>
		<div class="acciones-mes">
			<Button variant="secondary" size="sm" onclick={irMesActual}>Mes actual</Button>
			<Button variant="secondary" size="sm" onclick={() => abrirModal('rotacion')} disabled={!usuarios.length || cargando}>
				<RefreshCw size={15} /> Generar rotación
			</Button>
			<Button variant="primary" size="sm" onclick={() => abrirModal('nueva')} disabled={!usuarios.length || cargando}>
				<Plus size={15} /> Nueva guardia
			</Button>
		</div>
	</div>

	{#if cargando}
		<div class="estado"><LoadingState message="Cargando guardias..." /></div>
	{:else}
		<div class="tabla-wrap">
			<table class="tabla-guardias">
				<thead>
					<tr>
						<th class="col-fecha">Guardia</th>
						<th class="col-ing">Ingeniero</th>
						<th class="col-tipo">Tipo</th>
						<th class="col-notas">Notas</th>
						<th class="col-acciones"><span class="sr-only">Acciones</span></th>
					</tr>
				</thead>
				<tbody>
					{#each guardias as g (g.id)}
						<tr>
							<td class="col-fecha">
								<div class="guardia-rango">{rangoGuardia(g)}</div>
								<div class="guardia-dias">{diasGuardia(g)} día{diasGuardia(g) === 1 ? '' : 's'}</div>
							</td>
							<td class="col-ing">
								<div class="ing-persona">
									<span class="ing-avatar">{iniciales(g.nombre)}</span>
									<div class="ing-datos">
										<div class="usuario-nombre">{g.nombre}</div>
										{#if g.email}<div class="usuario-email">{g.email}</div>{/if}
									</div>
								</div>
							</td>
							<td class="col-tipo"><span class="tipo-badge">{tipoTexto(g.tipo)}</span></td>
							<td class="col-notas">{g.notas || '—'}</td>
							<td class="col-acciones">
								<button type="button" class="icon-btn" onclick={() => eliminar(g)} title="Eliminar guardia" aria-label="Eliminar guardia de {g.nombre}">
									<Trash2 size={16} />
								</button>
							</td>
						</tr>
					{/each}
					{#if guardias.length === 0}
						<tr>
							<td colspan="5" class="celda-vacia">
								<div class="vacio">
									<Shield size={26} />
									<div>
										<strong>Sin guardias en {MESES[mes - 1]} {anio}</strong>
										<span>Crea una guardia nueva o genera la rotación del mes.</span>
									</div>
								</div>
							</td>
						</tr>
					{/if}
				</tbody>
			</table>
		</div>
		<p class="nota-semana">
			La guardia cubre el fin de semana asignado. Puedes crear una guardia manual o generar la rotación
			del mes con los ingenieros seleccionados; el orden de selección marca el orden de la rotación.
		</p>
	{/if}

	{#if modal}
		<div class="modal-fondo">
			<button type="button" class="modal-velo" aria-label="Cerrar" tabindex="-1" onclick={cerrarModal}></button>
			<div class="modal-card" role="dialog" aria-modal="true" aria-labelledby="guardia-modal-titulo">
				<div class="modal-cabeza">
					<div>
						<h3 id="guardia-modal-titulo">
							{#if modal === 'nueva'}<Plus size={18} /> Nueva guardia{:else}<RefreshCw size={18} /> Generar rotación{/if}
						</h3>
						<p>
							{#if modal === 'nueva'}
								Asigna un fin de semana o rango de fechas a un ingeniero.
							{:else}
								Se crearán las guardias de fin de semana de {MESES[mes - 1]} {anio} en el orden en que selecciones a los ingenieros.
							{/if}
						</p>
					</div>
					<button type="button" class="modal-x" onclick={cerrarModal} aria-label="Cerrar" disabled={creando || generando}>
						<X size={18} />
					</button>
				</div>

				{#if error}
					<div class="modal-error" role="alert"><AlertTriangle size={15} />{error}</div>
				{/if}

				{#if modal === 'nueva'}
					<form onsubmit={(e) => { e.preventDefault(); crearNueva(); }}>
						<div class="modal-campos">
							<label class="campo">
								<span>Fecha inicio</span>
								<input type="date" bind:value={nuevo.fecha_inicio} disabled={creando} required />
							</label>
							<label class="campo">
								<span>Fecha fin</span>
								<input type="date" bind:value={nuevo.fecha_fin} disabled={creando} required />
							</label>
							<label class="campo campo-full">
								<span>Ingeniero</span>
								<select bind:value={nuevo.id_usuario} disabled={creando} required>
									<option value="">Selecciona un ingeniero</option>
									{#each usuarios as u (u.Id)}
										<option value={String(u.Id)}>{u.Nombre}</option>
									{/each}
								</select>
							</label>
							<label class="campo campo-full">
								<span>Notas</span>
								<textarea bind:value={nuevo.notas} rows={3} placeholder="Opcional" disabled={creando}></textarea>
							</label>
						</div>
						<div class="modal-pie">
							<Button variant="secondary" size="sm" type="button" onclick={cerrarModal} disabled={creando}>Cancelar</Button>
							<Button variant="primary" size="sm" type="submit" loading={creando} disabled={creando}>
								{#if !creando}<Plus size={15} />{/if}
								Crear guardia
							</Button>
						</div>
					</form>
				{:else}
					<div class="rotacion-campo">
						<span class="rotacion-label">Ingenieros en rotación</span>
						<div class="usuarios-rotacion">
							{#each usuarios as u (u.Id)}
								{@const activo = seleccionadosRotacion.includes(String(u.Id))}
								<button
									type="button"
									class="chip-usuario"
									class:activo
									onclick={() => toggleRotacion(u.Id)}
									disabled={generando}
								>
									<span class="chip-check">{#if activo}<CheckCircle2 size={15} />{:else}<span class="chip-vacio"></span>{/if}</span>
									{u.Nombre}
									{#if activo}<span class="chip-orden">{seleccionadosRotacion.indexOf(String(u.Id)) + 1}</span>{/if}
								</button>
							{/each}
						</div>
						{#if seleccionadosRotacion.length}
							<p class="rotacion-resumen">
								Orden: {seleccionadosRotacion.map((id) => usuarios.find((u) => String(u.Id) === id)?.Nombre).filter(Boolean).join(' → ')}
							</p>
						{/if}
					</div>
					<div class="modal-pie">
						<Button variant="secondary" size="sm" type="button" onclick={cerrarModal} disabled={generando}>Cancelar</Button>
						<Button variant="primary" size="sm" onclick={generarRotacion} loading={generando} disabled={generando || !seleccionadosRotacion.length}>
							{#if !generando}<RefreshCw size={15} />{/if}
							Generar rotación
						</Button>
					</div>
				{/if}
			</div>
		</div>
	{/if}
</div>

<style>
	.guardias-page { display: flex; flex-direction: column; gap: 0.75rem; }
	.barra {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 0.75rem;
		flex-wrap: wrap;
	}
	.nav-mes { display: flex; align-items: center; gap: 0.5rem; min-width: 0; }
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
		transition: background 0.15s;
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
	.acciones-mes {
		display: flex;
		align-items: center;
		justify-content: flex-end;
		gap: 0.5rem;
		flex-wrap: wrap;
	}

	.aviso {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.6rem 0.8rem;
		border-radius: 10px;
		font-size: var(--font-size-xs);
		line-height: 1.4;
		border: 1px solid transparent;
	}
	.aviso.ok { background: rgba(34, 197, 94, 0.1); border-color: rgba(34, 197, 94, 0.3); color: var(--color-success-light); }
	.aviso.error { background: rgba(239, 68, 68, 0.1); border-color: rgba(239, 68, 68, 0.35); color: var(--color-danger-light); }

	.estado { padding: 1rem 0; }
	.tabla-wrap {
		width: 100%;
		overflow-x: auto;
		-webkit-overflow-scrolling: touch;
		border: 1px solid var(--color-border);
		border-radius: 12px;
		background: var(--color-surface);
	}
	.tabla-guardias {
		width: 100%;
		min-width: 720px;
		border-collapse: separate;
		border-spacing: 0;
		font-size: var(--font-size-sm);
	}
	.tabla-guardias th,
	.tabla-guardias td {
		padding: 0.7rem 0.75rem;
		border-bottom: 1px solid rgba(255, 255, 255, 0.07);
		text-align: left;
		vertical-align: middle;
	}
	.tabla-guardias thead th {
		background: var(--color-surface-2);
		color: var(--color-text-muted);
		font-size: var(--font-size-xs);
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.04em;
		white-space: nowrap;
	}
	.tabla-guardias tbody tr:last-child td { border-bottom: none; }
	.tabla-guardias tbody tr:hover td { background: rgba(255, 255, 255, 0.02); }
	.col-fecha {
		position: sticky;
		left: 0;
		z-index: 1;
		min-width: 190px;
		background: var(--color-surface);
		border-right: 1px solid rgba(255, 255, 255, 0.08);
	}
	.tabla-guardias thead .col-fecha { background: var(--color-surface-2); z-index: 2; }
	.guardia-rango { font-weight: 700; color: var(--color-text); white-space: nowrap; }
	.guardia-dias { margin-top: 0.15rem; font-size: var(--font-size-2xs); color: var(--color-text-muted); }
	.col-ing { min-width: 190px; }
	.ing-persona { display: flex; align-items: center; gap: 0.6rem; min-width: 0; }
	.ing-avatar {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		width: 32px;
		height: 32px;
		flex-shrink: 0;
		border-radius: 999px;
		background: rgba(255, 107, 0, 0.13);
		border: 1px solid rgba(255, 107, 0, 0.25);
		color: var(--color-primary-light);
		font-size: var(--font-size-2xs);
		font-weight: 700;
	}
	.ing-datos { min-width: 0; }
	.usuario-nombre { font-weight: 700; color: var(--color-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
	.usuario-email { margin-top: 0.1rem; font-size: var(--font-size-2xs); color: var(--color-text-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
	.tipo-badge {
		display: inline-flex;
		align-items: center;
		padding: 0.2rem 0.5rem;
		border-radius: 999px;
		border: 1px solid rgba(255, 107, 0, 0.28);
		background: rgba(255, 107, 0, 0.1);
		color: var(--color-primary-light);
		font-size: var(--font-size-2xs);
		font-weight: 700;
		white-space: nowrap;
	}
	.col-notas { min-width: 180px; color: var(--color-text-muted); font-size: var(--font-size-xs); line-height: 1.4; }
	.col-acciones { width: 56px; text-align: center !important; }
	.icon-btn {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		width: 34px;
		height: 34px;
		border: 1px solid transparent;
		border-radius: 8px;
		background: transparent;
		color: var(--color-text-muted);
		cursor: pointer;
		transition: color 0.15s, background 0.15s, border-color 0.15s;
	}
	.icon-btn:hover { color: var(--color-danger-light); background: rgba(239, 68, 68, 0.1); border-color: rgba(239, 68, 68, 0.25); }
	.celda-vacia { padding: 1.5rem 1rem !important; }
	.vacio { display: flex; align-items: center; justify-content: center; gap: 0.75rem; color: var(--color-text-muted); text-align: left; }
	.vacio strong { display: block; color: var(--color-text); font-size: var(--font-size-sm); }
	.vacio span { display: block; margin-top: 0.15rem; font-size: var(--font-size-xs); }
	.sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0; }
	.nota-semana { margin: 0; font-size: var(--font-size-xs); line-height: 1.45; color: var(--color-text-muted); }

	/* Modal: mismo lenguaje que Asistencia Semanal */
	.modal-fondo { position: fixed; inset: 0; z-index: 1000; display: flex; align-items: center; justify-content: center; padding: 1rem; }
	.modal-velo { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; background: rgba(2, 6, 23, 0.72); backdrop-filter: blur(4px); cursor: default; }
	.modal-card {
		position: relative;
		z-index: 1;
		width: min(100%, 460px);
		max-height: calc(100dvh - 2rem);
		overflow-y: auto;
		padding: 1.1rem;
		border: 1px solid var(--color-border);
		border-radius: 16px;
		background: var(--color-surface);
		box-shadow: 0 24px 70px rgba(0, 0, 0, 0.5);
	}
	.modal-cabeza { display: flex; align-items: flex-start; justify-content: space-between; gap: 0.75rem; margin-bottom: 0.95rem; }
	.modal-cabeza h3 { display: flex; align-items: center; gap: 0.45rem; margin: 0; font-size: var(--font-size-lg); font-weight: 700; color: var(--color-text-strong); }
	.modal-cabeza p { margin: 0.35rem 0 0; font-size: var(--font-size-xs); line-height: 1.45; color: var(--color-text-muted); }
	.modal-x {
		display: inline-flex; align-items: center; justify-content: center;
		width: 32px; height: 32px; flex-shrink: 0;
		border: 1px solid transparent; border-radius: 8px;
		background: transparent; color: var(--color-text-muted); cursor: pointer;
	}
	.modal-x:hover:not(:disabled) { color: var(--color-text); background: rgba(255, 255, 255, 0.06); }
	.modal-x:disabled { opacity: 0.5; cursor: not-allowed; }
	.modal-error {
		display: flex; align-items: center; gap: 0.45rem;
		margin-bottom: 0.75rem; padding: 0.5rem 0.65rem;
		border: 1px solid rgba(239, 68, 68, 0.35); border-radius: 8px;
		background: rgba(239, 68, 68, 0.1); color: var(--color-danger-light);
		font-size: var(--font-size-xs); line-height: 1.4;
	}
	.modal-campos { display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; }
	.campo { display: flex; flex-direction: column; gap: 0.3rem; font-size: var(--font-size-xs); font-weight: 600; color: var(--color-text-muted); }
	.campo-full { grid-column: 1 / -1; }
	.campo input, .campo select, .campo textarea {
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
	.campo textarea { resize: vertical; min-height: 80px; }
	.campo input:focus, .campo select:focus, .campo textarea:focus {
		outline: none; border-color: var(--color-primary); box-shadow: 0 0 0 2px rgba(255, 107, 0, 0.15);
	}
	.modal-pie { display: flex; align-items: center; justify-content: flex-end; gap: 0.5rem; margin-top: 1rem; }
	.rotacion-campo { display: flex; flex-direction: column; gap: 0.45rem; }
	.rotacion-label { font-size: var(--font-size-xs); font-weight: 600; color: var(--color-text-muted); }
	.usuarios-rotacion { display: flex; flex-wrap: wrap; gap: 0.45rem; }
	.chip-usuario {
		display: inline-flex; align-items: center; gap: 0.35rem;
		padding: 0.4rem 0.6rem; border-radius: 999px;
		border: 1px solid var(--color-border);
		background: var(--color-bg);
		color: var(--color-text-soft, var(--color-text));
		font: inherit; font-size: var(--font-size-xs); cursor: pointer;
		transition: border-color 0.15s, background 0.15s;
	}
	.chip-usuario:hover:not(:disabled) { border-color: rgba(255, 107, 0, 0.5); }
	.chip-usuario.activo { border-color: rgba(255, 107, 0, 0.65); background: rgba(255, 107, 0, 0.12); color: var(--color-text); }
	.chip-usuario:disabled { opacity: 0.6; cursor: not-allowed; }
	.chip-check { display: inline-flex; align-items: center; justify-content: center; width: 15px; height: 15px; color: var(--color-primary-light); }
	.chip-vacio { width: 13px; height: 13px; border: 1px solid var(--color-border); border-radius: 4px; display: block; }
	.chip-orden { display: inline-flex; align-items: center; justify-content: center; min-width: 16px; height: 16px; border-radius: 999px; background: var(--color-primary); color: var(--color-white); font-size: 0.6rem; font-weight: 700; }
	.rotacion-resumen { margin: 0.2rem 0 0; font-size: var(--font-size-2xs); line-height: 1.4; color: var(--color-text-muted); }

	.nav-btn:focus-visible, .icon-btn:focus-visible, .modal-x:focus-visible,
	.chip-usuario:focus-visible, .campo input:focus-visible, .campo select:focus-visible, .campo textarea:focus-visible {
		outline: 2px solid var(--color-primary-light);
		outline-offset: 2px;
	}

	@media (max-width: 640px) {
		.barra { align-items: stretch; }
		.acciones-mes { justify-content: flex-start; }
		.rango-titulo { font-size: var(--font-size-sm); white-space: normal; }
		.col-fecha { min-width: 160px; }
		.tabla-guardias { min-width: 660px; }
		.modal-campos { grid-template-columns: 1fr; }
	}
</style>
