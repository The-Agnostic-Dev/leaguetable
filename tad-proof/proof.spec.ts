import { test, expect } from '@playwright/test';

test('Done when 1: When a fixture is scheduled for 00:30 on Saturday, the fixtures list groups it under the Saturday heading, not Friday.', async ({ page }) => {
  await page.goto('/accounts/login/');
  await page.locator('#id_username').fill('secretary');
  await page.locator('#id_password').fill('leaguetable2026');
  await page.getByRole('button', { name: 'Log in' }).click();
  await page.goto('/fixtures/');
  await page.locator('li.fixture a.score').first().click();
  await page.getByRole('link', { name: 'Reschedule' }).click();
  const kickoff = page.locator('input[name="kickoff"]');
  const value = await kickoff.inputValue();
  const datePart = value.split('T')[0];
  const [y, m, d] = datePart.split('-').map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d + 1));
  const sat = dt.toISOString().slice(0, 10);
  await kickoff.fill(`${sat}T00:30`);
  await page.getByRole('button', { name: 'Save fixture' }).click();
  const homeTeam = await page.locator('.scoreline a').nth(0).innerText();
  const awayTeam = await page.locator('.scoreline a').nth(1).innerText();
  await page.goto('/fixtures/');
  const section = page.locator('section.day', { hasText: homeTeam });
  await expect(section.locator('h2')).toContainText('Saturday');
  await expect(section.locator('h2')).not.toContainText('Friday');
  await expect(section.locator('li.fixture', { hasText: homeTeam })).toContainText(awayTeam);
});

test('Done when 2: The fixture detail page displays the day name "Saturday" matching the scheduled datetime.', async ({ page }) => {
  await page.goto('/accounts/login/');
  await page.locator('#id_username').fill('secretary');
  await page.locator('#id_password').fill('leaguetable2026');
  await page.getByRole('button', { name: 'Log in' }).click();
  await page.goto('/fixtures/');
  await page.locator('li.fixture a.score').first().click();
  await page.getByRole('link', { name: 'Reschedule' }).click();
  const kickoff = page.locator('input[name="kickoff"]');
  const value = await kickoff.inputValue();
  const datePart = value.split('T')[0];
  const [y, m, d] = datePart.split('-').map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d + 1));
  const sat = dt.toISOString().slice(0, 10);
  await kickoff.fill(`${sat}T00:30`);
  await page.getByRole('button', { name: 'Save fixture' }).click();
  await expect(page.locator('.match-date')).toContainText('Saturday');
  await expect(page.locator('.match-date')).not.toContainText('Friday');
  await expect(page.locator('.match-time')).toContainText('00:30');
});

test('Done when 3: The team page (e.g., Yaba Ballers) shows the fixture with the correct day "Saturday".', async ({ page }) => {
  await page.goto('/accounts/login/');
  await page.locator('#id_username').fill('secretary');
  await page.locator('#id_password').fill('leaguetable2026');
  await page.getByRole('button', { name: 'Log in' }).click();
  await page.goto('/fixtures/');
  await page.locator('li.fixture a.score').first().click();
  await page.getByRole('link', { name: 'Reschedule' }).click();
  const kickoff = page.locator('input[name="kickoff"]');
  const value = await kickoff.inputValue();
  const datePart = value.split('T')[0];
  const [y, m, d] = datePart.split('-').map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d + 1));
  const sat = dt.toISOString().slice(0, 10);
  await kickoff.fill(`${sat}T00:30`);
  await page.getByRole('button', { name: 'Save fixture' }).click();
  const awayTeam = await page.locator('.scoreline a').nth(1).innerText();
  await page.locator('.scoreline a').first().click();
  await expect(page.locator('.next-fixture')).toContainText(awayTeam);
  await expect(page.locator('.next-date')).toContainText('Saturday');
});

test('Done when 4: Other fixtures retain their existing correct day headings and details.', async ({ page }) => {
  await page.goto('/fixtures?matchday=6');
  await expect(page.locator('section.day h2')).toHaveCount(1);
  await expect(page.locator('section.day h2')).toContainText('Friday');
  await page.locator('li.fixture a.score').first().click();
  await expect(page.locator('.match-date')).toContainText('Friday');
});
