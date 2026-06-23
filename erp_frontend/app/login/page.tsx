"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { login } from "@/lib/api";

const DEMO_USERS = [
  { username: "admin", role: "erp_admin", label: "Admin (full access)" },
  { username: "manager", role: "erp_manager", label: "Manager (read + write claims/POs)" },
  { username: "viewer", role: "erp_viewer", label: "Viewer (read only)" },
];

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("secret");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await login(username, password);
      router.push("/dashboard");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-[80vh] flex items-center justify-center">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <span className="text-emerald-600 font-bold text-4xl">▦</span>
          <h1 className="text-2xl font-bold text-slate-900 mt-2">FreightAI ERP Portal</h1>
          <p className="text-slate-500 mt-1 text-sm">Sign in to access the ERP operations dashboard</p>
        </div>

        <div className="bg-white border rounded-xl p-8 shadow-sm space-y-5">
          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Username</label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
                placeholder="e.g. admin"
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Password</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
                placeholder="password"
                required
              />
            </div>

            {error && (
              <div className="bg-red-50 border border-red-200 text-red-700 text-sm px-3 py-2 rounded-lg">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-emerald-700 text-white rounded-lg py-2.5 font-medium hover:bg-emerald-800 disabled:opacity-50 transition-colors"
            >
              {loading ? "Signing in..." : "Sign In"}
            </button>
          </form>

          <div className="border-t pt-4">
            <p className="text-xs text-slate-500 mb-3 font-medium">Demo accounts (password: <code className="bg-slate-100 px-1 rounded">secret</code>)</p>
            <div className="space-y-2">
              {DEMO_USERS.map((u) => (
                <button
                  key={u.username}
                  type="button"
                  onClick={() => { setUsername(u.username); setPassword("secret"); }}
                  className={`w-full text-left px-3 py-2 rounded-lg border text-xs transition-colors ${
                    username === u.username
                      ? "border-emerald-400 bg-emerald-50 text-emerald-800"
                      : "border-slate-200 hover:border-slate-300 text-slate-600"
                  }`}
                >
                  <span className="font-medium">{u.username}</span>
                  <span className="text-slate-400 ml-2">— {u.label}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
