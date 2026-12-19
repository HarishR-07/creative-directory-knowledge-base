import { expect, test } from "@playwright/test";

for (const viewport of [{ width: 1440, height: 900 }, { width: 390, height: 844 }]) {
  test(`unapproved knowledge is labelled at ${viewport.width}px`, async ({ page }) => {
    const username = process.env.M20_TEST_ADMIN_USERNAME;
    const password = process.env.M20_TEST_ADMIN_PASSWORD;
    if (!username || !password) throw new Error("Disposable test credentials are required.");
    await page.setViewportSize(viewport);
    await page.goto("/");
    await page.getByLabel("Administrator name").fill(username);
    await page.getByLabel("Password", { exact: true }).fill(password);
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
    await page.goto("/creative-intelligence");
    await page.getByLabel("Business category").fill("architecture");
    await page.getByLabel("Website purpose").fill("project enquiries");
    await page.getByLabel("Audience").fill("homeowners");
    await page.getByLabel("Business description").fill("Architecture studio portfolio");
    await page.getByRole("button", { name: "Evaluate creative direction" }).click();
    await expect(page.getByText(/M18\/M19 direction:/)).toBeVisible();
    await expect(page.getByText("No approved recommendation selected for this domain.").first()).toBeVisible();
    const size = await page.evaluate(() => ({
      viewport: document.documentElement.clientWidth,
      content: document.documentElement.scrollWidth,
    }));
    expect(size.content).toBeLessThanOrEqual(size.viewport + 1);
  });
}
