"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Zap, Info, Sparkles, RotateCcw, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { SchemaSelector } from "@/components/SchemaSelector";
import { useMappingStore } from "@/lib/store";

const stepLabels: Record<string, string> = {
  mapping: "Ready to map",
  "review-mappings": "Reviewing mappings",
  transforms: "Generating transforms",
  "review-transforms": "Reviewing transforms",
  export: "Export",
};

export default function HomePage() {
  const router = useRouter();
  const setSourceSchema = useMappingStore((s) => s.setSourceSchema);
  const reset = useMappingStore((s) => s.reset);

  // Persisted state for resume detection
  const savedSchema = useMappingStore((s) => s.sourceSchema);
  const savedMappings = useMappingStore((s) => s.mappings);
  const savedStep = useMappingStore((s) => s.step);

  // Local state for new session (separate from persisted)
  const [newSchema, setNewSchema] = useState<"pdp" | "cdtl" | null>(null);
  const [hydrated, setHydrated] = useState(false);

  const [schemaCounts, setSchemaCounts] = useState({
    pdp: 0,
    cdtl: 0,
    lif: 0,
  });

  useEffect(() => {
    setHydrated(true);

    fetch("/api/schemas")
      .then((r) => r.json())
      .then((data) => {
        if (data.schemas) {
          setSchemaCounts({
            pdp: data.schemas.pdp.fieldCount,
            cdtl: data.schemas.cdtl.fieldCount,
            lif: data.schemas.lif.fieldCount,
          });
        }
      })
      .catch(console.error);
  }, []);

  const hasSavedSession =
    hydrated && savedSchema !== null && savedMappings.length > 0;

  const handleResume = () => {
    router.push("/mapping");
  };

  const handleDiscard = () => {
    reset();
  };

  const handleStart = () => {
    if (!newSchema) return;
    reset();
    setSourceSchema(newSchema);
    router.push("/mapping");
  };

  // Resume card stats
  const savedStats = hasSavedSession
    ? {
        matched: savedMappings.filter((m) => m.mappingType !== "NO_MATCH")
          .length,
        approved: savedMappings.filter((m) => m.status === "human-approved")
          .length,
        edited: savedMappings.filter((m) => m.status === "human-edited").length,
      }
    : null;

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-8">
      <div className="max-w-2xl w-full space-y-8">
        {/* Header */}
        <div className="text-center space-y-3">
          <div className="flex items-center justify-center gap-2 mb-4">
            <Sparkles className="w-8 h-8 text-primary" />
          </div>
          <h1 className="text-3xl font-bold tracking-tight">
            MDR AI Mapping Agent
          </h1>
          <p className="text-muted-foreground max-w-lg mx-auto">
            Standalone prototype of the AI-powered wire editor for the LIF
            Metadata Registry (MDR). Automates schema field mapping and JSONata
            transform generation between source data models and LIF.
          </p>

          {/* Mock context banner + info dialog */}
          <div className="flex items-center justify-center gap-2 pt-1">
            <Badge variant="outline" className="text-xs">
              Mock MDR Export Mode
            </Badge>
            <AlertDialog>
              <AlertDialogTrigger asChild>
                <Button variant="ghost" size="sm" className="h-6 w-6 p-0">
                  <Info className="w-3.5 h-3.5 text-muted-foreground" />
                </Button>
              </AlertDialogTrigger>
              <AlertDialogContent className="max-w-lg">
                <AlertDialogHeader className="text-left">
                  <AlertDialogTitle>
                    About this prototype
                  </AlertDialogTitle>
                  <AlertDialogDescription asChild>
                    <div className="space-y-3 text-sm text-muted-foreground">
                      <p>
                        This application is a standalone proof-of-concept that
                        replaces the manual wire editor in the LIF MDR frontend
                        with an AI-driven workflow.
                      </p>
                      <p>
                        In production, the MDR system would provide source and
                        target schemas via its export API{" "}
                        (<code className="text-xs bg-muted px-1 rounded">
                          GET /import_export/export/&#123;model_id&#125;
                        </code>). The AI agent would map fields and generate
                        transforms, then inject results back via{" "}
                        <code className="text-xs bg-muted px-1 rounded">
                          POST /transformation_groups/add_transformation
                        </code>.
                      </p>
                      <p>
                        This prototype uses static schema files and mock API
                        responses to demonstrate the full workflow without
                        requiring a live MDR instance. The output payload matches
                        the real MDR API contract, so the LIF core team can port
                        this directly into their platform.
                      </p>
                      <div className="rounded-md bg-muted/50 border p-3 text-xs space-y-1.5">
                        <div className="font-medium text-foreground">
                          Integration path
                        </div>
                        <div>
                          1. Replace static schema files with live MDR export
                          API calls
                        </div>
                        <div>
                          2. Replace mock upload with real POST to
                          /transformation_groups with authentication
                        </div>
                        <div>
                          3. EntityIdPath construction and export payload format
                          already match the real API contract
                        </div>
                      </div>
                    </div>
                  </AlertDialogDescription>
                </AlertDialogHeader>
                <AlertDialogFooter>
                  <AlertDialogAction>Got it</AlertDialogAction>
                </AlertDialogFooter>
              </AlertDialogContent>
            </AlertDialog>
          </div>
        </div>

        {/* Resume card */}
        {hasSavedSession && savedStats && (
          <div className="rounded-lg border-2 border-primary/30 bg-primary/5 p-5 space-y-3">
            <div className="flex items-center gap-2">
              <RotateCcw className="w-4 h-4 text-primary" />
              <span className="font-semibold text-sm">
                Resume Previous Session
              </span>
            </div>
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Badge variant="outline">{savedSchema.toUpperCase()}</Badge>
              <span>to</span>
              <Badge variant="outline">LIF</Badge>
              <span className="mx-1">|</span>
              <span>{savedMappings.length} mappings</span>
              <span className="mx-1">|</span>
              <span>{savedStats.matched} matched</span>
              {savedStats.approved > 0 && (
                <>
                  <span className="mx-1">|</span>
                  <span>{savedStats.approved} approved</span>
                </>
              )}
              {savedStats.edited > 0 && (
                <>
                  <span className="mx-1">|</span>
                  <span>{savedStats.edited} edited</span>
                </>
              )}
            </div>
            <div className="text-xs text-muted-foreground">
              Step: {stepLabels[savedStep] ?? savedStep}
            </div>
            <div className="flex gap-2 pt-1">
              <Button size="sm" onClick={handleResume} className="gap-1.5">
                <RotateCcw className="w-3 h-3" />
                Resume
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={handleDiscard}
                className="gap-1.5 text-muted-foreground"
              >
                <Trash2 className="w-3 h-3" />
                Discard
              </Button>
            </div>
          </div>
        )}

        {/* Pipeline context */}
        <div className="rounded-lg border bg-muted/30 p-4 text-sm space-y-3">
          <div className="font-medium text-foreground text-center">
            Where this fits in the LIF data pipeline
          </div>
          <div className="space-y-1.5 text-xs text-muted-foreground">
            <div className="flex gap-2">
              <span className="text-muted-foreground/60 shrink-0 w-6 text-right">1.</span>
              <span>Org decides to pull data from their SIS, LMS, or other system</span>
            </div>
            <div className="flex gap-2">
              <span className="text-muted-foreground/60 shrink-0 w-6 text-right">2.</span>
              <span>Someone defines a SourceSchema in MDR (entities + attributes describing the external format)</span>
            </div>
            <div className="flex gap-2 rounded-md bg-primary/10 border border-primary/20 px-2 py-1.5 -mx-2">
              <span className="text-primary font-semibold shrink-0 w-6 text-right">3.</span>
              <span className="text-primary font-medium">
                Someone draws the wires (source field to target field) in the MDR UI
              </span>
            </div>
            <div className="flex gap-2 rounded-md bg-primary/10 border border-primary/20 px-2 py-1.5 -mx-2">
              <span className="text-primary font-semibold shrink-0 w-6 text-right">4.</span>
              <span className="text-primary font-medium">
                Someone writes and tweaks JSONata transform expressions
              </span>
            </div>
            <div className="flex gap-2">
              <span className="text-muted-foreground/60 shrink-0 w-6 text-right">5.</span>
              <span>Someone creates an adapter and configures information_sources_config.yml</span>
            </div>
            <div className="flex gap-2">
              <span className="text-muted-foreground/60 shrink-0 w-6 text-right">6.</span>
              <span>System runs: Adapter, Translator (uses the mappings), Cache</span>
            </div>
          </div>
          <div className="text-xs text-center font-medium text-primary pt-1">
            This agent automates steps 3 and 4 with AI.
          </div>
        </div>

        {/* Schema selector — for new session */}
        <SchemaSelector
          selected={newSchema}
          onSelect={setNewSchema}
          schemaCounts={schemaCounts}
        />

        {/* Start button */}
        <div className="flex justify-center">
          <Button
            size="lg"
            onClick={handleStart}
            disabled={!newSchema}
            className="gap-2"
          >
            {hasSavedSession ? "Start New Session" : "Start Mapping"}
            <ArrowRight className="w-4 h-4" />
          </Button>
        </div>
      </div>
    </div>
  );
}
