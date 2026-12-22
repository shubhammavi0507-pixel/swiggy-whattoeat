import { test, expect } from "./demo";
test("report stays separate from student campus and protects observed events", async ({
  page,
}) => {
  await page.goto("/analytics");
  await expect(page.getByText("Conversion funnel")).toBeVisible();
  await expect(page.locator(".recharts-surface").first()).toBeVisible();
  const campus = page.getByLabel("Report campus");
  const first = await campus.inputValue();
  await campus.selectOption({ label: "Sahyadri Vale College · Pune" });
  await page.getByRole("button", { name: "30 days" }).click();
  await expect(page.locator("tbody tr")).toHaveCount(30);
  expect(
    await page.evaluate(() => document.body.scrollWidth <= innerWidth),
  ).toBeTruthy();
  await page.getByText("Event counts by activity date").click();
  await expect(page.getByText("Feedback submitted")).toBeVisible();
  await page.getByRole("button", { name: "Observed prototype" }).click();
  await expect(page.getByText("Analyst access required")).toBeVisible();
  await expect(page.getByRole("table")).toHaveCount(0);
  await page.getByRole("button", { name: "Synthetic demo" }).click();
  await page.getByLabel("Through").fill("2000-01-01");
  await expect(
    page.getByRole("alert").filter({ hasText: /90 days/ }),
  ).toBeVisible();
  await page.goto("/analytics");
  await expect(campus).toHaveValue(first);
});
test("recommendation signals share a decision across re-sorts and cart selection", async ({
  page,
}) => {
  const events: { kind: string; decision_id: string }[] = [];
  let selected = "";
  page.on("request", (request) => {
    if (request.url().endsWith("action=event"))
      events.push(request.postDataJSON());
    if (request.url().endsWith("action=save"))
      selected = request.postDataJSON().decision_id;
  });
  await page.goto("/");
  await page.getByLabel("Ask the food assistant").fill("dosa under 150");
  await page.getByLabel("Ask the food assistant").press("Enter");
  await expect(page.locator("article").first()).toBeVisible();
  await page.getByText("Cheapest first").click();
  await page
    .locator("article")
    .first()
    .getByRole("button", { name: /^Add / })
    .click();
  await expect.poll(() => selected).toBeTruthy();
  expect(events.some((e) => e.kind === "recommendation_viewed")).toBeTruthy();
  expect(
    events.some((e) => e.kind === "recommendation_requested"),
  ).toBeTruthy();
  expect([...new Set(events.map((e) => e.decision_id))]).toEqual([selected]);
});
