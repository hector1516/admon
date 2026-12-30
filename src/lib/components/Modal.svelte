<!-- Modal.svelte — Modal reutilizable para todas las apps ECCSA -->
<script lang="ts">
	interface Props {
		abierto: boolean;
		titulo?: string;
		ancho?: string;
		children?: any;
		onCerrar?: () => void;
	}
	let { abierto, titulo = '', ancho = '560px', children, onCerrar }: Props = $props();

	function cerrar() {
		onCerrar?.();
	}

	function handleKeydown(e: KeyboardEvent) {
		if (e.key === 'Escape' && abierto) cerrar();
	}
</script>

<svelte:window onkeydown={handleKeydown} />

{#if abierto}
	<!-- svelte-ignore a11y_click_events_have_key_events -->
	<!-- svelte-ignore a11y_no_static_element_interactions -->
	<div class="shell-modal-overlay" onclick={cerrar}>
		<!-- svelte-ignore a11y_click_events_have_key_events -->
		<!-- svelte-ignore a11y_no_static_element_interactions -->
		<div class="shell-modal" style="max-width: {ancho}" onclick={(e) => e.stopPropagation()}>
			{#if titulo}
				<div class="shell-modal-header">
					<h3>{titulo}</h3>
					<button class="shell-modal-close" onclick={cerrar}>✕</button>
				</div>
			{/if}
			<div class="shell-modal-body">
				{@render children?.()}
			</div>
		</div>
	</div>
{/if}

<style>
	.shell-modal-overlay {
		position: fixed;
		inset: 0;
		background: rgba(0, 0, 0, 0.6);
		backdrop-filter: blur(4px);
		z-index: 9999;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 1rem;
	}
	.shell-modal {
		width: 90%;
		background: var(--color-surface);
		border: 1px solid rgba(255, 255, 255, 0.1);
		border-radius: 16px;
		overflow: hidden;
		box-shadow: 0 24px 48px rgba(0, 0, 0, 0.4);
		max-height: 80vh;
		display: flex;
		flex-direction: column;
	}
	.shell-modal-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
		padding: 1rem 1.25rem;
		border-bottom: 1px solid rgba(255, 255, 255, 0.1);
	}
	.shell-modal-header h3 { margin: 0; font-size: var(--font-size-lg); color: var(--color-text-strong); }
	.shell-modal-close {
		background: transparent;
		border: none;
		color: var(--color-text-muted);
		font-size: var(--font-size-xl);
		cursor: pointer;
		padding: 0.25rem;
	}
	.shell-modal-close:hover { color: var(--color-text-strong); }
	.shell-modal-body {
		padding: 1.25rem;
		overflow-y: auto;
		flex: 1;
	}
</style>
