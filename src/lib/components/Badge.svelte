<!-- Badge.svelte — Badge de estatus reutilizable -->
<script lang="ts">
	interface Props {
		texto: string;
		variant?: 'success' | 'warning' | 'info' | 'danger' | 'primary';
		size?: 'sm' | 'md';
	}
	let { texto, variant = 'info', size = 'sm' }: Props = $props();
</script>

<span class="shell-badge shell-badge-{variant} shell-badge-{size}">
	{texto}
</span>

<style>
	.shell-badge {
		display: inline-block;
		font-weight: 700;
		border-radius: 999px;
		border: 1px solid transparent;
		white-space: nowrap;
	}
	.shell-badge-sm { font-size: var(--font-size-2xs); padding: 0.2rem 0.55rem; }
	.shell-badge-md { font-size: var(--font-size-xs); padding: 0.3rem 0.7rem; }
	.shell-badge-success { color: var(--color-success-light); background: rgba(74, 222, 128, 0.1); border-color: rgba(74, 222, 128, 0.25); }
	.shell-badge-warning { color: var(--color-warning-light); background: rgba(251, 191, 36, 0.1); border-color: rgba(251, 191, 36, 0.3); }
	.shell-badge-info { color: #60a5fa; background: rgba(96, 165, 250, 0.1); border-color: rgba(96, 165, 250, 0.25); }
	.shell-badge-danger { color: var(--color-danger-light); background: rgba(248, 113, 113, 0.1); border-color: rgba(248, 113, 113, 0.25); }
	.shell-badge-primary { color: var(--color-primary-light); background: rgba(255, 107, 0, 0.1); border-color: rgba(255, 107, 0, 0.3); }
</style>
