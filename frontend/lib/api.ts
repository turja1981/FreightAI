import type { ClaimOutput, KpiData, ProcessResponse } from "./types";

const BASE = "/api";

function authHeader(): HeadersInit {
  const token = typeof window !== "undefined" ? localStorage.getItem("token") : null;
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export async function login(username: string, password: string): Promise<string> {
  const res = await fetch(`${BASE}/auth/token`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) throw new Error("Login failed");
  const data = await res.json();
  localStorage.setItem("token", data.access_token);
  return data.access_token;
}

export async function uploadFiles(files: File[]): Promise<{ job_id: string; saved_paths: string[] }> {
  const form = new FormData();
  files.forEach((f) => form.append("files", f));
  const res = await fetch(`${BASE}/upload`, {
    method: "POST",
    headers: authHeader(),
    body: form,
  });
  if (!res.ok) throw new Error("Upload failed");
  return res.json();
}

export async function processClaim(params: {
  job_id: string;
  vendor_id?: string;
  video_path?: string;
  audio_path?: string;
  image_paths?: string[];
}): Promise<ProcessResponse> {
  const res = await fetch(`${BASE}/process`, {
    method: "POST",
    headers: { ...authHeader(), "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!res.ok) throw new Error("Processing failed");
  return res.json();
}

export async function fetchClaims(): Promise<ClaimOutput[]> {
  const res = await fetch(`${BASE}/claims`, { headers: authHeader() });
  if (!res.ok) throw new Error("Failed to fetch claims");
  return res.json();
}

export async function fetchClaim(claimId: string): Promise<ClaimOutput> {
  const res = await fetch(`${BASE}/claims/${claimId}`, { headers: authHeader() });
  if (!res.ok) throw new Error("Claim not found");
  return res.json();
}

export async function fetchKpi(): Promise<KpiData> {
  const res = await fetch(`${BASE}/audit/kpi`, { headers: authHeader() });
  if (!res.ok) throw new Error("Failed to fetch KPI");
  return res.json();
}
