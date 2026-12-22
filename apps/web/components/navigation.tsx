"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useRef } from "react";
import {
  MapPin,
  ChevronDown,
  ShoppingBag,
  Soup,
  X,
  Compass,
  Users,
  Utensils,
  Wallet,
} from "lucide-react";
import { home, sections } from "@/lib/sections";
import { useStudent } from "@/features/provider";
export function Campus() {
  const { data, campus } = useStudent();
  return (
    <label className="inline-flex relative items-center gap-1.5 text-[13px] font-bold min-h-11 cursor-pointer rounded-xl focus-within:ring-2 ring-orange-600">
      <MapPin size={17} className="text-[#ec6406]" strokeWidth={2.7} />
      <span>
        {data.campus.name}
        <small className="block text-stone-500 font-medium sm:mt-0.5 max-sm:inline max-sm:ml-2">
          Demo · {data.campus.city}
        </small>
      </span>
      <ChevronDown size={16} />
      <select
        aria-label="Campus"
        className="absolute inset-0 w-full opacity-0 cursor-pointer"
        value={data.campus.id}
        onChange={(e) => campus(e.target.value)}
      >
        {data.campuses.map((c) => (
          <option key={c.id} value={c.id}>
            {c.name} · {c.city}
          </option>
        ))}
      </select>
    </label>
  );
}
const links = [
  home,
  { id: "discover", title: "Discover", icon: Compass },
  { id: "group", title: "Group", icon: Users },
  { id: "mess", title: "Mess menu", icon: Utensils },
  { id: "budget", title: "Budget", icon: Wallet },
];
export function Navigation() {
  const { profile } = useStudent();
  const path = usePathname();
  const menu = useRef<HTMLDialogElement>(null);
  const count = profile.cart.reduce((n, l) => n + l.quantity, 0);
  return (
    <>
      <header className="bg-white border-b border-orange-100">
        <div className="wrap flex items-center justify-between gap-2 h-[68px] lg:h-[78px]">
          <div className="flex gap-5 items-center">
            <Link
              href="/"
              className="inline-flex items-center gap-2 text-[22px] font-extrabold tracking-[-.06em]"
            >
              <span className="p-1.5 bg-brand text-white rounded-[13px] -rotate-6">
                <Soup size={27} strokeWidth={2.5} />
              </span>
              <span>
                WhatTo<span className="text-[#eb6200]">Eat</span>
              </span>
            </Link>
            <div className="hidden sm:flex border-l border-stone-200 h-6 pl-4 items-center">
              <Campus />
            </div>
          </div>
          <nav
            aria-label="Main"
            className="fixed bottom-0 left-0 z-30 flex w-full justify-around border-t border-stone-200 bg-white pt-2 pb-[max(8px,env(safe-area-inset-bottom))] lg:static lg:border-0 lg:w-auto lg:py-0 lg:gap-5 xl:gap-8"
          >
            {links.map(({ id, title, icon: Icon }) => (
              <Link
                href={"/" + id}
                key={id}
                aria-current={path === "/" + id ? "page" : undefined}
                className="navitem"
              >
                <Icon size={20} className="lg:hidden" />
                {title}
              </Link>
            ))}
          </nav>
          <div className="flex items-center gap-2 md:gap-4">
            <Link
              href="/cart"
              className="min-h-11 min-w-11 flex items-center justify-center gap-2 text-sm font-bold hover:text-orange-700"
              aria-label={"Cart, " + count + " items"}
            >
              <span className="relative">
                <ShoppingBag size={22} />
                {count > 0 && (
                  <b className="bg-brand text-ink rounded-full absolute -top-2 -right-2 text-[10px] px-1">
                    {count}
                  </b>
                )}
              </span>
              <span className="hidden xl:block">Cart</span>
            </Link>
            <button
              className="flex items-center gap-1.5 min-h-11"
              aria-label="All pages"
              aria-haspopup="dialog"
              onClick={() => menu.current?.showModal()}
            >
              <span className="grid place-items-center size-10 bg-[#ffdfbb] text-[#7a3208] rounded-full font-extrabold">
                {profile.name[0].toUpperCase()}
              </span>
              <ChevronDown size={16} />
            </button>
          </div>
        </div>
      </header>
      <dialog
        ref={menu}
        aria-label="All pages"
        className="m-auto p-5 rounded-3xl max-w-[92vw] w-96 max-h-[85dvh] backdrop:bg-black/40"
      >
        <div className="flex justify-between items-center mb-2">
          <strong>{profile.name} · Demo</strong>
          <button
            className="round"
            aria-label="Close"
            onClick={() => menu.current?.close()}
          >
            <X />
          </button>
        </div>
        {[home, ...sections].map(({ id, title, icon: Icon }) => (
          <Link
            className="flex items-center gap-3 min-h-11 rounded-xl px-2 hover:bg-orange-50"
            key={id}
            href={"/" + id}
            onClick={() => menu.current?.close()}
          >
            <Icon size={18} />
            {title}
          </Link>
        ))}
      </dialog>
    </>
  );
}
