// Captures the README screenshot from the recorded runs in this checkout.
// Opt in with UPDATE_SCREENSHOT=1; otherwise the test is skipped.
import { test, expect } from "@playwright/test";

test.skip(!process.env.UPDATE_SCREENSHOT, "set UPDATE_SCREENSHOT=1 to capture");
test.use({ viewport: { width: 1280, height: 1100 }, deviceScaleFactor: 1.5 });

test("capture the dashboard", async ({ page }) => {
  await page.goto("/dashboard");
  await page.getByRole("button", { name: /Gemini.*flash-lite/i }).click();
  await page
    .getByRole("combobox", { name: "Outcome", exact: true })
    .selectOption("answer");
  const photo = page.getByRole("img", { name: /Museum vessel/ });
  await expect(photo).toBeVisible();
  await expect
    .poll(() => photo.evaluate((img) => img.complete && img.naturalWidth))
    .toBe(256);
  await page.screenshot({ path: "../docs/assets/dashboard.png" });
});
