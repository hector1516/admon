<script>
	import { Smartphone, Trash2, ArrowUp, Zap, Package, Lightbulb, ClipboardList, Mail } from 'lucide-svelte';
	import { isoLocal } from '$lib/fechas';

	import { onMount, tick } from 'svelte';
	import { navigate } from '$lib/router.js';
	import { auth } from '$lib/stores/auth.js';
	import { api } from '$lib/api.js';
	import { marked } from 'marked';
	import LoadingState from '$lib/components/LoadingState.svelte';
	import ErrorState from '$lib/components/ErrorState.svelte';

	// ECCSA IA — chat de UNA SOLA conversación por usuario (estilo ChatGPT).
	// Wobnimo: mascota 3D (Volt, robot LED) que reacciona al estado del chat.
	// Backend clon del HUB views/edwin_jarvis.py: 3 tools
	// (execute_query, send_quote_pdf, send_service_reports) + sugerencias SAT.
	// Sin sidebar: al abrir se usa la conversación más reciente del usuario
	// (o se crea una si no existe) y el botón 🗑️ la borra para empezar de cero.

	let conversacion = $state(null);
	let mensajes = $state([]);
	let nuevoMensaje = $state('');
	let enviando = $state(false);
	let loading = $state(true);
	let error = $state('');
	let messagesContainer = $state(null);
	let mascotState = $state('idle'); // idle | thinking | speaking | celebrating | error
	let mascotContainer = $state(null);
	let textareaEl = $state(null);
	let mascotInstance = null;

	// Sugerencias iniciales (solo cuando la conversación está vacía)
	const sugerencias = [
		{ Icono: Package, texto: '¿Cuántas cotizaciones tenemos este mes?' },
		{ Icono: Lightbulb, texto: 'Sugiere claves SAT para un motor eléctrico' },
		{ Icono: ClipboardList, texto: 'Resumen de reportes de servicio de la semana' },
		{ Icono: Mail, texto: 'Envíame una cotización por correo' }
	];

	// marked sin sanitizer propio: escapamos el HTML de entrada primero para que
	// la respuesta del modelo no pueda inyectar scripts; el Markdown (tablas,
	// listas, negritas) sigue procesándose con normalidad.
	marked.setOptions({ breaks: true, gfm: true });
	function renderMd(texto) {
		const escapado = String(texto ?? '')
			.replace(/&/g, '&amp;')
			.replace(/</g, '&lt;')
			.replace(/>/g, '&gt;');
		return marked.parse(escapado);
	}

	function apiHeaders() {
		return { 'Content-Type': 'application/json', ...auth.authHeader() };
	}

	// Una sola conversación: la más reciente; si no existe, se crea.
	async function abrirConversacion() {
		try {
			const lista = (await api.get('/ia/conversaciones')) || [];
			if (lista.length > 0) {
				await cargarMensajes(lista[0]);
			} else {
				await crearConversacion();
			}
		} catch (e) {
			error = e.message === 'Sesión expirada' ? e.message : 'No se pudo abrir la conversación.';
		} finally {
			loading = false;
		}
	}

	async function cargar() {
		loading = true;
		error = '';
		await abrirConversacion();
	}

	async function crearConversacion() {
		const res = await fetch('/api/ia/conversaciones', {
			method: 'POST',
			headers: apiHeaders(),
			body: JSON.stringify({ titulo: 'Nueva conversación' })
		});
		const data = await res.json().catch(() => ({}));
		if (!res.ok) throw new Error(data.detail || 'Error al crear la conversación.');
		conversacion = { Id: data.Id, Titulo: data.Titulo, FechaCreacion: data.FechaCreacion };
		mensajes = [];
	}

	async function cargarMensajes(conv) {
		conversacion = conv;
		mensajes = (await api.get(`/ia/conversaciones/${conv.Id}/mensajes`)) || [];
		autoScroll();
	}

	async function borrarConversacion() {
		if (!conversacion) return;
		if (!confirm('¿Eliminar la conversación y empezar de cero?')) return;
		error = '';
		try {
			const res = await fetch(`/api/ia/conversaciones/${conversacion.Id}`, {
				method: 'DELETE',
				headers: auth.authHeader()
			});
			if (!res.ok) {
				const data = await res.json().catch(() => ({}));
				throw new Error(data.detail || 'Error al eliminar.');
			}
			await crearConversacion();
		} catch (e) {
			error = e.message || 'Error al eliminar la conversación.';
		}
	}

	async function enviarMensaje(textoLibre) {
		const texto = (textoLibre ?? nuevoMensaje).trim();
		if (!texto || !conversacion || enviando) return;
		nuevoMensaje = '';
		if (textareaEl) textareaEl.style.height = 'auto';
		enviando = true;
		error = '';
		mascotState = 'thinking';

		// UI optimista: el mensaje del usuario aparece de inmediato
		const msgUsuario = {
			Id: Date.now(),
			Role: 'user',
			Contenido: texto,
			FechaRegistro: isoLocal()
		};
		mensajes = [...mensajes, msgUsuario];
		autoScroll();

		try {
			const res = await fetch(`/api/ia/conversaciones/${conversacion.Id}/mensajes`, {
				method: 'POST',
				headers: apiHeaders(),
				body: JSON.stringify({ contenido: texto })
			});
			const data = await res.json().catch(() => ({}));
			if (!res.ok) throw new Error(data.detail || 'Error al enviar.');

			// Reemplaza con el historial real (incluye la respuesta de la IA)
			mensajes = data.mensajes || [];
			mascotState = 'celebrating';

			// El backend titula la conversación con la primera pregunta
			if (conversacion.Titulo === 'Nueva conversación' && data.titulo) {
				conversacion.Titulo = data.titulo;
			}
			// Volver a idle después de celebrar
			setTimeout(() => { mascotState = 'idle'; }, 2000);
		} catch (e) {
			error = e.message || 'Error al enviar mensaje.';
			mascotState = 'error';
			mensajes = mensajes.filter((m) => m.Id !== msgUsuario.Id);
			setTimeout(() => { mascotState = 'idle'; }, 3000);
		} finally {
			enviando = false;
			autoScroll();
		}
	}

	function compartirWhatsApp(texto) {
		const clean = (texto || '').replace(/<[^>]*>/g, '').replace(/\*\*/g, '').trim();
		const url = 'https://wa.me/?text=' + encodeURIComponent(clean.slice(0, 500));
		window.open(url, '_blank');
	}

	function formatearFecha(fecha) {
		if (!fecha) return '';
		const d = new Date(fecha);
		if (Number.isNaN(d.getTime())) return '';
		const hoy = new Date();
		const ayer = new Date(hoy);
		ayer.setDate(ayer.getDate() - 1);
		if (d.toDateString() === hoy.toDateString()) {
			return 'Hoy ' + d.toLocaleTimeString('es-MX', { hour: '2-digit', minute: '2-digit' });
		}
		if (d.toDateString() === ayer.toDateString()) {
			return 'Ayer ' + d.toLocaleTimeString('es-MX', { hour: '2-digit', minute: '2-digit' });
		}
		return d.toLocaleDateString('es-MX', { day: '2-digit', month: 'short' }) +
			' ' + d.toLocaleTimeString('es-MX', { hour: '2-digit', minute: '2-digit' });
	}

	function ajustarAltura() {
		if (!textareaEl) return;
		textareaEl.style.height = 'auto';
		textareaEl.style.height = Math.min(textareaEl.scrollHeight, 160) + 'px';
	}

	$effect(() => {
		void mascotState;
		if (mascotInstance && typeof mascotInstance.setState === 'function') {
			mascotInstance.setState(mascotState);
		}
	});

	async function autoScroll() {
		await tick();
		if (messagesContainer) messagesContainer.scrollTop = messagesContainer.scrollHeight;
	}

	// Mantener el scroll abajo cuando llegan mensajes o cambia el "escribiendo"
	$effect(() => {
		void mensajes.length;
		void enviando;
		autoScroll();
	});

	onMount(async () => {
		if (!auth.isLoggedIn()) {
			navigate('/login', { replace: true });
			return;
		}
		await abrirConversacion();

		// Cargar Wobnimo (mascota 3D Volt) via dynamic import
		try {
			const [wobnimo, voltModule] = await Promise.all([
				import('https://cdn.jsdelivr.net/npm/wobnimo@0.2/dist/wobnimo.js'),
				import('https://cdn.jsdelivr.net/npm/wobnimo@0.2/dist/characters/volt.js')
			]);
			if (mascotContainer && voltModule.volt && wobnimo.mount) {
				mascotInstance = wobnimo.mount(mascotContainer, voltModule.volt);
				mascotInstance.setState(mascotState);
				// Ocultar fallback emoji
				const fallback = mascotContainer.querySelector('.mascot-fallback');
				if (fallback) fallback.style.display = 'none';
			}
		} catch (e) {
			console.error('Wobnimo load error:', e);
		}
	});
</script>

<div class="volt-page">
	<header class="volt-header">
		<div class="volt-brand">
			<div class="volt-avatar" bind:this={mascotContainer}>
				<span class="mascot-fallback" aria-hidden="true"><Zap size={34} strokeWidth={2.2} /></span>
			</div>
			<div class="volt-brand-copy">
				<div class="volt-name-row">
					<h1>Volt</h1>
					<span class="volt-online"><span class="volt-dot"></span>En línea</span>
				</div>
				<p>Asistente de ECCSA Automation</p>
			</div>
		</div>
		<button
			type="button"
			class="volt-clear"
			onclick={borrarConversacion}
			title="Eliminar la conversación y empezar de cero"
			aria-label="Eliminar la conversación y empezar de cero"
		>
			<Trash2 size={16} />
			<span>Limpiar conversación</span>
		</button>
	</header>

	{#if error}
		<div class="volt-error" role="alert">{error}</div>
	{/if}

	<main class="volt-chat" class:is-empty={!loading && !error && mensajes.length === 0} bind:this={messagesContainer} aria-live="polite">
		<div class="volt-feed">
			{#if loading}
				<div class="volt-state">
					<LoadingState message="Preparando a Volt..." />
				</div>
			{:else if error}
				<div class="volt-state">
					<ErrorState message={error} onRetry={cargar} />
				</div>
			{:else if mensajes.length === 0}
				<section class="volt-welcome">
					<div class="welcome-copy">
						<h2>¿En qué puedo ayudarte?</h2>
						<p>Volt consulta tus cotizaciones, reportes, clientes y tickets de ECCSA. Pregúntale con tus palabras.</p>
					</div>
					<div class="suggestion-grid">
						{#each sugerencias as s}
							{@const Icono = s.Icono}
							<button type="button" class="suggestion-card" onclick={() => enviarMensaje(s.texto)}>
								<span class="suggestion-icon" aria-hidden="true">
									<Icono size={18} />
								</span>
								<span class="suggestion-text">{s.texto}</span>
							</button>
						{/each}
					</div>
				</section>
			{:else}
				{#each mensajes as m (m.Id)}
					{@const esIA = m.Role === 'model' || m.Role === 'assistant'}
					<div class="message" class:user={!esIA} class:assistant={esIA}>
						{#if esIA}
							<div class="msg-avatar" aria-hidden="true"><Zap size={16} strokeWidth={2.2} /></div>
						{/if}
						<div class="message-bubble">
							{#if esIA}
								<div class="msg-meta"><span class="msg-sender">Volt</span></div>
								<div class="msg-content md">{@html renderMd(m.Contenido)}</div>
							{:else}
								<div class="msg-content">{m.Contenido}</div>
							{/if}
							<div class="msg-footer">
								{#if esIA}
									<button
										type="button"
										class="btn-wa-share"
										onclick={() => compartirWhatsApp(m.Contenido)}
										title="Compartir por WhatsApp"
									>
										<Smartphone size={14} /> WhatsApp
									</button>
								{/if}
								<span class="msg-time">{formatearFecha(m.FechaRegistro)}</span>
							</div>
						</div>
					</div>
				{/each}
				{#if enviando}
					<div class="message assistant typing">
						<div class="msg-avatar" aria-hidden="true"><Zap size={16} strokeWidth={2.2} /></div>
						<div class="message-bubble">
							<div class="msg-meta"><span class="msg-sender">Volt</span></div>
							<div class="msg-typing" aria-label="Volt está escribiendo">
								<span></span><span></span><span></span>
							</div>
						</div>
					</div>
				{/if}
			{/if}
		</div>
	</main>

	<footer class="volt-composer-wrap">
		<form class="composer" onsubmit={(e) => { e.preventDefault(); enviarMensaje(); }}>
			<textarea
				bind:this={textareaEl}
				bind:value={nuevoMensaje}
				placeholder="Pregúntale a Volt..."
				rows={1}
				aria-label="Mensaje para Volt"
				oninput={ajustarAltura}
				onkeydown={(e) => {
					if (e.key === 'Enter' && !e.shiftKey) {
						e.preventDefault();
						enviarMensaje();
					}
				}}
				disabled={enviando || !conversacion}
			></textarea>
			<button
				type="submit"
				class="send-btn"
				disabled={!nuevoMensaje.trim() || enviando || !conversacion}
				title="Enviar"
				aria-label="Enviar mensaje"
			>
				<ArrowUp size={19} strokeWidth={2.4} />
			</button>
		</form>
		<p class="composer-hint">Volt puede cometer errores; verifica los datos importantes.</p>
	</footer>
</div>

<style>
	.volt-page {
		position: relative;
		z-index: 1;
		height: calc(100vh - var(--banner-h));
		height: calc(100dvh - var(--banner-h));
		min-height: 0;
		display: flex;
		flex-direction: column;
		overflow: hidden;
		color: var(--color-text);
		background:
			radial-gradient(ellipse 80% 42% at 50% -8%, rgba(255, 107, 0, 0.19), transparent 68%),
			linear-gradient(180deg, var(--color-bg) 0%, var(--color-ink) 100%);
	}

	/* Cabecera: Volt como presencia principal, igual que el branding de Muse. */
	.volt-header {
		position: relative;
		display: flex;
		align-items: center;
		justify-content: center;
		flex-shrink: 0;
		width: 100%;
		max-width: 1040px;
		margin: 0 auto;
		padding: 1rem 1.1rem 0.85rem;
	}
	.volt-brand {
		display: flex;
		align-items: center;
		gap: 0.85rem;
		min-width: 0;
	}
	.volt-avatar {
		position: relative;
		width: 76px;
		height: 76px;
		border-radius: 22px;
		flex-shrink: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		overflow: hidden;
		background: radial-gradient(circle at 50% 28%, rgba(255, 174, 0, 0.26), rgba(255, 107, 0, 0.08) 55%, rgba(15, 23, 42, 0.55));
		border: 1px solid rgba(255, 174, 0, 0.28);
		box-shadow: 0 0 42px rgba(255, 107, 0, 0.18), inset 0 1px 0 rgba(255, 255, 255, 0.08);
	}
	.volt-avatar :global(wobnimo-mascot),
	.volt-avatar :global(canvas) {
		width: 100% !important;
		height: 100% !important;
		display: block;
	}
	.mascot-fallback {
		display: flex;
		align-items: center;
		justify-content: center;
		color: var(--color-primary-light);
	}
	.volt-brand-copy {
		min-width: 0;
	}
	.volt-name-row {
		display: flex;
		align-items: center;
		gap: 0.55rem;
	}
	.volt-brand-copy h1 {
		margin: 0;
		font-size: 1.35rem;
		font-weight: 700;
		line-height: 1.1;
		letter-spacing: -0.02em;
		color: var(--color-text-strong);
	}
	.volt-online {
		display: inline-flex;
		align-items: center;
		gap: 0.3rem;
		padding: 0.14rem 0.45rem;
		border-radius: 999px;
		border: 1px solid rgba(34, 197, 94, 0.18);
		background: rgba(34, 197, 94, 0.09);
		color: var(--color-success-light);
		font-size: 0.63rem;
		font-weight: 600;
		line-height: 1.25;
		white-space: nowrap;
	}
	.volt-dot {
		width: 5px;
		height: 5px;
		border-radius: 50%;
		background: var(--color-success);
		box-shadow: 0 0 8px rgba(34, 197, 94, 0.8);
	}
	.volt-brand-copy p {
		margin: 0.28rem 0 0;
		font-size: 0.78rem;
		line-height: 1.3;
		color: var(--color-text-muted);
	}
	.volt-clear {
		position: absolute;
		right: 1.1rem;
		top: 50%;
		transform: translateY(-50%);
		display: inline-flex;
		align-items: center;
		gap: 0.4rem;
		padding: 0.45rem 0.65rem;
		border: 1px solid rgba(148, 163, 184, 0.16);
		border-radius: 10px;
		background: rgba(30, 41, 59, 0.45);
		color: var(--color-text-muted);
		font: inherit;
		font-size: 0.75rem;
		font-weight: 500;
		cursor: pointer;
		transition: color 0.16s, border-color 0.16s, background 0.16s;
	}
	.volt-clear:hover {
		color: var(--color-text);
		border-color: rgba(248, 113, 113, 0.35);
		background: rgba(239, 68, 68, 0.08);
	}

	.volt-error {
		flex-shrink: 0;
		padding: 0.5rem 1rem;
		background: rgba(239, 68, 68, 0.12);
		border-top: 1px solid rgba(239, 68, 68, 0.16);
		border-bottom: 1px solid rgba(239, 68, 68, 0.16);
		color: var(--color-danger-light);
		font-size: 0.78rem;
		text-align: center;
	}

	/* Área de conversación: lienzo limpio y centrado. */
	.volt-chat {
		flex: 1;
		min-height: 0;
		overflow-y: auto;
		padding: 0.35rem 1.1rem 0.75rem;
		scrollbar-width: thin;
		scrollbar-color: rgba(148, 163, 184, 0.25) transparent;
	}
	.volt-feed {
		display: flex;
		flex-direction: column;
		gap: 1rem;
		width: 100%;
		max-width: 880px;
		min-height: 100%;
		margin: 0 auto;
	}
	.volt-chat.is-empty .volt-feed {
		justify-content: center;
		padding-bottom: 1.5rem;
	}
	.volt-state {
		padding: 1.5rem 0;
	}

	/* Estado inicial: saludo y sugerencias en tarjetas. */
	.volt-welcome {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 1.3rem;
		padding: clamp(1.2rem, 4vh, 3rem) 0 1rem;
		text-align: center;
	}
	.welcome-copy h2 {
		margin: 0;
		font-size: clamp(1.55rem, 3vw, 2.05rem);
		font-weight: 600;
		line-height: 1.15;
		letter-spacing: -0.025em;
		color: var(--color-text-strong);
	}
	.welcome-copy p {
		max-width: 480px;
		margin: 0.55rem auto 0;
		font-size: 0.9rem;
		line-height: 1.55;
		color: var(--color-text-muted);
	}
	.suggestion-grid {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 0.65rem;
		width: 100%;
		max-width: 740px;
		text-align: left;
	}
	.suggestion-card {
		display: flex;
		align-items: flex-start;
		gap: 0.7rem;
		padding: 0.85rem 0.9rem;
		border: 1px solid rgba(148, 163, 184, 0.16);
		border-radius: 14px;
		background: rgba(30, 41, 59, 0.55);
		color: var(--color-text-soft);
		font: inherit;
		font-size: 0.82rem;
		line-height: 1.4;
		text-align: left;
		cursor: pointer;
		transition: border-color 0.16s, background 0.16s, transform 0.16s;
	}
	.suggestion-card:hover {
		border-color: rgba(255, 107, 0, 0.45);
		background: rgba(255, 107, 0, 0.08);
		transform: translateY(-1px);
	}
	.suggestion-icon {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 32px;
		height: 32px;
		border-radius: 10px;
		flex-shrink: 0;
		background: rgba(255, 107, 0, 0.12);
		color: var(--color-primary-light);
	}
	.suggestion-text {
		padding-top: 0.28rem;
	}

	/* Mensajes. */
	.message {
		display: flex;
		align-items: flex-start;
		gap: 0.55rem;
		width: 100%;
		animation: messageIn 0.22s ease both;
	}
	.message.user { justify-content: flex-end; }
	.message.assistant { justify-content: flex-start; }
	@keyframes messageIn {
		from { opacity: 0; transform: translateY(5px); }
		to { opacity: 1; transform: translateY(0); }
	}
	.msg-avatar {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 32px;
		height: 32px;
		margin-top: 0.1rem;
		border-radius: 10px;
		flex-shrink: 0;
		background: rgba(255, 107, 0, 0.11);
		border: 1px solid rgba(255, 107, 0, 0.22);
		color: var(--color-primary-light);
	}
	.message-bubble {
		display: flex;
		flex-direction: column;
		gap: 0.35rem;
		max-width: min(78%, 700px);
	}
	.message.assistant .message-bubble {
		padding: 0.8rem 1rem 0.65rem;
		border: 1px solid rgba(148, 163, 184, 0.14);
		border-radius: 16px 16px 16px 6px;
		background: rgba(30, 41, 59, 0.64);
	}
	.message.user .message-bubble {
		padding: 0.7rem 0.95rem 0.55rem;
		border: 1px solid rgba(255, 107, 0, 0.3);
		border-radius: 16px 16px 6px 16px;
		background: linear-gradient(135deg, rgba(255, 107, 0, 0.18), rgba(255, 174, 0, 0.08));
		color: var(--color-text-strong);
	}
	.msg-meta {
		display: flex;
		align-items: center;
		gap: 0.4rem;
	}
	.msg-sender {
		color: var(--color-primary-light);
		font-size: 0.7rem;
		font-weight: 600;
		letter-spacing: 0.01em;
	}
	.msg-content {
		font-size: 0.92rem;
		line-height: 1.6;
		white-space: pre-wrap;
		overflow-wrap: anywhere;
	}
	.msg-content.md { white-space: normal; }
	.msg-content.md :global(p) { margin: 0.35rem 0; }
	.msg-content.md :global(p:first-child) { margin-top: 0; }
	.msg-content.md :global(p:last-child) { margin-bottom: 0; }
	.msg-content.md :global(strong) { color: var(--color-text-strong); }
	.msg-content.md :global(h1),
	.msg-content.md :global(h2),
	.msg-content.md :global(h3),
	.msg-content.md :global(h4) {
		margin: 0.8rem 0 0.35rem;
		font-weight: 600;
		line-height: 1.25;
		color: var(--color-text-strong);
	}
	.msg-content.md :global(h1) { font-size: 1.15rem; }
	.msg-content.md :global(h2) { font-size: 1.05rem; }
	.msg-content.md :global(h3),
	.msg-content.md :global(h4) { font-size: 0.95rem; }
	.msg-content.md :global(table) {
		display: block;
		width: 100%;
		margin: 0.5rem 0;
		border-collapse: collapse;
		overflow-x: auto;
		font-size: 0.82rem;
	}
	.msg-content.md :global(th),
	.msg-content.md :global(td) {
		padding: 0.3rem 0.55rem;
		border: 1px solid rgba(148, 163, 184, 0.2);
		text-align: left;
	}
	.msg-content.md :global(th) { background: rgba(255, 255, 255, 0.05); }
	.msg-content.md :global(ul),
	.msg-content.md :global(ol) { margin: 0.4rem 0; padding-left: 1.2rem; }
	.msg-content.md :global(code) {
		padding: 0.1rem 0.3rem;
		border-radius: 4px;
		background: rgba(255, 255, 255, 0.08);
		font-size: 0.85em;
	}
	.msg-content.md :global(pre) {
		padding: 0.6rem 0.75rem;
		border-radius: 8px;
		background: rgba(0, 0, 0, 0.35);
		overflow-x: auto;
	}
	.msg-content.md :global(pre code) { padding: 0; background: transparent; }
	.msg-content.md :global(blockquote) {
		margin: 0.5rem 0;
		padding-left: 0.75rem;
		border-left: 2px solid rgba(255, 107, 0, 0.45);
		color: var(--color-text-muted);
	}
	.msg-content.md :global(a) { color: var(--color-primary-light); }
	.msg-footer {
		display: flex;
		align-items: center;
		gap: 0.65rem;
		margin-top: 0.1rem;
	}
	.message.user .msg-footer { justify-content: flex-end; }
	.msg-time {
		margin-left: auto;
		color: var(--color-text-dim);
		font-size: 0.65rem;
		line-height: 1.2;
		white-space: nowrap;
	}
	.message.user .msg-time { color: rgba(248, 250, 252, 0.55); }
	.btn-wa-share {
		display: inline-flex;
		align-items: center;
		gap: 0.3rem;
		padding: 0.22rem 0.5rem;
		border: 1px solid rgba(37, 211, 102, 0.25);
		border-radius: 8px;
		background: transparent;
		color: var(--color-success-light);
		font: inherit;
		font-size: 0.68rem;
		font-weight: 600;
		cursor: pointer;
		transition: background 0.15s, border-color 0.15s;
	}
	.btn-wa-share:hover {
		background: rgba(37, 211, 102, 0.1);
		border-color: rgba(37, 211, 102, 0.4);
	}
	.msg-typing {
		display: flex;
		gap: 4px;
		padding: 0.2rem 0.1rem;
	}
	.msg-typing span {
		width: 7px;
		height: 7px;
		border-radius: 50%;
		background: var(--color-text-muted);
		animation: typing 1.4s infinite ease-in-out;
	}
	.msg-typing span:nth-child(2) { animation-delay: 0.2s; }
	.msg-typing span:nth-child(3) { animation-delay: 0.4s; }
	@keyframes typing {
		0%, 60%, 100% { transform: translateY(0); }
		30% { transform: translateY(-5px); }
	}

	/* Entrada: compositor flotante al fondo. */
	.volt-composer-wrap {
		flex-shrink: 0;
		padding: 0.55rem 1.1rem calc(0.65rem + env(safe-area-inset-bottom));
		background: linear-gradient(180deg, rgba(5, 8, 16, 0) 0%, rgba(5, 8, 16, 0.88) 28%, var(--color-ink) 100%);
	}
	.composer {
		display: flex;
		align-items: flex-end;
		gap: 0.55rem;
		width: 100%;
		max-width: 880px;
		margin: 0 auto;
		padding: 0.45rem 0.5rem 0.45rem 1rem;
		border: 1px solid rgba(148, 163, 184, 0.22);
		border-radius: 22px;
		background: rgba(30, 41, 59, 0.9);
		box-shadow: 0 18px 50px rgba(0, 0, 0, 0.25), inset 0 1px 0 rgba(255, 255, 255, 0.04);
		transition: border-color 0.16s, box-shadow 0.16s;
	}
	.composer:focus-within {
		border-color: rgba(255, 107, 0, 0.65);
		box-shadow: 0 18px 50px rgba(0, 0, 0, 0.25), 0 0 0 3px rgba(255, 107, 0, 0.12);
	}
	.composer textarea {
		flex: 1;
		min-width: 0;
		min-height: 32px;
		max-height: 160px;
		padding: 0.48rem 0;
		border: 0;
		outline: none;
		background: transparent;
		color: var(--color-text);
		font: inherit;
		font-size: 0.92rem;
		line-height: 1.5;
		resize: none;
	}
	.composer textarea::placeholder { color: var(--color-text-dim); }
	.composer textarea:disabled { opacity: 0.55; cursor: not-allowed; }
	.send-btn {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 40px;
		height: 40px;
		flex-shrink: 0;
		border: 0;
		border-radius: 14px;
		background: linear-gradient(135deg, var(--color-primary), var(--color-primary-light));
		color: var(--color-white);
		cursor: pointer;
		box-shadow: 0 6px 18px rgba(255, 107, 0, 0.24);
		transition: transform 0.12s, filter 0.15s, opacity 0.15s;
	}
	.send-btn:hover:not(:disabled) {
		filter: brightness(1.06);
		transform: translateY(-1px);
	}
	.send-btn:active:not(:disabled) { transform: scale(0.96); }
	.send-btn:disabled {
		opacity: 0.35;
		cursor: not-allowed;
		box-shadow: none;
	}
	.composer-hint {
		max-width: 880px;
		margin: 0.45rem auto 0;
		text-align: center;
		font-size: 0.63rem;
		line-height: 1.3;
		color: var(--color-text-dim);
	}

	.volt-clear:focus-visible,
	.suggestion-card:focus-visible,
	.send-btn:focus-visible,
	.btn-wa-share:focus-visible {
		outline: 2px solid var(--color-primary-light);
		outline-offset: 2px;
	}

	@media (max-width: 700px) {
		.volt-header {
			justify-content: flex-start;
			padding: 0.7rem 0.9rem 0.65rem;
		}
		.volt-brand { gap: 0.65rem; }
		.volt-avatar {
			width: 60px;
			height: 60px;
			border-radius: 18px;
		}
		.volt-brand-copy h1 { font-size: 1.15rem; }
		.volt-brand-copy p {
			max-width: 190px;
			font-size: 0.7rem;
			overflow: hidden;
			text-overflow: ellipsis;
			white-space: nowrap;
		}
		.volt-online { display: none; }
		.volt-clear { right: 0.85rem; padding: 0.45rem; }
		.volt-clear span { display: none; }
		.volt-chat { padding: 0.25rem 0.8rem 0.55rem; }
		.volt-welcome {
			gap: 1rem;
			padding-top: 0.9rem;
		}
		.welcome-copy h2 { font-size: 1.5rem; }
		.suggestion-grid { grid-template-columns: 1fr; }
		.message-bubble { max-width: 88%; }
		.volt-composer-wrap { padding: 0.45rem 0.75rem calc(0.55rem + env(safe-area-inset-bottom)); }
		.composer {
			border-radius: 18px;
			padding-left: 0.85rem;
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.message { animation: none; }
		.msg-typing span { animation: none; }
		.suggestion-card,
		.volt-clear,
		.send-btn,
		.btn-wa-share,
		.composer { transition: none; }
	}
</style>
