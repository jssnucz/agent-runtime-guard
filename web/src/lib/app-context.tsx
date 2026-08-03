"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { getAgents } from "@/lib/api";

interface AppState {
  mode: "live" | "sim";
  reduceMotion: boolean;
  intensity: number;
  toggleMotion: () => void;
  setIntensity: (v: number) => void;
}

const Ctx = createContext<AppState | null>(null);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [reduceMotion, setReduceMotion] = useState(false);
  const [intensity, setIntensity] = useState(100);
  const [mode, setMode] = useState<"live" | "sim">("sim");

  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    setReduceMotion(mq.matches);
    const onChange = (e: MediaQueryListEvent) => setReduceMotion(e.matches);
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);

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

  const toggleMotion = useCallback(() => setReduceMotion((v) => !v), []);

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
