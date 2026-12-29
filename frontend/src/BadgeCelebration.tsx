import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { ChevronRight, X } from "lucide-react";
import BadgeMedal from "./BadgeMedal";

type Badge = { id: string; title: string; tier: string; family: string; level: number; label: string; unlocked: boolean; secret?: boolean };

export default function BadgeCelebration({ api }: { api: (path: string) => Promise<{ items: Badge[] }> }) {
  const [blocked,setBlocked]=useState(false);
  useEffect(()=>{const check=()=>setBlocked(!!document.querySelector('dialog[open],[role="dialog"][aria-modal="true"],[data-completion-celebration]'));check();const observer=new MutationObserver(check);observer.observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:['open','role','aria-modal']});return()=>observer.disconnect()},[]);
  const [queue, setQueue] = useState<Badge[]>([]);
  useEffect(() => {
    let stopped = false;
    let seen: Set<string> | undefined;
    let running = false;
    let pending = false;
    async function refresh() {
      if (running) { pending = true; return; }
      running = true;
      try {
        const data = await api("/online/achievements");
        if (stopped) return;
        const unlocked = data.items.filter(badge => badge.unlocked);
        if (seen) {
          const fresh = unlocked.filter(badge => !seen!.has(badge.id));
          if (fresh.length) setQueue(previous => [...previous, ...fresh]);
        }
        seen ??= new Set();
        unlocked.forEach(badge => seen!.add(badge.id));
      } catch { /* A failed refresh must not interfere with saving progress. */ }
      finally {
        running = false;
        if (pending && !stopped) { pending = false; void refresh(); }
      }
    }
    const saved = () => { void refresh(); };
    window.addEventListener("tracker:progress-saved", saved);
    void refresh(); // Existing achievements establish the baseline, without a celebration.
    return () => { stopped = true; window.removeEventListener("tracker:progress-saved", saved); };
  }, [api]);

  const badge = queue[0];
  const advance = () => setQueue(previous => previous.slice(1));
  useEffect(() => {
    if (!badge||blocked) return;
    const timer = window.setTimeout(() => setQueue(previous => previous.slice(1)), 8000);
    const escape = (event: KeyboardEvent) => {
      if (event.key === "Escape"&&!document.querySelector('dialog[open],[role="dialog"][aria-modal="true"],[data-completion-celebration]')) {
        event.stopImmediatePropagation();
        setQueue(previous => previous.slice(1));
      }
    };
    window.addEventListener("keydown", escape, true);
    return () => { clearTimeout(timer); window.removeEventListener("keydown", escape, true); };
  }, [badge,blocked]);

  if (!badge||blocked) return null;
  return createPortal(<aside key={badge.id} className={`badge-celebration ${badge.secret ? "secret" : ""}`} aria-label="Nova conquista" >
    <div className="badge-celebration-particles" aria-hidden="true">{Array.from({ length: 16 }, (_, index) => <i key={index} style={{ "--particle": index } as React.CSSProperties} />)}</div>
    <button className="badge-celebration-close" aria-label="Fechar comemoração" onClick={advance}><X size={18} /></button>
    <div className="badge-celebration-content" role="status" aria-live="polite" aria-atomic="true">
      <BadgeMedal badge={badge} />
      <span className="badge-celebration-kicker">{badge.secret ? "Conquista secreta revelada!" : "Badge conquistada!"}</span>
      <strong>{badge.title}</strong>
      {!badge.secret && <span className="badge-celebration-tier">{badge.tier}</span>}
      <p>{badge.label}</p>
    </div>
    <button className="badge-celebration-next" onClick={queue.length > 1 ? advance : () => { advance(); window.dispatchEvent(new Event("tracker:open-achievements")); }}>
      {queue.length > 1 ? `Próxima conquista · ${queue.length - 1}` : "Ver minhas badges"}<ChevronRight size={16} />
    </button>
  </aside>, document.body);
}
