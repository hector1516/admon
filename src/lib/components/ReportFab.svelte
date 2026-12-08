<!-- ReportFab — botones flotantes: Volt (izq) + Reportar (der) -->
<script>
  import { Bug, MessageCircle } from 'lucide-svelte';

  const BOT_WHATSAPP = '528183589075'; // Volt bot

  let reporteAbierto = $state(false);
  let descripcion = $state('');
  let enviando = $state(false);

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
        // credentials: 'include',  // quita credentials para evitar CORS issues
        body: JSON.stringify({
          app: 'admon',
          pagina: window.location.pathname,
          descripcion,
          contexto: JSON.stringify(contexto)
        })
      });
      if (!resp.ok) {
        const errText = await resp.text().catch(() => '');
        throw new Error(`HTTP ${resp.status}: ${errText || 'Error al enviar reporte'}`);
      }
      cerrarReporte();
      alert('Reporte enviado. Gracias!');
    } catch (e) {
      // "Load failed" suele ser error de red/CORS
      const msg = e.name === 'TypeError' && e.message.includes('Load failed')
        ? 'Error de red/CORS. ¿El endpoint está accesible?'
        : (e.message || 'Error desconocido');
      alert('No se pudo enviar el reporte: ' + msg);
    } finally {
      enviando = false;
    }
  }

  function abrirBot() {
    window.open(`https://wa.me/${BOT_WHATSAPP}?text=Hola%20Volt`, '_blank');
  }
</script>

<!-- Botón flotante izquierda: Volt (WhatsApp) -->
<button class="fab fab--left fab--volt" onclick={abrirBot} aria-label="Abrir bot de WhatsApp">
  <MessageCircle size={22} />
</button>

<!-- Botón flotante derecha: Reportar -->
<button class="fab fab--right fab--report" onclick={abrirReporte} aria-label="Reportar problema">
  <svg class="siuu-icon" viewBox="0 0 24 24" width="22" height="22" fill="currentColor" stroke="none">
    <path d="M12 2C10.3 2 9 3.3 9 5s1.3 3 3 3 3-1.3 3-3-1.3-3-3-3zm-1 7l-3 4v7h2v-5l2-2 2 2v5h2v-7l-3-4h-2z" />
    <path d="M8 14l-2 6h2l1-4 1 4h2l-2-6H8zm8 0l-2 6h2l1-4 1 4h2l-2-6h-2z" opacity="0.7" />
  </svg>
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
  .fab--report { right: 16px; background: var(--color-danger); color: white; }
  .report-overlay {
    position: fixed; inset: 0; z-index: 100;
    background: rgba(0, 0, 0, 0.7);
    display: flex; align-items: center; justify-content: center; padding: 16px;
  }
  .report-modal {
    background: white; border-radius: 16px; padding: 24px;
    max-width: 420px; width: 100%;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
    color: #0f172a;
  }
  .report-modal h3 { margin: 0 0 8px; font-size: 18px; color: #0f172a; }
  .report-hint { font-size: 13px; color: #475569; margin: 0 0 16px; }
  .report-modal textarea {
    width: 100%; min-height: 100px; padding: 12px;
    border: 1px solid #cbd5e1; border-radius: 8px;
    font-family: inherit; font-size: 15px; resize: vertical;
    color: #0f172a; background: white;
  }
  .report-modal textarea::placeholder { color: #94a3b8; }
  .report-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 16px; }
  .btn { padding: 8px 16px; border-radius: 8px; border: none; cursor: pointer; font-size: 15px; }
  .btn--quiet { background: transparent; color: #475569; }
  .btn--primary { background: #ff6b00; color: white; }
  .btn--primary:disabled { opacity: 0.5; cursor: not-allowed; }
</style>