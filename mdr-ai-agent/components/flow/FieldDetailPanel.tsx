"use client";

import { useEffect, useCallback, useState } from "react";
import { X, Check, XCircle, RefreshCw, RotateCcw, Loader2 } from "lucide-react";
import { useMappingStore } from "@/lib/store";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Kbd } from "@/components/ui/kbd";
import { Separator } from "@/components/ui/separator";
import { TransformEditor } from "@/components/TransformEditor";

const statusLabels: Record<string, { label: string; variant: "default" | "secondary" | "destructive" | "outline" }> = {
  "ai-generated": { label: "AI Generated", variant: "secondary" },
  "human-edited": { label: "Human Edited", variant: "outline" },
  "human-approved": { label: "Approved", variant: "default" },
  rejected: { label: "Rejected", variant: "destructive" },
};

export function FieldDetailPanel() {
  const selectedId = useMappingStore((s) => s.selectedMapping);
  const mappings = useMappingStore((s) => s.mappings);
  const selectMapping = useMappingStore((s) => s.selectMapping);
  const approveMapping = useMappingStore((s) => s.approveMapping);
  const rejectMapping = useMappingStore((s) => s.rejectMapping);
  const updateMapping = useMappingStore((s) => s.updateMapping);

  const mapping = mappings.find((m) => m.id === selectedId);

  const handleApprove = useCallback(() => {
    if (mapping && mapping.status !== "human-approved") {
      approveMapping(mapping.id);
    }
  }, [mapping, approveMapping]);

  const handleReject = useCallback(() => {
    if (mapping && mapping.status !== "rejected") {
      rejectMapping(mapping.id);
    }
  }, [mapping, rejectMapping]);

  const handleReset = useCallback(() => {
    if (mapping && mapping.status !== "ai-generated") {
      updateMapping(mapping.id, { status: "ai-generated" });
    }
  }, [mapping, updateMapping]);

  const handleClose = useCallback(() => {
    selectMapping(null);
  }, [selectMapping]);

  // Keyboard shortcuts
  useEffect(() => {
    if (!mapping) return;

    const handler = (e: KeyboardEvent) => {
      // Skip if user is typing in an input/textarea
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;

      if (e.key === "a" && !e.metaKey && !e.ctrlKey && !e.altKey) {
        e.preventDefault();
        handleApprove();
      } else if (e.key === "r" && !e.metaKey && !e.ctrlKey && !e.altKey) {
        e.preventDefault();
        handleReject();
      } else if (e.key === "u" && !e.metaKey && !e.ctrlKey && !e.altKey) {
        e.preventDefault();
        handleReset();
      } else if (e.key === "Escape") {
        e.preventDefault();
        handleClose();
      }
    };

    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [mapping, handleApprove, handleReject, handleReset, handleClose]);

  if (!mapping) return null;

  const statusInfo = statusLabels[mapping.status] ?? statusLabels["ai-generated"];

  const [isRegenerating, setIsRegenerating] = useState(false);

  const handleRegenerate = async () => {
    if (!mapping.requiresTransform) return;

    setIsRegenerating(true);
    try {
      const res = await fetch("/api/transform", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ single: mapping }),
      });
      const data = await res.json();
      if (data.result) {
        updateMapping(mapping.id, {
          expression: data.result.jsonata_expression,
          transformExplanation: data.result.explanation,
          transformAssumptions: data.result.assumptions,
          status: "ai-generated",
        });
      }
    } catch (err) {
      console.error("Regenerate failed:", err);
    } finally {
      setIsRegenerating(false);
    }
  };

  const handleToggleTransform = () => {
    updateMapping(mapping.id, {
      requiresTransform: !mapping.requiresTransform,
      // Clear expression if toggling off
      ...(!mapping.requiresTransform ? {} : { expression: "", transformExplanation: undefined, transformAssumptions: undefined }),
    });
  };

  return (
    <div className="fixed right-0 top-0 h-full w-96 bg-background border-l shadow-lg z-50 overflow-y-auto">
      <div className="p-4">
        {/* Header */}
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-semibold">Mapping Detail</h3>
          <div className="flex items-center gap-1">
            <Kbd>Esc</Kbd>
            <Button
              variant="ghost"
              size="sm"
              onClick={handleClose}
            >
              <X className="w-4 h-4" />
            </Button>
          </div>
        </div>

        {/* Status */}
        <div className="flex items-center gap-2 mb-4">
          <Badge variant={statusInfo.variant}>{statusInfo.label}</Badge>
          <Badge variant="outline">{mapping.mappingType}</Badge>
          <Badge variant="outline">
            Confidence: {mapping.confidence}/5
          </Badge>
        </div>

        {/* Source field */}
        <div className="mb-4">
          <div className="text-xs font-semibold text-muted-foreground mb-1">
            SOURCE FIELD
          </div>
          <div className="rounded-md border p-3 bg-muted/30">
            <div className="text-sm font-medium">
              {mapping.source.fullPath}
            </div>
            <div className="text-xs text-muted-foreground mt-1">
              {mapping.source.description}
            </div>
            <div className="text-xs text-muted-foreground mt-1 font-mono">
              Schema: {mapping.source.schema.toUpperCase()}
            </div>
          </div>
        </div>

        {/* Target field */}
        <div className="mb-4">
          <div className="text-xs font-semibold text-muted-foreground mb-1">
            TARGET FIELD
          </div>
          {mapping.target ? (
            <div className="rounded-md border p-3 bg-indigo-50/50">
              <div className="text-sm font-medium">
                {mapping.target.fullPath}
              </div>
              <div className="text-xs text-muted-foreground mt-1">
                {mapping.target.description}
              </div>
              <div className="text-xs text-muted-foreground mt-1 font-mono">
                Type: {mapping.target.dataType}
              </div>
            </div>
          ) : (
            <div className="rounded-md border p-3 bg-gray-50 text-muted-foreground text-sm">
              No match
            </div>
          )}
        </div>

        {/* Reasoning */}
        {mapping.reasoning && (
          <div className="mb-4">
            <div className="text-xs font-semibold text-muted-foreground mb-1">
              AI REASONING
            </div>
            <div className="rounded-md border p-3 bg-muted/30 text-xs">
              {mapping.reasoning}
            </div>
          </div>
        )}

        <Separator className="my-4" />

        {/* Transform toggle */}
        {mapping.mappingType !== "NO_MATCH" && (
          <div className="mb-4 flex items-center justify-between">
            <div className="text-xs font-semibold text-muted-foreground">
              REQUIRES TRANSFORM
            </div>
            <button
              onClick={handleToggleTransform}
              className={`relative inline-flex h-5 w-9 items-center rounded-full transition-colors ${
                mapping.requiresTransform ? "bg-primary" : "bg-muted"
              }`}
            >
              <span
                className={`inline-block h-3.5 w-3.5 rounded-full bg-white transition-transform ${
                  mapping.requiresTransform ? "translate-x-4.5" : "translate-x-0.5"
                }`}
              />
            </button>
          </div>
        )}

        {/* Transform expression */}
        {mapping.requiresTransform && (
          <div className="mb-4">
            <div className="flex items-center justify-between mb-1">
              <div className="text-xs font-semibold text-muted-foreground">
                TRANSFORM EXPRESSION
              </div>
              <Button
                variant="ghost"
                size="sm"
                onClick={handleRegenerate}
                disabled={isRegenerating}
                className="h-6 text-xs"
              >
                {isRegenerating ? (
                  <Loader2 className="w-3 h-3 mr-1 animate-spin" />
                ) : (
                  <RefreshCw className="w-3 h-3 mr-1" />
                )}
                {isRegenerating ? "Generating..." : "Regenerate"}
              </Button>
            </div>
            <TransformEditor
              expression={mapping.expression}
              explanation={mapping.transformExplanation}
              assumptions={mapping.transformAssumptions}
              onChange={(expr) => updateMapping(mapping.id, { expression: expr })}
            />
          </div>
        )}

        <Separator className="my-4" />

        {/* Actions */}
        <div className="flex gap-2">
          <Button
            size="sm"
            variant="default"
            onClick={handleApprove}
            disabled={mapping.status === "human-approved"}
            className="flex-1 gap-1"
          >
            <Check className="w-3 h-3" />
            Approve
            <Kbd className="ml-auto bg-primary-foreground/20 border-primary-foreground/30 text-primary-foreground">A</Kbd>
          </Button>
          <Button
            size="sm"
            variant="destructive"
            onClick={handleReject}
            disabled={mapping.status === "rejected"}
            className="flex-1 gap-1"
          >
            <XCircle className="w-3 h-3" />
            Reject
            <Kbd className="ml-auto bg-destructive-foreground/20 border-destructive-foreground/30 text-destructive-foreground">R</Kbd>
          </Button>
        </div>
        <Button
          size="sm"
          variant="outline"
          onClick={handleReset}
          disabled={mapping.status === "ai-generated"}
          className="w-full mt-2 gap-1"
        >
          <RotateCcw className="w-3 h-3" />
          Reset to AI Generated
          <Kbd className="ml-auto">U</Kbd>
        </Button>
      </div>
    </div>
  );
}
