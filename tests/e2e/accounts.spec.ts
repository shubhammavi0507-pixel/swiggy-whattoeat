import { test, expect } from "@playwright/test";

test("registration, private cart, coupon, simulated receipt and rating survive sign-in", async ({
  page,
}) => {
  test.setTimeout(70000);
  page.setDefaultTimeout(15000);
  const email = crypto.randomUUID() + "@example.invalid";
  const password = crypto.randomUUID();
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  async function credentials() {
    await page.getByLabel("Email", { exact: true }).fill(email);
    await page.getByLabel("Password", { exact: true }).fill(password);
  }
  await page.goto("/orders");
  await expect(page.getByText("Order history")).toHaveCount(0);
  await button("Create account").click();
  await credentials();
  await button("Register").click();
  await page.getByLabel("First name").fill("Anika");
  await page.getByLabel("Dietary preference").selectOption("vegetarian");
  await button("Start exploring").click();
  await expect(page.getByText(/Hey, Anika/)).toBeVisible();
  await page.getByLabel("Add Masala Dosa to cart").click();
  await page.getByRole("link", { name: "Cart, 1 items" }).click();
  await page.getByLabel("Coupon code").fill("NOPE");
  await button("Apply coupon").click();
  await expect(page.getByText(/coupon is invalid/)).toBeVisible();
  await page.getByLabel("Coupon code").fill("campus10");
  await button("Apply coupon").click();
  await expect(button("Use best offer")).toBeVisible();
  await expect(page.getByText(/CAMPUS10 applied/)).toBeVisible();
  await page.goto("/profile");
  await button("Sign out").click();
  await button("Try a private demo").click();
  await expect(page.getByRole("link", { name: "Cart, 0 items" })).toBeVisible();
  await page.goto("/profile");
  await expect(page.getByLabel("First name")).not.toHaveValue("Anika");
  await button("Sign out").click();
  await credentials();
  await button("Sign in").click();
  await page.getByRole("link", { name: "Cart, 1 items" }).click();
  await expect(button("Use best offer")).toBeVisible();
  await page.getByRole("link", { name: "Checkout" }).click();
  await button("Place demo order").click();
  await expect(page.getByText("Demo order confirmed")).toBeVisible();
  await button("4 stars").click();
  await expect(page.getByText("Your rating · 4/5")).toBeVisible();
  await page.goto("/orders");
  await expect(page.getByText("Your rating · 4/5")).toBeVisible();
  await page.getByText("View bill").click();
  await expect(page.getByText("Final total")).toBeVisible();
  expect(
    await page.evaluate(() => document.body.scrollWidth <= innerWidth),
  ).toBeTruthy();
});
test("guest starts fresh after sign-out and removal persists", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByText("Try a private demo").click();
  await page.getByLabel("Add Masala Dosa to cart").click();
  await page.getByRole("link", { name: "Cart, 1 items" }).click();
  await page.getByLabel("Remove item").click();
  await expect(page.getByText(/Your cart is empty/)).toBeVisible();
  await page.reload();
  await expect(page.getByText(/Your cart is empty/)).toBeVisible();
  await page.goto("/profile");
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByText("Try a private demo")).toBeVisible();
  await page.goto("/checkout");
  await expect(page.getByText("Try a private demo")).toBeVisible();
});
