"use client";

import { useState, useMemo } from "react";
import { Check, XCircle, ArrowUpDown } from "lucide-react";
import { useMappingStore } from "@/lib/store";
import { mappingMatchesQuery } from "@/components/FindBar";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import type { FieldMapping } from "@/lib/types";

type SortKey = "source" | "target" | "type" | "confidence" | "status";

const statusVariant: Record<string, "default" | "secondary" | "destructive" | "outline"> = {
  "ai-generated": "secondary",
  "human-edited": "outline",
  "human-approved": "default",
  rejected: "destructive",
};

export function MappingTable() {
  const mappings = useMappingStore((s) => s.mappings);
  const searchQuery = useMappingStore((s) => s.searchQuery);
  const selectMapping = useMappingStore((s) => s.selectMapping);
  const approveMapping = useMappingStore((s) => s.approveMapping);
  const rejectMapping = useMappingStore((s) => s.rejectMapping);
  const updateMapping = useMappingStore((s) => s.updateMapping);

  const [sortKey, setSortKey] = useState<SortKey>("source");
  const [sortAsc, setSortAsc] = useState(true);

  const sorted = useMemo(() => {
    const filtered = searchQuery
      ? mappings.filter((m) => mappingMatchesQuery(m, searchQuery))
      : mappings;

    return [...filtered].sort((a, b) => {
      const getValue = (m: FieldMapping) => {
        switch (sortKey) {
          case "source": return m.source.fullPath;
          case "target": return m.target?.fullPath ?? "zzz";
          case "type": return m.mappingType;
          case "confidence": return String(m.confidence);
          case "status": return m.status;
        }
      };
      const va = getValue(a);
      const vb = getValue(b);
      return sortAsc ? va.localeCompare(vb) : vb.localeCompare(va);
    });
  }, [mappings, sortKey, sortAsc, searchQuery]);

  const toggleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortAsc(!sortAsc);
    } else {
      setSortKey(key);
      setSortAsc(true);
    }
  };

  const SortHeader = ({ label, column }: { label: string; column: SortKey }) => (
    <button
      onClick={() => toggleSort(column)}
      className="flex items-center gap-1 text-xs font-semibold text-muted-foreground hover:text-foreground"
    >
      {label}
      <ArrowUpDown className="w-3 h-3" />
    </button>
  );

  return (
    <div className="w-full overflow-auto">
      <table className="w-full text-xs">
        <thead>
          <tr className="border-b">
            <th className="py-2 px-2 text-left"><SortHeader label="Source" column="source" /></th>
            <th className="py-2 px-2 text-left"><SortHeader label="Target" column="target" /></th>
            <th className="py-2 px-2 text-left"><SortHeader label="Type" column="type" /></th>
            <th className="py-2 px-2 text-center">Transform</th>
            <th className="py-2 px-2 text-center"><SortHeader label="Conf." column="confidence" /></th>
            <th className="py-2 px-2 text-left"><SortHeader label="Status" column="status" /></th>
            <th className="py-2 px-2 text-right">Actions</th>
          </tr>
        </thead>
        <tbody>
          {sorted.map((m) => (
            <tr
              key={m.id}
              className="border-b hover:bg-muted/50 cursor-pointer"
              onClick={() => selectMapping(m.id)}
            >
              <td className="py-1.5 px-2 font-mono">{m.source.fullPath}</td>
              <td className="py-1.5 px-2 font-mono text-muted-foreground">
                {m.target?.fullPath ?? "NO_MATCH"}
              </td>
              <td className="py-1.5 px-2">
                <Badge variant="outline" className="text-[10px]">
                  {m.mappingType}
                </Badge>
              </td>
              <td className="py-1.5 px-2 text-center" onClick={(e) => e.stopPropagation()}>
                {m.mappingType !== "NO_MATCH" ? (
                  <button
                    onClick={() =>
                      updateMapping(m.id, {
                        requiresTransform: !m.requiresTransform,
                        ...(!m.requiresTransform ? {} : { expression: "", transformExplanation: undefined, transformAssumptions: undefined }),
                      })
                    }
                    className="cursor-pointer"
                    title="Toggle transform requirement"
                  >
                    {m.requiresTransform ? (
                      m.expression ? (
                        <span className="text-green-600">yes</span>
                      ) : (
                        <span className="text-amber-500">pending</span>
                      )
                    ) : (
                      <span className="text-muted-foreground hover:text-foreground">no</span>
                    )}
                  </button>
                ) : (
                  <span className="text-muted-foreground">-</span>
                )}
              </td>
              <td className="py-1.5 px-2 text-center">{m.confidence}/5</td>
              <td className="py-1.5 px-2">
                <Badge variant={statusVariant[m.status] ?? "secondary"} className="text-[10px]">
                  {m.status}
                </Badge>
              </td>
              <td className="py-1.5 px-2 text-right">
                <div className="flex items-center justify-end gap-1" onClick={(e) => e.stopPropagation()}>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="h-6 w-6 p-0"
                    onClick={() => approveMapping(m.id)}
                    disabled={m.status === "human-approved"}
                  >
                    <Check className="w-3 h-3 text-green-600" />
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="h-6 w-6 p-0"
                    onClick={() => rejectMapping(m.id)}
                    disabled={m.status === "rejected"}
                  >
                    <XCircle className="w-3 h-3 text-red-500" />
                  </Button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="text-xs text-muted-foreground mt-2">
        {sorted.length} of {mappings.length} mappings
      </div>
    </div>
  );
}
