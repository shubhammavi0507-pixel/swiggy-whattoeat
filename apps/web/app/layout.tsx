import "@fontsource-variable/plus-jakarta-sans";
import "./globals.css";
import { Provider } from "@/features/provider";
import { Status } from "@/components/status";
export const metadata = {
  title: "WhatToEat · Campus food guide",
  description: "An independent campus meal planning demo.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Provider>{children}</Provider>
        <footer className="wrap mt-12 border-t border-stone-200 py-6 mb-20 lg:mb-0 flex flex-wrap items-center justify-between gap-2 text-xs font-medium text-stone-600">
          <p>Independent project · Synthetic demo data · Illustrative photos</p>
          <Status />
        </footer>
      </body>
    </html>
  );
}
