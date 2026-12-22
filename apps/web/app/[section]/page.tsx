import { Memory } from "@/features/memory";
import { sections } from "@/lib/sections";
import { notFound } from "next/navigation";
import { Discover } from "@/features/discovery";
import { Group } from "@/features/groups";
import { Assistant } from "@/features/matches";
import { Mess } from "@/features/mess";
import { Profile, Budget, History } from "@/features/student";
import { Cart, Receipt } from "@/features/cart";
import { Analytics } from "@/features/analytics";

export const dynamicParams = false;

export function generateStaticParams() {
  return sections.map(({ id }) => ({ section: id }));
}
const screens: Record<string, React.ReactNode> = {
  assistant: <Assistant />,
  recommendations: <Assistant />,
  group: <Group />,
  mess: <Mess />,
  budget: <Budget />,
  profile: <Profile />,
  login: <Profile />,
  orders: <History />,
  discover: <Discover />,
  memory: <Memory />,
  cart: <Cart />,
  checkout: <Cart checkout />,
  receipt: <Receipt />,
  analytics: <Analytics />,
};
export default async function Page({
  params,
}: {
  params: Promise<{ section: string }>;
}) {
  const { section } = await params;
  const item = sections.find((s) => s.id === section);
  if (!item) notFound();
  return (
    <div className="wrap py-9">
      <div className="mb-7 flex gap-4 items-center">
        <div className="bg-orange-100 text-orange-800 rounded-2xl p-3">
          <item.icon size={28} />
        </div>
        <div>
          <p className="demo mb-2">
            {section === "analytics"
              ? "Campus insights · Prototype"
              : "Campus demo · Synthetic data"}
          </p>
          <h1>{item.title}</h1>
        </div>
      </div>
      {screens[section]}
    </div>
  );
}
