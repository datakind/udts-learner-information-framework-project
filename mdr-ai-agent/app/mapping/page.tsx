"use client";

import { useEffect, useCallback, useState } from "react";
import { useRouter } from "next/navigation";
import {
  ArrowLeft,
  Play,
  Wand2,
  LayoutGrid,
  Network,
  Download,
  CheckCheck,
  Loader2,
  AlertTriangle,
} from "lucide-react";
import { ReactFlowProvider } from "@xyflow/react";

import { useMappingStore } from "@/lib/store";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { MappingCanvas } from "@/components/flow/MappingCanvas";
import { FieldDetailPanel } from "@/components/flow/FieldDetailPanel";
import { MappingTable } from "@/components/MappingTable";
import { ExportPanel } from "@/components/ExportPanel";
import { FindBar } from "@/components/FindBar";
import type { FieldMapping, TransformResult } from "@/lib/types";

export default function MappingPage() {
  const router = useRouter();
  const store = useMappingStore();
  const {
    sourceSchema,
    mappings,
    view,
    step,
    isProcessing,
    progress,
    selectedMapping,
    setSourceFields,
    setTargetFields,
    setMappings,
    setIsProcessing,
    setProgress,
    setStep,
    setView,
    approveAll,
    updateMapping,
  } = store;

  const [error, setError] = useState<string | null>(null);
  const [exportOpen, setExportOpen] = useState(false);
  const [validationIssues, setValidationIssues] = useState<
    { type: string; message: string; mappingIds: string[] }[]
  >([]);
  const [showValidation, setShowValidation] = useState(false);

  const [hydrated, setHydrated] = useState(false);
  useEffect(() => setHydrated(true), []);

  // Redirect if no schema selected (wait for hydration to avoid flash)
  useEffect(() => {
    if (hydrated && !sourceSchema) {
      router.push("/");
    }
  }, [hydrated, sourceSchema, router]);

  // Load schema data on mount — skip if resuming (data already in store)
  const isResume =
    store.sourceFields.length > 0 && store.targetFields.length > 0;

  useEffect(() => {
    if (!sourceSchema || isResume) return;

    fetch(`/api/schemas?schema=${sourceSchema}`)
      .then((r) => r.json())
      .then((data) => {
        if (data.source) setSourceFields(data.source.fields);
        if (data.target) setTargetFields(data.target.fields);
        setStep("mapping");
      })
      .catch(console.error);
  }, [sourceSchema, isResume, setSourceFields, setTargetFields, setStep]);

  // Step 1: Run AI mapping
  const handleRunMapping = useCallback(async () => {
    if (!sourceSchema) return;
    setIsProcessing(true);
    setError(null);
    setProgress({ current: 0, total: 1, phase: "Mapping fields with AI..." });

    try {
      const res = await fetch("/api/mapping", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sourceSchema }),
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.error || "Mapping failed");
      }

      const data = await res.json();
      setMappings(data.mappings);
      setStep("review-mappings");
      setProgress({ current: 1, total: 1, phase: "Mapping complete" });
    } catch (err) {
      setError(String(err));
      console.error("Mapping error:", err);
    } finally {
      setIsProcessing(false);
    }
  }, [sourceSchema, setIsProcessing, setProgress, setMappings, setStep]);

  // Step 2: Generate transforms
  const handleGenerateTransforms = useCallback(async () => {
    const needsTransform = mappings.filter(
      (m) => m.requiresTransform && m.mappingType !== "NO_MATCH" && m.status !== "rejected"
    );

    if (needsTransform.length === 0) {
      setStep("review-transforms");
      return;
    }

    setIsProcessing(true);
    setError(null);
    setProgress({
      current: 0,
      total: needsTransform.length,
      phase: "Generating transforms...",
    });

    try {
      const res = await fetch("/api/transform", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mappings: needsTransform }),
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.error || "Transform generation failed");
      }

      const data = await res.json();
      const results: Record<string, TransformResult> = data.results;

      // Apply results to mappings
      for (const [mappingId, result] of Object.entries(results)) {
        updateMapping(mappingId, {
          expression: result.jsonata_expression,
          transformExplanation: result.explanation,
          transformAssumptions: result.assumptions,
          status: "ai-generated",
        });
      }

      setStep("review-transforms");
      setProgress({
        current: needsTransform.length,
        total: needsTransform.length,
        phase: "Transforms complete",
      });
    } catch (err) {
      setError(String(err));
      console.error("Transform error:", err);
    } finally {
      setIsProcessing(false);
    }
  }, [mappings, setIsProcessing, setProgress, setStep, updateMapping]);

  // Verify mappings for issues
  const handleVerify = useCallback(() => {
    const issues: { type: string; message: string; mappingIds: string[] }[] = [];

    // Check for duplicate targets (multiple source fields mapped to same target)
    const targetMap = new Map<string, string[]>();
    for (const m of mappings) {
      if (m.target && m.mappingType !== "NO_MATCH" && m.status !== "rejected") {
        const key = m.target.fullPath;
        const existing = targetMap.get(key) || [];
        existing.push(m.id);
        targetMap.set(key, existing);
      }
    }
    for (const [targetPath, ids] of targetMap) {
      if (ids.length > 1) {
        issues.push({
          type: "duplicate-target",
          message: `${ids.length} source fields mapped to "${targetPath}"`,
          mappingIds: ids,
        });
      }
    }

    // Check for missing transforms (requiresTransform but no expression)
    const missingTransforms = mappings.filter(
      (m) => m.requiresTransform && !m.expression && m.status !== "rejected"
    );
    if (missingTransforms.length > 0) {
      issues.push({
        type: "missing-transform",
        message: `${missingTransforms.length} field(s) need transform expressions`,
        mappingIds: missingTransforms.map((m) => m.id),
      });
    }

    // Check for low confidence mappings (confidence <= 2)
    const lowConf = mappings.filter(
      (m) => m.confidence <= 2 && m.mappingType !== "NO_MATCH" && m.status !== "rejected" && m.status !== "human-approved"
    );
    if (lowConf.length > 0) {
      issues.push({
        type: "low-confidence",
        message: `${lowConf.length} mapping(s) with low confidence (<=2)`,
        mappingIds: lowConf.map((m) => m.id),
      });
    }

    setValidationIssues(issues);
    setShowValidation(true);
  }, [mappings]);

  // Stats
  const stats = {
    total: mappings.length,
    matched: mappings.filter((m) => m.mappingType !== "NO_MATCH").length,
    noMatch: mappings.filter((m) => m.mappingType === "NO_MATCH").length,
    needsTransform: mappings.filter((m) => m.requiresTransform).length,
    hasTransform: mappings.filter((m) => m.expression !== "").length,
    approved: mappings.filter((m) => m.status === "human-approved").length,
  };

  if (!sourceSchema) return null;

  return (
    <div className="h-screen flex flex-col">
      {/* Header */}
      <header className="border-b px-4 py-2 flex items-center gap-4 bg-background shrink-0">
        <Button variant="ghost" size="sm" onClick={() => router.push("/")}>
          <ArrowLeft className="w-4 h-4 mr-1" />
          Back
        </Button>

        <div className="flex items-center gap-2">
          <Badge variant="outline">{sourceSchema.toUpperCase()}</Badge>
          <span className="text-xs text-muted-foreground">to</span>
          <Badge variant="outline">LIF</Badge>
        </div>

        {mappings.length > 0 && (
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <span>{stats.matched} matched</span>
            <span>{stats.noMatch} no-match</span>
            <span>{stats.approved} approved</span>
            {stats.needsTransform > 0 && (
              <span>{stats.hasTransform}/{stats.needsTransform} transforms</span>
            )}
          </div>
        )}

        {isProcessing && (
          <div className="flex items-center gap-2 text-xs text-primary">
            <Loader2 className="w-3 h-3 animate-spin" />
            {progress.phase}
          </div>
        )}

        <div className="ml-auto flex items-center gap-2">
          {/* Find bar */}
          {mappings.length > 0 && <FindBar />}
          {/* View toggle */}
          {mappings.length > 0 && (
            <div className="flex border rounded-md">
              <Button
                variant={view === "flow" ? "secondary" : "ghost"}
                size="sm"
                className="rounded-r-none"
                onClick={() => setView("flow")}
              >
                <Network className="w-3 h-3 mr-1" />
                Graph
              </Button>
              <Button
                variant={view === "table" ? "secondary" : "ghost"}
                size="sm"
                className="rounded-l-none"
                onClick={() => setView("table")}
              >
                <LayoutGrid className="w-3 h-3 mr-1" />
                Table
              </Button>
            </div>
          )}
        </div>
      </header>

      {/* Main content */}
      <div className="flex-1 relative overflow-hidden">
        {/* Step 1: No mappings yet */}
        {step === "mapping" && mappings.length === 0 && !isProcessing && (
          <div className="flex flex-col items-center justify-center h-full gap-4">
            <Play className="w-12 h-12 text-muted-foreground" />
            <h2 className="text-xl font-semibold">
              Ready to Map {sourceSchema.toUpperCase()} to LIF
            </h2>
            <p className="text-muted-foreground text-sm max-w-md text-center">
              The AI will analyze all source fields and find the best matching
              LIF target fields in a single batch call.
            </p>
            {error && (
              <p className="text-destructive text-sm">{error}</p>
            )}
            <Button size="lg" onClick={handleRunMapping} className="gap-2">
              <Wand2 className="w-4 h-4" />
              Run AI Mapping
            </Button>
          </div>
        )}

        {/* Processing indicator */}
        {isProcessing && (
          <div className="flex flex-col items-center justify-center h-full gap-4">
            <Loader2 className="w-12 h-12 text-primary animate-spin" />
            <h2 className="text-xl font-semibold">{progress.phase}</h2>
            <p className="text-muted-foreground text-sm">
              This may take a minute for {sourceSchema.toUpperCase()} schema...
            </p>
          </div>
        )}

        {/* Graph / Table view */}
        {!isProcessing && mappings.length > 0 && (
          <>
            {view === "flow" ? (
              <ReactFlowProvider>
                <MappingCanvas />
              </ReactFlowProvider>
            ) : (
              <div className="p-4 overflow-auto h-full">
                <MappingTable />
              </div>
            )}

            {/* Detail panel */}
            {selectedMapping && <FieldDetailPanel />}
          </>
        )}

        {/* Export dialog */}
        <Dialog open={exportOpen} onOpenChange={setExportOpen}>
          <DialogContent className="sm:max-w-3xl max-h-[85vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Export to MDR</DialogTitle>
            </DialogHeader>
            <ExportPanel />
          </DialogContent>
        </Dialog>
      </div>

      {/* Validation issues panel */}
      {showValidation && (
        <div className="border-t bg-muted/30 px-4 py-2 shrink-0">
          <div className="flex items-center justify-between mb-1">
            <div className="flex items-center gap-2 text-sm font-medium">
              <AlertTriangle className="w-4 h-4 text-amber-500" />
              {validationIssues.length === 0
                ? "No issues found"
                : `Found ${validationIssues.length} issue${validationIssues.length > 1 ? "s" : ""}`}
            </div>
            <Button variant="ghost" size="sm" onClick={() => setShowValidation(false)} className="h-6 text-xs">
              Dismiss
            </Button>
          </div>
          {validationIssues.length > 0 && (
            <div className="space-y-1">
              {validationIssues.map((issue, i) => (
                <div key={i} className="flex items-center gap-2 text-xs">
                  <Badge
                    variant={issue.type === "duplicate-target" ? "destructive" : "secondary"}
                    className="text-[10px]"
                  >
                    {issue.type === "duplicate-target"
                      ? "Duplicate"
                      : issue.type === "missing-transform"
                        ? "Missing"
                        : "Low Conf."}
                  </Badge>
                  <span>{issue.message}</span>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="h-5 text-[10px] px-1"
                    onClick={() => {
                      if (view === "table") {
                        const names = issue.mappingIds
                          .map((id) => mappings.find((m) => m.id === id)?.source.field)
                          .filter(Boolean);
                        store.setSearchQuery(names.join("|"));
                      } else {
                        // Select the first problematic mapping and pan to its node
                        store.selectMapping(issue.mappingIds[0]);
                        store.setFocusNodeId(issue.mappingIds[0]);
                      }
                    }}
                  >
                    Show
                  </Button>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Footer actions */}
      {!isProcessing && mappings.length > 0 && (
        <footer className="border-t px-4 py-2 flex items-center gap-2 bg-background shrink-0">
          <Button variant="outline" size="sm" onClick={approveAll}>
            <CheckCheck className="w-3 h-3 mr-1" />
            Approve All
          </Button>
          <Button
            size="sm"
            onClick={handleGenerateTransforms}
            className="gap-1"
          >
            <Wand2 className="w-3 h-3" />
            Generate Transforms
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={handleVerify}
            className="gap-1"
          >
            <AlertTriangle className="w-3 h-3" />
            Verify
          </Button>
          <Button
            size="sm"
            variant="default"
            onClick={() => setExportOpen(true)}
            className="ml-auto gap-1"
          >
            <Download className="w-3 h-3" />
            Export to MDR
          </Button>
        </footer>
      )}
    </div>
  );
}
