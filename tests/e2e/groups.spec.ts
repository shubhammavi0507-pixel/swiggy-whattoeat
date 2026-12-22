import { guestSession, test, expect } from "./demo";

test("two students join, confirm privately, compare and revise", async ({
  page,
  browser,
  baseURL,
}, testInfo) => {
  test.setTimeout(90000);
  const guest = await browser.newPage({
    baseURL,
    viewport: testInfo.project.use.viewport,
  });
  try {
    await guestSession(guest);
    await Promise.all([page.goto("/group"), guest.goto("/group")]);
    const button = (name: string) =>
      page.getByRole("button", { name, exact: true });
    await button("Create group").click();
    const code = page.locator("code");
    await expect(code).toHaveText(/^[A-Z2-9]{12}$/);
    await page.getByLabel("Budget (₹)", { exact: true }).fill("115");
    await page
      .getByRole("combobox", { name: "Diet", exact: true })
      .selectOption("vegan");
    await button("Confirm requirements").click();
    await expect(page.getByText("1 of 1 ready")).toBeVisible();
    await guest.getByLabel("Your display name").fill("Meera");
    await guest.getByLabel("Invitation code").fill(await code.innerText());
    await guest.getByRole("button", { name: "Join group" }).click();
    await expect(guest.getByText("1 of 2 ready")).toBeVisible();
    await expect(
      guest.getByRole("button", { name: "Find group pick" }),
    ).toHaveCount(0);
    await guest
      .getByRole("combobox", { name: "Diet", exact: true })
      .selectOption("non-vegetarian");
    await guest.getByRole("button", { name: "Confirm requirements" }).click();
    await expect(guest.getByText("2 of 2 ready")).toBeVisible();
    await button("Refresh").click();
    await button("Find group pick").click();
    await expect(page.getByText(/Lowest match/)).toBeVisible();
    await guest.reload();
    await expect(guest.getByText(/Lowest match/)).toBeVisible();
    for (const p of [page, guest]) {
      await expect(
        p.locator("summary").filter({ hasText: "Share ₹" }),
      ).toHaveCount(1);
      await p.getByText(/^Share ₹/).click();
      await expect(p.getByText(/^Delivery\s*₹/)).toBeVisible();
      expect(
        await p.evaluate(() => document.body.scrollWidth <= innerWidth),
      ).toBeTruthy();
    }
    await guest.getByLabel("Budget (₹)", { exact: true }).fill("1");
    await guest.getByRole("button", { name: "Update requirements" }).click();
    await expect(guest.getByText(/Lowest match/)).toHaveCount(0);
    await button("Refresh").click();
    await expect(page.getByText(/Lowest match/)).toHaveCount(0);
    await button("Find group pick").click();
    await expect(page.getByText(/No single restaurant/)).toBeVisible();
  } finally {
    await guest.close();
  }
});
