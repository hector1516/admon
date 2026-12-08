<!-- BottomNav — skin: ingram (rediseñado, Reportar en nav + Volt flotante) -->
<script>
  import { onMount, onDestroy } from 'svelte';
  import { path, navigate } from '$lib/router.js';
  import { ArrowLeft, Home, Search, Trophy, User, Bug, MessageCircle } from 'lucide-svelte';

  let navVisible = $state(true);
  let lastScrollY = 0;
  let ticking = false;
  let reporteAbierto = $state(false);
  let descripcion = $state('');
  let enviando = $state(false);

  function handleScroll() {
    if (!ticking) {
      requestAnimationFrame(() => {
        const currentScrollY = window.scrollY;
        if (currentScrollY > lastScrollY + 50) {
          navVisible = false;
        } else if (currentScrollY < lastScrollY) {
          navVisible = true;
        }
        lastScrollY = currentScrollY;
        ticking = false;
      });
      ticking = true;
    }
  }

  onMount(() => {
    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  });

  const items = [
    { icon: ArrowLeft, label: 'Atras', action: () => { if (window.history.length > 1) history.back(); else navigate('/dashboard'); } },
    { icon: Home, label: 'Inicio', action: () => navigate('/dashboard') },
    { icon: Search, label: 'Buscar', action: () => navigate('/busqueda') },
    { icon: Trophy, label: 'Legends', action: () => navigate('/legends') },
    { icon: User, label: 'Perfil', action: () => navigate('/perfil') },
  ];

  function isActive(item) {
    const p = $path;
    if (item.label === 'Inicio') return p === '/dashboard' || p === '/' || p === '';
    if (item.label === 'Legends') return p === '/legends';
    if (item.label === 'Buscar') return p === '/busqueda';
    if (item.label === 'Perfil') return p === '/perfil';
    return false;
  }

  function abrirReporte() {
    reporteAbierto = true;
    descripcion = '';
  }

  function cerrarReporte() {
    reporteAbierto = false;
    descripcion = '';
  }

  async function enviarReporte() {
    enviando = true;
    try {
      const contexto = {
        url: window.location.href,
        userAgent: navigator.userAgent,
        viewport: `${window.innerWidth}x${window.innerHeight}`,
        timestamp: new Date().toISOString()
      };
      const resp = await fetch('https://worker.ecc-sa.com.mx/api/panel/reportes', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: JSON.stringify({
          app: 'admon',
          pagina: window.location.pathname,
          descripcion,
          contexto: JSON.stringify(contexto)
        })
      });
      if (!resp.ok) throw new Error('Error al enviar reporte');
      cerrarReporte();
      alert('Reporte enviado. Gracias!');
    } catch (e) {
      alert('No se pudo enviar el reporte: ' + (e.message || 'Error desconocido'));
    } finally {
      enviando = false;
    }
  }

  function abrirBot() {
    window.open('https://wa.me/528183589075?text=Hola%20Volt', '_blank');
  }
</script>

<nav class="bottom-nav" class:hidden={!navVisible} class:visible={navVisible}>
  {#each items as item}
    <button class="nav-item" class:active={isActive(item)} onclick={item.action} aria-label={item.label}>
      <svelte:component this={item.icon} size={20} />
    </button>
  {/each}

  <!-- Botón Reportar (derecha) -->
  <button class="nav-item nav-item--fab nav-item--report" onclick={abrirReporte} aria-label="Reportar problema">
    <svg class="siuu-icon" viewBox="0 0 24 24" width="22" height="22" fill="currentColor" stroke="none">
      <!-- Silueta estilo "Siu" celebration -->
      <path d="M12 2C10.3 2 9 3.3 9 5s1.3 3 3 3 3-1.3 3-3-1.3-3-3-3zm-1 7l-3 4v7h2v-5l2-2 2 2v5h2v-7l-3-4h-2z" />
      <path d="M8 14l-2 6h2l1-4 1 4h2l-2-6H8zm8 0l-2 6h2l1-4 1 4h2l-2-6h-2z" opacity="0.7" />
    </svg>
    <span class="nav-label">Siuuuu!</span>
  </button>
</nav>

<!-- Botón Volt (flotante izquierda) -->
<button class="fab fab--volt" onclick={abrirBot} aria-label="Abrir bot de WhatsApp">
  <MessageCircle size={22} />
</button>

<!-- Modal de reporte -->
{#if reporteAbierto}
  <div class="report-overlay" onclick={cerrarReporte} role="dialog" aria-modal="true">
    <div class="report-modal" onclick={(e) => e.stopPropagation()}>
      <h3>Reportar problema</h3>
      <p class="report-hint">Describe el problema que encontraste.</p>
      <textarea bind:value={descripcion} placeholder="Describe el problema..." rows="4" disabled={enviando}></textarea>
      <div class="report-actions">
        <button class="btn btn--quiet" onclick={cerrarReporte} disabled={enviando}>Cancelar</button>
        <button class="btn btn--primary" onclick={enviarReporte} disabled={enviando || !descripcion.trim()}>
          {enviando ? 'Enviando...' : 'Enviar reporte'}
        </button>
      </div>
    </div>
  </div>
{/if}

<style>
  .bottom-nav {
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    z-index: var(--z-nav, 100);
    background: rgba(15, 23, 42, 0.85);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    display: flex;
    justify-content: space-around;
    padding: 0.4rem 0;
    padding-bottom: max(0.4rem, env(safe-area-inset-bottom));
    transition: transform 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
    will-change: transform;
    gap: 2px;
  }
  .bottom-nav.hidden { transform: translateY(100%); }
  .nav-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 0.15rem;
    padding: 0.4rem 0.5rem;
    border-radius: var(--radius-xs, 4px);
    cursor: pointer;
    transition: all 0.15s;
    color: var(--color-text-muted, var(--color-text-muted));
    background: none;
    border: none;
    font-family: inherit;
    min-width: 44px;
    min-height: 44px;
    font-size: 10px;
  }
  .nav-item.active { color: var(--color-primary, var(--color-primary)); background: rgba(255, 107, 0, 0.1); }
  .nav-item--fab { font-weight: 600; }
  .nav-item--report { color: var(--color-danger); }
  .nav-label { font-size: 9px; line-height: 1; }
  .fab {
    position: fixed;
    bottom: calc(64px + 12px + env(safe-area-inset-bottom));
    z-index: 50;
    width: 48px;
    height: 48px;
    border-radius: 50%;
    border: none;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
    transition: transform 0.2s, box-shadow 0.2s;
  }
  .fab:hover { transform: scale(1.08); box-shadow: 0 6px 16px rgba(0, 0, 0, 0.2); }
  .fab:active { transform: scale(0.95); }
  .fab--volt { left: 16px; background: var(--color-success); color: white; }
  .report-overlay {
    position: fixed; inset: 0; z-index: 100;
    background: rgba(0, 0, 0, 0.5);
    display: flex; align-items: center; justify-content: center; padding: 16px;
  }
  .report-modal {
    background: white; border-radius: 16px; padding: 24px;
    max-width: 420px; width: 100%;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2);
  }
  .report-modal h3 { margin: 0 0 8px; font-size: 18px; }
  .report-hint { font-size: 13px; color: var(--color-text-muted); margin: 0 0 16px; }
  .report-modal textarea {
    width: 100%; min-height: 100px; padding: 12px;
    border: 1px solid var(--color-border); border-radius: 8px;
    font-family: inherit; font-size: 15px; resize: vertical;
  }
  .report-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 16px; }
  .btn { padding: 8px 16px; border-radius: 8px; border: none; cursor: pointer; font-size: 15px; }
  .btn--quiet { background: transparent; color: var(--color-text-muted); }
  .btn--primary { background: var(--color-primary); color: white; }
  .btn--primary:disabled { opacity: 0.5; cursor: not-allowed; }
</style>