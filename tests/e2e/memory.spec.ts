import { test, expect } from "./demo";

test("personal menu, preference comparison and deletion", async ({ page }) => {
  await page.goto("/mess");
  await page.getByRole("button", { name: /Mon/ }).click();
  await page.getByRole("button", { name: "Edit lunch" }).click();
  await page.getByLabel("Main dish").fill("Student thali");
  await page
    .getByRole("combobox", { name: "Dish diet" })
    .selectOption("vegetarian");
  await page.getByLabel("Ingredients").fill("Onion, rice");
  await page.getByLabel("Included in my prepaid plan").check();
  await page.getByLabel(/I checked this menu/).check();
  await page.getByRole("button", { name: "Save menu entry" }).click();
  await expect(
    page.getByRole("heading", { name: "Student thali" }),
  ).toBeVisible();
  await page.getByLabel("Delivery cap (₹)").fill("1");
  await expect(page.getByText(/final price exceeds/)).toBeVisible();
  expect(
    await page.evaluate(() => document.body.scrollWidth <= innerWidth),
  ).toBeTruthy();
  await page.goto("/memory");
  await page.getByLabel("Ingredient", { exact: true }).fill("onion");
  await page.getByRole("button", { name: "Add dislike" }).click();
  await expect(
    page.getByRole("button", { name: "Remove onion" }),
  ).toBeVisible();
  await page.goto("/mess");
  await page.getByRole("button", { name: /Mon/ }).click();
  await page.getByRole("button", { name: "Compare lunch" }).click();
  await expect(
    page.getByText(/unverified · disliked ingredient/),
  ).toBeVisible();
  await page.getByRole("button", { name: "Edit lunch" }).click();
  await page.getByRole("button", { name: "Delete entry" }).click();
  await expect(page.getByText(/Student thali/)).toHaveCount(0);
});

test("memory persists, re-ranks suggestions and resets", async ({ page }) => {
  await page.goto("/memory");
  await page.getByLabel(/Learn from new delivered orders/).check();
  await page.getByRole("button", { name: "South Indian", exact: true }).click();
  await expect(page.getByRole("slider")).toHaveValue("100");
  await page.reload();
  await expect(page.getByRole("slider")).toHaveValue("100");
  expect(
    await page.evaluate(() => document.body.scrollWidth <= innerWidth),
  ).toBeTruthy();
  await page.goto("/assistant");
  await expect(page.locator("article").first()).toContainText(
    "South Indian preference 100/100",
  );
  await page.getByRole("button", { name: "Like", exact: true }).first().click();
  await expect(page.getByText(/Liked previously/).first()).toBeVisible();
  await page.goto("/memory");
  await page.getByRole("button", { name: "Reverse" }).click();
  await expect(page.getByText(/· Less often/)).toBeVisible();
  page.once("dialog", (d) => d.accept());
  await page.getByRole("button", { name: "Clear food memory" }).click();
  await expect(page.getByRole("slider")).toHaveCount(0);
  await expect(
    page.getByLabel(/Learn from new delivered orders/),
  ).not.toBeChecked();
  await expect(page.getByRole("button", { name: "Reverse" })).toHaveCount(0);
});
