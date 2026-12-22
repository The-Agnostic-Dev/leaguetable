import { test, expect } from '@playwright/test';

test(`Done when 1: The discipline page must show a player's yellow‑card total equal to the number of Card entries recorded for that player across all saved fixtures.`, async ({ page }) => {
  await page.goto('/accounts/login/');
  await page.locator('#id_username').fill('secretary');
  await page.locator('#id_password').fill('leaguetable2026');
  await page.getByRole('button', { name: 'Log in' }).click();

  const letters = Date.now().toString().split('').map(d => String.fromCharCode(65 + Number(d))).join('');
  const playerName = `QA One ${letters}`;
  const teamName = 'Yaba Ballers';
  const shortName = 'YAB';

  await page.goto('/teams/');
  await page.locator('li.card', { hasText: teamName }).getByRole('link', { name: teamName }).click();
  await page.getByRole('link', { name: 'Add player' }).click();
  await page.getByLabel('Full name').fill(playerName);
  await page.getByLabel('Shirt number').fill('87');
  await page.getByLabel('Position').selectOption('MF');
  await page.getByRole('button', { name: 'Add player' }).click();
  await expect(page.getByRole('heading', { name: teamName })).toBeVisible();

  await page.goto('/fixtures/?matchday=7');
  await page.locator('li.fixture', { hasText: teamName }).first().locator('a.score').click();
  await page.getByRole('link', { name: 'Enter result' }).click();
  await page.locator('#id_home_goals').fill('2');
  await page.locator('#id_away_goals').fill('1');
  await page.getByRole('button', { name: 'Add card' }).click();
  const cardRow = page.locator('#cards-rows .event-row').last();
  await cardRow.locator('select').nth(0).selectOption({ label: `${playerName} (${shortName})` });
  await cardRow.locator('select').nth(1).selectOption({ label: 'Yellow' });
  await cardRow.locator('input[type=number]').fill('25');
  await page.getByRole('button', { name: 'Save result' }).click();
  await expect(page.locator('.messages li')).toContainText('Result saved');

  await expect(page.locator('[data-testid=cards] li', { hasText: playerName })).toHaveCount(1);
  await page.goto('/discipline/');
  const row = page.locator('table[data-testid=discipline] tbody tr', { hasText: playerName });
  await expect(row).toHaveCount(1);
  await expect(row.locator('td.yellows')).toHaveText('1');
});

test(`Done when 2: When a fixture result is edited or corrected, any previously recorded Card entries for that fixture are replaced, not duplicated.`, async ({ page }) => {
  await page.goto('/accounts/login/');
  await page.locator('#id_username').fill('secretary');
  await page.locator('#id_password').fill('leaguetable2026');
  await page.getByRole('button', { name: 'Log in' }).click();

  const letters = Date.now().toString().split('').map(d => String.fromCharCode(65 + Number(d))).join('');
  const playerName = `QA Two ${letters}`;
  const teamName = 'Lekki Lions';
  const shortName = 'LEK';

  await page.goto('/teams/');
  await page.locator('li.card', { hasText: teamName }).getByRole('link', { name: teamName }).click();
  await page.getByRole('link', { name: 'Add player' }).click();
  await page.getByLabel('Full name').fill(playerName);
  await page.getByLabel('Shirt number').fill('88');
  await page.getByLabel('Position').selectOption('MF');
  await page.getByRole('button', { name: 'Add player' }).click();
  await expect(page.getByRole('heading', { name: teamName })).toBeVisible();

  await page.goto('/fixtures/?matchday=8');
  await page.locator('li.fixture', { hasText: teamName }).first().locator('a.score').click();
  await page.getByRole('link', { name: 'Enter result' }).click();
  await page.locator('#id_home_goals').fill('2');
  await page.locator('#id_away_goals').fill('1');
  await page.getByRole('button', { name: 'Add card' }).click();
  const cardRow = page.locator('#cards-rows .event-row').last();
  await cardRow.locator('select').nth(0).selectOption({ label: `${playerName} (${shortName})` });
  await cardRow.locator('select').nth(1).selectOption({ label: 'Yellow' });
  await cardRow.locator('input[type=number]').fill('25');
  await page.getByRole('button', { name: 'Save result' }).click();
  await expect(page.locator('.messages li')).toContainText('Result saved');

  await page.getByRole('link', { name: 'Edit result' }).click();
  await expect(page.locator('#cards-rows .event-row')).toHaveCount(1);
  const editCardRow = page.locator('#cards-rows .event-row').first();
  await editCardRow.locator('select').nth(0).selectOption({ label: `${playerName} (${shortName})` });
  await editCardRow.locator('select').nth(1).selectOption({ label: 'Yellow' });
  await editCardRow.locator('input[type=number]').fill('25');
  await page.locator('#id_home_goals').fill('3');
  await page.getByRole('button', { name: 'Save result' }).click();
  await expect(page.locator('.messages li')).toContainText('Result saved');

  await expect(page.locator('[data-testid=cards] li', { hasText: playerName })).toHaveCount(1);
  await page.goto('/discipline/');
  const row = page.locator('table[data-testid=discipline] tbody tr', { hasText: playerName });
  await expect(row).toHaveCount(1);
  await expect(row.locator('td.yellows')).toHaveText('1');
});

test(`Done when 3: No new yellow‑card entries are created unless a result (including cards) is entered for a fixture involving the player.`, async ({ page }) => {
  await page.goto('/accounts/login/');
  await page.locator('#id_username').fill('secretary');
  await page.locator('#id_password').fill('leaguetable2026');
  await page.getByRole('button', { name: 'Log in' }).click();

  const letters = Date.now().toString().split('').map(d => String.fromCharCode(65 + Number(d))).join('');
  const playerName = `QA Three ${letters}`;
  const teamName = 'Surulere United';

  await page.goto('/teams/');
  await page.locator('li.card', { hasText: teamName }).getByRole('link', { name: teamName }).click();
  await page.getByRole('link', { name: 'Add player' }).click();
  await page.getByLabel('Full name').fill(playerName);
  await page.getByLabel('Shirt number').fill('89');
  await page.getByLabel('Position').selectOption('MF');
  await page.getByRole('button', { name: 'Add player' }).click();
  await expect(page.getByRole('heading', { name: teamName })).toBeVisible();

  await page.goto('/discipline/');
  await expect(page.locator('table[data-testid=discipline] tbody tr', { hasText: playerName })).toHaveCount(0);

  await page.goto('/fixtures/?matchday=9');
  await page.locator('li.fixture', { hasText: teamName }).first().locator('a.score').click();
  await page.getByRole('link', { name: 'Enter result' }).click();
  await page.locator('#id_home_goals').fill('1');
  await page.locator('#id_away_goals').fill('0');
  await page.getByRole('button', { name: 'Save result' }).click();
  await expect(page.locator('.messages li')).toContainText('Result saved');

  await page.goto('/discipline/');
  await expect(page.locator('table[data-testid=discipline] tbody tr', { hasText: playerName })).toHaveCount(0);
});
