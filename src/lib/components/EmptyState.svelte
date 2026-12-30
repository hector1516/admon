<!-- EmptyState.svelte — Estado vacío reutilizable -->
<script lang="ts">
	interface Props {
		icon?: string;
		titulo: string;
		descripcion?: string;
		class?: string;
		children?: any;
	}
	let { icon = '📭', titulo, descripcion = '', class: className = '', children }: Props = $props();
</script>

<div class="shell-empty {className}">
	<span class="shell-empty-icon">{icon}</span>
	<h3 class="shell-empty-titulo">{titulo}</h3>
	{#if descripcion}
		<p class="shell-empty-desc">{descripcion}</p>
	{/if}
	{@render children?.()}
</div>

<style>
	.shell-empty {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		padding: 2rem 1rem;
		text-align: center;
		gap: 0.5rem;
	}
	.shell-empty-icon { font-size: 2.5rem; opacity: 0.6; }
	.shell-empty-titulo { font-size: 1rem; font-weight: 600; color: var(--color-text, #e2e8f0); margin: 0; }
	.shell-empty-desc { font-size: 0.8rem; color: var(--color-text-muted, #94a3b8); margin: 0; max-width: 300px; }
</style>
