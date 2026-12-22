import { freshMemory, type Session } from "./student";

export function recall(profile: Session, now: number) {
  const { since, cuisines, disliked, feedback } = profile.memory;
  const delivered =
    since === null
      ? []
      : profile.orders
          .filter(
            (o) =>
              o.dishes?.length && o.at >= since && o.at + o.eta * 60000 <= now,
          )
          .sort((a, b) => b.at - a.at)
          .slice(0, 10);
  const counts = new Map<string, number>();
  for (const order of delivered) {
    for (const cuisine of new Set(order.dishes?.map((d) => d.cuisine)))
      counts.set(cuisine, (counts.get(cuisine) ?? 0) + 1);
  }
  const learned = Object.fromEntries(
    [...counts].map(([c, k]) => [
      c,
      Math.round((100 * (k + 1)) / (delivered.length + 2)),
    ]),
  );
  const recent = delivered.flatMap((o) => o.dishes ?? []);
  const memory = {
    cuisines: { ...learned, ...cuisines },
    disliked,
    feedback: Object.fromEntries(
      Object.entries(feedback).map(([id, f]) => [id, f.vote]),
    ),
  };
  return {
    memory,
    learned,
    recent,
    ids: [...new Set(recent.map((d) => d.id))].slice(0, 20),
  };
}
export function feedbackFor(
  profile: Session,
  id: string,
  name: string,
  vote: 1 | -1,
) {
  const feedback = { ...profile.memory.feedback };
  const same = feedback[id]?.vote === vote;
  delete feedback[id];
  if (!same) feedback[id] = { name, vote };
  return {
    ...profile.memory,
    feedback: Object.fromEntries(Object.entries(feedback).slice(-50)),
  };
}
export function resetLearning(
  profile: Session,
  start: number | null,
  clear = false,
) {
  return {
    memory: { ...(clear ? freshMemory() : profile.memory), since: start },
    orders: profile.orders.map((o) => ({ ...o, dishes: undefined })),
  };
}
