"use client";

import { Textarea } from "@/components/ui/textarea";

interface TransformEditorProps {
  expression: string;
  explanation?: string;
  assumptions?: string[];
  onChange: (expression: string) => void;
}

export function TransformEditor({
  expression,
  explanation,
  assumptions,
  onChange,
}: TransformEditorProps) {
  return (
    <div className="space-y-2">
      <Textarea
        value={expression}
        onChange={(e) => onChange(e.target.value)}
        placeholder="JSONata expression..."
        className="font-mono text-xs min-h-[80px]"
      />
      {explanation && (
        <div className="text-xs text-muted-foreground">
          <span className="font-medium">Explanation:</span> {explanation}
        </div>
      )}
      {assumptions && assumptions.length > 0 && (
        <div className="text-xs text-muted-foreground">
          <span className="font-medium">Assumptions:</span>
          <ul className="list-disc list-inside mt-0.5">
            {assumptions.map((a, i) => (
              <li key={i}>{a}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
