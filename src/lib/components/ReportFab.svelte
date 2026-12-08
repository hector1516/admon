<!-- ReportFab — botones flotantes: Reportar (izq) + Bot (der) -->
<script>
  import { onMount } from 'svelte';
  import { Bug, MessageCircle } from 'lucide-svelte';

  // Número del bot de WhatsApp (configurable)
  const BOT_WHATSAPP = '5218123456789'; // TODO: obtener de API/config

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
      // Enviar a WorkersAdmon API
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
    window.open(`https://wa.me/${BOT_WHATSAPP}?text=Hola%20bot`, '_blank');
  }
</script>

<!-- Botón flotante izquierdo: Reportar -->
<button class="fab fab--left" onclick={abrirReporte} aria-label="Reportar problema">
  <Bug size={22} />
</button>

<!-- Botón flotante derecho: Bot de WhatsApp -->
<button class="fab fab--right" onclick={abrirBot} aria-label="Abrir bot de WhatsApp">
  <MessageCircle size={22} />
</button>

<!-- Modal de reporte -->
{#if reporteAbierto}
  <div class="report-overlay" onclick={cerrarReporte} role="dialog" aria-modal="true">
    <div class="report-modal" onclick={(e) => e.stopPropagation()}>
      <h3>Reportar problema</h3>
      <p class="report-hint">Describe el problema que encontraste. Se capturará automáticamente la página actual.</p>
      <textarea
        bind:value={descripcion}
        placeholder="Describe el problema..."
        rows="4"
        disabled={enviando}
      ></textarea>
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
  .fab--left { left: 16px; background: #D70015; color: white; }
  .fab--right { right: 16px; background: #25D366; color: white; }

  .report-overlay {
    position: fixed;
    inset: 0;
    z-index: 100;
    background: rgba(0, 0, 0, 0.5);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 16px;
  }
  .report-modal {
    background: white;
    border-radius: 16px;
    padding: 24px;
    max-width: 420px;
    width: 100%;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2);
  }
  .report-modal h3 { margin: 0 0 8px; font-size: 18px; }
  .report-hint { font-size: 13px; color: #666; margin: 0 0 16px; }
  .report-modal textarea {
    width: 100%;
    min-height: 100px;
    padding: 12px;
    border: 1px solid #ddd;
    border-radius: 8px;
    font-family: inherit;
    font-size: 15px;
    resize: vertical;
  }
  .report-actions {
    display: flex;
    justify-content: flex-end;
    gap: 8px;
    margin-top: 16px;
  }
  .btn { padding: 8px 16px; border-radius: 8px; border: none; cursor: pointer; font-size: 15px; }
  .btn--quiet { background: transparent; color: #666; }
  .btn--primary { background: #0066CC; color: white; }
  .btn--primary:disabled { opacity: 0.5; cursor: not-allowed; }
</style>