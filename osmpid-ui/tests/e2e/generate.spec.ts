import { test, expect, type Page } from '@playwright/test';

async function mockGenerate(page: Page, body: Record<string, unknown>, status = 200) {
  // Match API requests only (any host:port path that ends in /generate?...) —
  // NOT the SvelteKit /generate page navigation, which would otherwise be
  // intercepted by a broad `**/generate*` glob.
  await page.route(/\/generate\?/, async (route) => {
    await route.fulfill({
      status,
      contentType: 'application/json',
      body: JSON.stringify(body)
    });
  });
}

test('generate page produces an OSMPID and shows a copy button', async ({ page }) => {
  await mockGenerate(page, {
    persistent_id: 'way/99887766@12;2026-03-10T08:00:00Z?amenity',
    element_type: 'way',
    element_id: 99887766,
    version: 12,
    latest_child_timestamp: '2026-03-10T08:00:00Z'
  });

  await page.goto('/generate');
  await page.getByTestId('type-select').selectOption('way');
  await page.getByTestId('id-input').fill('99887766');
  await page.getByTestId('tags-input').fill('amenity');
  await page.getByTestId('generate-submit').click();

  await expect(page.getByTestId('generated-pid')).toHaveText(
    'way/99887766@12;2026-03-10T08:00:00Z?amenity'
  );
  await expect(page.getByTestId('copy-button')).toBeVisible();
});

test('generate page surfaces 404 errors from the API', async ({ page }) => {
  await mockGenerate(
    page,
    { error: 'not_found', detail: 'Referenced OSM object does not exist.' },
    404
  );

  await page.goto('/generate');
  await page.getByTestId('id-input').fill('1');
  await page.getByTestId('generate-submit').click();

  await expect(page.getByTestId('error')).toContainText('not exist');
});
