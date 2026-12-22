import type { components } from "../../../packages/contracts/api";
import { moods, stricter, type Pref, type Diet, type Mood } from "./student";

export type Intent = components["schemas"]["Intent"];
export async function extract(
  text: string,
  signal: AbortSignal,
): Promise<Intent> {
  const response = await fetch("/api/catalogue?action=intent", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
    signal: AbortSignal.any([signal, AbortSignal.timeout(21000)]),
  });
  if (!response.ok) throw Error("Intent unavailable");
  return (await response.json()).data;
}

function limit(current: number | null, next?: number | null) {
  return next == null
    ? current
    : current === null
      ? next
      : Math.min(current, next);
}

export function interpret(
  intent: Intent | undefined,
  base: Pref,
  saved: Diet,
): Pref | string {
  const h = intent?.hard_constraints ?? {};
  const s = intent?.soft_preferences ?? {};
  if (intent?.clarification_question) return intent.clarification_question;
  if (h.allergens?.length)
    return (
      "I can’t verify allergens (" +
      h.allergens.join(", ") +
      "). Please check with the kitchen."
    );
  if (
    h.diet === "jain" ||
    h.excluded_foods?.some(
      (x) =>
        !["pizza", "burger", "dosa", "biryani", "pasta", "non-veg"].includes(x),
    )
  )
    return "The demo menu can’t verify this restriction. Please check with the kitchen.";
  if ((s.foods?.join(" ").length ?? 0) > 80)
    return "Please narrow your dish search to 80 characters.";
  const existing = stricter(saved, base.diet);
  const diet = existing && stricter(existing, h.diet ?? "any");
  if (!diet) return "That conflicts with a saved diet or earlier request.";
  if ((h.group_size ?? 1) > 6)
    return "Demo quotes support groups of up to six.";
  const mood = (Object.keys(moods) as Mood[]).find((m) =>
    s.tastes?.some((t) => t === m.toLowerCase()),
  );
  const soft = { ...base.soft };
  if (s.meal_type) soft.meal_type = s.meal_type;
  if (s.nutrition?.length) soft.nutrition = s.nutrition;
  if (s.cuisines?.length) soft.cuisines = s.cuisines;
  if (s.tastes?.length)
    soft.tastes = s.tastes.filter(
      (t) => !Object.keys(moods).some((m) => m.toLowerCase() === t),
    );
  return {
    ...base,
    diet,
    soft,
    budget: limit(base.budget, h.budget_paise),
    minutes: limit(base.minutes, h.max_delivery_minutes),
    size: h.group_size ?? base.size,
    scope: h.budget_scope ?? base.scope,
    excluded_foods: [
      ...new Set([...base.excluded_foods, ...(h.excluded_foods ?? [])]),
    ],
    term: s.foods?.join(" ") || base.term,
    mood: mood ?? base.mood,
    hunger: s.hunger ?? base.hunger,
  };
}

export function members({ size = 1, scope, ...p }: Pref): Pref[] {
  const amount = p.budget;
  return Array.from({ length: size }, (_, i) => ({
    ...p,
    budget:
      amount !== null && scope === "total"
        ? Math.floor(amount / size) + Number(i < amount % size)
        : amount,
  }));
}
