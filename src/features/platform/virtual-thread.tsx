/** A long chat thread drawn as a window of rows inside a scroll box (Spec 07 req 2.3).
 * Short threads are drawn whole. Row heights are measured as rows appear. */
import { useCallback, useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";

import { VIRTUALISE_FROM, nearBottom, windowFor } from "@/lib/virtual-window";
import { useTr } from "@/i18n/provider";

const ESTIMATE = 88;

export function VirtualThread<T extends { id: string }>({
  items,
  render,
  label,
}: {
  items: T[];
  render: (item: T) => ReactNode;
  label: string;
}) {
  const tr = useTr();
  const box = useRef<HTMLDivElement>(null);
  const heights = useRef(new Map<string, number>());
  const [, bump] = useState(0);
  const [scrollTop, setScrollTop] = useState(0);
  const [viewport, setViewport] = useState(600);
  const stick = useRef(true);
  const observer = useRef<ResizeObserver | null>(null);
  const windowed = items.length >= VIRTUALISE_FROM;

  useEffect(() => {
    if (!windowed || typeof ResizeObserver === "undefined") return;
    observer.current = new ResizeObserver((entries) => {
      let changed = false;
      for (const entry of entries) {
        const id = (entry.target as HTMLElement).dataset["rowId"];
        const h = (entry.target as HTMLElement).offsetHeight; // includes the row's bottom gap
        if (id && h > 0 && heights.current.get(id) !== h) {
          heights.current.set(id, h);
          changed = true;
        }
      }
      if (changed) bump((n) => n + 1);
    });
    return () => observer.current?.disconnect();
  }, [windowed]);

  const measure = useCallback((el: HTMLElement | null) => {
    if (el) observer.current?.observe(el);
  }, []);

  const sizes = items.map((m) => heights.current.get(m.id) ?? ESTIMATE);
  const win = windowFor(sizes, scrollTop, viewport);

  useLayoutEffect(() => {
    const el = box.current;
    if (!windowed || !el) return;
    setViewport(el.clientHeight);
    if (stick.current) el.scrollTop = el.scrollHeight;
  }, [windowed, items.length, win.total]);

  if (!windowed) return <>{items.map((m) => render(m))}</>;

  return (
    <div
      ref={box}
      role="log"
      aria-label={tr(label)}
      className="max-h-[70vh] overflow-y-auto"
      onScroll={(e) => {
        const el = e.currentTarget;
        setScrollTop(el.scrollTop);
        setViewport(el.clientHeight);
        stick.current = nearBottom(el.scrollTop, el.clientHeight, el.scrollHeight);
      }}
    >
      <div style={{ paddingTop: win.padTop, paddingBottom: win.padBottom }} >
        {items.slice(win.start, win.end).map((m) => (
          <div key={m.id} data-row-id={m.id} ref={measure} className="pb-3">
            {render(m)}
          </div>
        ))}
      </div>
    </div>
  );
}
