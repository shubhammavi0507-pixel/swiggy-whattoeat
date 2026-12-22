import { expect, it } from "vitest";
import { initial, session, type Session } from "./student";
import { feedbackFor, recall, resetLearning } from "./memory";

function order(at: number) {
  const id = crypto.randomUUID();
  return {
    id,
    at,
    total: 5000,
    items: "Dosa",
    eta: 1,
    campus: "Demo",
    dishes: [
      { id, name: "Dosa", cuisine: "South Indian" },
      { id, name: "Idli", cuisine: "South Indian" },
    ],
  };
}
it("learns only from completed post-consent orders and counts each cuisine once per order", () => {
  const p: Session = {
    ...initial,
    orders: [order(1), order(200), order(300), order(70000)],
  };
  expect(recall(p, 80000).memory.cuisines).toEqual({});
  p.memory = { ...p.memory, since: 100 };
  const memory = recall(p, 80000);
  expect(memory.learned["South Indian"]).toBe(75);
  expect(memory.ids).toHaveLength(2);
  p.memory.cuisines = { "South Indian": 20 };
  expect(recall(p, 80000).memory.cuisines["South Indian"]).toBe(20);
  const clean = { ...p, ...resetLearning(p, null, true) };
  expect(recall(clean, 80000).ids).toEqual([]);
  expect(clean.orders.map((o) => o.total)).toEqual(
    p.orders.map((o) => o.total),
  );
  expect(clean.orders.every((o) => !o.dishes)).toBe(true);
});
it("bounds learning and makes feedback reversible", () => {
  const p = {
    ...initial,
    memory: { ...initial.memory, since: 1 },
    orders: Array.from({ length: 14 }, (_, i) => order(i + 1)),
  };
  expect(recall(p, 70000).ids).toHaveLength(10);
  const id = p.orders[0].id;
  const liked = { ...p, memory: feedbackFor(p, id, "Dosa", 1) };
  expect(recall(liked, 70000).memory.feedback[id]).toBe(1);
  expect(feedbackFor(liked, id, "Dosa", -1).feedback[id].vote).toBe(-1);
  expect(feedbackFor(liked, id, "Dosa", 1).feedback).toEqual({});
});
it("loads old profiles without clearing saved dishes or spending", () => {
  const p = session.parse({
    ...initial,
    memory: undefined,
    entries: undefined,
    choices: undefined,
    orders: [order(100)],
  });
  expect(p.memory.since).toBeNull();
  expect(p.orders[0].total).toBe(5000);
});
