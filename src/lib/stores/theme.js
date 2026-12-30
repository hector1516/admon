import { writable } from 'svelte/store';

const STORAGE_KEY = 'admon_theme';

function getInitialTheme() {
	if (typeof localStorage !== 'undefined') {
		const saved = localStorage.getItem(STORAGE_KEY);
		if (saved === 'dark' || saved === 'light') return saved;
	}
	if (typeof window !== 'undefined' && window.matchMedia('(prefers-color-scheme: dark)').matches) {
		return 'dark';
	}
	return 'light';
}

export const theme = writable(getInitialTheme());

export function toggleTheme() {
	theme.update(t => t === 'dark' ? 'light' : 'dark');
}

export function setTheme(t) {
	if (t === 'dark' || t === 'light') {
		theme.set(t);
	}
}

// Apply theme class to document
if (typeof document !== 'undefined') {
	theme.subscribe(t => {
		document.documentElement.setAttribute('data-theme', t);
		try { localStorage.setItem(STORAGE_KEY, t); } catch {}
	});
}
