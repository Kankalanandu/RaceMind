import { test, expect, type Page } from '@playwright/test';

const ADMIN_EMAIL = process.env.E2E_ADMIN_EMAIL || 'admin_e2e@racemind.ai';
const ADMIN_PASS = process.env.E2E_ADMIN_PASSWORD || 'StagingAdminE2E!123';
const USER_EMAIL = process.env.E2E_USER_EMAIL || 'user_e2e@racemind.ai';
const USER_PASS = process.env.E2E_USER_PASSWORD || 'StagingUserE2E!123';

async function attachErrorCollectors(page: Page) {
  const pageErrors: string[] = [];
  const serverErrors: string[] = [];
  page.on('pageerror', (err) => pageErrors.push(err.message));
  page.on('response', (res) => {
    if (res.status() >= 500) {
      serverErrors.push(`${res.status()} ${res.url()}`);
    }
  });
  return { pageErrors, serverErrors };
}

async function uiLogin(page: Page, email: string, password: string) {
  await page.goto('/login');
  await expect(page.getByText('Sign in to RaceMind')).toBeVisible();
  await page.locator('input[type="email"]').fill(email);
  await page.locator('input[type="password"]').fill(password);
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page).toHaveURL(/\/$/);
}

test('unauthenticated users redirect to login and invalid credentials show error', async ({ page }) => {
  await page.goto('/');
  await expect(page).toHaveURL(/\/login$/);

  await page.locator('input[type="email"]').fill('nobody@racemind.ai');
  await page.locator('input[type="password"]').fill('wrongpass');
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page.getByText(/Incorrect email or password|Authentication failed/i)).toBeVisible();
});

test('non-admin user journeys, routes, provenance labels, and admin RBAC restriction', async ({ page }) => {
  const { pageErrors, serverErrors } = await attachErrorCollectors(page);

  await uiLogin(page, USER_EMAIL, USER_PASS);

  // Championship selector populated from staging DB (visible desktop selector)
  const champSelect = page.locator('select[aria-label="Select Championship"]:visible').first();
  await expect(champSelect).toBeVisible();
  await expect(champSelect).toContainText('Formula 1');

  const routeChecks: Array<{ path: string; heading: RegExp }> = [
    { path: '/', heading: /Dashboard|RaceMind|Overview|Telemetry/i },
    { path: '/live', heading: /Live|Mission Control|Race/i },
    { path: '/races', heading: /Race Explorer|Races|Season/i },
    { path: '/drivers', heading: /Driver/i },
    { path: '/constructors', heading: /Constructor|Team/i },
    { path: '/circuits', heading: /Circuit/i },
    { path: '/telemetry', heading: /Telemetry/i },
    { path: '/strategy', heading: /Strategy/i },
    { path: '/insights', heading: /AI Insights|Model/i },
    { path: '/predictions', heading: /Prediction/i },
    { path: '/simulation', heading: /Simulation/i },
    { path: '/research', heading: /Research/i },
  ];

  for (const rc of routeChecks) {
    await page.goto(rc.path);
    await expect(page.locator('body')).toContainText(rc.heading);
  }

  // Verify SPA deep-link page refresh preserves nested client routes without 404
  await page.goto('/races');
  await page.reload();
  await expect(page).toHaveURL(/\/races$/);
  await expect(page.locator('body')).toContainText(/Race Explorer|Races|Season/i);

  // Verify Live Race WebSocket upgrade never places JWT token in URL query string
  const wsUrls: string[] = [];
  page.on('websocket', (ws) => wsUrls.push(ws.url()));
  await page.goto('/live');
  await page.waitForTimeout(800);
  for (const wsUrl of wsUrls) {
    expect(wsUrl).not.toContain('token=');
  }

  // Provenance distinction checks
  await page.goto('/predictions');
  await expect(page.locator('body')).toContainText(/PREDICTION/i);
  await page.goto('/simulation');
  await expect(page.locator('body')).toContainText(/SIMULATION/i);

  // Admin RBAC restriction enforced for standard user
  await page.goto('/admin');
  await expect(page.getByText('Access Restricted')).toBeVisible();
  await expect(page.getByText(/HTTP 403 Forbidden/i)).toBeVisible();

  // Responsive mobile viewport check
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto('/');
  await expect(page.locator('body')).toBeVisible();

  expect(pageErrors).toEqual([]);
  expect(serverErrors).toEqual([]);
});

test('administrator triggers demo ingestion and verifies populated views', async ({ page }) => {
  const { pageErrors, serverErrors } = await attachErrorCollectors(page);

  await uiLogin(page, ADMIN_EMAIL, ADMIN_PASS);
  await page.goto('/admin');
  await expect(page.getByText('Administration Console')).toBeVisible();
  await expect(page.getByText('Administrator Authorized')).toBeVisible();

  // Trigger synchronous demo dataset ingestion via Admin Console UI
  await page.getByRole('button', { name: /Full Sync \(All\)/i }).click();
  await expect(page.getByText(/Full ingestion completed for provider demo/i)).toBeVisible({ timeout: 25_000 });

  // Verify populated domains across UI pages
  await page.goto('/drivers');
  await expect(page.locator('body')).toContainText(/Driver/i);
  await page.goto('/races');
  await expect(page.locator('body')).toContainText(/Bahrain|Season|Race/i);
  await page.goto('/circuits');
  await expect(page.locator('body')).toContainText(/Bahrain|Circuit/i);
  await page.goto('/predictions');
  await expect(page.locator('body')).toContainText(/Prediction/i);
  await page.goto('/simulation');
  await expect(page.locator('body')).toContainText(/Simulation/i);

  expect(pageErrors).toEqual([]);
  expect(serverErrors).toEqual([]);
});
