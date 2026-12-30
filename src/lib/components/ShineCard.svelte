<script>
  export let title = '';
  export let value = '';
  export let subtitle = '';
  export let color = 'var(--color-primary)';
</script>

<div class="shine-card">
  <h3 class="text-sm font-medium text-[var(--color-text-secondary)] mb-1">{title}</h3>
  <p class="text-2xl font-bold" style="color: {color}">{value}</p>
  {#if subtitle}
    <p class="text-xs text-[var(--color-text-muted)] mt-1">{subtitle}</p>
  {/if}
  <slot />
</div>

<style>
  .shine-card {
    background: linear-gradient(110deg, var(--color-surface) 0%, var(--color-surface) 45%, var(--color-surface-hover) 50%, var(--color-surface) 55%, var(--color-surface) 100%);
    background-size: 200% 100%;
    animation: shine-sweep 3s ease-in-out infinite;
    border: 1px solid var(--color-border);
    border-radius: 12px;
    padding: 1.5rem;
    transition: border-color 0.2s;
  }
  .shine-card:hover {
    border-color: var(--color-border-hover);
  }
  @keyframes shine-sweep {
    0% { background-position: 200% 0; }
    100% { background-position: -200% 0; }
  }
</style>