<!-- SyncHeader — skin: ingram (rediseñado, solo banner superior) -->
<script>
  import { onMount } from 'svelte';
  import { ArrowLeft } from 'lucide-svelte';
  import ActionsBar from './ActionsBar.svelte';

  let {
    usuario = '',
    appVersion = '',
    shellVersion = '',
    fetcher = null,
    onsync = null,
    navItems = null,
    destacado = '/mi-asistencia',
    currentPath = '',
    onconfig = null,
    onlogout = null,
    ononline = null,
    backFallback = '/'
  } = $props();

  function normalizarRuta(p) {
    if (!p) return '/';
    const s = String(p).split('?')[0].split('#')[0];
    return s.length > 1 ? s.replace(/\/+$/, '') : s;
  }

  // --- Nombre del módulo actual ---
  function getModuleName(p) {
    if (!p && typeof window === 'undefined') return 'App';
    const path = normalizarRuta(p || (typeof window !== 'undefined' ? window.location.pathname : '/'));
    const NOMBRES = {
      '/': 'Home', '/dashboard': 'Dashboard', '/cotizaciones': 'Cotizaciones',
      '/cotizaciones/nueva': 'Nueva Cotización', '/clientes': 'Clientes',
      '/admin': 'Administración', '/legends': 'ECCSA Legends',
      '/estatus_servicios': 'Estatus de Servicios', '/kilometros': 'Kilómetros',
      '/tickets_oxxogas': 'Tickets OxxoGas', '/ia': 'ECCSA IA',
      '/panel': 'Dashboard', '/config': 'Configuración', '/perfil': 'Perfil',
      '/busqueda': 'Búsqueda', '/notas': 'Notas', '/firmas': 'Firmas',
      '/reglas': 'Reglas', '/redactar': 'Redactar', '/notificaciones': 'Notificaciones',
      '/tickets': 'Tickets', '/vales': 'Vales', '/reportes': 'Reportes',
      '/configuracion': 'Configuración', '/conocimiento': 'Conocimiento',
      '/vm': 'VM', '/repositorio': 'Repositorio', '/remisiones': 'Remisiones',
      '/guardias': 'Guardias', '/login': 'Login'
    };
    if (NOMBRES[path]) return NOMBRES[path];
    if (path.startsWith('/cotizaciones/')) return 'Detalle Cotización';
    if (path.startsWith('/clientes/')) return 'Detalle Cliente';
    if (path.startsWith('/tickets_oxxogas/')) return 'Detalle Ticket';
    if (path.startsWith('/tickets/')) return 'Detalle Ticket';
    if (path.startsWith('/kilometros/')) return 'Detalle Kilómetros';
    if (path.startsWith('/reportes/')) return 'Detalle Reporte';
    if (path.startsWith('/remisiones/')) return 'Detalle Remisión';
    if (path.startsWith('/vales/')) return 'Vales';
    if (path.startsWith('/cuenta/')) return 'Cuenta';
    return 'App';
  }

  const rutaActual = $derived(normalizarRuta(currentPath || (typeof window !== 'undefined' ? window.location.pathname : '/')));
  const nombreModulo = $derived(getModuleName(rutaActual));
  const mostrarAtras = $derived(!['/', '/dashboard', '/login'].includes(rutaActual));

  let urlCopiada = $state(false);
  let navVisible = $state(true);
  let lastScrollY = 0;
  let ticking = false;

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

  function irAtras() {
    if (typeof window === 'undefined') return;
    if (window.history.length > 1) {
      window.history.back();
    } else {
      window.location.assign(backFallback || '/');
    }
  }

  async function copiarUrl() {
    try {
      await navigator.clipboard.writeText(window.location.href);
      urlCopiada = true;
      setTimeout(() => urlCopiada = false, 2000);
    } catch {
      const ta = document.createElement('textarea');
      ta.value = window.location.href;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
      urlCopiada = true;
      setTimeout(() => urlCopiada = false, 2000);
    }
  }

</script>

<!-- Banner superior -->
<header class="sync-header" class:hidden={!navVisible}>
  <div class="sh-row sh-top">
    <div class="sh-left">
      {#if mostrarAtras}
        <button
          type="button"
          class="btn btn-sm btn-secondary sh-back"
          onclick={irAtras}
          title="Volver"
          aria-label="Volver"
        >
          <ArrowLeft size={16} />
        </button>
      {/if}
      <span class="sh-modulo">{nombreModulo}</span>
      {#if usuario}
        <span class="sh-usuario">{usuario}</span>
      {/if}
    </div>
    <ActionsBar {onconfig} {onlogout} {ononline} />
  </div>
  <div class="sh-row sh-url" onclick={copiarUrl} role="button" tabindex="0">
    <span class="sh-url-text">{typeof window !== 'undefined' ? window.location.href : ''}</span>
    {#if urlCopiada}
      <span class="sh-copiado">Copiado!</span>
    {/if}
  </div>
</header>

<style>
  :global(:root) {
    --banner-h: calc(4.05rem + env(safe-area-inset-top, 0px));
  }
  .sync-header {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    z-index: var(--z-nav, 100);
    display: block;
    padding: calc(0.4rem + env(safe-area-inset-top, 0px)) 0.75rem 0.4rem;
    background: rgba(15, 23, 42, 0.85);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    transition: transform 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
    will-change: transform;
  }
  .sync-header.hidden {
    transform: translateY(-100%);
  }
  .sh-row { display: flex; align-items: center; gap: 0.5rem; width: 100%; }
  .sh-top { justify-content: space-between; gap: 0.5rem; min-height: 32px; }
  .sh-left { display: flex; align-items: center; gap: 0.45rem; min-width: 0; flex: 1; }
  .sh-back { flex-shrink: 0; height: 32px; min-height: 32px; min-width: 32px; padding: 0.25rem 0.4rem; }
  .sh-modulo {
    font-size: var(--font-size-base);
    font-weight: 700;
    color: var(--color-text, var(--color-text-strong));
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .sh-usuario {
    font-size: var(--font-size-xs);
    color: var(--color-text-muted, var(--color-text-muted));
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .sh-top :global(.shell-actions) {
    flex: 0 0 auto;
    gap: 0.35rem;
    flex-wrap: nowrap;
  }
  .sh-top :global(.shell-actions .btn) {
    height: 32px;
    min-height: 32px;
    padding: 0.25rem 0.5rem;
    font-size: 0.75rem;
  }
  .sh-url { cursor: pointer; margin-top: 0.12rem; }
  .sh-url-text {
    font-size: var(--font-size-2xs); font-family: monospace;
    color: var(--color-text-muted, var(--color-text-muted));
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    max-width: 100%;
  }
  .sh-copiado { font-size: var(--font-size-2xs); color: var(--color-primary, var(--color-primary)); font-weight: 600; }
  @media (max-width: 520px) {
    .sh-usuario { display: none; }
    .sh-top :global(.shell-actions .btn) { padding: 0.25rem 0.45rem; }
  }
</style>
