"use client";

export type StepStatus = "pending" | "running" | "complete" | "error";

export const PIPELINE_STEPS = [
  { id: "inspector", label: "Inspector Agent", desc: "Analyzing video frames & audio (Claude Sonnet Vision)" },
  { id: "policy", label: "Policy Agent", desc: "Retrieving SLA policy via RAG (Claude Haiku)" },
  { id: "inventory", label: "Inventory Agent", desc: "Checking ERP impact (Claude Haiku)" },
  { id: "claim", label: "Claim Agent", desc: "Synthesizing structured claim (Claude Sonnet)" },
  { id: "governance", label: "Governance Agent", desc: "PII scrub & audit log (No LLM)" },
];

function StepIcon({ status }: { status: StepStatus }) {
  if (status === "complete") return <span className="text-green-500 font-bold text-lg leading-none mt-0.5">✓</span>;
  if (status === "running") return <span className="inline-block w-4 h-4 border-2 border-blue-500 border-t-transparent rounded-full animate-spin mt-1 shrink-0" />;
  if (status === "error") return <span className="text-red-500 font-bold text-lg leading-none mt-0.5">✗</span>;
  return <span className="w-4 h-4 rounded-full border-2 border-slate-300 mt-1 inline-block shrink-0" />;
}

export function AgentPipeline({ steps }: { steps: Record<string, StepStatus> }) {
  if (!Object.keys(steps).length) return null;
  return (
    <div className="space-y-2">
      <h2 className="font-semibold text-slate-800">Agent Pipeline</h2>
      {PIPELINE_STEPS.map((step) => {
        const status = steps[step.id] ?? "pending";
        return (
          <div
            key={step.id}
            className={`flex items-start gap-3 p-3 rounded-lg border transition-colors ${
              status === "running" ? "bg-blue-50 border-blue-200" :
              status === "complete" ? "bg-green-50 border-green-200" :
              status === "error" ? "bg-red-50 border-red-200" :
              "bg-white border-slate-200"
            }`}
          >
            <StepIcon status={status} />
            <div>
              <div className="font-medium text-slate-800 text-sm">{step.label}</div>
              <div className="text-slate-500 text-xs mt-0.5">{step.desc}</div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
