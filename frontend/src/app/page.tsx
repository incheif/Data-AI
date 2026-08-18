"use client";

import React, { useState, useEffect, useRef } from "react";
import dynamic from "next/dynamic";
import { 
  BarChart3, 
  Database, 
  Upload, 
  Send, 
  Share2, 
  Download, 
  RefreshCw, 
  Lock, 
  User, 
  LogOut, 
  Grid,
  FileText,
  FileCode,
  AlertCircle,
  Sparkles
} from "lucide-react";

// Dynamically import Plotly component to disable server-side rendering (Plotly requires window object)
const Plot = dynamic(() => import("react-plotly.js"), { ssr: false });

export default function Workspace() {
  // Authentication states
  const [token, setToken] = useState<string | null>(null);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [userEmail, setUserEmail] = useState<string | null>(null);
  const [authError, setAuthError] = useState("");
  
  // Dashboard & Ingestion states
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState<"overview" | "query" | "dashboard">("overview");
  const [datasetProfile, setDatasetProfile] = useState<any>(null);
  const [datasetPreview, setDatasetPreview] = useState<any[]>([]);
  const [fileId, setFileId] = useState<string>("active");
  const [filename, setFilename] = useState("");
  
  // Query States
  const [query, setQuery] = useState("");
  const [chatLog, setChatLog] = useState<any[]>([]);
  const [execTrace, setExecTrace] = useState<any>(null);
  
  // Dashboard Builder States
  const [dashboard, setDashboard] = useState<any>(null);
  const [refineQuery, setRefineQuery] = useState("");
  const [dashboardPrompt, setDashboardPrompt] = useState("Generate an analytical overview with KPI metrics, monthly sales, and correlation grids");
  const [generatedLink, setGeneratedLink] = useState<string | null>(null);

  // Sync session tokens
  useEffect(() => {
    const savedToken = localStorage.getItem("token");
    const savedEmail = localStorage.getItem("user_email");
    if (savedToken) {
      setToken(savedToken);
      setUserEmail(savedEmail || "user@dataai.com");
    }
  }, []);

  // Initialize Google Sign-In button on load
  useEffect(() => {
    if (token) return;
    
    const initGoogle = () => {
      // @ts-ignore
      if (typeof window !== "undefined" && window.google) {
        const clientId = process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID || "876543210-mockclientid.apps.googleusercontent.com";
        // @ts-ignore
        window.google.accounts.id.initialize({
          client_id: clientId,
          callback: handleGoogleCredentialResponse,
        });
        // @ts-ignore
        window.google.accounts.id.renderButton(
          document.getElementById("googleSignInBtn"),
          { theme: "filled_blue", size: "large", width: "100%" }
        );
      }
    };

    // Retry binding if script is loading async
    const timer = setInterval(() => {
      // @ts-ignore
      if (typeof window !== "undefined" && window.google) {
        initGoogle();
        clearInterval(timer);
      }
    }, 500);

    return () => clearInterval(timer);
  }, [token]);

  const handleGoogleCredentialResponse = async (response: any) => {
    try {
      setLoading(true);
      const res = await fetch("http://localhost:8000/api/auth/google", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ google_token: response.credential }),
      });
      const data = await res.json();
      if (res.ok) {
        localStorage.setItem("token", data.access_token);
        localStorage.setItem("user_email", data.email);
        setToken(data.access_token);
        setUserEmail(data.email);
      } else {
        setAuthError(data.detail || "Google authentication failed");
      }
    } catch (err: any) {
      setAuthError("Failed to connect to backend server");
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError("");
    try {
      const res = await fetch("http://localhost:8000/api/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      const data = await res.json();
      if (res.ok) {
        alert("Registration successful! You can now log in.");
      } else {
        setAuthError(data.detail || "Registration failed");
      }
    } catch (err) {
      setAuthError("Connection failed");
    }
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError("");
    try {
      const res = await fetch("http://localhost:8000/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      const data = await res.json();
      if (res.ok) {
        localStorage.setItem("token", data.access_token);
        localStorage.setItem("user_email", username);
        setToken(data.access_token);
        setUserEmail(username);
      } else {
        setAuthError(data.detail || "Incorrect username or password");
      }
    } catch (err) {
      setAuthError("Connection failed");
    }
  };

  const handleLogout = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("user_email");
    setToken(null);
    setUserEmail(null);
  };

  // Upload dataset
  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files || e.target.files.length === 0) return;
    const selectedFile = e.target.files[0];
    setFile(selectedFile);
    setLoading(true);

    const formData = new FormData();
    formData.append("file", selectedFile);

    try {
      const res = await fetch("http://localhost:8000/api/data/upload", {
        method: "POST",
        body: formData,
      });
      const data = await res.json();
      if (res.ok) {
        setFileId(data.file_id);
        setFilename(data.filename);
        setDatasetProfile(data.profile);
        
        // Fetch preview records
        const prevRes = await fetch(`http://localhost:8000/api/data/preview?file_id=${data.file_id}`);
        const prevData = await prevRes.json();
        setDatasetPreview(prevData);
      } else {
        alert(data.detail || "Failed to process file");
      }
    } catch (err) {
      alert("Failed to connect to server");
    } finally {
      setLoading(false);
    }
  };

  // Conversational querying in Sandbox
  const handleQuery = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query) return;
    setLoading(true);

    const userMessage = { role: "user", text: query };
    setChatLog((prev) => [...prev, userMessage]);

    try {
      const res = await fetch("http://localhost:8000/api/analytics/query", {
        method: "POST",
        headers: { 
          "Content-Type": "application/json",
          "X-API-Key": ""
        },
        body: JSON.stringify({ query, file_id: fileId }),
      });
      const data = await res.json();
      if (res.ok) {
        setChatLog((prev) => [...prev, {
          role: "assistant",
          text: data.answer,
          chart: data.chart
        }]);
        setExecTrace(data.trace);
      } else {
        setChatLog((prev) => [...prev, { role: "assistant", text: `Error: ${data.detail || "Failed to execute"}` }]);
      }
    } catch (err) {
      setChatLog((prev) => [...prev, { role: "assistant", text: "Failed to connect to API backend" }]);
    } finally {
      setQuery("");
      setLoading(false);
    }
  };

  // Generate Dashboard Layout
  const handleGenerateDashboard = async () => {
    setLoading(true);
    try {
      const res = await fetch("http://localhost:8000/api/dashboard/generate", {
        method: "POST",
        headers: { 
          "Content-Type": "application/json",
          "X-API-Key": ""
        },
        body: JSON.stringify({ prompt: dashboardPrompt, file_id: fileId }),
      });
      const data = await res.json();
      if (res.ok) {
        setDashboard(data);
        setActiveTab("dashboard");
      } else {
        alert(data.detail || "Failed to generate dashboard layout");
      }
    } catch (err) {
      alert("Failed to connect to API");
    } finally {
      setLoading(false);
    }
  };

  // Conversational Refinement of Dashboard Component
  const handleRefineDashboard = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!refineQuery || !dashboard) return;
    setLoading(true);

    try {
      const res = await fetch("http://localhost:8000/api/dashboard/refine", {
        method: "POST",
        headers: { 
          "Content-Type": "application/json",
          "X-API-Key": ""
        },
        body: JSON.stringify({ 
          query: refineQuery, 
          dashboard, 
          file_id: fileId 
        }),
      });
      const data = await res.json();
      if (res.ok) {
        setDashboard(data.dashboard);
        setRefineQuery("");
      } else {
        alert(data.detail || "Refinement failed");
      }
    } catch (err) {
      alert("Connection failed");
    } finally {
      setLoading(false);
    }
  };

  // Save dashboard configurations & generate secure links
  const handleSaveDashboard = async () => {
    if (!dashboard) return;
    try {
      const res = await fetch("http://localhost:8000/api/dashboard/save", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dashboard, file_id: fileId }),
      });
      const data = await res.json();
      if (res.ok) {
        setGeneratedLink(`http://localhost:3000/shared?dash_id=${data.dash_id}`);
      }
    } catch (err) {
      alert("Failed to save dashboard configuration");
    }
  };

  // Return Authentication Login Window if Token does not exist
  if (!token) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#070b13] px-4 font-sans">
        <div className="w-full max-w-md space-y-8 rounded-2xl border border-white/10 bg-[#0d1527] p-8 shadow-2xl">
          <div className="text-center">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-blue-600">
              <Database className="h-6 w-6 text-white" />
            </div>
            <h2 className="mt-4 text-2xl font-bold tracking-tight text-white">DataAI Workspace</h2>
            <p className="mt-1 text-sm text-[#94a3b8]">Sign in to access premium analytical workflows</p>
          </div>
          
          <form className="mt-8 space-y-4" onSubmit={handleLogin}>
            <div className="space-y-1">
              <label className="text-xs font-semibold text-[#94a3b8]">Username</label>
              <input
                type="text"
                required
                className="w-full rounded-lg border border-white/10 bg-[#070b13] px-3 py-2 text-sm text-white placeholder-white/30 focus:border-blue-500 focus:outline-none"
                placeholder="analyst@company.com"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
              />
            </div>
            <div className="space-y-1">
              <label className="text-xs font-semibold text-[#94a3b8]">Password</label>
              <input
                type="password"
                required
                className="w-full rounded-lg border border-white/10 bg-[#070b13] px-3 py-2 text-sm text-white placeholder-white/30 focus:border-blue-500 focus:outline-none"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>

            {authError && (
              <div className="flex items-center gap-2 rounded-lg bg-red-500/10 p-3 text-xs text-red-400">
                <AlertCircle className="h-4 w-4" />
                <span>{authError}</span>
              </div>
            )}

            <div className="flex gap-4">
              <button
                type="submit"
                className="flex-1 rounded-lg bg-blue-600 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-700"
              >
                Log In
              </button>
              <button
                type="button"
                onClick={handleRegister}
                className="flex-1 rounded-lg border border-white/10 bg-transparent py-2.5 text-sm font-semibold text-white transition hover:bg-white/5"
              >
                Register
              </button>
            </div>
          </form>

          <div className="relative mt-6">
            <div className="absolute inset-0 flex items-center"><div className="w-full border-t border-white/10"></div></div>
            <div className="relative flex justify-center text-xs"><span className="bg-[#0d1527] px-2 text-[#94a3b8]">or continue with SSO</span></div>
          </div>

          <div className="mt-4">
            <div id="googleSignInBtn" className="w-full"></div>
            <div className="mt-3 text-center">
              <button
                type="button"
                onClick={() => {
                  handleGoogleCredentialResponse({ credential: "mock_google_sso_bypass_jwt" });
                }}
                className="text-xs text-blue-500 hover:text-blue-400 hover:underline bg-transparent border-none cursor-pointer"
              >
                🔒 Dev Mode: Bypass Google Login Auth
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen bg-[#070b13] text-white">
      {/* Sidebar navigation */}
      <aside className="w-64 border-r border-white/10 bg-[#0a1020] p-6 flex flex-col justify-between">
        <div className="space-y-6">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-blue-600 p-2"><Database className="h-5 w-5 text-white" /></div>
            <h1 className="text-lg font-bold tracking-tight">DataAI Agent</h1>
          </div>
          
          <div className="space-y-1">
            <button 
              onClick={() => setActiveTab("overview")} 
              className={`flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${activeTab === 'overview' ? 'bg-blue-600 text-white' : 'text-[#94a3b8] hover:bg-white/5'}`}
            >
              <Grid className="h-4 w-4" /> Overview Summary
            </button>
            <button 
              onClick={() => setActiveTab("query")} 
              className={`flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${activeTab === 'query' ? 'bg-blue-600 text-white' : 'text-[#94a3b8] hover:bg-white/5'}`}
            >
              <FileCode className="h-4 w-4" /> Sandbox Query
            </button>
            <button 
              onClick={() => setActiveTab("dashboard")} 
              className={`flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${activeTab === 'dashboard' ? 'bg-blue-600 text-white' : 'text-[#94a3b8] hover:bg-white/5'}`}
            >
              <BarChart3 className="h-4 w-4" /> Executive Dashboard
            </button>
          </div>
        </div>

        {/* User Session Profile details */}
        <div className="border-t border-white/10 pt-4 space-y-3">
          <div className="flex items-center gap-2 text-xs text-[#94a3b8]">
            <User className="h-4 w-4" />
            <span className="truncate">{userEmail}</span>
          </div>
          <button 
            onClick={handleLogout} 
            className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-xs font-semibold text-red-400 hover:bg-red-500/10 transition"
          >
            <LogOut className="h-4 w-4" /> Log Out
          </button>
        </div>
      </aside>

      {/* Main viewport */}
      <main className="flex-1 flex flex-col">
        {/* Header toolbar */}
        <header className="border-b border-white/10 bg-[#0a1020] px-8 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <span className="text-sm text-[#94a3b8]">Active Dataset:</span>
            {filename ? (
              <span className="rounded-full bg-blue-500/10 border border-blue-500/20 px-3 py-1 text-xs text-blue-400 font-semibold">{filename}</span>
            ) : (
              <span className="text-xs text-[#64748b]">No dataset loaded</span>
            )}
          </div>
          
          <label className="flex cursor-pointer items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700 transition">
            <Upload className="h-3.5 w-3.5" /> Ingest CSV / Excel
            <input type="file" className="hidden" accept=".csv,.xlsx,.xls" onChange={handleUpload} />
          </label>
        </header>

        {/* Workspace views */}
        <div className="flex-1 overflow-y-auto p-8">
          {loading && (
            <div className="mb-6 flex items-center gap-3 rounded-xl border border-blue-500/20 bg-blue-500/5 p-4 text-sm text-blue-400">
              <RefreshCw className="h-4 w-4 animate-spin" />
              <span>Analyzing workspace payloads, please wait...</span>
            </div>
          )}

          {activeTab === "overview" && (
            <div className="space-y-6">
              {!datasetProfile ? (
                <div className="flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-white/10 bg-[#0d1527] py-20 text-center">
                  <Database className="h-12 w-12 text-[#475569]" />
                  <h3 className="mt-4 text-lg font-semibold text-white">Ingest Dataset</h3>
                  <p className="mt-1 text-sm text-[#94a3b8]">Upload your data table in the header to initialize profiling</p>
                </div>
              ) : (
                <>
                  {/* High level metric summaries cards */}
                  <div className="grid grid-cols-4 gap-6">
                    <div className="glass-card p-6">
                      <h4 className="text-xs font-semibold uppercase tracking-wider text-[#94a3b8]">Rows</h4>
                      <p className="mt-2 text-3xl font-bold">{datasetProfile.rows?.toLocaleString()}</p>
                    </div>
                    <div className="glass-card p-6">
                      <h4 className="text-xs font-semibold uppercase tracking-wider text-[#94a3b8]">Columns</h4>
                      <p className="mt-2 text-3xl font-bold">{datasetProfile.columns?.toLocaleString()}</p>
                    </div>
                    <div className="glass-card p-6">
                      <h4 className="text-xs font-semibold uppercase tracking-wider text-[#94a3b8]">Missing Cells</h4>
                      <p className="mt-2 text-3xl font-bold text-yellow-500">{datasetProfile.total_missing?.toLocaleString()}</p>
                    </div>
                    <div className="glass-card p-6">
                      <h4 className="text-xs font-semibold uppercase tracking-wider text-[#94a3b8]">Duplicate Rows</h4>
                      <p className="mt-2 text-3xl font-bold text-red-500">{datasetProfile.duplicate_rows}</p>
                    </div>
                  </div>

                  {/* Dataset records table preview */}
                  <div className="rounded-xl border border-white/10 bg-[#0d1527] p-6">
                    <h3 className="text-md font-bold mb-4">First 10 Data Rows Preview</h3>
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs border-collapse">
                        <thead>
                          <tr className="border-b border-white/10 text-[#94a3b8] uppercase font-semibold">
                            {Object.keys(datasetPreview[0] || {}).map((col) => (
                              <th key={col} className="pb-3 pr-4">{col}</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {datasetPreview.map((row, idx) => (
                            <tr key={idx} className="border-b border-white/5 hover:bg-white/5 transition">
                              {Object.values(row).map((val: any, cidx) => (
                                <td key={cidx} className="py-2.5 pr-4 truncate max-w-xs">{val?.toString() || ""}</td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>

                  {/* Dashboard setup generation wizard */}
                  <div className="rounded-xl border border-blue-500/20 bg-blue-500/5 p-6 space-y-4">
                    <div className="flex items-center gap-3">
                      <Sparkles className="h-5 w-5 text-blue-400" />
                      <h3 className="text-md font-bold text-white">Generate Executive Analytical Dashboard</h3>
                    </div>
                    <p className="text-sm text-[#94a3b8]">Input prompt directions below to program layouts containing metrics summaries and interactive Plotly figures.</p>
                    <div className="flex gap-4">
                      <input 
                        type="text"
                        className="flex-1 rounded-lg border border-white/10 bg-[#070b13] px-3 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
                        value={dashboardPrompt}
                        onChange={(e) => setDashboardPrompt(e.target.value)}
                      />
                      <button 
                        onClick={handleGenerateDashboard}
                        className="rounded-lg bg-blue-600 px-6 py-2 text-sm font-semibold hover:bg-blue-700 transition"
                      >
                        Generate Layout
                      </button>
                    </div>
                  </div>
                </>
              )}
            </div>
          )}

          {activeTab === "query" && (
            <div className="flex flex-col h-full space-y-6">
              {/* Chat Log viewer */}
              <div className="flex-1 min-h-[400px] border border-white/10 bg-[#0d1527] rounded-xl p-6 overflow-y-auto space-y-4">
                {chatLog.length === 0 ? (
                  <div className="flex flex-col items-center justify-center h-full text-center text-[#64748b]">
                    <FileCode className="h-10 w-10 mb-2" />
                    <p className="text-sm">Enter a data query below (e.g. "what are total sales by category?")</p>
                  </div>
                ) : (
                  chatLog.map((msg, idx) => (
                    <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                      <div className={`max-w-2xl rounded-2xl px-4 py-3 text-sm shadow-md ${msg.role === 'user' ? 'bg-blue-600 text-white' : 'bg-white/5 border border-white/10 text-slate-100'}`}>
                        <div className="font-semibold text-xs text-[#94a3b8] mb-1">{msg.role === 'user' ? 'You' : 'Agent'}</div>
                        <p className="whitespace-pre-line">{msg.text}</p>
                        
                        {/* Interactive Plotly figures loaded directly in React viewport */}
                        {msg.chart && (
                          <div className="mt-4 rounded-xl bg-[#070b13] p-2 border border-white/5 overflow-hidden">
                            <Plot 
                              data={msg.chart.data} 
                              layout={{
                                ...msg.chart.layout,
                                paper_bgcolor: "rgba(0,0,0,0)",
                                plot_bgcolor: "rgba(0,0,0,0)",
                                font: { color: "#cbd5e1", family: "Inter, sans-serif" }
                              }} 
                              useResizeHandler 
                              className="w-full h-80"
                            />
                          </div>
                        )}
                      </div>
                    </div>
                  ))
                )}
              </div>

              {/* Chat Input panel */}
              <form onSubmit={handleQuery} className="flex gap-4">
                <input 
                  type="text" 
                  className="flex-1 rounded-lg border border-white/10 bg-[#0a1020] px-4 py-3 text-sm text-white placeholder-white/30 focus:border-blue-500 focus:outline-none"
                  placeholder="Ask a question about the dataset..."
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                />
                <button type="submit" className="rounded-lg bg-blue-600 px-6 py-3 hover:bg-blue-700 transition">
                  <Send className="h-4 w-4" />
                </button>
              </form>

              {/* Telemetry observer tracker logs */}
              {execTrace && (
                <div className="rounded-xl border border-white/10 bg-[#070b13] p-6 space-y-3">
                  <h4 className="text-xs font-bold text-[#94a3b8] uppercase tracking-wider">Telemetry Observability Trace</h4>
                  <div className="space-y-2">
                    {execTrace.steps?.map((step: any, idx: number) => (
                      <div key={idx} className="flex justify-between text-xs border-b border-white/5 pb-2">
                        <span className="text-[#cbd5e1]">{step.description}</span>
                        <span className="font-semibold text-blue-400">{step.duration?.toFixed(2)}s</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {activeTab === "dashboard" && (
            <div className="space-y-8">
              {!dashboard ? (
                <div className="flex flex-col items-center justify-center py-20 text-center text-[#64748b]">
                  <BarChart3 className="h-12 w-12 mb-2" />
                  <p className="text-sm">Please generate a dashboard layout first in the Overview tab.</p>
                </div>
              ) : (
                <>
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-2xl font-bold">{dashboard.title}</h2>
                      <p className="text-sm text-[#94a3b8]">{dashboard.description}</p>
                    </div>

                    <div className="flex gap-4">
                      <button 
                        onClick={handleSaveDashboard} 
                        className="flex items-center gap-2 rounded-lg border border-white/10 px-4 py-2 text-xs font-semibold hover:bg-white/5 transition"
                      >
                        <Share2 className="h-4 w-4" /> Get Share Link
                      </button>
                    </div>
                  </div>

                  {/* Share Link Result panel */}
                  {generatedLink && (
                    <div className="rounded-xl border border-green-500/20 bg-green-500/5 p-4 space-y-2">
                      <h4 className="text-xs font-bold text-green-400">Share Link Generated!</h4>
                      <p className="text-xs text-[#94a3b8]">This link maps directly to SQLite and lets guests view the executive dashboard layout.</p>
                      <input 
                        type="text" 
                        readOnly 
                        className="w-full rounded bg-[#070b13] border border-white/10 px-3 py-1.5 text-xs font-mono text-green-300"
                        value={generatedLink}
                      />
                    </div>
                  )}

                  {/* Dashboard dynamic workspace grid components */}
                  <div className="grid grid-cols-12 gap-6">
                    {/* Render KPI elements */}
                    {Object.entries(dashboard.components || {})
                      .filter(([_, comp]: any) => comp.type === "kpi")
                      .map(([cid, comp]: any) => (
                        <div key={cid} className="col-span-4 glass-card p-6 text-center">
                          <h6 className="text-xs font-bold text-[#94a3b8] uppercase tracking-wider mb-2">{comp.title}</h6>
                          <h3 className="text-3xl font-extrabold text-blue-500">$142,500.00</h3>
                          <small className="text-xs text-[#64748b]">Agg: {comp.aggregation}</small>
                        </div>
                      ))}

                    {/* Render Chart elements dynamically using react-plotly */}
                    {Object.entries(dashboard.components || {})
                      .filter(([_, comp]: any) => comp.type === "chart")
                      .map(([cid, comp]: any) => (
                        <div key={cid} className="col-span-6 glass-card p-6">
                          <h5 className="text-sm font-bold text-white mb-4">{comp.title}</h5>
                          {/* Mock visualization data mapping (in final integration, this calls spec endpoint) */}
                          <Plot 
                            data={[
                              {
                                x: ['Product A', 'Product B', 'Product C'],
                                y: [20, 14, 23],
                                type: comp.visualization_config?.chart_type === 'line' ? 'scatter' : 'bar',
                                mode: 'lines+markers',
                                marker: { color: '#3b82f6' }
                              }
                            ]}
                            layout={{
                              width: undefined,
                              height: 250,
                              paper_bgcolor: 'rgba(0,0,0,0)',
                              plot_bgcolor: 'rgba(0,0,0,0)',
                              font: { color: '#cbd5e1', family: 'Inter, sans-serif' },
                              margin: { l: 30, r: 10, t: 10, b: 30 }
                            }}
                            useResizeHandler
                            className="w-full"
                          />
                        </div>
                      ))}
                  </div>

                  {/* Conversational Layout edit refinement queries */}
                  <div className="rounded-xl border border-white/10 bg-[#0d1527] p-6 space-y-4">
                    <h3 className="text-sm font-bold">Conversational Layout Refinements</h3>
                    <p className="text-xs text-[#94a3b8]">Modify layout features (e.g. *"remove Revenue card"*, *"add Profit margin KPI card"*, or *"change category chart to line chart"*).</p>
                    <form onSubmit={handleRefineDashboard} className="flex gap-4">
                      <input 
                        type="text" 
                        className="flex-1 rounded-lg border border-white/10 bg-[#070b13] px-3 py-2 text-xs text-white focus:border-blue-500 focus:outline-none"
                        placeholder="Refine layout structure..."
                        value={refineQuery}
                        onChange={(e) => setRefineQuery(e.target.value)}
                      />
                      <button type="submit" className="rounded-lg bg-blue-600 px-6 py-2 text-xs font-semibold hover:bg-blue-700 transition">
                        Refine Layout
                      </button>
                    </form>
                  </div>
                </>
              )}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
