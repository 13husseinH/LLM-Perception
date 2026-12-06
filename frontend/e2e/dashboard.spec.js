import { test, expect } from "@playwright/test";
import { readFile } from "node:fs/promises";

test.beforeEach(async ({ page }) => {
  await page.route("**/*", (route) => {
    const host = new URL(route.request().url()).hostname;
    return ["127.0.0.1", "localhost"].includes(host)
      ? route.continue()
      : route.abort();
  });
});
test("inspect recorded M5 conditions, filter rate limits, compare pairs and download", async ({
  page,
}, info) => {
  await page.goto("/dashboard");
  await page.getByRole("button", { name: /Groq.*qwen/i }).click();
  await expect(
    page.getByRole("heading", { name: "qwen/qwen3.8-27b" }),
  ).toBeVisible();
  await page
    .getByRole("combobox", { name: "Outcome", exact: true })
    .selectOption("rate_limit");
  await expect(page.getByText("19 / 100 observations")).toBeVisible();
  await expect(page.getByText("No image supplied")).toBeVisible();
  await expect(page.getByRole("img", { name: /Museum vessel/ })).toBeVisible();
  await page.getByLabel("Show reviewed silhouette bounds").uncheck();
  await expect(
    page.getByLabel("Reviewed silhouette bounds", { exact: true }),
  ).toHaveCount(0);
  await page.getByLabel("Show local raw answers").check();
  await expect(page.getByText("No recorded response.")).toBeVisible();
  await page.screenshot({
    path: info.outputPath("inspection.png"),
    fullPage: true,
  });
  for (const fmt of ["json", "csv", "html"]) {
    const pending = page.waitForEvent("download");
    await page
      .getByRole("link", { name: "Download " + fmt.toUpperCase() })
      .click();
    const file = await pending;
    const content = await readFile(await file.path(), "utf8");
    expect(content).toContain("rate_limit");
    expect(content).not.toContain("raw_text");
  }
  await page.getByRole("button", { name: "Compare", exact: true }).click();
  await expect(
    page.getByText("24 / 40", { exact: true }).first(),
  ).toBeVisible();
  const pairedFile = page.waitForEvent("download");
  await page.getByRole("link", { name: "Export comparison JSON" }).click();
  const exported = JSON.parse(
    await readFile(await (await pairedFile).path(), "utf8"),
  );
  expect(exported.paired[2].first_minus_second.denominator).toBe(24);
  await page.getByLabel("Second run").selectOption("groq");
  await expect(page.getByRole("alert")).toContainText("distinct");
});
test("start, cancel and inspect local mock jobs", async ({ page }) => {
  await page.goto("/dashboard");
  await page.getByRole("button", { name: /Run experiment/ }).click();
  await page.getByRole("button", { name: "Start experiment" }).click();
  await page.getByRole("button", { name: "Cancel job" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: /cancelled/i }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Inspect result" }).first().click();
  await expect(page.locator(".status-tag")).toHaveText("cancelled", {
    ignoreCase: true,
  });
  await page.getByRole("button", { name: "Compare", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText("finished");
  await page.getByRole("button", { name: "Jobs", exact: true }).click();
  await page.getByRole("button", { name: "Start experiment" }).click();
  const finished = page
    .locator(".job-list li")
    .filter({ hasText: /finished.*100 \/ 100/i });
  await expect(finished).toBeVisible({ timeout: 30000 });
  await finished.getByRole("button", { name: "Inspect result" }).click();
  await page.getByLabel("Show local raw answers").check();
  await expect(page.locator(".raw pre").first()).toHaveText("unknown");
  await page.getByRole("button", { name: "Compare", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText(
    "generation or image settings",
  );
});
test("keyboard navigation and failed archive recovery at narrow width", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.route("**/api/v1/runs", (route) =>
    route.fulfill({
      status: 503,
      json: { detail: "Archive temporarily unavailable" },
    }),
  );
  await page.goto("/dashboard");
  await expect(page.getByRole("alert")).toContainText(
    "Archive temporarily unavailable",
  );
  await page.unroute("**/api/v1/runs");
  await page.getByRole("button", { name: "Refresh saved runs" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.getByText("No image supplied")).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
});
