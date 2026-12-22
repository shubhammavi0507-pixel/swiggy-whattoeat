"use client";
import { ArrowRight, Sparkles, Dices } from "lucide-react";
import { useState } from "react";
import { moods, money, type Pref, type Mood } from "@/lib/student";

export function Search({
  prefs,
  onChange,
  submit,
  assistant = false,
}: {
  prefs: Pref;
  onChange: (p: Pref) => void;
  submit: (text: string, surprise: boolean) => void;
  assistant?: boolean;
}) {
  const [text, set] = useState("");
  return (
    <div className="mx-auto max-w-[714px] w-full">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          submit(text.trim(), false);
          if (assistant) set("");
        }}
        className="rounded-[20px] border border-[#ffd0a5] bg-white shadow-[0_6px_18px_#a1430010,0_3px_0_#f2b57f44] p-2 pl-4 sm:pl-6 flex items-center gap-3 focus-within:ring-2 ring-orange-500"
      >
        <Sparkles className="text-[#ef6a08] shrink-0" fill="#ffb954" />
        <input
          className="w-full min-w-0 outline-none! h-12 sm:h-14 text-base md:text-lg placeholder:text-stone-500"
          value={text}
          onChange={(e) => set(e.target.value)}
          maxLength={500}
          aria-label="Ask the food assistant"
          placeholder={
            assistant ? "Ask about a meal…" : "Try “Spicy under ₹150”"
          }
        />
        <button
          className="bg-brand rounded-[15px] hover:bg-orange-400 size-12 sm:size-14 shrink-0 grid place-items-center"
          aria-label="Find meals"
        >
          <ArrowRight size={25} strokeWidth={2.5} />
        </button>
      </form>
      <div className="search-chips flex gap-2 justify-center items-center flex-wrap mt-5">
        {[10000, 15000, 20000].map((n) => (
          <button
            key={n}
            className="chip"
            aria-pressed={prefs.budget === n}
            onClick={() =>
              onChange({ ...prefs, budget: n === prefs.budget ? null : n })
            }
          >
            ≤&nbsp;{money(n)}
          </button>
        ))}
        <span className="hidden sm:block mx-1 h-6 border-l border-orange-200" />
        {(Object.keys(moods) as Mood[]).map(
          (m) =>
            m && (
              <button
                key={m}
                className="chip"
                aria-pressed={prefs.mood === m}
                onClick={() =>
                  onChange({ ...prefs, mood: prefs.mood === m ? "" : m })
                }
              >
                <span aria-hidden>{moods[m]}</span>
                {m}
              </button>
            ),
        )}
      </div>
      <button
        className="inline-flex gap-2 items-center min-h-11 text-[#a93d08] font-bold text-sm hover:underline mt-1"
        onClick={() => submit("Surprise me", true)}
      >
        <Dices size={19} className="-rotate-12" />
        Surprise me
      </button>
    </div>
  );
}
