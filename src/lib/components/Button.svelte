<!-- Button.svelte — Botón reutilizable para todas las apps ECCSA -->
<script lang="ts">
	import { createEventDispatcher } from 'svelte';

	const dispatch = createEventDispatcher();

	interface Props {
		variant?: 'primary' | 'secondary' | 'danger' | 'ghost';
		size?: 'sm' | 'md' | 'lg';
		disabled?: boolean;
		loading?: boolean;
		fullWidth?: boolean;
		class?: string;
		onclick?: () => void;
		children?: any;
		[key: string]: any;
	}
	let {
		variant = 'primary',
		size = 'md',
		disabled = false,
		loading = false,
		fullWidth = false,
		class: className = '',
		onclick,
		children,
		...rest
	}: Props = $props();

	function handleClick(e: MouseEvent) {
		onclick?.();
		dispatch('click', e);
	}
</script>

<button
	class="shell-btn shell-btn-{variant} shell-btn-{size} {fullWidth ? 'shell-btn-full' : ''} {className}"
	disabled={disabled || loading}
	onclick={handleClick}
	{...rest}
>
	{#if loading}
		<span class="shell-btn-spinner"></span>
	{/if}
	{@render children?.()}
</button>

<style>
	.shell-btn {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		gap: 0.4rem;
		font-weight: 600;
		border: 1px solid transparent;
		border-radius: 8px;
		cursor: pointer;
		transition: transform 0.1s, opacity 0.15s, background 0.15s;
		min-height: 40px;
		min-width: 36px;
		-webkit-tap-highlight-color: transparent;
	}
	.shell-btn:active { transform: scale(0.97); }
	.shell-btn:disabled { opacity: 0.5; cursor: not-allowed; transform: none; }

	/* Sizes */
	.shell-btn-sm { font-size: 0.78rem; padding: 0.35rem 0.7rem; min-height: 32px; }
	.shell-btn-md { font-size: 0.85rem; padding: 0.5rem 0.9rem; }
	.shell-btn-lg { font-size: 0.95rem; padding: 0.6rem 1.1rem; min-height: 46px; }
	.shell-btn-full { width: 100%; }

	/* Variants */
	.shell-btn-primary {
		background: var(--color-primary);
		color: var(--color-white);
	}
	.shell-btn-primary:hover { background: var(--color-primary-light, #ff8c33); }
	.shell-btn-secondary {
		background: var(--color-surface);
		color: var(--color-text);
		border-color: rgba(255,255,255,0.1);
	}
	.shell-btn-secondary:hover { background: rgba(255,255,255,0.05); }
	.shell-btn-danger {
		background: var(--color-danger);
		color: var(--color-white);
	}
	.shell-btn-danger:hover { background: #dc2626; }
	.shell-btn-ghost {
		background: transparent;
		color: var(--color-text-muted);
	}
	.shell-btn-ghost:hover { background: rgba(255,255,255,0.05); color: var(--color-text); }

	/* Spinner */
	.shell-btn-spinner {
		width: 16px; height: 16px;
		border: 2px solid rgba(255,255,255,0.3);
		border-top-color: var(--color-white);
		border-radius: 50%;
		animation: spin 0.6s linear infinite;
	}
	@keyframes spin { to { transform: rotate(360deg); } }
</style>
