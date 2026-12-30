<script>
  export let title = '';
  export let subtitle = '';
  export let badge = '';
  export let badgeColor = 'var(--color-primary)';
</script>

<div class="animated-card">
  <div class="relative z-10">
    {#if title}
      <h3 class="font-semibold text-[var(--color-text)] mb-1">{title}</h3>
    {/if}
    {#if subtitle}
      <p class="text-sm text-[var(--color-text-secondary)]">{subtitle}</p>
    {/if}
    {#if badge}
      <span class="inline-block mt-2 text-xs px-2 py-0.5 rounded" style="background: var(--color-accent-muted); color: {badgeColor}">{badge}</span>
    {/if}
    <slot />
  </div>
</div>

<style>
  .animated-card {
    position: relative;
    border-radius: 12px;
    overflow: hidden;
    padding: 1.5rem;
    background: var(--color-surface);
    border: 1px solid var(--color-border);
  }
  .animated-card::before {
    content: '';
    position: absolute;
    inset: -1px;
    border-radius: 12px;
    background: conic-gradient(from 0deg, transparent 0 340deg, var(--color-primary) 360deg);
    animation: rotate-border 6s linear infinite;
    opacity: 0.15;
  }
  .animated-card::after {
    content: '';
    position: absolute;
    inset: 1px;
    border-radius: 11px;
    background: var(--color-surface);
  }
  .animated-card > * { position: relative; z-index: 1; }
  @keyframes rotate-border { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
</style>