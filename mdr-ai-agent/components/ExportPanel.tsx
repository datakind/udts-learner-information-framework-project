"use client";

import { useState } from "react";
import { Download, Check, X, Upload } from "lucide-react";
import { toast } from "sonner";
import { useMappingStore } from "@/lib/store";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import type { CreateTransformationDTO } from "@/lib/types";
import type { MockUploadResponse } from "@/lib/mock/mdr-api";

export function ExportPanel() {
  const mappings = useMappingStore((s) => s.mappings);
  const sourceSchema = useMappingStore((s) => s.sourceSchema);
  const setExportData = useMappingStore((s) => s.setExportData);
  const [isExporting, setIsExporting] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [exportResult, setExportResult] = useState<{
    group: {
      Id: number;
      Name: string;
      SourceDataModelId: number;
      TargetDataModelId: number;
      GroupVersion: string;
    };
    stats: { total: number; exported: number; skipped: number };
    transformations: CreateTransformationDTO[];
  } | null>(null);

  const stats = {
    total: mappings.length,
    matched: mappings.filter((m) => m.mappingType !== "NO_MATCH").length,
    approved: mappings.filter((m) => m.status === "human-approved").length,
    withTransform: mappings.filter((m) => m.expression !== "").length,
    rejected: mappings.filter((m) => m.status === "rejected").length,
  };

  const handleExport = async () => {
    setIsExporting(true);
    try {
      const exportable = mappings.filter((m) => m.status !== "rejected");
      const res = await fetch("/api/export", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mappings: exportable }),
      });
      const data = await res.json();
      setExportResult(data);
      setExportData(data.transformations);
    } catch (err) {
      console.error("Export failed:", err);
      toast.error("Export failed");
    } finally {
      setIsExporting(false);
    }
  };

  const handleUpload = async () => {
    setIsUploading(true);
    try {
      const exportable = mappings.filter((m) => m.status !== "rejected");
      const res = await fetch("/api/upload", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mappings: exportable, sourceSchema }),
      });
      const data: MockUploadResponse = await res.json();
      if (data.success) {
        toast.success("Mock upload successful", {
          description: `Group ${data.groupId} — ${data.transformationCount} transformations`,
        });
      } else {
        toast.error("Mock upload completed with errors", {
          description: data.validationErrors.join("; "),
        });
      }
    } catch (err) {
      console.error("Upload failed:", err);
      toast.error("Upload failed");
    } finally {
      setIsUploading(false);
    }
  };

  const handleDownload = () => {
    if (!exportResult) return;
    const blob = new Blob([JSON.stringify(exportResult, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `mdr-export-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-4 overflow-hidden">
      {/* Stats */}
      <div className="grid grid-cols-3 sm:grid-cols-5 gap-3">
        {[
          { value: stats.total, label: "Total", color: "" },
          { value: stats.matched, label: "Matched", color: "text-primary" },
          { value: stats.approved, label: "Approved", color: "text-green-600" },
          { value: stats.withTransform, label: "Transforms", color: "text-blue-600" },
          { value: stats.rejected, label: "Rejected", color: "text-red-500" },
        ].map((s) => (
          <div key={s.label} className="rounded-md border py-2 text-center min-w-0">
            <div className={`text-xl font-bold ${s.color}`}>{s.value}</div>
            <div className="text-xs text-muted-foreground">{s.label}</div>
          </div>
        ))}
      </div>

      {/* Action buttons */}
      <div className="flex flex-wrap gap-2">
        <Button onClick={handleExport} disabled={isExporting}>
          {isExporting ? "Exporting..." : "Generate MDR Export"}
        </Button>
        {exportResult && (
          <>
            <Button variant="outline" onClick={handleDownload}>
              <Download className="w-4 h-4 mr-1" />
              Download JSON
            </Button>
            <Button
              variant="secondary"
              onClick={handleUpload}
              disabled={isUploading}
            >
              <Upload className="w-4 h-4 mr-1" />
              {isUploading ? "Uploading..." : "Upload to MDR (Mock)"}
            </Button>
          </>
        )}
      </div>

      {/* Export result */}
      {exportResult && (
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <Check className="w-4 h-4 text-green-600" />
            <span className="text-sm font-medium">Export complete</span>
            <Badge variant="outline">
              Group ID: {exportResult.group.Id}
            </Badge>
          </div>
          <div className="flex gap-3 text-xs text-muted-foreground">
            <span>{exportResult.stats.exported} transformations exported</span>
            <span>{exportResult.stats.skipped} skipped (NO_MATCH)</span>
          </div>
          <div className="flex gap-2 text-xs">
            <Badge variant="secondary">
              Source Model: {exportResult.group.SourceDataModelId}
            </Badge>
            <Badge variant="secondary">
              Target Model: {exportResult.group.TargetDataModelId}
            </Badge>
            <Badge variant="secondary">
              Version: {exportResult.group.GroupVersion}
            </Badge>
          </div>

          {/* EntityIdPath preview */}
          <details className="text-xs">
            <summary className="cursor-pointer text-muted-foreground hover:text-foreground">
              EntityIdPath preview (first 5)
            </summary>
            <div className="mt-1 rounded-md border bg-muted/30 p-2 space-y-1 font-mono overflow-hidden">
              {exportResult.transformations.slice(0, 5).map((t, i) => (
                <div key={i} className="flex gap-2">
                  <span className="text-muted-foreground truncate max-w-48">
                    {t.Name.replace("Map ", "")}
                  </span>
                  <span className="text-green-700">
                    src={t.SourceAttributes[0]?.EntityIdPath}
                  </span>
                  <span className="text-blue-700">
                    tgt={t.TargetAttribute.EntityIdPath}
                  </span>
                </div>
              ))}
            </div>
          </details>

          {/* Full JSON preview */}
          <div className="rounded-md border bg-muted/30 p-3 max-h-64 overflow-auto">
            <pre className="text-xs font-mono whitespace-pre-wrap break-all">
              {JSON.stringify(exportResult.transformations, null, 2)}
            </pre>
          </div>

          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              setExportResult(null);
              setExportData(null);
            }}
          >
            <X className="w-3 h-3 mr-1" /> Clear
          </Button>
        </div>
      )}
    </div>
  );
}
