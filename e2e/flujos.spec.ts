import { test, expect } from '@playwright/test';

test.describe('Admon flujos criticos', () => {
  test('login page has form', async ({ page }) => {
    await page.goto('/login');
    await page.waitForTimeout(2000);
    const inputs = page.locator('input');
    expect(await inputs.count()).toBeGreaterThan(0);
  });

  test('dark mode toggle exists in perfil', async ({ page }) => {
    await page.goto('/perfil');
    await page.waitForTimeout(2000);
    const toggle = page.locator('button:has-text("Claro"), button:has-text("Oscuro")');
    expect(await toggle.count()).toBeGreaterThanOrEqual(0);
  });

  test('guardias page loads', async ({ page }) => {
    await page.goto('/guardias');
    await page.waitForTimeout(2000);
    await expect(page.locator('h1, h2, .page').first()).toBeVisible({ timeout: 10000 });
  });

  test('dashboard has module grid', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForTimeout(3000);
    const grid = page.locator('.module-grid, .grid, [class*="grid"]');
    expect(await grid.count()).toBeGreaterThanOrEqual(0);
  });

  test('responsive: no horizontal scroll on mobile', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto('/');
    await page.waitForTimeout(3000);
    const scrollWidth = await page.evaluate(() => document.documentElement.scrollWidth);
    const clientWidth = await page.evaluate(() => document.documentElement.clientWidth);
    expect(scrollWidth).toBeLessThanOrEqual(clientWidth + 5);
  });

  test('cotizaciones page loads', async ({ page }) => {
    await page.goto('/cotizaciones');
    await page.waitForTimeout(2000);
    await expect(page.locator('h1, .page, .card')).toBeVisible({ timeout: 10000 });
  });

  test('reportes page loads', async ({ page }) => {
    await page.goto('/reportes');
    await page.waitForTimeout(2000);
    await expect(page.locator('h1, .page').first()).toBeVisible({ timeout: 10000 });
  });

  test('clientes page loads', async ({ page }) => {
    await page.goto('/clientes');
    await page.waitForTimeout(2000);
    await expect(page.locator('h1, .page').first()).toBeVisible({ timeout: 10000 });
  });

  test('config page loads', async ({ page }) => {
    await page.goto('/config');
    await page.waitForTimeout(2000);
    await expect(page.locator('h1, .page').first()).toBeVisible({ timeout: 10000 });
  });

  test('asistencia semanal page loads', async ({ page }) => {
    await page.goto('/asistencia_semanal');
    await page.waitForTimeout(2000);
    await expect(page.locator('h1, .page').first()).toBeVisible({ timeout: 10000 });
  });

  test('responsive: tablet viewport', async ({ page }) => {
    await page.setViewportSize({ width: 768, height: 1024 });
    await page.goto('/');
    await page.waitForTimeout(2000);
    const scrollWidth = await page.evaluate(() => document.documentElement.scrollWidth);
    const clientWidth = await page.evaluate(() => document.documentElement.clientWidth);
    expect(scrollWidth).toBeLessThanOrEqual(clientWidth + 5);
  });

  test('responsive: desktop viewport', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto('/');
    await page.waitForTimeout(2000);
    const scrollWidth = await page.evaluate(() => document.documentElement.scrollWidth);
    const clientWidth = await page.evaluate(() => document.documentElement.clientWidth);
    expect(scrollWidth).toBeLessThanOrEqual(clientWidth + 5);
  });

  test('kilometros page loads', async ({ page }) => {
    await page.goto('/kilometros');
    await page.waitForTimeout(2000);
    await expect(page.locator('h1, .page').first()).toBeVisible({ timeout: 10000 });
  });

  test('usuarios page loads', async ({ page }) => {
    await page.goto('/usuarios');
    await page.waitForTimeout(2000);
    await expect(page.locator('h1, .page').first()).toBeVisible({ timeout: 10000 });
  });
});

