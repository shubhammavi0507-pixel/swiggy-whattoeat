const { chromium } = require("@playwright/test"),
  path = require("path");
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH || "/usr/bin/chromium",
  });
  try {
    const p = await browser.newPage({
      baseURL: process.env.DEMO_URL || "http://127.0.0.1:3321",
      viewport: { width: 1360, height: 900 },
      deviceScaleFactor: 2,
      reducedMotion: "reduce",
    });
    p.setDefaultTimeout(8000);
    const save = async (name, locator = p) => {
      await p.waitForTimeout(850);
      await p.evaluate(() => document.fonts.ready);
      await locator.screenshot({
        path: path.join(__dirname, "../assets/screenshots", name + ".png"),
        animations: "disabled",
      });
      console.log(name);
    };
    const go = async (url) => {
      await p.goto(url);
      await p.waitForTimeout(1100);
    };
    await go("/");
    await p.getByText("Try a private demo").click();
    const input = p.getByLabel("Ask the food assistant");
    await input.waitFor();
    await save("home");
    await p.setViewportSize({ width: 390, height: 844 });
    await save("mobile");
    await p.setViewportSize({ width: 1360, height: 900 });
    await input.fill("₹100 tak spicy veg khana chahiye");
    await save("request");
    await input.press("Enter");
    const a = p.locator("article");
    await a.first().waitFor();
    await save("assistant");
    await save("results", a.first().locator(".."));
    for (let i = 0; i < 3; i++) await save("pick" + i, a.nth(i));
    await a.first().locator("summary").click();
    await save("score", a.first().locator("details"));
    await a.first().locator("summary").click();
    await a.first().getByRole("button", { name: /^Add / }).click();
    await p.waitForTimeout(700);
    await go("/cart");
    await save("cart");
    await go("/checkout");
    await save("checkout");
    await p.getByText("Place demo order").click();
    await p.getByText("Demo order confirmed").waitFor();
    await save("confirmed");
    await go("/mess");
    await save("mess");
    await go("/analytics");
    await save("analytics");
    await go("/memory");
    await save("memory");
    await go("/group");
    await p.getByText("Find group pick").click();
    await p
      .getByText(/Lowest match/)
      .first()
      .waitFor();
    await save(
      "group",
      p
        .getByText(/Group proposal/)
        .first()
        .locator("xpath=ancestor::section[1]"),
    );
  } finally {
    await browser.close();
  }
})();
