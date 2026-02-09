import { create } from "zustand";
import { persist } from "zustand/middleware";
import type {
  SourceField,
  TargetField,
  FieldMapping,
  WorkflowStep,
  CreateTransformationDTO,
} from "@/lib/types";

interface Progress {
  current: number;
  total: number;
  phase: string;
}

interface MappingStore {
  // Data
  sourceSchema: "pdp" | "cdtl" | null;
  sourceFields: SourceField[];
  targetFields: TargetField[];
  mappings: FieldMapping[];

  // UI state
  selectedMapping: string | null;
  view: "flow" | "table";
  step: WorkflowStep;
  isProcessing: boolean;
  progress: Progress;

  // Actions — data loading
  setSourceSchema: (schema: "pdp" | "cdtl") => void;
  setSourceFields: (fields: SourceField[]) => void;
  setTargetFields: (fields: TargetField[]) => void;

  // Actions — AI workflow
  setMappings: (mappings: FieldMapping[]) => void;
  setIsProcessing: (processing: boolean) => void;
  setProgress: (progress: Progress) => void;
  setStep: (step: WorkflowStep) => void;

  // Actions — mapping editing
  selectMapping: (id: string | null) => void;
  updateMapping: (id: string, updates: Partial<FieldMapping>) => void;
  reassignMapping: (mappingId: string, newTargetId: number) => void;
  approveMapping: (id: string) => void;
  rejectMapping: (id: string) => void;
  approveAll: () => void;

  // Actions — view
  setView: (view: "flow" | "table") => void;

  // Actions — search
  searchQuery: string;
  setSearchQuery: (query: string) => void;

  // Actions — focus (pan-to-node in graph view)
  focusNodeId: string | null;
  setFocusNodeId: (id: string | null) => void;

  // Actions — export
  exportData: CreateTransformationDTO[] | null;
  setExportData: (data: CreateTransformationDTO[] | null) => void;

  // Actions — reset
  reset: () => void;
}

const initialState = {
  sourceSchema: null as "pdp" | "cdtl" | null,
  sourceFields: [] as SourceField[],
  targetFields: [] as TargetField[],
  mappings: [] as FieldMapping[],
  selectedMapping: null as string | null,
  view: "flow" as const,
  step: "select" as WorkflowStep,
  isProcessing: false,
  progress: { current: 0, total: 0, phase: "" },
  searchQuery: "",
  focusNodeId: null as string | null,
  exportData: null as CreateTransformationDTO[] | null,
};

export const useMappingStore = create<MappingStore>()(
  persist(
    (set) => ({
  ...initialState,

  setSourceSchema: (schema) => set({ sourceSchema: schema }),
  setSourceFields: (fields) => set({ sourceFields: fields }),
  setTargetFields: (fields) => set({ targetFields: fields }),

  setMappings: (mappings) => set({ mappings }),
  setIsProcessing: (processing) => set({ isProcessing: processing }),
  setProgress: (progress) => set({ progress }),
  setStep: (step) => set({ step }),

  selectMapping: (id) => set({ selectedMapping: id }),

  updateMapping: (id, updates) =>
    set((state) => ({
      mappings: state.mappings.map((m) =>
        m.id === id
          ? { ...m, ...updates, status: updates.status ?? ("human-edited" as const) }
          : m
      ),
    })),

  reassignMapping: (mappingId, newTargetId) =>
    set((state) => {
      const target = state.targetFields.find((t) => t.id === newTargetId);
      if (!target) return state;
      return {
        mappings: state.mappings.map((m) =>
          m.id === mappingId
            ? {
                ...m,
                target,
                targets: [target],
                mappingType: "CLEAN_MATCH" as const,
                status: "human-edited" as const,
                expression: "",
                requiresTransform: false,
                confidence: 5,
                reasoning: "Manually reassigned by user",
                transformExplanation: undefined,
                transformAssumptions: undefined,
              }
            : m
        ),
      };
    }),

  approveMapping: (id) =>
    set((state) => ({
      mappings: state.mappings.map((m) =>
        m.id === id ? { ...m, status: "human-approved" as const } : m
      ),
    })),

  rejectMapping: (id) =>
    set((state) => ({
      mappings: state.mappings.map((m) =>
        m.id === id ? { ...m, status: "rejected" as const } : m
      ),
    })),

  approveAll: () =>
    set((state) => ({
      mappings: state.mappings.map((m) =>
        m.status === "ai-generated"
          ? { ...m, status: "human-approved" as const }
          : m
      ),
    })),

  setView: (view) => set({ view }),
  setSearchQuery: (query) => set({ searchQuery: query }),
  setFocusNodeId: (id) => set({ focusNodeId: id }),
  setExportData: (data) => set({ exportData: data }),

  reset: () => set(initialState),
    }),
    {
      name: "mdr-mapping-store",
      partialize: (state) => ({
        sourceSchema: state.sourceSchema,
        sourceFields: state.sourceFields,
        targetFields: state.targetFields,
        mappings: state.mappings,
        step: state.step,
        view: state.view,
        exportData: state.exportData,
      }),
    }
  )
);
