"use client";

import { Handle, Position, type NodeProps, type Node } from "@xyflow/react";
import { cn } from "@/lib/utils";

export type TargetFieldNodeData = {
  label: string;
  fullPath: string;
  description: string;
  dataType: string;
  isMatched: boolean;
};

export type TargetFieldNodeType = Node<TargetFieldNodeData, "targetField">;

/**
 * Build a smart display label from a dot-separated path:
 *  1 segment:  "willingToTravelIndicator" → main="willingToTravelIndicator", prefix=null
 *  2 segments: "Common.informationSourceId" → main="Common.informationSourceId", prefix=null
 *  3 segments: "Person.CourseLearningExperience.startDate" → main="CourseLearningExperience.startDate", prefix="Person"
 *  4 segments: "Person.CredentialAward.Identity.hashed" → main="Identity.hashed", prefix="Person...CredentialAward"
 */
function smartLabel(fullPath: string): { main: string; prefix: string | null } {
  const parts = fullPath.split(".");
  if (parts.length <= 2) {
    return { main: fullPath, prefix: null };
  }
  // Main label = last 2 segments (parent.field)
  const main = parts.slice(-2).join(".");
  // Prefix = remaining ancestors, abbreviated if > 1
  const ancestors = parts.slice(0, -2);
  const prefix =
    ancestors.length <= 2
      ? ancestors.join(".")
      : `${ancestors[0]}...${ancestors[ancestors.length - 1]}`;
  return { main, prefix };
}

export function TargetFieldNode({
  data,
  selected,
}: NodeProps<TargetFieldNodeType>) {
  const { main, prefix } = smartLabel(data.fullPath);

  return (
    <div
      className={cn(
        "rounded-md border-2 px-3 py-2 shadow-sm min-w-[200px] max-w-[260px]",
        data.isMatched
          ? "border-indigo-400 bg-indigo-50"
          : "border-gray-200 bg-gray-50 opacity-50",
        selected && "ring-2 ring-primary ring-offset-1"
      )}
    >
      <Handle
        type="target"
        position={Position.Left}
        className="!w-2 !h-2 !bg-indigo-500 !border-background"
      />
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
      <div className="text-[9px] text-muted-foreground mt-0.5 font-mono">
        {data.dataType}
      </div>
    </div>
  );
}
