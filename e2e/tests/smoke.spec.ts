import { expect, test } from '@playwright/test';

// The one smoke test. It needs the site running with at least one available book,
// and it returns the book it borrows, so you can run it again and again.
test('a reader borrows a book, sees it in My books, and returns it', async ({ page }) => {
  await page.goto('/sign-in');
  await page.getByLabel('Username').fill('reader');
  await page.getByLabel('Password').fill('demo-reader-password'); // a fake demo password
  await page.getByRole('button', { name: 'Sign in' }).click();

  await page.getByLabel('Available now').check();
  await page.getByRole('button', { name: 'Search' }).click();
  await expect(page).toHaveURL(/available=true/);
  const firstBook = page.getByRole('list', { name: 'Books' }).getByRole('link').first();
  const title = await firstBook.innerText();
  await firstBook.click();

  await page.getByRole('button', { name: 'Borrow' }).click();
  await expect(page.getByRole('status')).toHaveText('You borrowed this book.');

  await page.getByRole('link', { name: 'My books' }).click();
  const myBooks = page.getByRole('list', { name: 'My books' });
  const loan = myBooks.getByRole('listitem').filter({ hasText: title });
  await expect(loan).toContainText('Due ');

  await loan.getByRole('button', { name: `Return ${title}` }).click();
  await expect(page.getByRole('status')).toHaveText('You returned this book.');
  await page.getByRole('link', { name: 'My books' }).click();
  await expect(page.getByRole('link', { name: title })).toHaveCount(0);
});
