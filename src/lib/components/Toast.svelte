<!-- Toast.svelte — Notificación temporal reutilizable -->
<script lang="ts">
	interface Props {
		mensaje: string;
		tipo?: 'success' | 'error' | 'info' | 'warning';
		duracion?: number;
		visible?: boolean;
		onCerrar?: () => void;
	}
	let { mensaje, tipo = 'info', duracion = 3000, visible = true, onCerrar }: Props = $props();

	$effect(() => {
		if (visible && duracion > 0) {
			const t = setTimeout(() => {
				visible = false;
				onCerrar?.();
			}, duracion);
			return () => clearTimeout(t);
		}
	});
</script>

{#if visible}
	<div class="shell-toast shell-toast-{tipo}" role="alert">
		<span class="shell-toast-icon">
			{#if tipo === 'success'}✓{:else if tipo === 'error'}✕{:else if tipo === 'warning'}⚠{:else}ℹ{/if}
		</span>
		<span class="shell-toast-msg">{mensaje}</span>
		<button class="shell-toast-close" onclick={() => { visible = false; onCerrar?.(); }}>✕</button>
	</div>
{/if}

<style>
	.shell-toast {
		position: fixed;
		top: 1rem;
		left: 50%;
		transform: translateX(-50%);
		display: flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.75rem 1rem;
		border-radius: 10px;
		font-size: 0.875rem;
		font-weight: 500;
		z-index: 9999;
		box-shadow: 0 4px 20px rgba(0,0,0,0.3);
		animation: slideDown 0.3s ease-out;
		max-width: 90vw;
	}
	@keyframes slideDown {
		from { opacity: 0; transform: translateX(-50%) translateY(-20px); }
		to { opacity: 1; transform: translateX(-50%) translateY(0); }
	}
	.shell-toast-success { background: rgba(34,197,94,0.15); border: 1px solid rgba(34,197,94,0.3); color: var(--color-success-light); }
	.shell-toast-error { background: rgba(239,68,68,0.15); border: 1px solid rgba(239,68,68,0.3); color: var(--color-danger-light); }
	.shell-toast-warning { background: rgba(251,191,36,0.15); border: 1px solid rgba(251,191,36,0.3); color: var(--color-warning-light); }
	.shell-toast-info { background: rgba(96,165,250,0.15); border: 1px solid rgba(96,165,250,0.3); color: #60a5fa; }
	.shell-toast-close {
		background: none; border: none; color: inherit; opacity: 0.6;
		cursor: pointer; padding: 0.2rem; font-size: 0.75rem;
	}
	.shell-toast-close:hover { opacity: 1; }
</style>
