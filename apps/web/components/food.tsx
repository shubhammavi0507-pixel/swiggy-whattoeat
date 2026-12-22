"use client";
import { feedbackFor } from "@/lib/memory";
import { Heart, Clock3, Plus, Check, ChevronDown, SearchX } from "lucide-react";
import { motion, useReducedMotion } from "motion/react";
import { useStudent } from "@/features/provider";
import { diets, money, type Food, type Match, type Quote } from "@/lib/student";
import { Button } from "./ui/button";
import Link from "next/link";
import { getImageProps } from "next/image";

// Serve the two 4×4 photo sheets through Next's image optimizer.
function sheet(src: string) {
  return (
    "url(" +
    getImageProps({ src, width: 768, height: 512, alt: "" }).props.src +
    ")"
  );
}
const mealsImage = sheet("/menu.png");
const snacksImage = sheet("/snacks.png");

const photos = [
  /chicken.*biryani|mutton.*biryani/i,
  /dosa/i,
  /roll/i,
  /noodle|thukpa/i,
  /chicken.*rice|chicken curry/i,
  /idli|vada/i,
  /rajma|chole|dal.*rice/i,
  /chaat|puri|bhel/i,
  /momo/i,
  /sandwich|toast/i,
  /paratha|thepla|roti|chapati/i,
  /tikka|paneer|kebab|chaap/i,
  /poha|upma|bath|lemon rice/i,
  /thali|meals|kulcha/i,
  /pav|pao|dabeli/i,
  /rice|biryani|bowl|salad|pulao/i,
];
const snacks = [
  /bhel/i,
  /sev puri/i,
  /corn chaat/i,
  /dahi|papdi/i,
  /samosa/i,
  /medu vada/i,
  /lemon rice|pulihora|tamarind/i,
  /curd rice/i,
  /palak paneer|matar paneer|paneer bhurji/i,
  /dal |khichdi|pappu/i,
  /fried rice|veg pulao|veg dum/i,
  /manchurian|chilli chicken|chilli paneer|chicken 65/i,
  /mishti|meetha|bebinca|jigarthanda|kesari/i,
  /chop|cutlet|punugulu|pakora/i,
  /vada pav|dabeli/i,
  /parotta/i,
];
export function Picture({ name }: { name: string }) {
  const snack = snacks.findIndex((p) => p.test(name));
  const i = snack >= 0 ? snack : photos.findIndex((p) => p.test(name));
  return i < 0 ? (
    <div
      className="grid h-full place-items-center text-6xl bg-orange-100"
      aria-hidden
    >
      {/doi|meetha|poli|bebinca|jigarthanda/i.test(name) ? "🍮" : "🍲"}
    </div>
  ) : (
    <div
      aria-hidden
      className="h-full bg-[#efdfcf]"
      style={{
        backgroundImage: snack >= 0 ? snacksImage : mealsImage,
        backgroundSize: "404% 404%",
        backgroundPosition:
          (((i % 4) * 101 + 0.5) / 304) * 100 +
          "% " +
          ((Math.floor(i / 4) * 101 + 0.5) / 304) * 100 +
          "%",
      }}
    />
  );
}
export function Empty({
  children = "Try a different filter or another campus.",
}: {
  children?: React.ReactNode;
}) {
  return (
    <div className="panel text-center col-span-full" role="status">
      <SearchX className="mx-auto mb-3 text-orange-600" />
      <p>{children}</p>
    </div>
  );
}
export function DietMark({ diet }: { diet: string }) {
  const veg = diet !== "non-vegetarian";
  return (
    <span
      title={diet}
      className={
        "bg-white border-[1.5px] inline-grid place-items-center size-4 shrink-0 rounded-[3px] " +
        (veg ? "text-green-700" : "text-red-700")
      }
    >
      <i className="bg-current rounded-full size-2" />
      <span className="sr-only">{diet}</span>
    </span>
  );
}
export function Breakdown({ quote: q }: { quote: Quote }) {
  return (
    <dl className="text-sm space-y-3">
      {Object.entries({
        Food: q.subtotal_paise,
        Packaging: q.packaging_paise,
        Delivery: q.delivery_paise,
        Platform: q.platform_paise,
        Tax: q.tax_paise,
        Coupon: -q.discount_paise,
        "Final total": q.total_paise,
      }).map(([name, n]) => (
        <div
          key={name}
          className="between last:border-t last:pt-3 last:font-bold last:text-lg border-stone-200"
        >
          <dt>{name}</dt>
          <dd>{money(n)}</dd>
        </div>
      ))}
    </dl>
  );
}
export function Card({
  decisionId,
  food,
  match,
  cap = null,
}: {
  food: Food;
  match?: Match;
  decisionId?: string;
  cap?: number | null;
}) {
  const { data, profile, update, add } = useStudent();
  const { dish: d, quote } = food;
  const reduceMotion = useReducedMotion();
  const liked = profile.favorites.includes(d.id);
  const extras =
    match?.dish_ids
      .slice(1)
      .map((id) => data.foods.find((f) => f.dish.id === id)!) ?? [];
  const dishes = [d, ...extras.map((f) => f.dish)];
  const name = dishes.map((item) => item.name).join(" + ");
  const added = dishes.every((item) =>
    profile.cart.some((l) => l.id === item.id),
  )
    ? profile.cart.find((l) => l.id === d.id)
    : undefined;
  return (
    <motion.article
      whileHover={reduceMotion ? undefined : { y: -3 }}
      transition={{ duration: 0.18 }}
      className="flex flex-col min-w-0 rounded-[22px] border border-[#ebdfd6] bg-white overflow-hidden shadow-[0_5px_15px_#51260006] focus-within:border-orange-500 hover:shadow-[0_10px_26px_#51260014] motion-safe:transition-shadow"
    >
      <div className="relative aspect-[1.64] overflow-hidden">
        <div className="flex h-full">
          {dishes.map((item) => (
            <div className="flex-1" key={item.id}>
              <Picture name={item.name} />
            </div>
          ))}
        </div>
        <button
          className="absolute right-3 top-3 grid place-items-center size-11 rounded-full bg-white/95 shadow-sm"
          aria-pressed={liked}
          aria-label={"Save " + d.name}
          onClick={() =>
            update({
              favorites: liked
                ? profile.favorites.filter((x) => x !== d.id)
                : [...profile.favorites, d.id],
            })
          }
        >
          <Heart
            size={21}
            fill={liked ? "#e33d34" : "none"}
            color={liked ? "#e33d34" : "currentColor"}
          />
        </button>
        <span className="absolute bottom-3 left-3 rounded-lg px-2 py-1.5 text-xs font-bold flex items-center gap-1.5 bg-white">
          <Clock3 size={14} />
          {match?.eta_minutes ?? d.eta_minutes} min
        </span>
        {match && (
          <b className="absolute top-3 left-3 bg-[#12573b] text-white text-xs px-3 py-2 rounded-full">
            {match.score}/100 match
          </b>
        )}
      </div>
      <div className="p-4 flex flex-col flex-1">
        <div className="flex gap-2 items-center">
          {dishes.map((item) => (
            <DietMark key={item.id} diet={item.diet} />
          ))}
          <h3 className="text-[17px] leading-tight">{name}</h3>
        </div>
        <p className="text-[13px] text-stone-600 mt-1.5">
          {
            data.restaurants.find((s) => s.restaurant.id === d.restaurant_id)
              ?.restaurant.name
          }
        </p>
        {match && (
          <p className="muted mt-3">
            {[match.reasons[0], match.reasons[2]].filter(Boolean).join(" · ")}
            <span className="block text-green-800 mt-1 text-xs font-semibold">
              {match.reasons.slice(3).join(" · ")}
            </span>
          </p>
        )}
        <div className="mt-auto pt-4 between">
          <div>
            <strong className="block text-xl font-extrabold tracking-tight">
              {money(quote.total_paise)}
            </strong>
            <span className="block text-xs text-stone-600">
              All fees included
            </span>
          </div>
          {added ? (
            <Button asChild variant="outline" className="px-3 text-green-800">
              <Link href="/cart">
                <Check size={15} />
                Cart ({added.quantity})
              </Link>
            </Button>
          ) : (
            <Button
              aria-label={"Add " + name + " to cart"}
              onClick={() => add(food, cap, extras, decisionId)}
              className="bg-[#fff4e9] rounded-xl text-orange-800 border border-[#ffb87b] hover:bg-orange-100 min-h-11 px-4 gap-1.5"
            >
              Add <Plus size={16} />
            </Button>
          )}
        </div>
        {match &&
          dishes.map((item) => (
            <div
              key={item.id}
              className="flex gap-2 flex-wrap items-center mt-2 text-xs"
              role="group"
              aria-label={"Feedback for " + item.name}
            >
              {dishes.length > 1 && <span className="w-full">{item.name}</span>}
              {([1, -1] as const).map((v) => (
                <button
                  key={v}
                  className="chip"
                  aria-pressed={profile.memory.feedback[item.id]?.vote === v}
                  onClick={() =>
                    update({
                      memory: feedbackFor(profile, item.id, item.name, v),
                    })
                  }
                >
                  {v === 1 ? "Like" : "Less often"}
                </button>
              ))}
            </div>
          ))}
        <details className="mt-2 text-sm">
          <summary className="flex min-h-11 items-center gap-1 text-stone-600 font-semibold">
            {match ? "Why this match?" : "Meal details"}
            <ChevronDown size={15} />
          </summary>
          <p className="muted mb-3">
            {dishes
              .map(
                (item) =>
                  diets[item.diet] +
                  " · " +
                  item.grams +
                  " g · ~" +
                  item.kcal +
                  " kcal · " +
                  item.protein_g +
                  " g protein",
              )
              .join(" / ")}
            . Illustrative nutrition. Allergen information unavailable.
          </p>
          {match && (
            <div className="bg-green-50 rounded-xl p-3 mb-3">
              {Object.entries(match.points).map(([label, n]) => (
                <p key={label} className="between capitalize">
                  {label}
                  <b>+{n}</b>
                </p>
              ))}
              <small>
                Missing preferences and unknown ratings receive half credit.
                Variety uses recent picks when supplied.
              </small>
            </div>
          )}
          <Breakdown quote={quote} />
        </details>
      </div>
    </motion.article>
  );
}
