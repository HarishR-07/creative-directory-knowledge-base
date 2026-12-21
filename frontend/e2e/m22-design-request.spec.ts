import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";

const username = process.env.M20_TEST_ADMIN_USERNAME;
const password = process.env.M20_TEST_ADMIN_PASSWORD;

async function signIn(page: import("@playwright/test").Page) {
  if (!username || !password) throw new Error("Disposable browser-test credentials were not provided.");
  await page.goto("/");
  await page.getByLabel("Administrator name").fill(username);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
}

for (const viewport of [
  { width: 1440, height: 900 }, { width: 1280, height: 800 }, { width: 768, height: 1024 },
  { width: 390, height: 844 }, { width: 360, height: 800 },
]) {
  test(`brief to selected blueprint and JSON export at ${viewport.width}px`, async ({ page }) => {
    const errors: string[] = [];
    const failedRequests: string[] = [];
    page.on("pageerror", error => errors.push(error.message));
    page.on("console", message => { if (message.type() === "error") errors.push(message.text()); });
    page.on("requestfailed", request => {
      const reason = request.failure()?.errorText ?? "failed";
      if (reason !== "net::ERR_ABORTED") failedRequests.push(`${request.url()}: ${reason}`);
    });
    page.on("response", response => {
      if (response.url().includes("/api/") && response.status() >= 400) {
        failedRequests.push(`${response.status()} ${response.url()}`);
      }
    });
    await signIn(page);
    await page.setViewportSize(viewport);
    await page.goto("/creative-intelligence");
    await page.getByLabel("Brand or project name").fill("Harbor Learning");
    await page.getByLabel("Business category").fill("education");
    await page.getByLabel("Website purpose").fill("enrolment and course discovery");
    await page.getByLabel("Audience").fill("adult learners and employers");
    await page.getByLabel("Brand personality").fill("clear, optimistic, trustworthy");
    await page.getByLabel("Business description").fill("An online learning provider with short professional courses and certificates.");
    await page.getByLabel("Functional requirements").fill("Course search, learning outcomes and accessible enquiry form");
    await page.getByLabel("Primary conversion").fill("Find a course");
    await page.getByRole("button", { name: "Evaluate creative direction" }).click();

    await expect(page.getByRole("heading", { name: "Design directions" })).toBeVisible();
    const choices = page.locator('input[name="selected-direction"]');
    await expect(choices).toHaveCount(2);
    const secondChoice = choices.nth(1);
    await secondChoice.check();
    const selectedId = await secondChoice.getAttribute("value");
    const selectedName = (await secondChoice.evaluate(input =>
      input.closest("label")?.querySelector("strong")?.textContent ?? "")).trim();
    await page.getByRole("button", { name: "Generate selected blueprint" }).click();
    await expect(page.getByRole("heading", { name: `${selectedName} blueprint` })).toBeVisible();
    await expect(page.getByText("Pages and structure")).toBeVisible();
    await expect(page.getByText("Decision rationale")).toBeVisible();

    const downloadPromise = page.waitForEvent("download");
    await page.getByRole("button", { name: "Export blueprint JSON" }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe("creative-directory-blueprint.v1.json");
    const exported = JSON.parse(await readFile((await download.path())!, "utf8")) as {
      selected_direction?: { direction_id?: string };
    };
    expect(exported.selected_direction?.direction_id).toBe(selectedId);
    const size = await page.evaluate(() => ({ width: document.documentElement.clientWidth,
      scroll: document.documentElement.scrollWidth }));
    expect(size.scroll).toBeLessThanOrEqual(size.width + 1);
    expect(errors).toEqual([]);
    expect(failedRequests).toEqual([]);
  });
}
