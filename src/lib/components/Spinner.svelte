<!-- Spinner.svelte — Indicador de carga -->
<script lang="ts">
	interface Props {
		size?: 'sm' | 'md' | 'lg';
		color?: string;
		class?: string;
	}
	let { size = 'md', color = 'var(--color-primary, #ff6b00)', class: className = '' }: Props = $props();
	const sz = size === 'sm' ? 16 : size === 'lg' ? 32 : 24;
</script>

<div class="shell-spinner {className}" style="width: {sz}px; height: {sz}px; border-color: {color} transparent {color} transparent;"></div>

<style>
	.shell-spinner {
		border: 2px solid;
		border-radius: 50%;
		animation: spin 0.6s linear infinite;
	}
	@keyframes spin { to { transform: rotate(360deg); } }
</style>
