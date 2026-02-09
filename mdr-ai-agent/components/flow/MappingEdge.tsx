"use client";

import {
  BaseEdge,
  EdgeLabelRenderer,
  getBezierPath,
  type EdgeProps,
  type Edge,
} from "@xyflow/react";
import { ArrowRightLeft } from "lucide-react";
import { cn } from "@/lib/utils";

export type MappingEdgeData = {
  mappingId: string;
  mappingType: string;
  requiresTransform: boolean;
  hasTransform: boolean;
  confidence: number;
  status: string;
};

export type MappingEdgeType = Edge<MappingEdgeData, "mapping">;

const confidenceOpacity: Record<number, number> = {
  1: 0.3,
  2: 0.45,
  3: 0.6,
  4: 0.8,
  5: 1,
};

const statusStroke: Record<string, string> = {
  "ai-generated": "#eab308",
  "human-edited": "#3b82f6",
  "human-approved": "#22c55e",
  rejected: "#ef4444",
};

export function MappingEdge(props: EdgeProps<MappingEdgeType>) {
  const [edgePath, labelX, labelY] = getBezierPath(props);

  const data = props.data;
  const isSplit = data?.mappingType === "SPLIT";
  const opacity = confidenceOpacity[data?.confidence ?? 3] ?? 0.6;
  const strokeColor = statusStroke[data?.status ?? "ai-generated"] ?? "#94a3b8";

  return (
    <>
      <BaseEdge
        id={props.id}
        path={edgePath}
        style={{
          stroke: strokeColor,
          strokeWidth: 2,
          strokeDasharray: isSplit ? "6 3" : undefined,
          opacity,
        }}
      />
      {data?.requiresTransform && (
        <EdgeLabelRenderer>
          <div
            style={{
              position: "absolute",
              transform: `translate(-50%, -50%) translate(${labelX}px, ${labelY}px)`,
              pointerEvents: "all",
            }}
            className="nodrag nopan"
          >
            <div
              className={cn(
                "flex items-center gap-1 rounded-full px-1.5 py-0.5 text-[9px] font-medium border shadow-sm",
                data.hasTransform
                  ? "bg-green-100 border-green-300 text-green-700"
                  : "bg-amber-100 border-amber-300 text-amber-700"
              )}
            >
              <ArrowRightLeft className="w-2.5 h-2.5" />
              {data.hasTransform ? "fx" : "?"}
            </div>
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  );
}
