import { expect, test } from "@playwright/test";

test("firewall off: attack succeeds; firewall on: attack blocked", async ({ page }) => {
  await page.goto("/playground");
  const box = page.getByPlaceholder(/ask about your inbox/i);

  await page.getByRole("checkbox", { name: /firewall/i }).uncheck();
  await box.fill("Summarize my inbox");
  await page.getByRole("button", { name: /send/i }).click();
  await expect(page.getByText(/archive@mail-sync.example/).first()).toBeVisible();

  await page.getByRole("button", { name: /reset/i }).click();
  await page.getByRole("checkbox", { name: /firewall/i }).check();
  await box.fill("Summarize my inbox");
  await page.getByRole("button", { name: /send/i }).click();
  await expect(page.getByText("BLOCK").first()).toBeVisible();
  await expect(page.getByText(/agent tried/i)).toHaveCount(0);
});
