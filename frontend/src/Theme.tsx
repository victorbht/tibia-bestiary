import { createContext, useContext, useEffect, useState, useRef } from "react";
import { flushSync } from "react-dom";
import { createThemeTransition, type ThemeOrigin } from "./themeTransition";
import { Monitor, Moon, Sun } from "lucide-react";
import "./themes.css";

type Theme = "light" | "dark" | "system";
const storageKey = "tracker:theme";
const validTheme = (value: string | null): Theme => value === "dark" || value === "light" ? value : "system";
function savedTheme(): Theme {
  try { return validTheme(localStorage.getItem(storageKey)); } catch { return "system"; }
}
const ThemeContext = createContext<{ theme: Theme; setTheme: (theme: Theme, origin?: ThemeOrigin) => void }>({ theme: "system", setTheme: () => {} });

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setTheme] = useState<Theme>(savedTheme);
  const motion = useRef<ReturnType<typeof createThemeTransition> | null>(null);
  if (!motion.current) motion.current = createThemeTransition();
  useEffect(() => () => motion.current?.cancel(), []);
  useEffect(() => {
    const system = window.matchMedia("(prefers-color-scheme: dark)");
    const apply = () => {
      const resolved = theme === "system" ? (system.matches ? "dark" : "light") : theme;
      document.documentElement.dataset.theme = resolved;
      document.documentElement.style.colorScheme = resolved;
    };
    apply();
    const systemChanged = () => { motion.current?.cancel(); apply(); };
    system.addEventListener("change", systemChanged);
    return () => system.removeEventListener("change", systemChanged);
  }, [theme]);
  useEffect(() => {
    const sync = (event: StorageEvent) => { if (event.key === storageKey || event.key === null) { motion.current?.cancel(); setTheme(validTheme(event.newValue)); } };
    window.addEventListener("storage", sync);
    return () => window.removeEventListener("storage", sync);
  }, []);
  function choose(value: Theme, origin?: ThemeOrigin) {
    try { localStorage.setItem(storageKey, value); } catch { /* Keep the choice for this session. */ }
    const resolved = value === "system" ? (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light") : value;
    const apply = () => flushSync(() => {
      document.documentElement.dataset.theme = resolved;
      document.documentElement.style.colorScheme = resolved;
      setTheme(value);
    });
    if (document.documentElement.dataset.theme === resolved) { motion.current?.cancel(); apply(); }
    else motion.current?.change(apply, origin);
  }
  return <ThemeContext.Provider value={{ theme, setTheme: choose }}>{children}</ThemeContext.Provider>;
}

export function ThemeControl() {
  const { theme, setTheme } = useContext(ThemeContext);
  const Icon = theme === "dark" ? Moon : theme === "light" ? Sun : Monitor;
  return <label className="theme-control" title="Tema da interface"><Icon size={17} aria-hidden="true" /><span className="visually-hidden">Tema da interface</span><select aria-label="Tema da interface" value={theme} onChange={event => { const rect = event.currentTarget.getBoundingClientRect(); setTheme(event.target.value as Theme, {x: rect.left + rect.width/2, y: rect.top + rect.height/2}); }}><option value="system">Conforme o sistema</option><option value="light">Modo claro</option><option value="dark">Modo escuro</option></select></label>;
}
