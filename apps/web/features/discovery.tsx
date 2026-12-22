"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import Image from "next/image";
import Link from "next/link";
import {
  ArrowRight,
  Flame,
  Users,
  Utensils,
  Search as SearchIcon,
  Heart,
  ArrowUpRight,
} from "lucide-react";
import { useStudent } from "./provider";
import { Search } from "@/components/search";
import { Card, Empty } from "@/components/food";
import { Campus } from "@/components/navigation";
import {
  blank,
  diets,
  compatible,
  money,
  paise,
  type Diet,
  type Food,
} from "@/lib/student";
import { Button } from "@/components/ui/button";

const trends = [
  "Chicken Dum Biryani",
  "Masala Dosa",
  "Paneer Kathi Roll",
  "Veg Hakka Noodles",
  "Veg Steamed Momos",
  "Paneer Tikka",
  "Pav Bhaji",
  "Aloo Paratha",
  "Malabar Chicken Biryani",
  "Podi Dosa",
  "Paneer Millet Bowl",
  "Vegetable Chop",
  "Rajma Chawal",
  "Idli Sambar",
  "Chicken Hakka Noodles",
  "Bombay Veg Sandwich",
  "Kanda Poha",
  "Paneer Paratha",
  "Veg Dum Biryani",
  "Dahi Puri",
  "Paneer Momos",
  "Chana Millet Salad",
  "Ragi Dosa",
];
function popularity(f: Food) {
  const i = trends.indexOf(f.dish.name);
  return i === -1 ? 999 : i;
}
export function Home() {
  const { profile, data, ask, clock } = useStudent();
  const router = useRouter();
  const [p, set] = useState(blank);
  const list = data.foods
    .filter(
      ({ dish: d, quote: q }) =>
        compatible(profile.diet, d.diet) &&
        (p.budget === null || q.total_paise <= p.budget) &&
        (!p.mood ||
          (p.mood === "Comfort"
            ? d.tastes.some((t) => ["mild", "creamy", "savoury"].includes(t))
            : p.mood === "Light"
              ? d.kcal <= 350
              : d.tastes.some((t) => t === p.mood.toLowerCase()))),
    )
    .sort((a, b) => popularity(a) - popularity(b));
  const today = data.menu.filter((m) => m.window.weekday === clock.weekday);
  const next =
    today.find((m) => m.window.end_minute > clock.minutes) ?? today.at(-1);
  const own = next && profile.entries[next.window.id];
  return (
    <>
      <div className="sm:hidden text-center">
        <Campus />
      </div>
      <section className="relative overflow-hidden bg-[#fff0df] border-b border-orange-100 text-center pt-6 pb-3 sm:pt-10 sm:pb-5">
        <div className="max-w-[1510px] absolute inset-0 mx-auto pointer-events-none">
          <Image
            src="/samosa.svg"
            alt=""
            unoptimized
            width={320}
            height={280}
            className="hero-art left-[1%] -rotate-[12deg]"
          />
          <Image
            src="/noodles.svg"
            alt=""
            unoptimized
            width={540}
            height={420}
            className="hero-art right-[1%] rotate-[9deg]"
          />
        </div>
        <div className="relative wrap">
          <p className="font-semibold text-stone-700 text-lg break-words">
            Hey, {profile.name} 👋
          </p>
          <h1 className="text-[36px] sm:text-[46px] lg:text-[56px] leading-[1.08] mt-2 mb-7 sm:mb-9 tracking-[-.05em]">
            What are you{" "}
            <span className="text-[#c44b00] relative inline-block">
              craving?
              <svg
                className="absolute -bottom-2 inset-x-0 w-full"
                aria-hidden
                viewBox="0 0 210 13"
              >
                <path
                  d="M4 10Q98 -3 206 7Q99 4 4 10"
                  fill="#fc8019"
                  stroke="#fc8019"
                  strokeWidth="3"
                  strokeLinecap="round"
                />
              </svg>
            </span>
          </h1>
          <Search
            prefs={p}
            onChange={set}
            submit={(text, surprise) => {
              ask({ text, prefs: p, surprise });
              router.push("/assistant");
            }}
          />
        </div>
      </section>
      <div className="wrap pt-7 md:pt-9">
        <div className="between mb-5">
          <h2 className="flex items-center gap-2">
            <Flame size={27} stroke="#e95a04" fill="#fc8019" />
            Trending on campus
          </h2>
          <Link className="action shrink-0" href="/discover">
            View all <ArrowRight size={17} />
          </Link>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 xl:gap-5">
          {list.slice(0, 4).map((f) => (
            <Card food={f} cap={p.budget} key={f.dish.id} />
          ))}
          {!list.length && (
            <Empty>
              Nothing matches yet.{" "}
              <button className="action" onClick={() => set(blank)}>
                Clear filters
              </button>
            </Empty>
          )}
        </div>
        <div className="grid gap-5 md:grid-cols-2 mt-7">
          <Link
            href="/mess"
            className="panel bg-[#e8f5e9]! border-[#cde6d2]! hover:shadow-md"
          >
            <div className="between">
              <h2 className="flex gap-3 items-center">
                <Utensils className="text-green-800" />
                Today’s mess
              </h2>
              <ArrowUpRight />
            </div>
            {next ? (
              <p className="mt-4 capitalize">
                <b>{next.window.meal}</b> ·{" "}
                {own
                  ? own.name +
                    (compatible(profile.diet, own.diet)
                      ? " · Personal entry"
                      : " · Outside your diet")
                  : next.items
                      .filter((i) => compatible(profile.diet, i.diet))
                      .map((i) => i.name)
                      .join(" & ") || "No compatible dishes"}
              </p>
            ) : (
              <p>Menu unavailable</p>
            )}
          </Link>
          <Link
            href="/group"
            className="panel bg-[#f0ebff]! border-[#e0d8fd]! hover:shadow-md"
          >
            <div className="between">
              <h2 className="flex gap-3 items-center">
                <Users className="text-purple-800" />
                Eating with friends?
              </h2>
              <ArrowUpRight />
            </div>
            <p className="mt-4">
              Find individual meals from one restaurant and split delivery.
            </p>
          </Link>
        </div>
      </div>
    </>
  );
}
export function Discover({ saved = false }: { saved?: boolean }) {
  const { data, profile } = useStudent();
  const [q, type] = useState("");
  const [diet, choose] = useState<Diet>("any");
  const [budget, cap] = useState("");
  const [cuisine, filter] = useState("");
  const [sort, order] = useState("Trending");
  const [only, save] = useState(saved);
  const [limit, show] = useState(12);
  const invalidBudget =
    !!budget &&
    (!/^\d+(?:\.\d{1,2})?$/.test(budget) || Number(budget) > 100000);
  const max = invalidBudget ? 0 : budget ? paise(budget) : null;
  const rows = data.foods
    .filter(
      ({ dish: d, quote }) =>
        compatible(profile.diet, d.diet) &&
        compatible(diet, d.diet) &&
        (!only || profile.favorites.includes(d.id)) &&
        (!cuisine || d.cuisine === cuisine) &&
        (max === null || quote.total_paise <= max) &&
        [
          d.name,
          d.cuisine,
          data.restaurants.find((r) => r.restaurant.id === d.restaurant_id)
            ?.restaurant.name,
        ]
          .join(" ")
          .toLowerCase()
          .includes(q.trim().toLowerCase()),
    )
    .sort((a, b) =>
      sort === "Fastest"
        ? a.dish.eta_minutes - b.dish.eta_minutes
        : sort === "Lowest price"
          ? a.quote.total_paise - b.quote.total_paise
          : sort === "Highest price"
            ? b.quote.total_paise - a.quote.total_paise
            : popularity(a) - popularity(b),
    );
  function clear() {
    type("");
    choose("any");
    cap("");
    filter("");
    order("Trending");
    save(false);
  }
  return (
    <div className="stack">
      <div className="panel stack">
        <div className="flex gap-2">
          <label className="flex items-center gap-2 field focus-within:ring-2 ring-orange-500">
            <SearchIcon size={19} />
            <input
              placeholder="Search dishes, cuisines or restaurants"
              className="w-full outline-none!"
              aria-label="Search dishes"
              value={q}
              onChange={(e) => type(e.target.value)}
              maxLength={80}
            />
          </label>
          <button
            aria-label="Saved dishes"
            className="chip"
            aria-pressed={only}
            onClick={() => save(!only)}
          >
            <Heart size={20} fill={only ? "currentColor" : "none"} />
          </button>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <label>
            Max total (₹)
            <input
              className="field"
              type="number"
              min="0"
              max="100000"
              step=".01"
              placeholder="No limit"
              value={budget}
              onChange={(e) => cap(e.target.value)}
            />
          </label>
          <label>
            Cuisine
            <select
              className="field"
              value={cuisine}
              onChange={(e) => filter(e.target.value)}
            >
              <option value="">All cuisines</option>
              {[...new Set(data.foods.map((f) => f.dish.cuisine))]
                .sort()
                .map((c) => (
                  <option key={c}>{c}</option>
                ))}
            </select>
          </label>
          <label>
            Diet
            <select
              className="field"
              value={diet}
              onChange={(e) => choose(e.target.value as Diet)}
            >
              {Object.entries(diets).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>
          <label>
            Sort by
            <select
              className="field"
              value={sort}
              onChange={(e) => order(e.target.value)}
            >
              {["Trending", "Lowest price", "Highest price", "Fastest"].map(
                (c) => (
                  <option key={c}>{c}</option>
                ),
              )}
            </select>
          </label>
        </div>
      </div>
      {invalidBudget && (
        <p role="alert">
          Enter a total between ₹0 and ₹100,000 with at most two decimal places.
        </p>
      )}
      <div className="between">
        <p aria-live="polite">
          {rows.length} dishes {max !== null ? " · up to " + money(max) : ""} ·{" "}
          {diets[profile.diet]} profile
        </p>
        <button className="action" onClick={clear}>
          Reset
        </button>
      </div>
      <div className="foodgrid">
        {rows.slice(0, limit).map((f) => (
          <Card key={f.dish.id} food={f} cap={max} />
        ))}
        {!rows.length && <Empty />}
      </div>
      {rows.length > limit && (
        <Button
          variant="outline"
          className="self-center"
          onClick={() => show(limit + 12)}
        >
          Show more dishes
        </Button>
      )}
    </div>
  );
}
