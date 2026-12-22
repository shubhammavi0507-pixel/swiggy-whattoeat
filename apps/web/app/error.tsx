"use client";
import { Button } from "@/components/ui/button";
export default function ErrorView({ reset }: { reset: () => void }) {
  return (
    <div role="alert">
      <p className="mb-5">We couldn’t load this page.</p>
      <Button onClick={reset}>Try again</Button>
    </div>
  );
}
