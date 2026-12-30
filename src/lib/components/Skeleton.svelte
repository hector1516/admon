<!-- Skeleton.svelte — Placeholder de carga animado -->
<script lang="ts">
	interface Props {
		width?: string;
		height?: string;
		rounded?: boolean;
		class?: string;
	}
	let { width = '100%', height = '1rem', rounded = false, class: className = '' }: Props = $props();
</script>

<div class="shell-skeleton {rounded ? 'shell-skeleton-rounded' : ''} {className}" style="width: {width}; height: {height};"></div>

<style>
	.shell-skeleton {
		background: linear-gradient(90deg, rgba(255,255,255,0.05) 25%, rgba(255,255,255,0.1) 50%, rgba(255,255,255,0.05) 75%);
		background-size: 200% 100%;
		animation: shimmer 1.5s infinite;
		border-radius: 4px;
	}
	.shell-skeleton-rounded { border-radius: 999px; }
	@keyframes shimmer {
		0% { background-position: 200% 0; }
		100% { background-position: -200% 0; }
	}
</style>
