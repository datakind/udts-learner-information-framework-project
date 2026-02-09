"use client";

import { Database, ArrowRight } from "lucide-react";
import { cn } from "@/lib/utils";

interface SchemaSelectorProps {
  selected: "pdp" | "cdtl" | null;
  onSelect: (schema: "pdp" | "cdtl") => void;
  schemaCounts: {
    pdp: number;
    cdtl: number;
    lif: number;
  };
}

const schemaInfo = {
  pdp: {
    name: "PDP",
    fullName: "Postsecondary Data Partnership",
    description:
      "Flat schema with student enrollment, course, and outcome fields",
  },
  cdtl: {
    name: "CDTL",
    fullName: "Credential Transparency Description Language",
    description:
      "Hierarchical schema with credential, assessment, and competency fields",
  },
};

export function SchemaSelector({
  selected,
  onSelect,
  schemaCounts,
}: SchemaSelectorProps) {
  return (
    <div className="space-y-4">
      <div className="text-sm font-medium text-muted-foreground">
        Select source schema to map to LIF ({schemaCounts.lif} target fields)
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {(["pdp", "cdtl"] as const).map((schema) => {
          const info = schemaInfo[schema];
          const count = schemaCounts[schema];
          const isSelected = selected === schema;

          return (
            <button
              key={schema}
              onClick={() => onSelect(schema)}
              className={cn(
                "rounded-lg border-2 p-4 text-left transition-all hover:shadow-md",
                isSelected
                  ? "border-primary bg-primary/5 shadow-sm"
                  : "border-border hover:border-primary/50"
              )}
            >
              <div className="flex items-start gap-3">
                <div
                  className={cn(
                    "rounded-md p-2",
                    isSelected ? "bg-primary text-primary-foreground" : "bg-muted"
                  )}
                >
                  <Database className="w-5 h-5" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold">{info.name}</span>
                    <span className="text-xs text-muted-foreground font-mono">
                      {count} fields
                    </span>
                  </div>
                  <div className="text-xs text-muted-foreground mt-0.5">
                    {info.fullName}
                  </div>
                  <div className="text-xs text-muted-foreground mt-1">
                    {info.description}
                  </div>
                </div>
              </div>
              {isSelected && (
                <div className="flex items-center gap-1 mt-3 text-xs text-primary font-medium">
                  <ArrowRight className="w-3 h-3" />
                  Map to LIF ({schemaCounts.lif} fields)
                </div>
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
}
