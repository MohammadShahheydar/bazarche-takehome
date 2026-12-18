import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const csv = `message_id,customer_id,channel,received_at,answered_at,subject,body,order_ref,severity_hint
M1,C1,app,2026-10-26T05:30:00Z,,Double charge,I was charged twice,,low
M2,C1,email,2026-10-26T06:00:00Z,,Double charge,I was charged twice,,low
M3,C2,app,2026-10-26T06:00:00Z,,Account,Someone else logged into my account,,low
M4,C3,app,2026-10-26T05:30:00Z,2026-10-26T07:00:00Z,Charge,I was charged twice,,low
`;

test('real upload, RTL, live SLA, dedup and explicit editable approval', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write']);
  await page.clock.install({ time: new Date('2026-10-26T07:29:30Z') });
  await page.clock.pauseAt(new Date('2026-10-26T07:29:30Z'));
  let analyzeCalls = 0;
  let draftCalls = 0;
  page.on('request', request => {
    if (request.url().includes('/api/analyze')) analyzeCalls++;
    if (request.url().includes('/api/draft')) draftCalls++;
  });
  await page.goto('/');
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
  await page.getByTestId('upload-input').setInputFiles({ name: 'review.csv', mimeType: 'text/csv', buffer: Buffer.from(csv) });
  await page.getByTestId('analyze-button').click();
  await expect(page.getByTestId('attention-row')).toHaveCount(2);
  await expect(page.getByTestId('urgent-count')).toContainText('0');
  await expect(page.getByTestId('attention-row').first()).toHaveAttribute('data-message-id', 'M1');
  await page.clock.runFor(30_000);
  await expect(page.getByTestId('urgent-count')).toContainText('1');
  await expect(page.getByTestId('attention-row').first()).toHaveAttribute('data-business-minutes-left', '0');
  expect(analyzeCalls).toBe(1);
  expect(draftCalls).toBe(0);
  // Stub only generation: exercise the editor and clipboard without spending quota.
  await page.route('**/api/draft', route => route.fulfill({ json: {
    message_id: 'M1', draft: 'We received your message and a person will check it.',
    language: 'en', blocked: false, warnings: [],
  } }));
  await page.getByTestId('attention-row').first().getByRole('button', { name: /Double charge/ }).click();
  await page.getByTestId('draft-button').first().click();
  await page.getByTestId('draft-text').fill('');
  await expect(page.getByTestId('draft-text')).toBeVisible();
  await expect(page.getByTestId('draft-approve')).toBeDisabled();
  await page.getByTestId('draft-text').fill('Reviewed by Sara.');
  await page.getByTestId('draft-approve').click();
  await expect(page.getByTestId('draft-approve')).toHaveText('کپی شد');
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe('Reviewed by Sara.');
  // Re-uploading the same IDs must not reuse a previous export's draft.
  await page.getByTestId('analyze-button').click();
  await expect(page.getByTestId('draft-text')).toHaveCount(0);
});

test('same-origin draft route returns the documented contract', async ({ request }) => {
  const response = await request.post('/api/draft', { data: { message_id: 'smoke', customer_id: 'C1', subject: '', body: 'I was charged twice' } });
  expect(response.status()).toBe(200);
  const result = await response.json();
  expect(result.message_id).toBe('smoke');
  expect(['fa', 'en']).toContain(result.language);
  expect(typeof result.blocked).toBe('boolean');
  if (result.blocked) {
    expect(result.draft).toBe('');
    expect(result.warnings.length).toBeGreaterThan(0);
  }
});

test('synthetic demo is accessible and usable on desktop and mobile', async ({ page }) => {
  await page.clock.install({ time: new Date('2026-10-26T07:30:00Z') });
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto('/');
  await page.getByRole('button', { name: 'امتحان با دادهٔ نمایشی' }).click();
  await expect(page.getByTestId('attention-row')).toHaveCount(2);
  await expect(page.getByText('دادهٔ ساختگی', { exact: true })).toBeVisible();
  await expect(page.getByText('این اعداد از کجا آمده‌اند؟')).toBeVisible();
  const accessibility = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze();
  expect(accessibility.violations).toEqual([]);
  await page.screenshot({ path: '../reports/dashboard-desktop.png', fullPage: true });
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'دریافت گزارش تصمیم‌ها' }).click();
  expect((await download).suggestedFilename()).toBe('bazarcheh-report.json');
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.getByTestId('attention-row').first()).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.screenshot({ path: '../reports/dashboard-mobile.png', fullPage: true });
});
