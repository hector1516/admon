<!-- SyncHeader — skin: ingram (rediseñado, solo banner superior) -->
<script>
  import { onMount } from 'svelte';

  let { usuario = '', appVersion = '', shellVersion = '', fetcher = null, onsync = null, navItems = null, destacado = '/mi-asistencia' } = $props();

  // --- Nombre del módulo actual ---
  function getModuleName() {
    if (typeof window === 'undefined') return 'App';
    const p = window.location.pathname;
    const NOMBRES = {
      '/': 'App', '/dashboard': 'Dashboard', '/cotizaciones': 'Cotizaciones',
      '/cotizaciones/nueva': 'Nueva Cotización', '/clientes': 'Clientes',
      '/admin': 'Administración', '/legends': 'ECCSA Legends',
      '/estatus_servicios': 'Estatus de Servicios', '/kilometros': 'Kilómetros',
      '/tickets_oxxogas': 'Tickets OxxoGas', '/ia': 'ECCSA IA',
      '/panel': 'Dashboard', '/config': 'Configuración', '/perfil': 'Perfil',
      '/busqueda': 'Búsqueda', '/notas': 'Notas', '/firmas': 'Firmas',
      '/reglas': 'Reglas', '/redactar': 'Redactar', '/notificaciones': 'Notificaciones',
      '/tickets': 'Tickets', '/vales': 'Vales', '/reportes': 'Reportes',
      '/': 'Home', '/tickets': 'Tickets', '/kilometros': 'Kilometros', '/configuracion': 'Configuracion', '/conocimiento': 'Conocimiento', '/vm': 'VM', '/repositorio': 'Repositorio', '/remisiones': 'Remisiones',
    };
    if (NOMBRES[p]) return NOMBRES[p];
    if (p.startsWith('/cotizaciones/')) return 'Detalle Cotización';
    if (p.startsWith('/clientes/')) return 'Detalle Cliente';
    if (p.startsWith('/tickets_oxxogas/')) return 'Detalle Ticket';
    if (p.startsWith('/kilometros/')) return 'Detalle Kilómetros';
    if (p.startsWith('/cuenta/')) return 'Cuenta';
    return 'App';
  }

  let nombreModulo = $state(getModuleName());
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
    <span class="sh-modulo">{nombreModulo}</span>
    {#if usuario}
      <span class="sh-usuario">{usuario}</span>
    {/if}
  </div>
  <div class="sh-row sh-url" onclick={copiarUrl} role="button" tabindex="0">
    <span class="sh-url-text">{typeof window !== 'undefined' ? window.location.href : ''}</span>
    {#if urlCopiada}
      <span class="sh-copiado">Copiado!</span>
    {/if}
  </div>
</header>

<style>
  .sync-header {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    z-index: var(--z-nav, 100);
    padding: 0.5rem 1rem;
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
  .sh-row { display: flex; align-items: center; gap: 0.5rem; }
  .sh-top { justify-content: space-between; }
  .sh-modulo { font-size: var(--font-size-lg); font-weight: 700; color: var(--color-text, var(--color-text-strong)); }
  .sh-usuario { font-size: var(--font-size-xs); color: var(--color-text-muted, var(--color-text-muted)); }
  .sh-url { cursor: pointer; margin-top: 0.15rem; }
  .sh-url-text {
    font-size: var(--font-size-2xs); font-family: monospace;
    color: var(--color-text-muted, var(--color-text-muted));
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    max-width: 85%;
  }
  .sh-copiado { font-size: var(--font-size-2xs); color: var(--color-primary, var(--color-primary)); font-weight: 600; }
</style>