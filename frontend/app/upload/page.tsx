"use client";
import { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { uploadFiles, processClaim } from "@/lib/api";
import type { ProcessResponse } from "@/lib/types";

type StepStatus = "pending" | "running" | "complete" | "error";

const STEPS = [
  { id: "inspector", label: "Inspector Agent", desc: "Analyzing video frames & audio (Claude Sonnet Vision)" },
  { id: "policy", label: "Policy Agent", desc: "Retrieving SLA policy via RAG (Claude Haiku)" },
  { id: "inventory", label: "Inventory Agent", desc: "Checking ERP impact (Claude Haiku)" },
  { id: "claim", label: "Claim Agent", desc: "Synthesizing structured claim (Claude Sonnet)" },
  { id: "governance", label: "Governance Agent", desc: "PII scrub & audit log (No LLM)" },
];

export default function UploadPage() {
  const [files, setFiles] = useState<File[]>([]);
  const [vendorId, setVendorId] = useState("vendor_acme");
  const [steps, setSteps] = useState<Record<string, StepStatus>>({});
  const [result, setResult] = useState<ProcessResponse | null>(null);
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const onDrop = useCallback((accepted: File[]) => {
    setFiles((prev) => [...prev, ...accepted]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "video/*": [], "audio/*": [], "image/*": [] },
  });

  const simulateSteps = async (finalResult: ProcessResponse) => {
    for (let i = 0; i < STEPS.length; i++) {
      setSteps((prev) => ({ ...prev, [STEPS[i].id]: "running" }));
      await new Promise((r) => setTimeout(r, 600 + i * 400));
      setSteps((prev) => ({
        ...prev,
        [STEPS[i].id]: finalResult.errors.length > 0 && i === 0 ? "error" : "complete",
      }));
    }
  };

  const handleSubmit = async () => {
    if (!files.length) return;
    setProcessing(true);
    setError(null);
    setResult(null);
    setSteps({});

    try {
      // Auto-login with demo credentials if no token
      if (!localStorage.getItem("token")) {
        const { login } = await import("@/lib/api");
        await login("worker", "secret");
      }

      const { job_id, saved_paths } = await uploadFiles(files);

      const videoPath = saved_paths.find((p) => p.match(/\.(mp4|mov|avi|webm)$/i));
      const audioPath = saved_paths.find((p) => p.match(/\.(mp3|wav|m4a|ogg)$/i));
      const imagePaths = saved_paths.filter((p) => p.match(/\.(jpg|jpeg|png|gif|webp)$/i));

      const processPromise = processClaim({ job_id, vendor_id: vendorId, video_path: videoPath, audio_path: audioPath, image_paths: imagePaths });

      // Simulate step progress while processing
      const stepSimulation = simulateSteps({ job_id, claim_id: null, status: null, alert_level: null, total_claim_value: null, compliance_passed: false, errors: [] });

      const [processResult] = await Promise.all([processPromise, stepSimulation]);
      setResult(processResult);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Processing failed");
    } finally {
      setProcessing(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">New Freight Inspection</h1>
        <p className="text-slate-500 mt-1">Upload video, audio, or images of damaged freight</p>
      </div>

      {/* Dropzone */}
      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-colors ${
          isDragActive ? "border-blue-500 bg-blue-50" : "border-slate-300 hover:border-slate-400"
        }`}
      >
        <input {...getInputProps()} />
        <p className="text-slate-600 font-medium">
          {isDragActive ? "Drop files here..." : "Drag & drop video, audio, or images here"}
        </p>
        <p className="text-slate-400 text-sm mt-1">or click to browse</p>
      </div>

      {files.length > 0 && (
        <div className="space-y-1">
          {files.map((f, i) => (
            <div key={i} className="flex items-center gap-2 text-sm text-slate-700 bg-slate-50 px-3 py-2 rounded">
              <span className="font-medium">{f.name}</span>
              <span className="text-slate-400">({(f.size / 1024).toFixed(0)} KB)</span>
            </div>
          ))}
        </div>
      )}

      {/* Vendor selector */}
      <div>
        <label className="block text-sm font-medium text-slate-700 mb-1">Vendor</label>
        <select
          value={vendorId}
          onChange={(e) => setVendorId(e.target.value)}
          className="border rounded-lg px-3 py-2 text-sm w-full"
        >
          <option value="vendor_acme">Acme Logistics Ltd</option>
          <option value="vendor_beta">Beta Freight Co</option>
          <option value="vendor_gamma">Gamma Supply Chain</option>
        </select>
      </div>

      <button
        onClick={handleSubmit}
        disabled={!files.length || processing}
        className="w-full bg-slate-900 text-white rounded-lg py-3 font-medium disabled:opacity-50 hover:bg-slate-800 transition-colors"
      >
        {processing ? "Processing..." : "Run Agentic Analysis"}
      </button>

      {/* Agent Pipeline Tracker */}
      {Object.keys(steps).length > 0 && (
        <div className="space-y-2">
          <h2 className="font-semibold text-slate-800">Agent Pipeline</h2>
          {STEPS.map((step) => {
            const status = steps[step.id] ?? "pending";
            return (
              <div key={step.id} className="flex items-start gap-3 p-3 bg-white border rounded-lg">
                <StepIcon status={status} />
                <div>
                  <div className="font-medium text-slate-800 text-sm">{step.label}</div>
                  <div className="text-slate-500 text-xs">{step.desc}</div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Result */}
      {result && !processing && (
        <div className={`p-4 rounded-xl border ${result.errors.length ? "bg-red-50 border-red-200" : "bg-green-50 border-green-200"}`}>
          {result.errors.length > 0 ? (
            <p className="text-red-700 text-sm">Errors: {result.errors.join(", ")}</p>
          ) : (
            <div className="space-y-1">
              <p className="text-green-800 font-medium">Claim created: {result.claim_id}</p>
              <p className="text-green-700 text-sm">Status: {result.status} | Alert: {result.alert_level} | Value: ${result.total_claim_value?.toLocaleString()}</p>
              <a href="/claims" className="text-blue-600 text-sm underline">View all claims →</a>
            </div>
          )}
        </div>
      )}

      {error && <p className="text-red-600 text-sm">{error}</p>}
    </div>
  );
}

function StepIcon({ status }: { status: StepStatus }) {
  if (status === "complete") return <span className="text-green-500 font-bold text-lg">✓</span>;
  if (status === "running") return <span className="inline-block w-4 h-4 border-2 border-blue-500 border-t-transparent rounded-full animate-spin mt-0.5" />;
  if (status === "error") return <span className="text-red-500 font-bold text-lg">✗</span>;
  return <span className="w-4 h-4 rounded-full border-2 border-slate-300 mt-0.5 inline-block" />;
}
