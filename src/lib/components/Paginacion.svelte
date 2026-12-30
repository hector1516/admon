<!-- Paginacion.svelte — Paginación reutilizable para todas las apps ECCSA -->
<script lang="ts">
	interface Props {
		total: number;
		porPagina?: number;
		etiqueta?: string;
		pagina: number;
	}
	let { total, porPagina = 100, etiqueta = 'items', pagina = $bindable(1) }: Props = $props();

	const totalPaginas = $derived(Math.ceil(total / porPagina));
	const desde = $derived((pagina - 1) * porPagina + 1);
	const hasta = $derived(Math.min(pagina * porPagina, total));
</script>

{#if totalPaginas > 1}
	<div class="shell-paginacion">
		<button class="btn btn-sm btn-secondary" disabled={pagina <= 1} onclick={() => pagina = Math.max(1, pagina - 1)}>
			← Anterior
		</button>
		<span class="info">
			{desde}-{hasta} de {total} {etiqueta}
		</span>
		<button class="btn btn-sm btn-secondary" disabled={pagina >= totalPaginas} onclick={() => pagina = Math.min(totalPaginas, pagina + 1)}>
			Siguiente →
		</button>
	</div>
{/if}

<style>
	.shell-paginacion {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 1rem;
		margin-top: 1rem;
		padding: 0.5rem;
	}
	.info {
		font-size: var(--font-size-xs);
		color: var(--color-text-muted);
	}
</style>
