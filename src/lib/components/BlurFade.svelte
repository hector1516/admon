<script>
  import { onMount } from 'svelte';

  export let delay = 0;
  export let duration = 0.5;
  export let yOffset = 8;
  export let blur = '6px';
  export let once = true;

  let element;
  let isVisible = false;
  let hasAnimated = false;

  onMount(() => {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting && (!once || !hasAnimated)) {
          setTimeout(() => {
            isVisible = true;
            hasAnimated = true;
          }, delay * 1000);
        } else if (!once && !entry.isIntersecting) {
          isVisible = false;
        }
      });
    }, { threshold: 0.1, rootMargin: '-50px' });

    if (element) observer.observe(element);
    return () => observer.disconnect();
  });
</script>

<div bind:this={element} class="blur-fade" class:visible={isVisible} style="transition: opacity {duration}s ease, filter {duration}s ease, transform {duration}s ease;">
  <slot />
</div>

<style>
  .blur-fade {
    opacity: 0;
    filter: blur(6px);
    transform: translateY(8px);
  }
  .blur-fade.visible {
    opacity: 1;
    filter: blur(0);
    transform: translateY(0);
  }
</style>