"use client";
import { useEffect, useState, useMemo } from "react";
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Clock3,
  MousePointerClick,
  ShoppingBag,
  Wallet,
  RefreshCw,
  UsersRound,
  FlaskConical,
  Activity,
} from "lucide-react";
import { useStudent } from "./provider";
import { money } from "@/lib/student";
import { AccountError, type Query, type Report } from "@/lib/account";

const day = 86400000;
const date = (at: number) =>
  new Date(at + 330 * 60000).toISOString().slice(0, 10);
const percent = (n: number, d: number) =>
  d ? ((100 * n) / d).toFixed(1) + "%" : "No data";
const labels: Record<string, string> = {
  recommendation_requested: "Requests",
  recommendation_viewed: "Results viewed",
  recommendation_selected: "Selected",
  cart_item_added: "Item additions",
  checkout_started: "Checkout started",
  simulated_order_completed: "Simulated orders",
  group_created: "Groups created",
  group_optimized: "Groups optimized",
  feedback_submitted: "Feedback submitted",
  mess_chosen: "Mess choice changes",
};
const orange = "#eb700f",
  teal = "#087a70";

export function Analytics() {
  const { data, now, analystCampuses } = useStudent();
  const [source, choose] = useState<Query["source"]>("synthetic");
  const [campus, select] = useState(data.campus.id);
  const [from, start] = useState(date(now - 6 * day));
  const [to, end] = useState(date(now));
  const [revision, refresh] = useState(0);
  const demo = source === "synthetic";
  const available = data.campuses.filter(
    (c) => demo || analystCampuses.includes(c.id),
  );
  const valid =
    from &&
    to &&
    from >= "1970-01-01" &&
    from <= to &&
    Date.parse(to) - Date.parse(from) < 90 * day;
  const query = useMemo(
    () => ({ campus_id: campus, source, start: from, end: to }),
    [campus, source, from, to],
  );
  return (
    <div className="stack">
      <div className="panel stack">
        <div className="between flex-wrap gap-3">
          <div
            className="flex flex-wrap gap-2"
            role="group"
            aria-label="Data source"
          >
            <button
              className="chip"
              aria-pressed={demo}
              onClick={() => choose("synthetic")}
            >
              <FlaskConical size={16} />
              Synthetic demo
            </button>
            <button
              className="chip"
              aria-pressed={!demo}
              onClick={() => {
                if (!analystCampuses.includes(campus))
                  select(analystCampuses[0] ?? campus);
                choose("observed");
              }}
            >
              <Activity size={16} />
              Observed prototype
            </button>
          </div>
          {!!available.length && (
            <button
              className="action gap-2"
              onClick={() => refresh((n) => n + 1)}
            >
              <RefreshCw size={16} />
              Refresh
            </button>
          )}
        </div>
        <p className="muted">
          {demo
            ? "Synthetic demo · Generated examples for the last 30 days. No observed activity is included."
            : "Observed prototype · Recorded interactions with a synthetic menu. Orders and delivery are simulated."}{" "}
          These figures do not measure real-world sales or business impact.
        </p>
        {!!available.length && (
          <div className="grid md:grid-cols-[1.5fr_1fr_1fr_auto] gap-3 items-end">
            <label>
              Report campus
              <select
                className="field"
                value={campus}
                onChange={(e) => select(e.target.value)}
              >
                {available.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} · {c.city}
                  </option>
                ))}
              </select>
            </label>
            <label>
              From
              <input
                type="date"
                className="field"
                value={from}
                onChange={(e) => start(e.target.value)}
              />
            </label>
            <label>
              Through
              <input
                type="date"
                className="field"
                value={to}
                onChange={(e) => end(e.target.value)}
              />
            </label>
            <div className="flex gap-2 pb-0.5">
              {[7, 30].map((n) => (
                <button
                  className="chip whitespace-nowrap"
                  key={n}
                  onClick={() => {
                    start(date(now - (n - 1) * day));
                    end(date(now));
                  }}
                >
                  {n} days
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
      {!available.length ? (
        <div className="panel stack">
          <h2>Analyst access required</h2>
          <p>
            Observed reports are restricted to approved campuses. Ask the demo
            administrator for access using your registered profile’s analyst
            access ID.
          </p>
        </div>
      ) : !valid ? (
        <p role="alert">
          Select 1 to 90 days in order, inclusive of both dates (IST).
        </p>
      ) : (
        <Load
          key={JSON.stringify([query, revision])}
          query={query}
          retry={() => refresh((n) => n + 1)}
        />
      )}
    </div>
  );
}
function Load({ query, retry }: { query: Query; retry: () => void }) {
  const { analytics } = useStudent();
  const [data, set] = useState<Report>();
  const [error, fail] = useState("");
  useEffect(() => {
    let active = true;
    analytics(query)
      .then((value) => {
        if (value.source !== query.source) throw Error();
        if (active) set(value);
      })
      .catch((e) => {
        if (active)
          fail(
            e instanceof AccountError && e.status === 403
              ? "Analyst access required."
              : "Report unavailable. Check your connection.",
          );
      });
    return () => {
      active = false;
    };
  }, [analytics, query]);
  if (error)
    return (
      <div className="panel" role="alert">
        {error}{" "}
        <button className="action" onClick={retry}>
          Retry
        </button>
      </div>
    );
  if (!data)
    return (
      <div className="panel h-64 motion-safe:animate-pulse" role="status">
        Loading campus report…
      </div>
    );
  if (!Object.values(data.counts).some(Boolean))
    return (
      <p className="panel" role="status">
        No data in this range.
      </p>
    );
  return <Dashboard report={data} />;
}
function Distribution({
  title,
  items,
  color,
}: {
  title: string;
  items: Record<string, number>;
  color: string;
}) {
  const rows = Object.entries(items).map(([label, count]) => ({
    label,
    count,
  }));
  return (
    <section className="panel stack">
      <h2>{title}</h2>
      {!rows.some((r) => r.count) ? (
        <p>No data</p>
      ) : (
        <>
          <div style={{ height: Math.max(180, rows.length * 35) }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                title={title}
                layout="vertical"
                data={rows}
                margin={{ right: 32 }}
              >
                <XAxis type="number" hide />
                <YAxis
                  type="category"
                  dataKey="label"
                  width={98}
                  fontSize={12}
                  interval={0}
                  tickLine={false}
                  axisLine={false}
                />
                <Tooltip cursor={{ fill: "#fff4e9" }} />
                <Bar
                  dataKey="count"
                  name="Requests"
                  fill={color}
                  radius={[0, 6, 6, 0]}
                  barSize={17}
                  label={{ position: "right", fontSize: 12 }}
                  isAnimationActive={false}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <ul className="sr-only">
            {rows.map((r) => (
              <li key={r.label}>
                {r.label} · {r.count}
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}
function Dashboard({ report: r }: { report: Report }) {
  const f = r.funnel;
  const requests = f.recommendation_requested;
  const kpis = [
    {
      title: "Avg. decision time",
      value:
        r.decision_ms === null
          ? "No data"
          : (r.decision_ms / 1000).toFixed(1) + " s",
      hint: "Request to first selection",
      icon: Clock3,
    },
    {
      title: "Selection rate",
      value: percent(f.recommendation_selected, f.recommendation_viewed),
      hint: "Of viewed shortlists",
      icon: MousePointerClick,
    },
    {
      title: "Order conversion",
      value: percent(f.simulated_order_completed, requests),
      hint: "Of recommendation requests",
      icon: ShoppingBag,
    },
    {
      title: "Avg. order value",
      value: r.orders ? money(Math.round(r.value / r.orders)) : "No data",
      hint: r.orders + " simulated orders",
      icon: Wallet,
    },
  ];
  const categories = Object.fromEntries(
    Object.entries(r.categories)
      .filter(([k]) => k !== "Unspecified")
      .slice(0, 6),
  );
  const metrics = [
    [
      "Budget adherence",
      percent(r.compliant, r.capped),
      r.compliant + " of " + r.capped + " capped orders within budget",
    ],
    [
      "Repeat usage",
      percent(r.returning, r.users),
      r.returning + " of " + r.users + " accounts requested on multiple days",
    ],
    [
      "Student satisfaction",
      r.stars === null ? "No data" : r.stars.toFixed(2) + " / 5",
      r.ratings + " rated orders · latest rating in range",
    ],
    [
      "Mess uptake",
      percent(r.mess, requests),
      r.mess + " requests ending in a prepaid choice",
    ],
  ];
  return (
    <>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        {kpis.map(({ title, value, hint, icon: Icon }, i) => (
          <section
            className={
              "panel p-4! md:p-5! " + (i === 2 ? "bg-ink! text-white" : "")
            }
            key={title}
          >
            <Icon size={21} className="text-brand mb-4" />
            <h3 className="text-sm">{title}</h3>
            <p className="text-xl sm:text-3xl font-extrabold tracking-tight my-1 break-words">
              {value}
            </p>
            <p className="text-xs opacity-80">{hint}</p>
          </section>
        ))}
      </div>
      <div className="grid lg:grid-cols-[1.4fr_1fr] gap-5">
        <section className="panel stack">
          <h2>Campus demand</h2>
          <div className="flex gap-5 flex-wrap text-sm font-bold">
            <span className="text-orange-800">{requests} requests</span>
            <span className="text-teal-800">{r.orders} simulated orders</span>
          </div>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart
                title="Daily requests and simulated orders"
                data={r.daily}
                margin={{ right: 15, top: 8 }}
              >
                <CartesianGrid vertical={false} stroke="#eee4db" />
                <XAxis
                  dataKey="day"
                  tickFormatter={(v) => String(v).slice(5)}
                  fontSize={12}
                  axisLine={false}
                  tickLine={false}
                  minTickGap={12}
                />
                <YAxis
                  width={32}
                  fontSize={12}
                  allowDecimals={false}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip />
                <Area
                  name="Requests"
                  dataKey="requests"
                  fill={orange}
                  stroke={orange}
                  strokeWidth={3}
                  dot={r.daily.length === 1}
                  fillOpacity={0.11}
                  isAnimationActive={false}
                />
                <Area
                  name="Simulated orders"
                  dataKey="orders"
                  fill={teal}
                  stroke={teal}
                  strokeWidth={3}
                  dot={r.daily.length === 1}
                  fillOpacity={0.09}
                  isAnimationActive={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          <p className="muted">
            {money(r.value)} in simulated order value · All orders placed in
            range
          </p>
        </section>
        <section className="panel stack">
          <h2>Conversion funnel</h2>
          {Object.entries(f)
            .filter(([key]) => key !== "cart_item_added")
            .map(([key, value]) => (
              <div key={key}>
                <div className="between text-sm mb-1 gap-2">
                  <span>
                    {key === "recommendation_selected"
                      ? "Added from shortlist"
                      : labels[key]}
                  </span>
                  <b className="shrink-0">
                    {value} · {percent(value, requests)}
                  </b>
                </div>
                <div className="bg-orange-50 rounded-full h-2">
                  <div
                    className="bg-brand rounded-full h-full"
                    style={{
                      width: (requests ? (100 * value) / requests : 0) + "%",
                    }}
                  />
                </div>
              </div>
            ))}
          <p className="muted">
            Distinct requests started in range, including later outcomes. Only
            linked orders count here.
          </p>
        </section>
      </div>
      <div className="grid md:grid-cols-2 gap-5">
        <Distribution
          title="Budget distribution"
          items={r.budgets}
          color={orange}
        />
        <div className="stack">
          <Distribution
            title="Most requested categories"
            items={categories}
            color={teal}
          />
          <p className="muted px-2">
            Top six food, cuisine or meal labels ·{" "}
            {r.categories.Unspecified ?? 0} requests without a recognized
            category
          </p>
        </div>
        <section className="panel stack">
          <h2>Recommendation performance</h2>
          {metrics.map(([name, value, hint]) => (
            <div key={name}>
              <div className="between gap-2 flex-wrap">
                <h3 className="text-base">{name}</h3>
                <b>{value}</b>
              </div>
              <p className="muted">{hint}</p>
            </div>
          ))}
        </section>
        <section className="panel stack">
          <UsersRound size={29} className="text-orange-700" />
          <h2>Group orders</h2>
          <div className="grid grid-cols-2 gap-3">
            {[
              ["Created", r.groups],
              ["Optimized", r.optimized],
              ["Completion", percent(r.optimized, r.groups)],
              [
                "Est. delivery savings",
                r.optimized ? money(r.savings) : "No data",
              ],
            ].map(([name, value]) => (
              <div key={name}>
                <p className="muted">{name}</p>
                <b className="text-xl break-words">{value}</b>
              </div>
            ))}
          </div>
          <p className="muted">
            Completion means the group found a feasible proposal. Estimated
            savings compare separate deliveries with one shared delivery from
            the same restaurant. No orders were placed by the group engine.
          </p>
        </section>
      </div>
      <section className="panel stack">
        <h2>Daily breakdown</h2>
        <div
          className="overflow-auto max-h-96"
          tabIndex={0}
          role="region"
          aria-label="Daily activity"
        >
          <table className="w-full text-left whitespace-nowrap text-sm tabular-nums">
            <caption className="text-left muted">
              {r.source === "synthetic"
                ? "Synthetic demo"
                : "Observed prototype"}{" "}
              · Inclusive dates in IST
            </caption>
            <thead>
              <tr>
                {[
                  "Date",
                  "Requests",
                  "Selected",
                  "Mess",
                  "Orders",
                  "Simulated value",
                ].map((k) => (
                  <th className="p-3 sticky top-0 bg-white" key={k}>
                    {k}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {r.daily.map((d) => (
                <tr className="border-t border-orange-100" key={d.day}>
                  {[
                    d.day,
                    d.requests,
                    d.selected,
                    d.mess,
                    d.orders,
                    money(d.value),
                  ].map((value, i) => (
                    <td key={i} className="p-3">
                      {value}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <details>
          <summary className="action">Event counts by activity date</summary>
          {Object.entries(r.counts).map(([key, n]) => (
            <div className="between py-1 text-sm" key={key}>
              <span>{labels[key]}</span>
              <b>{n}</b>
            </div>
          ))}
        </details>
      </section>
    </>
  );
}
