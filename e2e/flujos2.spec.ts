import { test, expect } from '@playwright/test';

test.use({ browserName: 'chromium' });

test.describe('Admon flujos2', () => {
  test('dark mode toggle cambia el tema', async ({ page }) => {
    await page.addInitScript(() => {
      localStorage.setItem('admon_token', 'fake-token');
      localStorage.setItem('admon_expires', String(Date.now() + 86400000));
      localStorage.setItem('admon_user', JSON.stringify({ nombre: 'Test' }));
    });
    await page.goto('/perfil');
    await page.waitForTimeout(2000);
    const before = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
    const toggle = page.locator('button.theme-toggle');
    await expect(toggle).toBeVisible({ timeout: 10000 });
    await toggle.click();
    await page.waitForTimeout(500);
    const after = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
    expect(after).not.toBe(before);
  });

  const authInit = async (page) => {
    await page.addInitScript(() => {
      localStorage.setItem('admon_token', 'fake-token');
      localStorage.setItem('admon_expires', String(Date.now() + 86400000));
      localStorage.setItem('admon_user', JSON.stringify({ nombre: 'Test' }));
    });
  };

  test('guardias muestra tabla', async ({ page }) => {
    await authInit(page);
    await page.goto('/guardias');
    await page.waitForTimeout(3000);
    await expect(page.locator('table.tabla')).toBeVisible({ timeout: 10000 });
  });

  test('asistencia semanal carga', async ({ page }) => {
    await authInit(page);
    await page.goto('/asistencia_semanal');
    await page.waitForTimeout(3000);
    await expect(page.locator('h1, .page').first()).toBeVisible({ timeout: 10000 });
  });

  for (const ruta of ['/cotizaciones', '/reportes', '/clientes']) {
    test(`sin scroll horizontal en movil: ${ruta}`, async ({ page }) => {
      await authInit(page);
      await page.setViewportSize({ width: 375, height: 812 });
      await page.goto(ruta);
      await page.waitForTimeout(3000);
      const scrollWidth = await page.evaluate(() => document.documentElement.scrollWidth);
      const clientWidth = await page.evaluate(() => document.documentElement.clientWidth);
      expect(scrollWidth).toBeLessThanOrEqual(clientWidth + 5);
    });
  }

  test('header/banner visible', async ({ page }) => {
    await page.addInitScript(() => {
      localStorage.setItem('admon_token', 'fake-token');
      localStorage.setItem('admon_expires', String(Date.now() + 86400000));
      localStorage.setItem('admon_user', JSON.stringify({ nombre: 'Test' }));
    });
    await page.goto('/');
    await page.waitForTimeout(4000);
    await expect(page.locator('header.sync-header, .sync-header').first()).toBeVisible({ timeout: 15000 });
  });
});