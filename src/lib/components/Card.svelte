<!-- Card.svelte — Componente de tarjeta reutilizable para todas las apps ECCSA -->
<script lang="ts">
	interface Props {
		/** Variante visual */
		variant?: 'default' | 'list' | 'grid' | 'ticket';
		/** Si es clickeable */
		clickable?: boolean;
		/** Clase CSS adicional */
		class?: string;
		children?: any;
		[key: string]: any;
	}
	let { variant = 'default', clickable = false, class: className = '', children, ...rest }: Props = $props();
</script>

<div class="shell-card shell-card-{variant} {clickable ? 'shell-card-clickable' : ''} {className}" {...rest}>
	{@render children?.()}
</div>

<style>
	.shell-card {
		background: var(--color-surface);
		border: 1px solid rgba(255, 255, 255, 0.07);
		border-radius: 12px;
		padding: 0.75rem;
		transition: transform 0.15s, border-color 0.15s;
	}
	.shell-card-clickable {
		cursor: pointer;
	}
	.shell-card-clickable:hover {
		transform: translateY(-3px);
		border-color: rgba(255, 107, 0, 0.5);
	}
	.shell-card-list {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		padding: 0.65rem 0.75rem;
	}
	.shell-card-grid {
		display: flex;
		flex-direction: column;
		gap: 0.35rem;
	}
	.shell-card-ticket {
		position: relative;
		overflow: hidden;
	}
</style>
