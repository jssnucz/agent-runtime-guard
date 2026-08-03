"use client";

import { createContext, useCallback, useContext, useEffect, useSyncExternalStore, useState } from "react";
import { getAgents } from "@/lib/api";

interface AppState {
  mode: "live" | "sim";
  reduceMotion: boolean;
  intensity: number;
  toggleMotion: () => void;
  setIntensity: (v: number) => void;
}

const Ctx = createContext<AppState | null>(null);

function subscribeReduceMotion(cb: () => void) {
  const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
  mq.addEventListener("change", cb);
  return () => mq.removeEventListener("change", cb);
}

function getReduceMotion() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

export function AppProvider({ children }: { children: React.ReactNode }) {
  const sysReduce = useSyncExternalStore(subscribeReduceMotion, getReduceMotion, () => false);
  const [override, setOverride] = useState<boolean | null>(null);
  const reduceMotion = override ?? sysReduce;
  const [intensity, setIntensity] = useState(100);
  const [mode, setMode] = useState<"live" | "sim">("sim");

  useEffect(() => {
    document.documentElement.classList.toggle("reduce-motion", reduceMotion);
  }, [reduceMotion]);

  useEffect(() => {
    document.documentElement.style.setProperty("--bg-a", String(intensity / 100));
  }, [intensity]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await getAgents();
        if (!cancelled) setMode("live");
      } catch {
        /* keep sim */
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const toggleMotion = useCallback(
    () => setOverride((v) => !(v ?? sysReduce)),
    [sysReduce]
  );

  return (
    <Ctx.Provider value={{ mode, reduceMotion, intensity, toggleMotion, setIntensity }}>
      {children}
    </Ctx.Provider>
  );
}

export function useApp(): AppState {
  const v = useContext(Ctx);
  if (!v) throw new Error("useApp must be used within AppProvider");
  return v;
}