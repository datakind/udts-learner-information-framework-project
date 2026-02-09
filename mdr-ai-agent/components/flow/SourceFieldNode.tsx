"use client";

import { Handle, Position, type NodeProps, type Node } from "@xyflow/react";
import { cn } from "@/lib/utils";
import type { MappingStatus } from "@/lib/types";

export type SourceFieldNodeData = {
  label: string;
  description: string;
  schema: string;
  mappingId: string | null;
  status: MappingStatus | null;
  mappingType: string | null;
};

export type SourceFieldNodeType = Node<SourceFieldNodeData, "sourceField">;

const statusColors: Record<string, string> = {
  "ai-generated": "border-yellow-400 bg-yellow-50",
  "human-edited": "border-blue-400 bg-blue-50",
  "human-approved": "border-green-400 bg-green-50",
  rejected: "border-red-400 bg-red-50",
};

/**
 * For source fields: if the label has dots (CDTL), show entity as a prefix
 * and the field name as the main label.
 * PDP fields are flat so they display as-is.
 */
function smartSourceLabel(label: string): { main: string; prefix: string | null } {
  const parts = label.split(".");
  if (parts.length <= 1) {
    return { main: label, prefix: null };
  }
  // main = field name (last part), prefix = entity path
  return { main: parts[parts.length - 1], prefix: parts.slice(0, -1).join(".") };
}

export function SourceFieldNode({
  data,
  selected,
}: NodeProps<SourceFieldNodeType>) {
  const isNoMatch = data.mappingType === "NO_MATCH";
  const colorClass = isNoMatch
    ? "border-gray-300 bg-gray-50 opacity-60"
    : data.status
      ? statusColors[data.status] ?? "border-gray-300 bg-white"
      : "border-gray-300 bg-white";

  const { main, prefix } = smartSourceLabel(data.label);

  return (
    <div
      className={cn(
        "rounded-md border-2 px-3 py-2 shadow-sm min-w-[180px] max-w-[220px]",
        colorClass,
        selected && "ring-2 ring-primary ring-offset-1"
      )}
    >
      {prefix && (
        <div className="text-[9px] text-muted-foreground/70 truncate">
          {prefix}
        </div>
      )}
      <div className="text-xs font-semibold text-foreground truncate">
        {main}
      </div>
      {data.description && (
        <div className="text-[10px] text-muted-foreground mt-0.5 line-clamp-2">
          {data.description}
        </div>
      )}
      <Handle
        type="source"
        position={Position.Right}
        className="!w-2 !h-2 !bg-primary !border-background"
      />
    </div>
  );
}
