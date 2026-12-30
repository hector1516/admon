<!-- SearchBar.svelte — Barra de búsqueda reutilizable -->
<script lang="ts">
	interface Props {
		placeholder?: string;
		value?: string;
		onSearch?: (query: string) => void;
		debounce?: number;
	}
	let { placeholder = 'Buscar...', value = $bindable(''), onSearch, debounce = 300 }: Props = $props();

	let timer: ReturnType<typeof setTimeout>;

	$effect(() => {
		const q = value;
		clearTimeout(timer);
		if (!q.trim()) return;
		timer = setTimeout(() => {
			onSearch?.(q);
		}, debounce);
	});
</script>

<div class="shell-searchbar">
	<span class="search-icon">🔍</span>
	<input
		type="text"
		class="search-input"
		{placeholder}
		bind:value
	/>
	{#if value}
		<button class="clear-btn" onclick={() => (value = '')} title="Limpiar">✕</button>
	{/if}
</div>

<style>
	.shell-searchbar {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		background: var(--color-bg);
		border: 1px solid rgba(255, 255, 255, 0.1);
		border-radius: 8px;
		padding: 0.5rem 0.75rem;
		transition: border-color 0.15s;
	}
	.shell-searchbar:focus-within {
		border-color: var(--color-primary);
	}
	.search-icon { font-size: var(--font-size-sm); opacity: 0.6; }
	.search-input {
		flex: 1;
		background: transparent;
		border: none;
		color: var(--color-text-strong);
		font-size: var(--font-size-sm);
		font-family: inherit;
		outline: none;
	}
	.search-input::placeholder { color: var(--color-text-dim); }
	.clear-btn {
		background: transparent;
		border: none;
		color: var(--color-text-dim);
		cursor: pointer;
		font-size: var(--font-size-xs);
		padding: 0.1rem;
	}
	.clear-btn:hover { color: var(--color-text-strong); }
</style>
