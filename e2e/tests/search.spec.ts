import { expect, test } from '@playwright/test';

// A model answer for exercise 2 (qa/02-from-requirement-to-test.md): test cases 1 and 4.
test('search finds a book by part of its title, in small letters', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Search by title or author').fill('soup');
  await page.getByRole('button', { name: 'Search' }).click();

  const books = page.getByRole('list', { name: 'Books' }).getByRole('listitem');
  await expect(books).toHaveCount(1);
  await expect(books).toContainText('Soup for a Rainy Tuesday');
});

test('search says so when nothing matches', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Search by title or author').fill('submarine');
  await page.getByRole('button', { name: 'Search' }).click();

  await expect(page.getByText('No books match your search.')).toBeVisible();
  await expect(page.getByRole('list', { name: 'Books' })).toHaveCount(0);
});
