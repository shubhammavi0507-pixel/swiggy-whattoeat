import { test, expect, type Page } from "./demo";
async function fits(page: Page) {
  await expect(page.locator("h1")).toBeVisible();
  expect(
    await page.evaluate(() => document.body.scrollWidth <= innerWidth),
  ).toBeTruthy();
}
test("meal request, constrained basket, checkout and spend", async ({
  page,
}) => {
  await page.goto("/");
  await page
    .getByLabel("Ask the food assistant")
    .fill("veg dosa under ₹150 in 25 min");
  await page.getByLabel("Ask the food assistant").press("Enter");
  await expect(page.getByText("Up to ₹149.99")).toBeVisible();
  const first = page.locator("article").first();
  await expect(first).toContainText(/Dosa/);
  await first.getByText("Why this match?").click();
  await expect(first).toContainText("variety");
  await fits(page);
  await first.getByRole("button", { name: /^Add / }).click();
  await page.getByRole("link", { name: "Cart, 1 items" }).click();
  await page.getByLabel("Increase quantity").click();
  await expect(page.getByText(/Over the order limit/)).toBeVisible();
  await page.getByLabel("Decrease quantity").click();
  await page.getByRole("link", { name: "Checkout" }).click();
  await fits(page);
  await page.getByRole("button", { name: "Place demo order" }).click();
  await expect(page.getByText("Demo order confirmed")).toBeVisible();
  await page.getByText("Check weekly budget").click();
  await expect(page.getByText(/1 × .*Dosa/)).toBeVisible();
  await page.reload();
  await expect(page.getByText(/1 × .*Dosa/)).toHaveCount(1);
  await fits(page);
});
test("profile, discovery, empty state and campus switch", async ({ page }) => {
  await page.goto("/profile");
  await page.getByLabel("First name").fill("Asha");
  await page.getByLabel("Dietary preference").selectOption("vegetarian");
  await page.getByText("Save profile").click();
  await page.getByRole("navigation").getByText("Home").click();
  await expect(page.getByText(/Hey, Asha/)).toBeVisible();
  await page.getByText("View all").click();
  await page.getByLabel("Search dishes").fill("chicken");
  await expect(page.getByText(/0 dishes/)).toBeVisible();
  await page.getByText("Reset", { exact: true }).click();
  await page.getByLabel("Cuisine").selectOption("South Indian");
  await page.getByLabel("Sort by").selectOption("Lowest price");
  await expect(page.locator("article").first()).toContainText("Idli Sambar");
  await page.getByLabel("Save Idli Sambar").click();
  await page.getByLabel("Saved dishes").click();
  await expect(page.locator("article")).toHaveCount(1);
  await fits(page);
  await page.getByRole("navigation").getByText("Home").click();
  await page
    .locator("select[aria-label=Campus]:visible")
    .first()
    .selectOption({ label: "Sahyadri Vale College · Pune" });
  await expect(page.getByText("Pav Bhaji", { exact: true })).toBeVisible();
  await page.getByText("Surprise me").click();
  await expect(page.locator("article")).toHaveCount(1);
});
test("group, mess, budget and fixture report fit the viewport", async ({
  page,
}) => {
  await page.goto("/group");
  await page.getByText("Add friend").click();
  await page.getByText("Find group pick").click();
  await expect(page.getByText(/Lowest match/)).toBeVisible();
  await fits(page);
  await page.goto("/mess");
  await page.getByRole("button", { name: /Mon/ }).click();
  await page.getByText("Plan this meal").first().click();
  await expect(page.getByText("Planned", { exact: true })).toBeVisible();
  await fits(page);
  await page.goto("/budget");
  await page.getByLabel("Weekly target").fill("850");
  await page.getByText("Update target").click();
  await expect(page.getByText(/₹850 left/)).toBeVisible();
  await fits(page);
  await page.goto("/analytics");
  await expect(page.getByRole("table")).toBeVisible();
  await fits(page);
  await page.getByLabel("From", { exact: true }).fill("2000-01-01");
  await page.getByLabel("Through").fill("2000-01-02");
  await expect(page.getByText("No data in this range.")).toBeVisible();
});
test("catalogue failure can be retried", async ({ page }) => {
  await page.route(
    "**/api/catalogue?campus=*",
    (r) => r.fulfill({ status: 503 }),
    { times: 1 },
  );
  await page.goto("/");
  await page.getByText("Retry menu").click();
  await expect(page.getByText("Trending on campus")).toBeVisible();
});

test("illustrations load and weekly overages need confirmation", async ({
  page,
}) => {
  await page.goto("/");
  const url = await page
    .locator("article")
    .first()
    .locator("[style*=background-image]")
    .evaluate((el) => getComputedStyle(el).backgroundImage.slice(5, -2));
  expect((await page.request.get(url)).ok()).toBeTruthy();
  await page.getByLabel("Add Masala Dosa to cart").click();
  await page.goto("/budget");
  await page.getByLabel("Weekly target").fill("50");
  await page.getByText("Update target").click();
  await page.getByRole("link", { name: "Cart, 1 items" }).click();
  await page.getByRole("link", { name: "Checkout" }).click();
  const order = page.getByText("Place demo order");
  await expect(order).toBeDisabled();
  await page.getByRole("checkbox").check();
  await expect(order).toBeEnabled();
});

test("intent keeps group scope explicit and blocks unknown allergy safety", async ({
  page,
}) => {
  await page.goto("/assistant");
  const field = page.getByLabel("Ask the food assistant");
  await field.fill("Four people, no pizza, budget 400.");
  await field.press("Enter");
  await expect(
    page.getByText("Is that budget for the group or per person?"),
  ).toBeVisible();
  await expect(page.getByText("No pizza", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Total budget" }).click();
  await expect(page.getByText(/Group pick · one serving each/)).toBeVisible();
  await field.fill("मुझे मूंगफली से एलर्जी है");
  await field.press("Enter");
  await expect(page.getByText(/can’t verify allergens/)).toBeVisible();
  await expect(page.getByText(/Group pick · one serving each/)).toHaveCount(0);
  await fits(page);
});

test("refine, surprise and add an optimized combo at the quoted total", async ({
  page,
}) => {
  await page.goto("/assistant");
  const field = page.getByLabel("Ask the food assistant");
  const ask = async (text: string, action: string) => {
    const ready = page.waitForResponse(
      (r) => r.url().endsWith("action=" + action) && r.ok(),
    );
    await field.fill(text);
    await field.press("Enter");
    await ready;
  };
  await ask("Spicy veg under ₹200", "recommendations");
  await expect(page.locator("article")).toHaveCount(3);
  await ask("within 30 minutes", "refine");
  await expect(page.getByText("Up to ₹199.99")).toBeVisible();
  await page.getByRole("button", { name: "Surprise me" }).click();
  await expect(page.locator("article")).toHaveCount(1);
  await page.getByRole("button", { name: "Start over" }).click();
  await page.getByRole("button", { name: "Combos" }).click();
  const ready = page.waitForResponse(
    (r) => r.url().endsWith("action=optimize") && r.ok(),
  );
  await page.getByRole("button", { name: "Cheapest first" }).click();
  await ready;
  const combo = page.locator("article").first();
  await expect(combo.locator("h3")).toContainText(" + ");
  await combo.getByText("Why this match?").click();
  await expect(combo.getByText("Platform")).toBeVisible();
  const price = await combo.locator("strong").first().innerText();
  await fits(page);
  await combo.getByRole("button", { name: /^Add / }).click();
  await page.getByRole("link", { name: "Cart, 2 items" }).click();
  await expect(page.getByText(price, { exact: true }).first()).toBeVisible();
});

test("spicy request links to meals when Gemini times out", async ({ page }) => {
  await page.goto("/assistant");
  await page.route("**/api/catalogue?action=intent", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.data.fallback_reason = "timeout";
    await route.fulfill({ response, json: body });
  });
  const field = page.getByLabel("Ask the food assistant");
  await field.fill("suggest something spicy");
  await field.press("Enter");
  await expect(page.getByText(/Gemini timed out/)).toBeVisible();
  await page.getByRole("link", { name: /View meal results/ }).click();
  const meals = page.locator("#meal-results article");
  await expect(meals).toHaveCount(3);
  await expect(meals.first()).toBeInViewport();
});
