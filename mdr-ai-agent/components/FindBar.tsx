"use client";

import { useEffect, useRef } from "react";
import { Search, X } from "lucide-react";
import { useMappingStore } from "@/lib/store";
import { Kbd } from "@/components/ui/kbd";

export function FindBar() {
  const searchQuery = useMappingStore((s) => s.searchQuery);
  const setSearchQuery = useMappingStore((s) => s.setSearchQuery);
  const mappings = useMappingStore((s) => s.mappings);
  const inputRef = useRef<HTMLInputElement>(null);

  // Cmd+F / Ctrl+F to focus
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "f") {
        e.preventDefault();
        inputRef.current?.focus();
        inputRef.current?.select();
      }
      if (e.key === "Escape" && document.activeElement === inputRef.current) {
        setSearchQuery("");
        inputRef.current?.blur();
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [setSearchQuery]);

  // Count matches
  const matchCount = searchQuery
    ? mappings.filter((m) => mappingMatchesQuery(m, searchQuery)).length
    : 0;

  return (
    <div className="flex items-center gap-1.5 border rounded-md px-2 py-1 bg-background">
      <Search className="w-3 h-3 text-muted-foreground shrink-0" />
      <input
        ref={inputRef}
        type="text"
        placeholder="Find field..."
        value={searchQuery}
        onChange={(e) => setSearchQuery(e.target.value)}
        className="bg-transparent text-xs outline-none w-32 placeholder:text-muted-foreground"
      />
      {searchQuery && (
        <>
          <span className="text-[10px] text-muted-foreground shrink-0">
            {matchCount} found
          </span>
          <button
            onClick={() => setSearchQuery("")}
            className="text-muted-foreground hover:text-foreground"
          >
            <X className="w-3 h-3" />
          </button>
        </>
      )}
      {!searchQuery && (
        <Kbd className="shrink-0">
          {typeof navigator !== "undefined" && /Mac/.test(navigator.userAgent)
            ? "\u2318"
            : "Ctrl"}
          F
        </Kbd>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Fuzzy match — simple subsequence match
// ---------------------------------------------------------------------------

export function fuzzyMatch(text: string, query: string): boolean {
  const t = text.toLowerCase();
  const q = query.toLowerCase();
  let ti = 0;
  for (let qi = 0; qi < q.length; qi++) {
    const idx = t.indexOf(q[qi], ti);
    if (idx === -1) return false;
    ti = idx + 1;
  }
  return true;
}

export function mappingMatchesQuery(
  m: { source: { fullPath: string }; target?: { fullPath: string } | null },
  query: string
): boolean {
  if (!query) return true;
  return (
    fuzzyMatch(m.source.fullPath, query) ||
    (m.target ? fuzzyMatch(m.target.fullPath, query) : false)
  );
}
