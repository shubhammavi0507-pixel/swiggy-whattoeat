import { test, expect } from "./demo";
test("live API, navigation and all preview pages", async ({
  page,
  request,
}) => {
  await page.goto("/");
  await expect(page.locator("footer").getByRole("status")).toHaveText(
    "API connected",
  );
  await expect(page.locator("main img").first()).toHaveJSProperty(
    "complete",
    true,
  );
  expect(
    await page
      .locator("main img")
      .first()
      .evaluate((el) => (el as HTMLImageElement).naturalWidth),
  ).toBeGreaterThan(0);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.getByRole("button", { name: "Find meals" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(
    "Food assistant",
  );
  await page.getByRole("button", { name: "All pages" }).click();
  const links = page.getByRole("dialog").getByRole("link");
  await expect(links).toHaveCount(15);
  for (const link of await links.all()) {
    const response = await request.get((await link.getAttribute("href"))!);
    expect(response.status()).toBe(200);
  }
  await page.keyboard.press("Escape");
  await page.getByRole("navigation").getByText("Mess menu").click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Mess menu");
});
test("retry after outage", async ({ page }) => {
  await page.route("**/api/health", (r) => r.fulfill({ status: 503 }), {
    times: 1,
  });
  await page.goto("/");
  await page.getByRole("button", { name: "Retry" }).click();
  await expect(page.locator("footer").getByRole("status")).toHaveText(
    "API connected",
  );
});

test("unlisted sections return 404 and menu works by keyboard", async ({
  page,
}) => {
  const missing = await page.goto("/unlisted-section");
  expect(missing?.status()).toBe(404);
  await page.goto("/");
  await page.getByRole("button", { name: "All pages" }).press("Enter");
  const dialog = page.getByRole("dialog");
  await expect(dialog).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("button", { name: "All pages" })).toBeFocused();
});
test("cart fits 320px and the quantity controls work by keyboard", async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 760 });
  await page.goto("/");
  await page.getByLabel("Add Masala Dosa to cart").press("Enter");
  await page.getByRole("link", { name: "Cart, 1 items" }).click();
  await page.getByLabel("Increase quantity").press("Space");
  await expect(page.getByText("Final total")).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.getByLabel("Remove item").press("Enter");
  await expect(page.getByText(/Your cart is empty/)).toBeVisible();
});
