<!-- FormField.svelte — Campo de formulario reutilizable -->
<script lang="ts">
	interface Props {
		label: string;
		id?: string;
		type?: 'text' | 'number' | 'email' | 'password' | 'textarea' | 'select';
		value?: string | number;
		placeholder?: string;
		required?: boolean;
		disabled?: boolean;
		error?: string;
		options?: { value: string; label: string }[];
		rows?: number;
	}
	let {
		label,
		id = '',
		type = 'text',
		value = $bindable(''),
		placeholder = '',
		required = false,
		disabled = false,
		error = '',
		options = [],
		rows = 3
	}: Props = $props();
</script>

<div class="shell-field">
	<label for={id} class="shell-label">
		{label}
		{#if required}<span class="required">*</span>{/if}
	</label>

	{#if type === 'textarea'}
		<textarea
			{id}
			class="shell-input"
			class:shell-input-error={!!error}
			{placeholder}
			{disabled}
			{rows}
			bind:value
		></textarea>
	{:else if type === 'select'}
		<select
			{id}
			class="shell-input"
			class:shell-input-error={!!error}
			{disabled}
			bind:value
		>
			{#each options as opt}
				<option value={opt.value}>{opt.label}</option>
			{/each}
		</select>
	{:else}
		<input
			{id}
			{type}
			class="shell-input"
			class:shell-input-error={!!error}
			{placeholder}
			{disabled}
			bind:value
		/>
	{/if}

	{#if error}
		<span class="shell-error">{error}</span>
	{/if}
</div>

<style>
	.shell-field {
		margin-bottom: 0.75rem;
	}
	.shell-label {
		display: block;
		font-size: var(--font-size-xs);
		color: var(--color-text-muted);
		margin-bottom: 0.3rem;
		font-weight: 600;
	}
	.required {
		color: var(--color-danger);
		margin-left: 0.15rem;
	}
	.shell-input {
		width: 100%;
		padding: 0.6rem 0.75rem;
		background: var(--color-bg);
		border: 1px solid rgba(255, 255, 255, 0.1);
		border-radius: 8px;
		color: var(--color-text-strong);
		font-size: var(--font-size-sm);
		font-family: inherit;
		transition: border-color 0.15s;
	}
	.shell-input:focus {
		outline: none;
		border-color: var(--color-primary);
	}
	.shell-input-error {
		border-color: var(--color-danger);
	}
	.shell-error {
		display: block;
		font-size: var(--font-size-xs);
		color: var(--color-danger);
		margin-top: 0.25rem;
	}
	textarea.shell-input {
		resize: vertical;
		min-height: 60px;
	}
	select.shell-input {
		appearance: auto;
	}
</style>
