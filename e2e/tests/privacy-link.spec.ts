import { expect, test } from '@playwright/test';

// Episode 2, the first test. Without its last line it still passes when the page is
// missing. Try it with the planted bug `dead-link` (docs/BUGS.md).
test('the privacy link opens the privacy page', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('link', { name: 'Privacy' }).click();
  await expect(page).toHaveURL('/privacy');
  await expect(page.getByRole('heading', { name: 'Privacy' })).toBeVisible();
});
