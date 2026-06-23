"use client";
import { useState, useCallback } from "react";
import { uploadFiles, processClaim } from "@/lib/api";
import type { ProcessResponse } from "@/lib/types";
import { AgentPipeline, PIPELINE_STEPS } from "@/components/AgentPipeline";
import type { StepStatus } from "@/components/AgentPipeline";
import { UploadZone } from "@/components/UploadZone";

export default function UploadPage() {
  const [files, setFiles] = useState<File[]>([]);
  const [vendorId, setVendorId] = useState("vendor_acme");
  const [steps, setSteps] = useState<Record<string, StepStatus>>({});
  const [result, setResult] = useState<ProcessResponse | null>(null);
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFiles = useCallback((accepted: File[]) => {
    setFiles((prev) => [...prev, ...accepted]);
  }, []);

  const simulateSteps = async (hasErrors: boolean) => {
    for (let i = 0; i < PIPELINE_STEPS.length; i++) {
      setSteps((prev) => ({ ...prev, [PIPELINE_STEPS[i].id]: "running" }));
      await new Promise((r) => setTimeout(r, 600 + i * 400));
      setSteps((prev) => ({
        ...prev,
        [PIPELINE_STEPS[i].id]: hasErrors && i === 0 ? "error" : "complete",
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
      if (!localStorage.getItem("token")) {
        const { login } = await import("@/lib/api");
        await login("worker", "secret");
      }

      const { job_id, saved_paths } = await uploadFiles(files);

      const videoPath = saved_paths.find((p) => /\.(mp4|mov|avi|webm)$/i.test(p));
      const audioPath = saved_paths.find((p) => /\.(mp3|wav|m4a|ogg)$/i.test(p));
      const imagePaths = saved_paths.filter((p) => /\.(jpg|jpeg|png|gif|webp)$/i.test(p));

      const processPromise = processClaim({ job_id, vendor_id: vendorId, video_path: videoPath, audio_path: audioPath, image_paths: imagePaths });
      const stepSim = simulateSteps(false);

      const [processResult] = await Promise.all([processPromise, stepSim]);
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
        <p className="text-slate-500 mt-1">Upload video, audio, or images of damaged freight to start the agentic analysis</p>
      </div>

      <UploadZone onFiles={handleFiles} files={files} />

      {/* Vendor selector */}
      <div>
        <label className="block text-sm font-medium text-slate-700 mb-1">Vendor</label>
        <select
          value={vendorId}
          onChange={(e) => setVendorId(e.target.value)}
          className="border rounded-lg px-3 py-2 text-sm w-full focus:outline-none focus:ring-2 focus:ring-slate-400"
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
        {processing ? "Running Agentic Analysis..." : "Run Agentic Analysis"}
      </button>

      <AgentPipeline steps={steps} />

      {result && !processing && (
        <div className={`p-4 rounded-xl border ${result.errors.length ? "bg-red-50 border-red-200" : "bg-green-50 border-green-200"}`}>
          {result.errors.length > 0 ? (
            <p className="text-red-700 text-sm">Errors: {result.errors.join(", ")}</p>
          ) : (
            <div className="space-y-1">
              <p className="text-green-800 font-medium">✓ Claim created: <span className="font-mono">{result.claim_id}</span></p>
              <p className="text-green-700 text-sm">
                Status: {result.status} · Alert: {result.alert_level} · Value: ${result.total_claim_value?.toLocaleString()}
              </p>
              <p className="text-green-600 text-xs mt-1">
                {result.compliance_passed ? "✓ Compliance passed · Claim submitted to ERP" : "⚠ Compliance check pending"}
              </p>
              <a href="/claims" className="text-blue-600 text-sm underline block mt-1">View all claims →</a>
            </div>
          )}
        </div>
      )}

      {error && <p className="text-red-600 text-sm bg-red-50 border border-red-200 px-3 py-2 rounded-lg">{error}</p>}
    </div>
  );
}
