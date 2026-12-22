import { test, expect } from '@playwright/test';

async function signIn(page: any) {
  await page.goto('/accounts/login/');
  await page.getByLabel('Username').fill('referee');
  await page.getByLabel('Password').fill('leaguetable2026');
  await page.getByRole('button', { name: 'Log in' }).click();
  await expect(page.getByRole('button', { name: 'Log out' })).toBeVisible();
}

async function openYabaLekkiResultForm(page: any) {
  await page.goto('/fixtures');
  await page.locator('li.fixture', { hasText: 'Yaba Ballers' }).filter({ hasText: 'Lekki Lions' }).locator('a.score').click();
  await page.getByRole('link', { name: 'Enter result' }).click();
  await expect(page.getByRole('heading', { name: 'Enter result' })).toBeVisible();
}

test('Done when 1: When entering a match result, if a scorer is selected for a team whose goal count is zero, the system displays an error (e.g., "Scorer cannot be assigned when team has zero goals") and does not save the result.', async ({ page }) => {
  await signIn(page);
  await openYabaLekkiResultForm(page);
  await page.locator('#id_home_goals').fill('1');
  await page.locator('#id_away_goals').fill('0');
  await page.getByRole('button', { name: 'Add scorer' }).click();
  await page.locator('#goals-rows select').selectOption({ label: 'Femi Akinola (LEK)' });
  await page.locator('#goals-rows .event-row input[type=number]').fill('10');
  await page.getByRole('button', { name: 'Save result' }).click();
  await expect(page.getByText('A team cannot have more scorers than its own goals.', { exact: true })).toBeVisible();
  await expect(page.getByText(/Result saved/)).toHaveCount(0);
  await page.getByRole('link', { name: 'Cancel' }).click();
  await expect(page.getByTestId('score')).toHaveText('Scheduled');
});

test('Done when 2: The match page after a failed save shows no scorer listed for that team.', async ({ page }) => {
  await signIn(page);
  await openYabaLekkiResultForm(page);
  await page.locator('#id_home_goals').fill('1');
  await page.locator('#id_away_goals').fill('0');
  await page.getByRole('button', { name: 'Add scorer' }).click();
  await page.locator('#goals-rows select').selectOption({ label: 'Femi Akinola (LEK)' });
  await page.locator('#goals-rows .event-row input[type=number]').fill('10');
  await page.getByRole('button', { name: 'Save result' }).click();
  await expect(page.getByText('A team cannot have more scorers than its own goals.', { exact: true })).toBeVisible();
  await page.getByRole('link', { name: 'Cancel' }).click();
  await expect(page.getByTestId('score')).toHaveText('Scheduled');
  await expect(page.getByText('Femi Akinola')).toHaveCount(0);
});

test('Done when 3: The top‑scorers list does not include the player for that match when the team scored zero goals.', async ({ page }) => {
  await signIn(page);
  await openYabaLekkiResultForm(page);
  await page.locator('#id_home_goals').fill('1');
  await page.locator('#id_away_goals').fill('0');
  await page.getByRole('button', { name: 'Add scorer' }).click();
  await page.locator('#goals-rows select').selectOption({ label: 'Femi Akinola (LEK)' });
  await page.locator('#goals-rows .event-row input[type=number]').fill('10');
  await page.getByRole('button', { name: 'Save result' }).click();
  await expect(page.getByText('A team cannot have more scorers than its own goals.', { exact: true })).toBeVisible();
  await page.goto('/scorers');
  await expect(page.locator('#scorers tbody tr', { hasText: 'Femi Akinola' })).toHaveCount(0);
});

test('Done when 4: If the number of scorer entries for a team exceeds the number of goals entered for that team, the same validation error is shown and the save is prevented.', async ({ page }) => {
  await signIn(page);
  await openYabaLekkiResultForm(page);
  await page.locator('#id_home_goals').fill('1');
  await page.locator('#id_away_goals').fill('1');
  await page.getByRole('button', { name: 'Add scorer' }).click();
  await page.locator('#goals-rows select').nth(0).selectOption({ label: 'Emeka Okafor (YAB)' });
  await page.locator('#goals-rows .event-row input[type=number]').nth(0).fill('10');
  await page.getByRole('button', { name: 'Add scorer' }).click();
  await page.locator('#goals-rows select').nth(1).selectOption({ label: 'Tunde Bakare (YAB)' });
  await page.locator('#goals-rows .event-row input[type=number]').nth(1).fill('20');
  await page.getByRole('button', { name: 'Save result' }).click();
  await expect(page.getByText('A team cannot have more scorers than its own goals.', { exact: true })).toBeVisible();
  await expect(page.getByText(/Result saved/)).toHaveCount(0);
  await page.getByRole('link', { name: 'Cancel' }).click();
  await expect(page.getByTestId('score')).toHaveText('Scheduled');
});

test('Done when 5: The validation works for both home and away teams.', async ({ page }) => {
  await signIn(page);
  await openYabaLekkiResultForm(page);
  await page.locator('#id_home_goals').fill('0');
  await page.locator('#id_away_goals').fill('1');
  await page.getByRole('button', { name: 'Add scorer' }).click();
  await page.locator('#goals-rows select').selectOption({ label: 'Emeka Okafor (YAB)' });
  await page.locator('#goals-rows .event-row input[type=number]').fill('10');
  await page.getByRole('button', { name: 'Save result' }).click();
  await expect(page.getByText('A team cannot have more scorers than its own goals.', { exact: true })).toBeVisible();
  await page.locator('#id_home_goals').fill('1');
  await page.locator('#id_away_goals').fill('0');
  await page.locator('#goals-rows select').selectOption({ label: 'Femi Akinola (LEK)' });
  await page.getByRole('button', { name: 'Save result' }).click();
  await expect(page.getByText('A team cannot have more scorers than its own goals.', { exact: true })).toBeVisible();
  await expect(page.getByText(/Result saved/)).toHaveCount(0);
  await page.getByRole('link', { name: 'Cancel' }).click();
  await expect(page.getByTestId('score')).toHaveText('Scheduled');
});
