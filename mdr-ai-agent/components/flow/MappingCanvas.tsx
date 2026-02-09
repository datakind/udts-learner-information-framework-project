"use client";

import { useMemo, useCallback, useState, useEffect } from "react";
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  Panel,
  useNodesState,
  useEdgesState,
  reconnectEdge,
  useReactFlow,
  type NodeTypes,
  type EdgeTypes,
  type Node,
  type Edge,
  type Connection,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import dagre from "dagre";
import { EyeOff, Eye, Target } from "lucide-react";

import { useMappingStore } from "@/lib/store";
import { fuzzyMatch } from "@/components/FindBar";
import { Button } from "@/components/ui/button";
import {
  SourceFieldNode,
  type SourceFieldNodeType,
} from "./SourceFieldNode";
import {
  TargetFieldNode,
  type TargetFieldNodeType,
} from "./TargetFieldNode";
import { MappingEdge, type MappingEdgeType } from "./MappingEdge";

const nodeTypes: NodeTypes = {
  sourceField: SourceFieldNode,
  targetField: TargetFieldNode,
};

const edgeTypes: EdgeTypes = {
  mapping: MappingEdge,
};

// ---------------------------------------------------------------------------
// Dagre layout — left-to-right
// ---------------------------------------------------------------------------

function layoutGraph(
  nodes: Node[],
  edges: Edge[]
): { nodes: Node[]; edges: Edge[] } {
  const g = new dagre.graphlib.Graph();
  g.setDefaultEdgeLabel(() => ({}));
  g.setGraph({ rankdir: "LR", nodesep: 12, ranksep: 300, marginx: 40, marginy: 40 });

  for (const node of nodes) {
    g.setNode(node.id, { width: 220, height: 60 });
  }
  for (const edge of edges) {
    g.setEdge(edge.source, edge.target);
  }

  dagre.layout(g);

  const laidOutNodes = nodes.map((node) => {
    const pos = g.node(node.id);
    return {
      ...node,
      position: { x: pos.x - 110, y: pos.y - 30 },
    };
  });

  return { nodes: laidOutNodes, edges };
}

// ---------------------------------------------------------------------------
// Build nodes & edges from mappings
// ---------------------------------------------------------------------------

function buildGraph(
  store: ReturnType<typeof useMappingStore.getState>,
  showNoMatch: boolean,
  showAllTargets: boolean
) {
  const { mappings, targetFields } = store;

  const matchedMappings = mappings.filter((m) => m.mappingType !== "NO_MATCH");
  const noMatchMappings = mappings.filter((m) => m.mappingType === "NO_MATCH");

  const rawNodes: Node[] = [];
  const rawEdges: Edge[] = [];
  const usedTargetIds = new Set<number>();

  // Create source nodes + edges for matched mappings
  for (const mapping of matchedMappings) {
    const sourceId = `source-${mapping.id}`;

    rawNodes.push({
      id: sourceId,
      type: "sourceField",
      position: { x: 0, y: 0 },
      data: {
        label: mapping.source.fullPath,
        description: mapping.source.description,
        schema: mapping.source.schema,
        mappingId: mapping.id,
        status: mapping.status,
        mappingType: mapping.mappingType,
      },
    } as SourceFieldNodeType);

    if (mapping.target) {
      const targetId = `target-${mapping.target.id}`;
      usedTargetIds.add(mapping.target.id);

      rawEdges.push({
        id: `edge-${mapping.id}`,
        source: sourceId,
        target: targetId,
        type: "mapping",
        reconnectable: "target",
        data: {
          mappingId: mapping.id,
          mappingType: mapping.mappingType,
          requiresTransform: mapping.requiresTransform,
          hasTransform: mapping.expression !== "",
          confidence: mapping.confidence,
          status: mapping.status,
        },
      } as MappingEdgeType);

      // Handle SPLIT — additional targets
      if (mapping.targets && mapping.targets.length > 1) {
        for (let i = 1; i < mapping.targets.length; i++) {
          const t = mapping.targets[i];
          const tid = `target-${t.id}`;
          usedTargetIds.add(t.id);
          rawEdges.push({
            id: `edge-${mapping.id}-${i}`,
            source: sourceId,
            target: tid,
            type: "mapping",
            reconnectable: "target",
            data: {
              mappingId: mapping.id,
              mappingType: mapping.mappingType,
              requiresTransform: mapping.requiresTransform,
              hasTransform: mapping.expression !== "",
              confidence: mapping.confidence,
              status: mapping.status,
            },
          } as MappingEdgeType);
        }
      }
    }
  }

  // Create target nodes — matched ones
  const matchedTargets = targetFields.filter((t) => usedTargetIds.has(t.id));
  for (const tf of matchedTargets) {
    rawNodes.push({
      id: `target-${tf.id}`,
      type: "targetField",
      position: { x: 0, y: 0 },
      data: {
        label: tf.field,
        fullPath: tf.fullPath,
        description: tf.description,
        dataType: tf.dataType,
        isMatched: true,
      },
    } as TargetFieldNodeType);
  }

  // Layout matched nodes first
  const { nodes: laidOutMatched, edges: laidOutEdges } = layoutGraph(rawNodes, rawEdges);

  // Track bottom and right extents for appending extra nodes
  let maxY = 0;
  let maxX = 0;
  for (const n of laidOutMatched) {
    if (n.position.y + 60 > maxY) maxY = n.position.y + 60;
    if (n.position.x + 220 > maxX) maxX = n.position.x + 220;
  }

  const extraNodes: Node[] = [];

  // Show unmatched target fields
  if (showAllTargets) {
    const unmatchedTargets = targetFields.filter(
      (t) => !usedTargetIds.has(t.id)
    );
    const targetStartX = maxX + 80;
    const targetStartY = 40;
    for (let i = 0; i < unmatchedTargets.length; i++) {
      const tf = unmatchedTargets[i];
      extraNodes.push({
        id: `target-${tf.id}`,
        type: "targetField",
        position: { x: targetStartX, y: targetStartY + i * 72 },
        data: {
          label: tf.field,
          fullPath: tf.fullPath,
          description: tf.description,
          dataType: tf.dataType,
          isMatched: false,
        },
      } as TargetFieldNodeType);
    }
    // Update maxY if unmatched targets extend further
    const unmatchedBottom = targetStartY + unmatchedTargets.length * 72;
    if (unmatchedBottom > maxY) maxY = unmatchedBottom;
  }

  // Show no-match source fields
  if (showNoMatch && noMatchMappings.length > 0) {
    const startY = maxY + 60;
    for (let idx = 0; idx < noMatchMappings.length; idx++) {
      const mapping = noMatchMappings[idx];
      extraNodes.push({
        id: `source-${mapping.id}`,
        type: "sourceField",
        position: { x: 40, y: startY + idx * 52 },
        data: {
          label: mapping.source.fullPath,
          description: mapping.source.description,
          schema: mapping.source.schema,
          mappingId: mapping.id,
          status: mapping.status,
          mappingType: mapping.mappingType,
        },
      } as SourceFieldNodeType);
    }
  }

  return {
    nodes: [...laidOutMatched, ...extraNodes],
    edges: laidOutEdges,
  };
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export function MappingCanvas() {
  const store = useMappingStore();
  const selectMapping = useMappingStore((s) => s.selectMapping);
  const reassignMapping = useMappingStore((s) => s.reassignMapping);
  const searchQuery = useMappingStore((s) => s.searchQuery);
  const focusNodeId = useMappingStore((s) => s.focusNodeId);
  const setFocusNodeId = useMappingStore((s) => s.setFocusNodeId);
  const { setCenter, getZoom } = useReactFlow();
  const [showNoMatch, setShowNoMatch] = useState(false);
  const [showAllTargets, setShowAllTargets] = useState(false);

  const noMatchCount = useMemo(
    () => store.mappings.filter((m) => m.mappingType === "NO_MATCH").length,
    [store.mappings]
  );

  const { nodes: layoutNodes, edges: layoutEdges } = useMemo(
    () => buildGraph(store, showNoMatch, showAllTargets),
    [store.mappings, store.targetFields, showNoMatch, showAllTargets] // eslint-disable-line react-hooks/exhaustive-deps
  );

  // Apply search dimming to nodes
  const searchedNodes = useMemo(() => {
    if (!searchQuery) return layoutNodes;
    return layoutNodes.map((node) => {
      const label =
        (node.data as { label?: string }).label ??
        (node.data as { fullPath?: string }).fullPath ??
        "";
      const matches = fuzzyMatch(label, searchQuery);
      return {
        ...node,
        style: {
          ...node.style,
          opacity: matches ? 1 : 0.15,
          transition: "opacity 0.15s",
        },
      };
    });
  }, [layoutNodes, searchQuery]);

  const [nodes, setNodes, onNodesChange] = useNodesState(searchedNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(layoutEdges);

  // Sync nodes when layout or search changes
  useEffect(() => {
    setNodes(searchedNodes);
  }, [searchedNodes, setNodes]);

  // Sync edges when layout changes
  useEffect(() => {
    setEdges(layoutEdges);
  }, [layoutEdges, setEdges]);

  // Pan to focused node when set from outside (e.g. Verify → Show)
  useEffect(() => {
    if (!focusNodeId) return;

    const nodeId = `source-${focusNodeId}`;
    const node = nodes.find((n) => n.id === nodeId);
    if (node) {
      // Zoom in closer and offset left so the target/edge is visible
      // (detail panel covers ~384px on the right, so shift center left)
      setCenter(node.position.x + 300, node.position.y + 30, {
        zoom: 1.2,
        duration: 500,
      });
    }
    // Clear after navigating
    setFocusNodeId(null);
  }, [focusNodeId, nodes, setCenter, getZoom, setFocusNodeId]);

  // Handle edge reconnection: user drags target end to a different target node
  const onReconnect = useCallback(
    (oldEdge: Edge, newConnection: Connection) => {
      const data = oldEdge.data as { mappingId: string } | undefined;
      if (!data?.mappingId || !newConnection.target) return;

      const newTargetId = parseInt(
        newConnection.target.replace("target-", ""),
        10
      );
      if (isNaN(newTargetId)) return;

      // Update edges visually for immediate feedback
      setEdges((eds) => reconnectEdge(oldEdge, newConnection, eds));
      // Update the store (will rebuild graph on next render)
      reassignMapping(data.mappingId, newTargetId);
    },
    [reassignMapping, setEdges]
  );

  // Handle new connections: user draws edge from source to target
  const onConnect = useCallback(
    (connection: Connection) => {
      if (!connection.source || !connection.target) return;

      const mappingId = connection.source.replace("source-", "");
      const newTargetId = parseInt(
        connection.target.replace("target-", ""),
        10
      );
      if (isNaN(newTargetId)) return;

      const mapping = store.mappings.find((m) => m.id === mappingId);
      if (!mapping) return;

      reassignMapping(mappingId, newTargetId);
    },
    [store.mappings, reassignMapping]
  );

  const onNodeClick = useCallback(
    (_: React.MouseEvent, node: Node) => {
      if (node.type === "sourceField") {
        const data = node.data as { mappingId: string | null };
        if (data.mappingId) selectMapping(data.mappingId);
      } else if (node.type === "targetField") {
        const targetId = node.id.replace("target-", "");
        const mapping = store.mappings.find(
          (m) => m.target && String(m.target.id) === targetId
        );
        if (mapping) selectMapping(mapping.id);
      }
    },
    [selectMapping, store.mappings]
  );

  const onEdgeClick = useCallback(
    (_: React.MouseEvent, edge: Edge) => {
      const data = edge.data as { mappingId: string } | undefined;
      if (data?.mappingId) selectMapping(data.mappingId);
    },
    [selectMapping]
  );

  return (
    <div className="w-full h-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onNodeClick={onNodeClick}
        onEdgeClick={onEdgeClick}
        onReconnect={onReconnect}
        onConnect={onConnect}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        fitView
        fitViewOptions={{ padding: 0.1 }}
        minZoom={0.1}
        maxZoom={2}
        proOptions={{ hideAttribution: true }}
      >
        <Background gap={16} size={1} />
        <Controls />
        <MiniMap
          nodeStrokeWidth={3}
          zoomable
          pannable
          className="!bg-background"
        />
        <Panel position="top-left">
          <div className="flex gap-1.5">
            {noMatchCount > 0 && (
              <Button
                variant="outline"
                size="sm"
                onClick={() => setShowNoMatch((v) => !v)}
                className="bg-background shadow-sm text-xs gap-1.5"
              >
                {showNoMatch ? (
                  <>
                    <EyeOff className="w-3 h-3" />
                    Hide No-Match ({noMatchCount})
                  </>
                ) : (
                  <>
                    <Eye className="w-3 h-3" />
                    Show No-Match ({noMatchCount})
                  </>
                )}
              </Button>
            )}
            {store.targetFields.length > 0 && (
              <Button
                variant="outline"
                size="sm"
                onClick={() => setShowAllTargets((v) => !v)}
                className="bg-background shadow-sm text-xs gap-1.5"
              >
                {showAllTargets ? (
                  <>
                    <EyeOff className="w-3 h-3" />
                    Hide Unmatched Targets
                  </>
                ) : (
                  <>
                    <Target className="w-3 h-3" />
                    Show All Targets
                  </>
                )}
              </Button>
            )}
          </div>
        </Panel>
      </ReactFlow>
    </div>
  );
}
