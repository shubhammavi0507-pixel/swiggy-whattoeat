import { expect, it } from "vitest";
import { interpret, members, type Intent } from "./intent";
import { blank, indiaTime, session, initial } from "./student";
const intent = (
  hard_constraints: Intent["hard_constraints"],
  soft_preferences: Intent["soft_preferences"] = {},
): Intent => ({ source: "local", hard_constraints, soft_preferences });
it("keeps hard constraints while merging intent", () => {
  expect(
    interpret(
      intent(
        { diet: "vegetarian", budget_paise: 14999, max_delivery_minutes: 20 },
        { tastes: ["spicy"] },
      ),
      blank,
      "vegan",
    ),
  ).toMatchObject({ diet: "vegan", budget: 14999, minutes: 20, mood: "Spicy" });
  expect(
    interpret(intent({ diet: "non-vegetarian" }), blank, "vegetarian"),
  ).toMatch(/conflicts/);
  expect(interpret(intent({ allergens: ["nuts"] }), blank, "any")).toMatch(
    /allergens/,
  );
});
it("splits only explicit group totals and preserves paise", () => {
  const p = { ...blank, size: 3, budget: 10001 };
  expect(members({ ...p, scope: "total" }).map((m) => m.budget)).toEqual([
    3334, 3334, 3333,
  ]);
  expect(members({ ...p, scope: "per_person" })[0]).toEqual({
    ...blank,
    budget: 10001,
  });
});
it("sets Monday week boundaries at midnight in Kolkata", () => {
  const midnight = Date.parse("2026-12-21T00:00:00+05:30");
  expect(indiaTime(midnight).week).toBe(midnight);
  expect(indiaTime(midnight - 1).weekday).toBe(7);
});
it("rejects invalid browser quantities", () => {
  expect(
    session.safeParse({
      ...initial,
      cart: [{ id: crypto.randomUUID(), quantity: 21 }],
    }).success,
  ).toBe(false);
});
it("retains a dish across follow-ups and never silently raises a chip cap", () => {
  expect(
    interpret(
      intent({ budget_paise: 17999, max_delivery_minutes: 20 }),
      { ...blank, term: "dosa", budget: 10000 },
      "any",
    ),
  ).toMatchObject({ budget: 10000, minutes: 20, term: "dosa" });
  expect(
    interpret(intent({ max_delivery_minutes: 24 }), blank, "any"),
  ).toMatchObject({
    budget: null,
    minutes: 24,
  });
});
