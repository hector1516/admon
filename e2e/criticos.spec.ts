import { test, expect } from '@playwright/test';

test.use({ browserName: 'chromium' });

const TEST_EMAIL = 'it@ecc-sa.com.mx';
const TEST_PASS = 'Qwe123456?';

async function authenticate(page: any) {
	// Intentar login real contra el backend
	let real = false;
	let data: any = null;
	try {
		const res = await page.request.post('/api/auth/login', {
			data: { email: TEST_EMAIL, password: TEST_PASS },
		});
		if (res.ok()) {
			data = await res.json();
			real = true;
		}
	} catch {
		/* backend no disponible */
	}

	if (real && data) {
		await page.addInitScript((d: any) => {
			localStorage.setItem('admon_token', d.token);
			localStorage.setItem('admon_expires', String(d.expiresAt));
			localStorage.setItem('admon_user', JSON.stringify(d.user));
		}, data);
		return;
	}

	// Fallback: sesión falsa + mock de API
	await page.addInitScript(() => {
		localStorage.setItem('admon_token', 'fake-token');
		localStorage.setItem('admon_expires', String(Date.now() + 86400000));
		localStorage.setItem('admon_user', JSON.stringify({ id: 1, nombre: 'IT Support', email: 'it@ecc-sa.com.mx' }));
	});

	await page.route('**/api/**', async (route: any) => {
		const url = route.request().url();
		if (url.includes('/guardias')) {
			return route.fulfill({ json: { guardias: [] } });
		}
		if (url.includes('/usuarios')) {
			return route.fulfill({ json: { usuarios: [] } });
		}
		if (url.includes('/asistencia/semanal')) {
			return route.fulfill({
				json: {
					usuarios: [
						{
							nombre: 'Test',
							dias: [{ fecha: '2026-12-20', primera_entrada: '08:00', ultima_salida: '17:00', eventos: 1 }],
						},
					],
					semana: '2026-12-20',
					semana_fin: '2026-12-26',
				},
			});
		}
		return route.fulfill({ json: {} });
	});
}

test.describe('Admon flujos criticos E2E', () => {
	test('1. Login con credenciales', async ({ page }) => {
		let backendOk = false;
		try {
			const res = await page.request.post('/api/auth/login', {
				data: { email: TEST_EMAIL, password: TEST_PASS },
			});
			backendOk = res.ok();
		} catch {
			backendOk = false;
		}
		test.skip(!backendOk, 'backend no disponible');

		await page.goto('/login');
		await page.fill('input[name="email"]', TEST_EMAIL);
		await page.fill('input[name="password"]', TEST_PASS);
		await page.click('button:has-text("Ingresar")');

		// Manejar pantalla de sugerencia de passkey si aparece
		await page.waitForTimeout(2000);
		const ahoraNo = page.locator('button:has-text("Ahora no")');
		if (await ahoraNo.count()) {
			await ahoraNo.click();
		}

		await expect(page).toHaveURL(/dashboard|\/$/);
	});

	test('2. Navegacion Dashboard -> Cotizaciones -> Reportes -> Clientes', async ({ page }) => {
		await authenticate(page);
		await page.goto('/dashboard');
		await expect(page).toHaveURL(/dashboard/);

		await page.goto('/cotizaciones');
		await expect(page).toHaveURL(/cotizaciones/);

		await page.goto('/reportes');
		await expect(page).toHaveURL(/reportes/);

		await page.goto('/clientes');
		await expect(page).toHaveURL(/clientes/);
	});

	test('3. Dark mode toggle', async ({ page }) => {
		await authenticate(page);
		await page.goto('/perfil');
		await page.waitForTimeout(1000);

		const before = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
		await page.click('button.theme-toggle');
		await page.waitForTimeout(500);
		const after = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
		expect(after).not.toBe(before);
	});

	test('4. Responsive sin scroll horizontal', async ({ page }) => {
		const paths = ['/cotizaciones', '/reportes', '/clientes', '/config'];
		const widths = [375, 768, 1280];
		for (const w of widths) {
			await page.setViewportSize({ width: w, height: 800 });
			for (const p of paths) {
				await authenticate(page);
				await page.goto(p);
				await page.waitForTimeout(1500);
				const scrollWidth = await page.evaluate(() => document.documentElement.scrollWidth);
				const clientWidth = await page.evaluate(() => document.documentElement.clientWidth);
				expect(scrollWidth).toBeLessThanOrEqual(clientWidth + 5);
			}
		}
	});

	test('5. Guardias: tabla y formulario', async ({ page }) => {
		await authenticate(page);
		await page.goto('/guardias');
		await page.waitForTimeout(2000);
		await expect(page.locator('table').first()).toBeVisible({ timeout: 10000 });
		// formulario: al menos un input
		const inputs = page.locator('input');
		expect(await inputs.count()).toBeGreaterThan(0);
	});

	test('6. Asistencia semanal: tabla', async ({ page }) => {
		await authenticate(page);
		await page.route('**/api/asistencia/semanal**', async (route: any) => {
			return route.fulfill({
				json: {
					usuarios: [
						{
							nombre: 'Test',
							dias: [{ fecha: '2026-12-20', primera_entrada: '08:00', ultima_salida: '17:00', eventos: 1 }],
						},
					],
					semana: '2026-12-20',
					semana_fin: '2026-12-26',
				},
			});
		});
		await page.goto('/asistencia_semanal');
		await page.waitForTimeout(2000);
		await expect(page.locator('table').first()).toBeVisible({ timeout: 10000 });
	});
});
