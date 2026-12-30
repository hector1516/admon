<script>
  import { onMount, createEventDispatcher } from 'svelte';
  const dispatch = createEventDispatcher();
  let inputRef;
  let containerRef;
  let opacity = 0;
  let mouseX = 0;
  let mouseY = 0;

  export let placeholder = '';
  export let type = 'text';
  export let value = '';
  export let name = '';
  export let id = '';
  export let autocomplete = 'off';
  export let disabled = false;
  export let label = '';

  function handleMouseMove(e) {
    const rect = containerRef.getBoundingClientRect();
    mouseX = e.clientX - rect.left;
    mouseY = e.clientY - rect.top;
  }

  function handleMouseEnter() { opacity = 1; }
  function handleMouseLeave() { opacity = 0; }
  function handleFocus() { opacity = 1; }
  function handleBlur() { opacity = 0; }
</script>

<div class="spotlight-input" bind:this={containerRef}
     on:mousemove={handleMouseMove}
     on:mouseenter={handleMouseEnter}
     on:mouseleave={handleMouseLeave}>
  {#if label}
    <label for={id} class="block text-sm text-secondary mb-1 font-medium">{label}</label>
  {/if}
  <div class="relative">
    <input
      bind:this={inputRef}
      {type}
      {name}
      {id}
      {placeholder}
      {autocomplete}
      {disabled}
      bind:value
      on:input={(e) => dispatch('input', e)}
      on:focus={handleFocus}
      on:blur={handleBlur}
      class="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-2.5 text-sm text-[var(--color-text)] transition-colors duration-200 placeholder:text-[var(--color-text-muted)] focus:border-[var(--color-primary)] focus:outline-none"
    />
    <div
      class="pointer-events-none absolute inset-0 rounded-lg opacity-0 transition-opacity duration-300"
      style="opacity: {opacity}; background: radial-gradient(200px circle at {mouseX}px {mouseY}px, var(--color-accent-muted), transparent 70%);"
    ></div>
  </div>
</div>

<style>
  .spotlight-input { position: relative; }
</style>