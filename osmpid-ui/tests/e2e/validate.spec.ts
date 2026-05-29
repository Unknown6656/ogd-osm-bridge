import { test, expect, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

/**
 * Mock the GET /validate endpoint to deterministic responses so we can
 * exercise every one of the five SPECS §5 outcomes without needing a
 * running backend.
 */
async function mockValidate(page: Page, body: Record<string, unknown>, status = 200) {
  // Match API requests only (any host:port path that ends in /validate?...)
  // and not e.g. a future /validate SvelteKit route.
  await page.route(/\/validate\?/, async (route) => {
    await route.fulfill({
      status,
      contentType: 'application/json',
      body: JSON.stringify(body)
    });
  });
}

async function submit(page: Page, id: string) {
  await page.getByTestId('osmpid-input').fill(id);
  await page.getByTestId('validate-submit').click();
}

test.describe('Validate page — all five status states', () => {
  test('unchanged shows green badge and OpenStreetMap link', async ({ page }) => {
    await mockValidate(page, {
      status: 'unchanged',
      persistent_id: 'node/2641352539@7;2026-03-12T10:15:00Z?amenity',
      element_type: 'node',
      element_id: 2641352539,
      version: 7,
      latest_child_timestamp: '2026-03-12T10:15:00Z'
    });

    await page.goto('/');
    await submit(page, 'node/2641352539@7;2026-03-12T10:15:00Z?amenity');

    await expect(page.getByTestId('status-badge')).toHaveAttribute('data-status', 'unchanged');
    const link = page.getByTestId('osm-link');
    await expect(link).toBeVisible();
    await expect(link).toHaveAttribute(
      'href',
      'https://www.openstreetmap.org/node/2641352539'
    );
  });

  test('changed shows amber badge, old vs new diff, and reason chips', async ({ page }) => {
    await mockValidate(page, {
      status: 'changed',
      persistent_id: 'node/2641352539@8;2026-03-28T14:22:00Z?amenity',
      element_type: 'node',
      element_id: 2641352539,
      version: 8,
      latest_child_timestamp: '2026-03-28T14:22:00Z',
      changed_reason: {
        version_changed: true,
        child_changed: true,
        tag_changed: true
      }
    });

    await page.goto('/');
    await submit(page, 'node/2641352539@7;2026-03-12T10:15:00Z?amenity');

    await expect(page.getByTestId('status-badge')).toHaveAttribute('data-status', 'changed');
    await expect(page.getByTestId('old-pid')).toContainText('@7');
    await expect(page.getByTestId('new-pid')).toContainText('@8');
    await expect(page.getByTestId('reason-version_changed')).toBeVisible();
    await expect(page.getByTestId('reason-child_changed')).toBeVisible();
    await expect(page.getByTestId('reason-tag_changed')).toBeVisible();
  });

  test('deleted shows red badge with element ref', async ({ page }) => {
    await mockValidate(page, {
      status: 'deleted',
      element_type: 'node',
      element_id: 2641352539
    });

    await page.goto('/');
    await submit(page, 'node/2641352539@7');

    await expect(page.getByTestId('status-badge')).toHaveAttribute('data-status', 'deleted');
    await expect(page.getByTestId('validation-result')).toContainText('node/2641352539');
  });

  test('unknown shows red badge', async ({ page }) => {
    await mockValidate(page, { status: 'unknown' });

    await page.goto('/');
    await submit(page, 'node/999999999999@1');

    await expect(page.getByTestId('status-badge')).toHaveAttribute('data-status', 'unknown');
  });

  test('malformed (422) shows gray badge', async ({ page }) => {
    await mockValidate(page, { status: 'malformed' }, 422);

    await page.goto('/');
    await submit(page, 'not-an-osmpid');

    await expect(page.getByTestId('status-badge')).toHaveAttribute('data-status', 'malformed');
  });
});

test('Validate page has no axe-core accessibility violations', async ({ page }) => {
  await mockValidate(page, {
    status: 'unchanged',
    persistent_id: 'node/2641352539@7',
    element_type: 'node',
    element_id: 2641352539,
    version: 7
  });
  await page.goto('/');
  await submit(page, 'node/2641352539@7');
  await page.getByTestId('validation-result').waitFor();

  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa'])
    .analyze();

  expect(results.violations, JSON.stringify(results.violations, null, 2)).toEqual([]);
});
