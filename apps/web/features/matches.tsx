"use client";
import { useEffect, useState } from "react";
import { recall } from "@/lib/memory";
import { MessNote } from "./mess";
import { useStudent } from "./provider";

import { Search } from "@/components/search";
import { Card, Empty, Picture } from "@/components/food";
import { Sparkles, X } from "lucide-react";
import {
  blank,
  diets,
  money,
  preview,
  recommend,
  type Action,
  type Decision,
  type MealMode,
  type Pref,
  type Match,
} from "@/lib/student";
import { interpret, extract, members, type Intent } from "@/lib/intent";

const fallbackMessages = {
  timeout: "Gemini timed out",
  unavailable: "Gemini unavailable",
  invalid_response: "Gemini response failed validation",
  rate_limited: "Gemini rate limit reached",
  unconfigured: "Gemini settings missing or invalid",
  unsafe_input: "Request needs rephrasing",
};

type ResultProps = { people: Pref[]; pick?: number; previous?: Pref };
function Results(props: ResultProps) {
  const [decisionId] = useState(() => crypto.randomUUID());
  const [mode, setMode] = useState<MealMode>("auto");
  const [cheap, sort] = useState(false);
  const [recent, change] = useState<string[]>([]);
  const action: Action =
    props.pick !== undefined
      ? "surprise"
      : cheap
        ? "optimize"
        : props.previous
          ? "refine"
          : "recommendations";
  return (
    <div id="meal-results" tabIndex={-1} className="stack scroll-mt-4">
      {props.people.length === 1 && (
        <div className="flex gap-2 flex-wrap items-center">
          {(["auto", "single", "combo"] as const).map((value) => (
            <button
              key={value}
              className="chip"
              aria-pressed={mode === value}
              onClick={() => setMode(value)}
            >
              {
                { auto: "All meals", single: "Single dishes", combo: "Combos" }[
                  value
                ]
              }
            </button>
          ))}
          {props.pick === undefined && (
            <button
              className="chip sm:ml-auto"
              aria-pressed={cheap}
              onClick={() => sort(!cheap)}
            >
              Cheapest first
            </button>
          )}
        </div>
      )}
      <MealList
        key={JSON.stringify([props, action, mode, recent])}
        {...props}
        decisionId={decisionId}
        action={action}
        mode={mode}
        recent={recent}
        change={change}
      />
    </div>
  );
}
function MealList({
  decisionId,
  people,
  pick,
  previous,
  action,
  mode,
  recent,
  change,
}: ResultProps & {
  decisionId: string;
  action: Action;
  mode: MealMode;
  recent: string[];
  change: (ids: string[]) => void;
}) {
  const { data, profile, now, clock, track } = useStudent();
  const active = data.menu.find(
    ({ window: w }) =>
      w.weekday === clock.weekday &&
      w.start_minute <= clock.minutes &&
      clock.minutes < w.end_minute,
  );
  const { memory, ids } = recall(profile, now);
  const [rows, show] = useState<Match[]>();
  const [decision, describe] = useState<Decision>();
  const [failed, fail] = useState(false);
  const [attempt, retry] = useState(0);
  const single = people.length === 1;
  const request = JSON.stringify(
    single
      ? {
          campus_id: data.campus.id,
          preferences: people[0],
          mode,
          seed: pick ?? 0,
          recent_ids: [...new Set([...recent, ...ids])].slice(0, 20),
          memory,
          entry: active ? profile.entries[active.window.id] : undefined,
          previous: action === "refine" ? previous : undefined,
        }
      : { campus_id: data.campus.id, people },
  );
  useEffect(() => {
    let active = true;
    const body = JSON.parse(request);
    if (single) {
      const p: Pref = body.preferences;
      track({
        kind: "recommendation_requested",
        decision_id: decisionId,
        campus_id: body.campus_id,
        budget: p.budget,
        category: (
          p.soft?.foods?.[0] ||
          p.soft?.cuisines?.[0] ||
          p.soft?.meal_type ||
          p.term ||
          ""
        ).slice(0, 60),
      });
    }
    const operation = single
      ? recommend(action, body).then((result) => {
          if (active) describe(result);
          return result.matches;
        })
      : preview("matches", body);
    operation
      .then((list) => {
        if (active) show(list);
      })
      .catch(() => {
        if (active) fail(true);
      });
    return () => {
      active = false;
    };
  }, [request, attempt, single, action, active?.window.id, track, decisionId]);
  useEffect(() => {
    if (
      single &&
      rows?.some((m) =>
        m.dish_ids.every((id) => data.foods.some((f) => f.dish.id === id)),
      )
    )
      track({
        kind: "recommendation_viewed",
        category: "",
        campus_id: data.campus.id,
        decision_id: decisionId,
      });
  }, [single, rows, track, data, decisionId]);
  if (failed)
    return (
      <Empty>
        Couldn’t reach the kitchen.{" "}
        <button
          className="action"
          onClick={() => {
            fail(false);
            retry(attempt + 1);
          }}
        >
          Retry
        </button>
      </Empty>
    );
  if (!rows)
    return (
      <div
        role="status"
        className="h-60 motion-safe:animate-pulse rounded-3xl grid place-items-center bg-orange-100"
      >
        Checking meals and prices…
      </div>
    );
  const matches = rows.filter((m) =>
    m.dish_ids.every((id) => data.foods.some((f) => f.dish.id === id)),
  );
  const note = decision?.mess?.active ? (
    <MessNote decisionId={decisionId} check={decision.mess} />
  ) : null;
  if (!matches.length)
    return (
      <>
        {note}
        <Empty>
          {single ? (
            <>
              <strong>
                {decision?.limitation ?? "Meals unavailable. Please refresh."}
              </strong>
              {decision?.minimum_paise != null && (
                <p>
                  Lowest eligible total before your cap is{" "}
                  {money(decision.minimum_paise)}.
                </p>
              )}
              {decision?.alternatives?.map((a) => (
                <p key={a}>{a}</p>
              ))}
            </>
          ) : (
            "No common dish fits everyone’s diet and budget."
          )}
        </Empty>
      </>
    );
  if (!single) {
    const first = matches[0];
    const d = data.foods.find((f) => f.dish.id === first.dish_id)!.dish;
    return (
      <div className="panel grid gap-5 sm:grid-cols-2">
        <div className="rounded-2xl overflow-hidden aspect-[1.5]">
          <Picture name={d.name} />
        </div>
        <div className="stack">
          <p className="demo">Group pick · one serving each</p>
          <h2>{d.name}</h2>
          <p>
            Lowest match {first.score}/100 · {d.eta_minutes} min
          </p>
          <p>
            Final total <strong>{money(first.quote.total_paise)}</strong>
          </p>
          <ul>
            {first.shares.map((share, i) => (
              <li key={i} className="between py-2 border-b border-stone-200">
                {i ? "Friend " + i : "You"}
                <b>{money(share)}</b>
              </li>
            ))}
          </ul>
          <p className="muted">Shared proposal only. No payment or delivery.</p>
        </div>
      </div>
    );
  }
  const visible = matches;
  return (
    <div className="stack">
      {decision?.mess?.status === "mess" && note}
      <p aria-live="polite" className="font-bold">
        {pick !== undefined
          ? "Your surprise pick"
          : visible.length +
            (visible.length === 1 ? " match" : " matches")}{" "}
        · {data.campus.city}
      </p>
      <div className="foodgrid">
        {visible.map((m) => (
          <Card
            key={m.dish_ids.join()}
            match={m}
            decisionId={decisionId}
            cap={people[0].budget}
            food={{
              dish: data.foods.find((f) => f.dish.id === m.dish_id)!.dish,
              quote: m.quote,
            }}
          />
        ))}
      </div>
      <button
        className="action mx-auto"
        onClick={() =>
          change(recent.length ? [] : matches.flatMap((m) => m.dish_ids))
        }
      >
        {recent.length ? "Reset variety" : "Favor different dishes"}
      </button>
      {decision?.mess?.status !== "mess" && note}
    </div>
  );
}
export function Assistant() {
  const { profile, prompt, ask } = useStudent();
  const [history, set] = useState<string[]>([]);
  const [index, next] = useState(0);
  const text = prompt?.text ?? "";
  const query = prompt?.surprise ? "" : text;
  const [attempt, retry] = useState(0);
  const [reply, receive] = useState<{
    query: string;
    attempt: number;
    intent?: Intent;
  }>();
  useEffect(() => {
    if (!query) return;
    const controller = new AbortController();
    extract(query, controller.signal)
      .then((intent) => {
        if (!controller.signal.aborted) receive({ query, attempt, intent });
      })
      .catch(() => {
        if (!controller.signal.aborted) receive({ query, attempt });
      });
    return () => controller.abort();
  }, [query, attempt]);
  const current =
    reply?.query === query && reply.attempt === attempt ? reply : undefined;
  const intent = current?.intent;
  const parsed =
    query && !intent
      ? current
        ? "Couldn’t read your request."
        : "Reading your request…"
      : interpret(intent, prompt?.prefs ?? blank, profile.diet);
  const p = typeof parsed === "string" ? (prompt?.prefs ?? blank) : parsed;
  function edit(prefs: Pref) {
    ask({ prefs, text: "", surprise: false });
  }
  const blocked = Boolean(
    intent?.hard_constraints.allergens?.length ||
    (intent && typeof parsed === "string" && !intent.clarification_question),
  );
  const needsScope =
    typeof parsed !== "string" &&
    (p.size ?? 1) > 1 &&
    p.budget !== null &&
    !p.scope;
  const tags: Partial<Record<keyof Pref, string>> = {
    budget: p.budget !== null ? "Up to " + money(p.budget) : "",
    diet: p.diet !== "any" ? diets[p.diet] : "",
    minutes: p.minutes ? p.minutes + " min" : "",
    hunger: p.hunger ? p.hunger + " hunger" : "",
    size: p.size ? p.size + " people" : "",
    scope: p.scope?.replace("_", " "),
    excluded_foods: p.excluded_foods.length
      ? "No " + p.excluded_foods.join(", ")
      : "",
    soft: [
      p.soft?.meal_type,
      ...(p.soft?.cuisines ?? []),
      ...(p.soft?.tastes ?? []),
      ...(p.soft?.nutrition ?? []),
    ]
      .filter(Boolean)
      .join(" · ")
      .replaceAll("_", " "),
    term: p.term,
    mood: p.mood,
  };
  return (
    <div className="stack">
      <div className="panel text-center">
        <div className="max-w-[714px] mx-auto space-y-3 mb-5 text-left">
          {history.map((msg, i) => (
            <p className="ml-auto w-fit max-w-full break-words muted" key={i}>
              {msg}
            </p>
          ))}
          {text && (
            <p className="bg-orange-100 rounded-2xl rounded-br-sm px-5 py-3 ml-auto w-fit max-w-full break-words">
              {text}
            </p>
          )}
          <div className="flex gap-3 items-start">
            <Sparkles className="text-orange-600 shrink-0" />
            <p role="status">
              {typeof parsed === "string"
                ? parsed
                : needsScope
                  ? "Is that budget for the group or per person?"
                  : prompt
                    ? "Here’s what I picked up. Tap a preference to remove it."
                    : "Tell me your budget, mood and time. Try “Filling veg lunch under ₹150 in 25 minutes”."}
            </p>
          </div>
          <div className="flex gap-2 flex-wrap">
            {current && !intent && (
              <button className="action" onClick={() => retry(attempt + 1)}>
                Retry
              </button>
            )}
            {needsScope && (
              <>
                <button
                  className="action"
                  onClick={() => edit({ ...p, scope: "total" })}
                >
                  Total budget
                </button>
                <button
                  className="action"
                  onClick={() => edit({ ...p, scope: "per_person" })}
                >
                  Per person
                </button>
              </>
            )}
            {(Object.keys(tags) as (keyof Pref)[]).map(
              (k) =>
                tags[k] && (
                  <button
                    key={k}
                    className="chip capitalize"
                    disabled={
                      !!(query && !current) ||
                      blocked ||
                      (k === "diet" && p.diet === profile.diet)
                    }
                    onClick={() => edit({ ...p, [k]: blank[k] })}
                  >
                    {tags[k]}
                    {k === "diet" && p.diet === profile.diet ? (
                      " · profile"
                    ) : (
                      <X size={14} />
                    )}
                  </button>
                ),
            )}
            {prompt && typeof parsed !== "string" && !needsScope && (
              <a
                className="action px-4 rounded-full bg-orange-100"
                href="#meal-results"
              >
                View meal results ↓
              </a>
            )}
            {prompt && (
              <button
                className="action"
                onClick={() => {
                  ask(undefined);
                  set([]);
                }}
              >
                Start over
              </button>
            )}
          </div>
        </div>
        {query && !current ? (
          <p role="status" className="muted">
            Checking your preferences…
          </p>
        ) : blocked ? (
          <p className="muted">Start over to make a new request.</p>
        ) : (
          <Search
            assistant
            prefs={p}
            onChange={edit}
            submit={(msg, surprise) => {
              if (text) set([...history, text].slice(-3));
              next(index + 1);
              ask({ text: msg, prefs: p, surprise });
            }}
          />
        )}
        <p className="muted">
          Demo assistant ·{" "}
          {intent?.source === "gemini"
            ? "Gemini + local checks"
            : intent?.fallback_reason
              ? "Local fallback · " + fallbackMessages[intent.fallback_reason]
              : "Local rules"}{" "}
          · Allergy safety is unknown. Meal type and unsupported nutrition goals
          are shown for reference.
        </p>
      </div>
      {typeof parsed !== "string" && !needsScope && (
        <Results
          key={JSON.stringify([p, prompt?.surprise, index, text])}
          previous={
            query && history.length && prompt?.prefs && !prompt.prefs.size
              ? members(prompt.prefs)[0]
              : undefined
          }
          people={members(p)}
          pick={prompt?.surprise ? index : undefined}
        />
      )}
    </div>
  );
}
