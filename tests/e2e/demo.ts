import { expect, type Page, test as base } from "@playwright/test";
export async function guestSession(page: Page) {
  const url = new URL("/api/account?action=demo", "http://127.0.0.1:3100");
  const result = await page.request.post(url.toString(), {
    headers: { Origin: url.origin, "X-WTE": "1" },
    data: {},
  });
  expect(result.ok()).toBeTruthy();
}
export const test = base.extend({
  page: async ({ page }, runPage) => {
    await guestSession(page);
    await runPage(page);
  },
});
export { expect, type Page };
