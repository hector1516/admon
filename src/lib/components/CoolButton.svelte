<script>
  export let label = 'Guardar';
  export let onClick = () => {};
  export let disabled = false;
  export let loading = false;

  function handleClick(e) {
    if (disabled || loading) return;
    // Cool mode particles
    const container = document.createElement('div');
    container.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:9999;overflow:hidden';
    document.body.appendChild(container);
    const colors = ['var(--color-primary)', 'var(--color-success)', 'var(--color-warning)', 'var(--color-info)'];
    for (let i = 0; i < 20; i++) {
      const p = document.createElement('div');
      const size = 6 + Math.random() * 8;
      const x = e.clientX + (Math.random() - 0.5) * 60;
      const y = e.clientY + (Math.random() - 0.5) * 60;
      p.style.cssText = `position:absolute;width:${size}px;height:${size}px;border-radius:50%;background:${colors[Math.floor(Math.random()*colors.length)]};left:${x}px;top:${y}px;opacity:1;transition:all 0.6s ease-out`;
      container.appendChild(p);
      requestAnimationFrame(() => {
        p.style.transform = `translate(${(Math.random()-0.5)*150}px, ${-80-Math.random()*150}px) rotate(${Math.random()*360}deg)`;
        p.style.opacity = '0';
        p.style.width = '2px';
        p.style.height = '2px';
      });
    }
    setTimeout(() => container.remove(), 700);
    onClick();
  }
</script>

<button
  class="btn btn-primary relative overflow-hidden"
  {disabled}
  on:click={handleClick}
>
  {#if loading}
    <span class="animate-spin inline-block w-4 h-4 border-2 border-white/30 border-t-white rounded-full"></span>
    Guardando...
  {:else}
    {label}
  {/if}
</button>

<style>
  .btn { padding: 0.5rem 1rem; border-radius: 8px; font-weight: 500; cursor: pointer; transition: opacity 0.2s; }
  .btn:disabled { opacity: 0.5; cursor: not-allowed; }
  .btn-primary { background: var(--color-primary); color: var(--color-white); border: none; }
  .btn-primary:hover:not(:disabled) { opacity: 0.9; }
</style>