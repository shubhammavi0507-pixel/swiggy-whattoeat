"use client";
import { useEffect, useState } from "react";
import { checkHealth } from "@/lib/api";
export function Status() {
  const [state, setState] = useState("Checking service…");
  const [attempt, retry] = useState(0);
  useEffect(() => {
    let current = true;
    checkHealth().then(
      () => current && setState("API connected"),
      () => current && setState("API offline"),
    );
    return () => {
      current = false;
    };
  }, [attempt]);
  return (
    <div role="status" className="flex items-center gap-2">
      <span
        className={`size-2 rounded-full ${state === "API connected" ? "bg-emerald-600" : "bg-orange-400"}`}
      />
      {state}
      {state === "API offline" && (
        <button
          className="min-h-11 underline"
          onClick={() => {
            setState("Checking service…");
            retry(attempt + 1);
          }}
        >
          Retry
        </button>
      )}
    </div>
  );
}
