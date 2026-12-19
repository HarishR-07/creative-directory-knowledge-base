import { expect, test, type Page } from "@playwright/test";
import { mkdir } from "node:fs/promises";
import { join } from "node:path";

const username = process.env.M20_TEST_ADMIN_USERNAME;
const password = process.env.M20_TEST_ADMIN_PASSWORD;
const screenshots = join(process.cwd(), "test-results", "screenshots");

test.beforeAll(async () => mkdir(screenshots, { recursive: true }));

async function signIn(page: Page) {
  if (!username || !password) throw new Error("Disposable Stage H2 browser credentials were not provided.");
  await page.goto("/");
  await page.getByLabel("Administrator name").fill(username);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
  const session = await page.request.get("/api/session");
  expect(await session.json()).toEqual({ authenticated: true });
}

test("authenticates, reviews disposable records, and renders integrated M18/M19/M20 recommendations", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  const failedResponses: string[] = [];
  const consoleErrors: string[] = [];
  page.on("response", response => {
    if (response.status() >= 400) failedResponses.push(`${response.status()} ${response.url()}`);
  });
  page.on("pageerror", error => consoleErrors.push(error.message));
  page.on("console", message => {
    if (message.type() === "error") consoleErrors.push(message.text());
  });
  page.on("requestfailed", request => {
    failedResponses.push(`${request.failure()?.errorText ?? "Request failed"} ${request.url()}`);
  });

  await signIn(page);
  await expect(page.getByRole("button", { name: /Stage H2 synthetic approval record/ })).toHaveCount(0);

  await page.getByRole("button", { name: "Review queue" }).click();
  await page.getByLabel("Filter entity type").selectOption("knowledge");
  await page.getByRole("button", { name: /Stage H2 synthetic approval record/ }).click();
  await expect(page.getByRole("heading", { name: "Stage H2 synthetic approval record" })).toBeVisible();
  await expect(page.getByText("No previous reviews.")).toBeVisible();
  await page.getByLabel("Review rationale").fill("Synthetic CI approval after reviewing fixture evidence.");
  for (const label of [
    "I inspected the cited source and references.",
    "The evidence supports the claims in this context.",
    "The evidence type and scope are appropriate.",
    "The stated limitations are accurate.",
  ]) await page.getByLabel(label).check();
  await page.getByRole("button", { name: "approved", exact: true }).click();
  await expect(page.getByRole("status").filter({ hasText: "Review saved." })).toBeVisible();

  await page.getByLabel("Filter review status").selectOption("approved");
  await page.getByRole("button", { name: /Stage H2 synthetic approval record/ }).click();
  await expect(page.getByText(/pending_review → approved/)).toBeVisible();

  await page.getByLabel("Filter review status").selectOption("pending_review");
  await page.getByRole("button", { name: /Stage H2 synthetic rejection record/ }).click();
  await expect(page.getByText("No previous reviews.")).toBeVisible();
  await page.getByLabel("Review rationale").fill("Synthetic CI rejection of the disposable fixture.");
  await page.getByRole("button", { name: "rejected", exact: true }).click();
  await expect(page.getByRole("status").filter({ hasText: "Review saved." })).toBeVisible();
  await page.getByLabel("Filter review status").selectOption("rejected");
  await page.getByRole("button", { name: /Stage H2 synthetic rejection record/ }).click();
  await expect(page.getByText(/pending_review → rejected/)).toBeVisible();

  await page.goto("/visual-preview");
  await page.getByLabel("Business category").fill("saas");
  await page.getByLabel("Website purpose").fill("product");
  await page.getByLabel("Audience").fill("product teams");
  await page.getByLabel("Personality").fill("professional");
  await page.getByLabel("Business description").fill("Analytics data visualization for product teams");
  await page.getByLabel("Primary conversion").fill("Start a trial");
  await page.getByRole("button", { name: "Evaluate brief" }).click();
  await expect(page.getByRole("heading", { name: "Typography hierarchy" })).toBeVisible();
  await expect(page.locator("small").filter({ hasText: "Fixture Interface" }).first()).toBeVisible();

  await page.goto("/creative-intelligence");
  await expect(page.getByRole("heading", { name: "Motion, interaction & storytelling" })).toBeVisible();
  await page.getByLabel("Business description").fill("Analytics data visualization for distributed product teams");
  await page.getByLabel("Performance budget").selectOption("generous");
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect(page.getByLabel("Reduced motion requested")).toBeChecked();
  await page.getByRole("button", { name: "Evaluate creative direction" }).click();
  await expect(page.getByText(/M18\/M19 direction: recommended/)).toBeVisible();

  const motion = page.locator("section").filter({ has: page.getByText("Motion", { exact: true }) }).first();
  await expect(motion.getByRole("heading", { name: "Synthetic button confirmation" })).toBeVisible();
  await expect(motion.getByText(/Alternative: Use a static label and state change\./)).toBeVisible();
  await motion.getByRole("button", { name: "Try the contract preview" }).click();
  await expect(motion.getByRole("button", { name: "Action confirmed" })).toBeVisible();

  const interaction = page.locator("section").filter({ has: page.getByText("Interaction", { exact: true }) }).first();
  await expect(interaction.getByRole("heading", { name: "Enquiry form form", exact: true })).toBeVisible();
  await interaction.getByRole("button", { name: "submit" }).click();
  await expect(interaction.getByText("success", { exact: true })).toBeVisible();
  await expect(interaction.getByRole("status")).toContainText("Show a confirmation.");

  const spatial = page.locator("section").filter({ has: page.getByText("3D storytelling", { exact: true }) }).first();
  await expect(spatial.getByRole("heading", { name: "Synthetic spatial option", exact: true })).toBeVisible();
  await expect(spatial.getByText("2D alternative:")).toBeVisible();
  await expect(spatial.getByText("Use a labelled sequence of product photographs.", { exact: true })).toBeVisible();

  await page.getByLabel("Interactive 3D rendering is supported").check();
  await page.getByRole("button", { name: "Evaluate creative direction" }).click();
  const spatialAfter3d = page.locator("section").filter({ has: page.getByText("3D storytelling", { exact: true }) }).first();
  await expect(spatialAfter3d.getByRole("heading", { name: "use 3d", exact: true })).toBeVisible();
  await expect(spatialAfter3d.getByText(/Spatial concept · no 3D renderer loaded/)).toBeVisible();

  await mkdir(screenshots, { recursive: true });
  await page.screenshot({ path: join(screenshots, "1440x900-creative-intelligence.png"), fullPage: true });
  expect(consoleErrors, "browser page errors").toEqual([]);
  expect(failedResponses, "failed HTTP responses").toEqual([]);
});

for (const viewport of [
  { width: 1440, height: 900 },
  { width: 1280, height: 800 },
  { width: 768, height: 1024 },
  { width: 390, height: 844 },
  { width: 360, height: 800 },
]) {
  test(`responsive layout at ${viewport.width}x${viewport.height}`, async ({ page }) => {
    await page.setViewportSize(viewport);
    await signIn(page);
    const dashboardSize = await page.evaluate(() => ({
      viewport: document.documentElement.clientWidth,
      document: document.documentElement.scrollWidth,
    }));
    expect(dashboardSize.document, `dashboard overflow at ${viewport.width}px`).toBeLessThanOrEqual(dashboardSize.viewport + 1);
    await page.screenshot({ path: join(screenshots, `${viewport.width}x${viewport.height}-dashboard.png`), fullPage: true });
    await page.goto("/creative-intelligence");
    await expect(page.getByRole("heading", { name: "Motion, interaction & storytelling" })).toBeVisible();
    await expect(page.getByRole("link", { name: /Dashboard/ })).toBeVisible();
    await page.getByLabel("Business description").fill("Analytics data visualization for distributed product teams");
    await page.getByLabel("Target device").selectOption(viewport.width <= 390 ? "mobile" : viewport.width <= 768 ? "tablet" : "desktop");
    await page.getByRole("button", { name: "Evaluate creative direction" }).click();
    await expect(page.getByText(/M18\/M19 direction: recommended/)).toBeVisible();
    const motionPanel = page.locator("section").filter({ has: page.getByText("Motion", { exact: true }) }).first();
    await expect(motionPanel.getByRole("heading", { name: "Synthetic button confirmation" })).toBeVisible();
    const spatialPanel = page.locator("section").filter({ has: page.getByText("3D storytelling", { exact: true }) }).first();
    if (viewport.width <= 390) {
      await expect(spatialPanel.getByText("2D alternative:")).toBeVisible();
      await expect(spatialPanel.getByText("Use a labelled sequence of product photographs.", { exact: true })).toBeVisible();
    }
    const target = await page.getByRole("button", { name: "Evaluate creative direction" }).boundingBox();
    expect(target?.width).toBeGreaterThanOrEqual(24);
    expect(target?.height).toBeGreaterThanOrEqual(24);
    const dimensions = await page.evaluate(() => ({
      viewport: document.documentElement.clientWidth,
      document: document.documentElement.scrollWidth,
    }));
    expect(dimensions.document, `creative-intelligence page overflow at ${viewport.width}px`).toBeLessThanOrEqual(dimensions.viewport + 1);
    await page.screenshot({ path: join(screenshots, `${viewport.width}x${viewport.height}-creative-intelligence.png`), fullPage: true });
  });
}
