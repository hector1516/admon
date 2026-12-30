<!-- Tabs.svelte — Pestañas reutilizables -->
<script lang="ts">
	interface Tab {
		id: string;
		label: string;
		icon?: string;
	}
	interface Props {
		tabs: Tab[];
		active?: string;
		onchange?: (id: string) => void;
		class?: string;
	}
	let { tabs, active = tabs[0]?.id || '', onchange, class: className = '' }: Props = $props();
</script>

<div class="shell-tabs {className}">
	<div class="shell-tabs-bar">
		{#each tabs as tab}
			<button
				class="shell-tab {active === tab.id ? 'shell-tab-active' : ''}"
				onclick={() => { active = tab.id; onchange?.(tab.id); }}
			>
				{#if tab.icon}<span class="shell-tab-icon">{tab.icon}</span>{/if}
				<span class="shell-tab-label">{tab.label}</span>
			</button>
		{/each}
	</div>
</div>

<style>
	.shell-tabs-bar {
		display: flex;
		gap: 0.25rem;
		border-bottom: 1px solid rgba(255,255,255,0.08);
		overflow-x: auto;
		-webkit-overflow-scrolling: touch;
	}
	.shell-tab {
		display: flex;
		align-items: center;
		gap: 0.35rem;
		padding: 0.6rem 1rem;
		background: none;
		border: none;
		border-bottom: 2px solid transparent;
		color: var(--color-text-muted, #94a3b8);
		font-size: 0.8rem;
		font-weight: 500;
		cursor: pointer;
		white-space: nowrap;
		min-height: 44px;
		transition: color 0.15s, border-color 0.15s;
	}
	.shell-tab:hover { color: var(--color-text, #e2e8f0); }
	.shell-tab-active {
		color: var(--color-primary, #ff6b00);
		border-bottom-color: var(--color-primary, #ff6b00);
	}
	.shell-tab-icon { font-size: 1rem; }
</style>
