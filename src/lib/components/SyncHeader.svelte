<!-- SyncHeader — banner superior estándar de las apps -->
<script>
  import { onMount } from 'svelte';
  import {
    ArrowLeft, Home, Settings, Car, ClipboardList, Fuel, Ticket, FileText,
    Folder, Monitor, BookOpen, Trophy, Shield, Users, User, Contact, Package,
    Activity, Clock, Bot, Search, Wrench, FilePen, Camera, Pencil, Link, Send,
    Receipt, BarChart3, Flag, Scale, Bell, Image as ImageIcon, Eye
  } from 'lucide-svelte';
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
    appName = 'App',
    appLogo = '',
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

  function getMeta(p) {
    const path = normalizarRuta(p);
    if (path === '/' || path === '/dashboard') {
      return { title: appName, icon: null, home: true };
    }
    const fijas = {
      '/configuracion': ['Configuración', Settings],
      '/config': ['Configuración', Settings],
      '/perfil': ['Perfil', User],
      '/legends': ['ECCSA Legends', Trophy],
      '/guardias': ['Mis Guardias', Shield],
      '/kilometros': ['Registro Kilómetros', Car],
      '/kilometros/registrar': ['Registrar Kilómetros', Car],
      '/reportes': ['Reportes de Servicio', ClipboardList],
      '/registro_reportes': ['Registro de Reportes', ClipboardList],
      '/tickets': ['Tickets OxxoGas', Fuel],
      '/tickets_oxxogas': ['Tickets de OxxoGas', Fuel],
      '/tickets_oxxogas/capturar': ['Capturar Ticket OxxoGas', Fuel],
      '/vales': ['Solicitar Vales QR', Ticket],
      '/vales/nuevo': ['Nueva Solicitud de Vale', Ticket],
      '/remisiones': ['Remisiones', FileText],
      '/conocimiento': ['Base de Conocimientos', BookOpen],
      '/repositorio': ['Repositorio Clientes', Folder],
      '/vm': ['Máquinas Virtuales', Monitor],
      '/admin': ['Administración', Settings],
      '/admin/usuarios': ['Usuarios', Users],
      '/usuarios': ['Usuarios', Users],
      '/asistencia': ['Asistencia', Clock],
      '/ia': ['ECCSA IA', Bot],
      '/panel': ['Dashboard', BarChart3],
      '/notas': ['Notas', FilePen],
      '/busqueda': ['Búsqueda Global', Search],
      '/bitacora': ['Bitácora de Actividad', FileText],
      '/estatus_servicios': ['Estatus de Servicios', Activity],
      '/cotizaciones_materiales': ['Cotizaciones Materiales', ClipboardList],
      '/cotizaciones/nueva': ['Nueva Cotización', ClipboardList],
      '/cotizaciones/comparar': ['Comparador de Cotizaciones', Scale],
      '/clientes': ['Clientes', Contact],
      '/automoviles': ['Automóviles', Car],
      '/compras': ['Compras en Línea', Package],
      '/compras_detalle': ['Compra', Package]
    };
    if (fijas[path]) return { title: fijas[path][0], icon: fijas[path][1], home: false };
    const prefijos = [
      ['/cotizaciones/', 'Cotización', ClipboardList],
      ['/clientes/', 'Detalle de Cliente', Contact],
      ['/usuarios/', 'Detalle de Usuario', User],
      ['/reportes/', 'Reporte de Servicio', ClipboardList],
      ['/registro_reportes/', 'Reporte de Servicio', ClipboardList],
      ['/remisiones/', 'Remisión', FileText],
      ['/kilometros/vehiculo/', 'Detalle de Vehículo', Car],
      ['/tickets_oxxogas/', 'Ticket OxxoGas', Fuel],
      ['/tickets/', 'Ticket OxxoGas', Fuel],
      ['/vales/', 'Vale', Ticket],
      ['/compras/', 'Compra', Package]
    ];
    for (const [pref, title, icon] of prefijos) {
      if (path.startsWith(pref)) return { title, icon, home: false };
    }
    return { title: appName, icon: Home, home: false };
  }

  const rutaActual = $derived(normalizarRuta(currentPath || (typeof window !== 'undefined' ? window.location.pathname : '/')));
  const meta = $derived(getMeta(rutaActual));
  const mostrarAtras = $derived(!['/', '/dashboard', '/login'].includes(rutaActual));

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
</script>

<!-- Banner superior -->
<header class="sync-header" class:hidden={!navVisible}>
  <div class="sh-row sh-bar">
    <div class="sh-left">
      {#if mostrarAtras}
        <button
          type="button"
          class="btn btn-sm btn-secondary sh-icon-btn sh-back"
          onclick={irAtras}
          title="Volver"
          aria-label="Volver"
        >
          <ArrowLeft size={16} />
        </button>
      {/if}
      <span class="sh-page-icon">
        {#if meta.home}
          <img class="sh-logo" src={appLogo} alt={appName} />
        {:else}
          <svelte:component this={meta.icon} size={20} />
        {/if}
      </span>
      <span class="sh-title">{meta.title}</span>
      {#if usuario}
        <span class="sh-usuario">{usuario}</span>
      {/if}
    </div>
    <ActionsBar {onconfig} {onlogout} {ononline} />
  </div>
</header>

<style>
  :global(:root) {
    --banner-h: calc(3.5rem + env(safe-area-inset-top, 0px));
  }
  .sync-header {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    z-index: var(--z-nav, 100);
    display: block;
    padding: calc(0.35rem + env(safe-area-inset-top, 0px)) 0.75rem 0.35rem;
    background: rgba(15, 23, 42, 0.88);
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
  .sh-bar { justify-content: space-between; min-height: 36px; }
  .sh-left { display: flex; align-items: center; gap: 0.45rem; min-width: 0; flex: 1; }
  .sh-icon-btn,
  .sh-back {
    flex-shrink: 0;
    height: 32px;
    min-height: 32px;
    min-width: 32px;
    padding: 0.25rem 0.45rem;
  }
  .sh-page-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 28px;
    height: 28px;
    flex-shrink: 0;
    color: var(--color-primary);
  }
  .sh-logo { width: 28px; height: 28px; object-fit: contain; border-radius: 6px; }
  .sh-title {
    font-size: var(--font-size-base);
    font-weight: 700;
    color: var(--color-text, var(--color-text-strong));
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .sh-usuario {
    font-size: var(--font-size-xs);
    color: var(--color-text-muted, var(--color-text-muted));
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .sh-bar :global(.shell-actions) {
    flex: 0 0 auto;
    gap: 0.35rem;
    flex-wrap: nowrap;
  }
  .sh-bar :global(.shell-actions .btn) {
    height: 32px;
    min-height: 32px;
    padding: 0.25rem 0.5rem;
    font-size: 0.75rem;
  }
  @media (max-width: 640px) {
    .sh-usuario { display: none; }
    .sh-bar :global(.shell-actions .btn) { padding: 0.25rem 0.45rem; }
  }
</style>
