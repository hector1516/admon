<!-- Input.svelte — Input reutilizable -->
<script lang="ts">
	interface Props {
		label?: string;
		type?: 'text' | 'number' | 'email' | 'password' | 'date' | 'time' | 'search';
		value?: string | number;
		placeholder?: string;
		required?: boolean;
		disabled?: boolean;
		error?: string;
		id?: string;
		class?: string;
		[key: string]: any;
	}
	let {
		label = '',
		type = 'text',
		value = $bindable(''),
		placeholder = '',
		required = false,
		disabled = false,
		error = '',
		id = '',
		class: className = '',
		...rest
	}: Props = $props();

	const inputId = id || `input-${Math.random().toString(36).slice(2, 8)}`;
</script>

<div class="shell-input-group {className}">
	{#if label}
		<label class="shell-input-label" for={inputId}>
			{label}{#if required}<span class="shell-input-req">*</span>{/if}
		</label>
	{/if}
	<input
		id={inputId}
		{type}
		bind:value
		{placeholder}
		{required}
		{disabled}
		class="shell-input {error ? 'shell-input-error' : ''}"
		{...rest}
	/>
	{#if error}
		<span class="shell-input-error-msg">{error}</span>
	{/if}
</div>

<style>
	.shell-input-group { display: flex; flex-direction: column; gap: 0.3rem; }
	.shell-input-label { font-size: 0.8rem; font-weight: 500; color: var(--color-text-muted, #94a3b8); }
	.shell-input-req { color: var(--color-danger, #ef4444); margin-left: 0.2rem; }
	.shell-input {
		width: 100%;
		padding: 0.5rem 0.75rem;
		background: var(--color-surface, #1e293b);
		border: 1px solid rgba(255,255,255,0.1);
		border-radius: 8px;
		color: var(--color-text, #e2e8f0);
		font-size: 0.875rem;
		min-height: 44px;
		transition: border-color 0.15s;
	}
	.shell-input:focus { outline: none; border-color: var(--color-primary, #ff6b00); }
	.shell-input:disabled { opacity: 0.5; }
	.shell-input-error { border-color: var(--color-danger, #ef4444); }
	.shell-input-error-msg { font-size: 0.75rem; color: var(--color-danger, #ef4444); }
</style>
