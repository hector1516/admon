<script>
  export let text = '';
  export let onClick = () => {};
  export let href = '';
  export let color = 'var(--color-primary)';
  export let className = '';
</script>

{#if href}
  <a {href} class="glitch-btn {className}" on:click={onClick}>
    <div class="glitch-text">
      {#if $$slots.default}
        <slot />
      {:else}
        <span class="original">{text}</span>
        <span class="slide-up">{text}</span>
      {/if}
    </div>
    <div class="brightness"><div class="brightness-bar"></div></div>
  </a>
{:else}
  <button class="glitch-btn {className}" on:click={onClick}>
    <div class="glitch-text">
      {#if $$slots.default}
        <slot />
      {:else}
        <span class="original">{text}</span>
        <span class="slide-up">{text}</span>
      {/if}
    </div>
    <div class="brightness"><div class="brightness-bar"></div></div>
  </button>
{/if}

<style>
  .glitch-btn {
    position: relative; overflow: hidden; border-radius: 8px;
    background: var(--color-surface); border: 1px solid var(--color-border);
    padding: 0.5rem 1rem; font-weight: 500; color: var(--color-text);
    transition: all 0.3s; cursor: pointer; display: inline-flex; align-items: center;
    text-decoration: none;
  }
  .glitch-btn:hover { background: var(--color-surface-hover); border-color: var(--color-primary); }
  .glitch-text { position: relative; overflow: hidden; display: inline-block; }
  .glitch-text .original { display: block; transition: transform 0.3s ease; }
  .glitch-text .slide-up { position: absolute; top: 0; left: 0; transform: translateY(100%); transition: transform 0.3s ease; }
  .glitch-btn:hover .glitch-text .original { transform: translateY(-100%); }
  .glitch-btn:hover .glitch-text .slide-up { transform: translateY(0); }
  .brightness { position: absolute; inset: 0; display: flex; justify-content: center; align-items: center; animation: brightness-sweep 3s ease-in-out infinite; pointer-events: none; }
  .brightness-bar { width: 32px; height: 100%; background: rgba(255,255,255,0.1); filter: blur(8px); }
  @keyframes brightness-sweep { 0% { transform: translateX(-100%); } 100% { transform: translateX(100%); } }
</style>