import { z } from "zod";
import type { components } from "../../../packages/contracts/api";
type S = components["schemas"];
export type Food = S["Listing"];
export type Match = S["Match"];
export type Quote = S["Quote"];
export type Catalogue = {
  campus: S["Campus"];
  campuses: S["Campus"][];
  foods: Food[];
  restaurants: S["StoreInfo"][];
  menu: S["Meal"][];
};
export const diets = {
  any: "All diets",
  vegetarian: "Vegetarian",
  vegan: "Vegan",
  "non-vegetarian": "Non-veg",
};
export const moods = { Spicy: "🌶️", Comfort: "🍛", Light: "🥗", Sweet: "🍨" };
export type Diet = keyof typeof diets;
export type Mood = keyof typeof moods | "";
export type Pref = Required<S["Preference"]> & {
  size?: number;
  scope?: "total" | "per_person";
};
export const blank: Pref = {
  allergens: [],
  excluded_foods: [],
  soft: null,
  budget: null,
  minutes: null,
  diet: "any",
  mood: "",
  hunger: "",
  term: "",
};
export function compatible(diet: Diet, food: string) {
  return (
    diet === "any" ||
    diet === food ||
    (diet === "vegetarian" && food === "vegan")
  );
}
export function stricter(a: Diet, b: Diet): Diet | null {
  return compatible(a, b) ? b : compatible(b, a) ? a : null;
}
export const money = (n: number) =>
  "₹" +
  (n / 100).toLocaleString("en-IN", {
    minimumFractionDigits: n % 100 ? 2 : 0,
    maximumFractionDigits: 2,
  });
export const paise = (s: string) => Math.round(Number(s) * 100);
export function indiaTime(date: number) {
  const ist = new Date(date + 330 * 60000);
  const weekday = ist.getUTCDay() || 7;
  return {
    weekday,
    minutes: ist.getUTCHours() * 60 + ist.getUTCMinutes(),
    week:
      Date.UTC(
        ist.getUTCFullYear(),
        ist.getUTCMonth(),
        ist.getUTCDate() - weekday + 1,
      ) -
      330 * 60000,
  };
}
const limit = z.number().int().min(0).max(10000000).nullable();
const line = z.object({
  id: z.uuid(),
  quantity: z.number().int().min(1).max(20),
});
const label = z.string().trim().min(1).max(60);
export const entrySchema = z.object({
  window_id: z.uuid(),
  name: label,
  diet: z.enum(["vegan", "vegetarian", "non-vegetarian"]),
  checked: z.boolean(),
  included: z.boolean(),
  ingredients: z.array(label).max(15),
  cuisine: label.nullable(),
  taste: z
    .enum(["mild", "spicy", "sweet", "savoury", "smoky", "creamy", "tangy"])
    .nullable(),
  portion: z.enum(["low", "medium", "high"]).nullable(),
});
export type Entry = z.infer<typeof entrySchema>;
export type Comparison = S["Comparison"];
export type WindowMeal = S["Meal"];
const memorySchema = z.object({
  since: z.number().int().nonnegative().nullable(),
  cuisines: z.record(label, z.number().int().min(0).max(100)),
  disliked: z.array(label).max(20),
  feedback: z.record(
    z.uuid(),
    z.object({
      vote: z.union([z.literal(-1), z.literal(1)]),
      name: z.string(),
    }),
  ),
});
export const freshMemory = (): z.infer<typeof memorySchema> => ({
  since: null,
  cuisines: {},
  disliked: [],
  feedback: {},
});
const receipt = z.object({
  rating: z.number().int().min(1).max(5).nullish(),
  quote: z.custom<Quote>().optional(),
  dishes: z
    .array(z.object({ id: z.uuid(), cuisine: label, name: z.string() }))
    .max(20)
    .optional(),
  id: z.uuid(),
  at: z.number(),
  total: z.number().int().nonnegative(),
  items: z.string(),
  eta: z.number(),
  campus: z.string(),
});
export const session = z.object({
  name: z.string().trim().min(1).max(32),
  campus: z.union([z.literal(""), z.uuid()]),
  diet: z.enum(["any", "vegan", "vegetarian", "non-vegetarian"]),
  target: z.number().int().positive().max(10000000),
  favorites: z.array(z.uuid()),
  cart: z.array(line).max(20),
  cap: limit,
  coupon: z.string().max(32).default(""),
  orders: z.array(receipt),
  mess: z.array(z.string()),
  memory: memorySchema.default(freshMemory),
  entries: z.record(z.uuid(), entrySchema).default({}),
  choices: z.record(z.string(), z.string()).default({}),
});
export type Session = z.infer<typeof session>;
export const initial: Session = {
  name: "Aarav",
  campus: "",
  diet: "any",
  target: 100000,
  favorites: [],
  cart: [],
  cap: null,
  coupon: "",
  orders: [],
  mess: [],
  memory: freshMemory(),
  entries: {},
  choices: {},
};
export async function preview<T extends "quote" | "matches">(
  action: T,
  payload: T extends "quote" ? S["Cart"] : S["Request"],
): Promise<T extends "quote" ? Quote : Match[]> {
  const res = await fetch("/api/catalogue?action=" + action, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal: AbortSignal.timeout(10000),
  });
  if (!res.ok) throw Error("Preview unavailable");
  return (await res.json()).data;
}

export type Decision = S["Decision"];
export type MealMode = S["Search"]["mode"];
export type Action =
  "recommendations" | "refine" | "optimize" | "surprise" | "compare";
export async function recommend(
  action: Action,
  body: S["Search"] | S["Refinement"] | S["CompareRequest"],
): Promise<Decision> {
  const response = await fetch("/api/catalogue?action=" + action, {
    method: "POST",
    body: JSON.stringify(body),
    headers: { "Content-Type": "application/json" },
    signal: AbortSignal.timeout(10000),
  });
  if (!response.ok) throw Error("Meals unavailable");
  return (await response.json()).data;
}
