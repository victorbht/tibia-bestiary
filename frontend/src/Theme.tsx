import { createContext, useContext, useEffect, useState } from "react";
import { Monitor, Moon, Sun } from "lucide-react";
import "./themes.css";

type Theme = "light" | "dark" | "system";
const storageKey = "tracker:theme";
const validTheme = (value: string | null): Theme => value === "dark" || value === "light" ? value : "system";
function savedTheme(): Theme {
  try { return validTheme(localStorage.getItem(storageKey)); } catch { return "system"; }
}
const ThemeContext = createContext<{ theme: Theme; setTheme: (theme: Theme) => void }>({ theme: "system", setTheme: () => {} });

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setTheme] = useState<Theme>(savedTheme);
  useEffect(() => {
    const system = window.matchMedia("(prefers-color-scheme: dark)");
    const apply = () => {
      const resolved = theme === "system" ? (system.matches ? "dark" : "light") : theme;
      document.documentElement.dataset.theme = resolved;
      document.documentElement.style.colorScheme = resolved;
    };
    apply();
    system.addEventListener("change", apply);
    return () => system.removeEventListener("change", apply);
  }, [theme]);
  useEffect(() => {
    const sync = (event: StorageEvent) => { if (event.key === storageKey || event.key === null) setTheme(validTheme(event.newValue)); };
    window.addEventListener("storage", sync);
    return () => window.removeEventListener("storage", sync);
  }, []);
  function choose(value: Theme) {
    setTheme(value);
    try { localStorage.setItem(storageKey, value); } catch { /* Keep the choice for this session. */ }
  }
  return <ThemeContext.Provider value={{ theme, setTheme: choose }}>{children}</ThemeContext.Provider>;
}

export function ThemeControl() {
  const { theme, setTheme } = useContext(ThemeContext);
  const Icon = theme === "dark" ? Moon : theme === "light" ? Sun : Monitor;
  return <label className="theme-control" title="Tema da interface"><Icon size={17} aria-hidden="true" /><span className="visually-hidden">Tema da interface</span><select aria-label="Tema da interface" value={theme} onChange={event => setTheme(event.target.value as Theme)}><option value="system">Conforme o sistema</option><option value="light">Modo claro</option><option value="dark">Modo escuro</option></select></label>;
}
