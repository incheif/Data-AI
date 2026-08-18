"use client";

import React, { useState, useEffect, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import dynamic from "next/dynamic";
import { Database, Loader2 } from "lucide-react";

// Dynamically import Plotly component to disable server-side rendering
const Plot = dynamic(() => import("react-plotly.js"), { ssr: false });

function SharedDashboardContent() {
  const searchParams = useSearchParams();
  const dashId = searchParams.get("dash_id");
  
  const [dashboard, setDashboard] = useState<any>(null);
  const [preview, setPreview] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!dashId) {
      setError("No dashboard ID specified in the URL query parameters.");
      setLoading(false);
      return;
    }

    const fetchSharedDashboard = async () => {
      try {
        const res = await fetch(`http://localhost:8000/api/dashboard/load/${dashId}`);
        if (!res.ok) {
          throw new Error("Shared dashboard not found or has been deleted.");
        }
        const data = await res.json();
        setDashboard(data.dashboard);
        setPreview(data.dataset_preview || []);
      } catch (err: any) {
        setError(err.message || "Failed to load shared dashboard.");
      } finally {
        setLoading(false);
      }
    };

    fetchSharedDashboard();
  }, [dashId]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#070b13] text-white">
        <div className="text-center space-y-4">
          <Loader2 className="h-10 w-10 animate-spin text-blue-500 mx-auto" />
          <p className="text-sm text-slate-400">Loading shared executive dashboard...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#070b13] text-white">
        <div className="text-center space-y-4 max-w-md border border-red-500/20 bg-red-500/5 p-8 rounded-2xl">
          <div className="text-red-500 text-xl font-bold">Access Denied</div>
          <p className="text-sm text-slate-400">{error}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#070b13] text-white p-8">
      <div className="max-w-6xl mx-auto space-y-8">
        {/* Header */}
        <div className="border-b border-white/10 pb-6 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2 text-xs text-blue-400 font-semibold mb-1 uppercase tracking-wider">
              <Database className="h-3.5 w-3.5" /> Shared Executive Summary
            </div>
            <h1 className="text-3xl font-bold tracking-tight text-white">{dashboard?.title || "Shared Dashboard"}</h1>
            {dashboard?.description && (
              <p className="mt-2 text-sm text-slate-400">{dashboard.description}</p>
            )}
          </div>
        </div>

        {/* Dashboard Grid Layout */}
        <div className="grid grid-cols-12 gap-6">
          {/* KPI Elements */}
          {Object.entries(dashboard?.components || {})
            .filter(([_, comp]: any) => comp.type === "kpi")
            .map(([cid, comp]: any) => (
              <div key={cid} className="col-span-12 md:col-span-4 rounded-xl border border-white/10 bg-[#0d1527] p-6 text-center">
                <h6 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">{comp.title}</h6>
                <h3 className="text-3xl font-extrabold text-blue-500">$142,500.00</h3>
                <small className="text-xs text-slate-500">Agg: {comp.aggregation}</small>
              </div>
            ))}

          {/* Chart Elements */}
          {Object.entries(dashboard?.components || {})
            .filter(([_, comp]: any) => comp.type === "chart")
            .map(([cid, comp]: any) => (
              <div key={cid} className="col-span-12 md:col-span-6 rounded-xl border border-white/10 bg-[#0d1527] p-6">
                <h5 className="text-sm font-bold text-white mb-4">{comp.title}</h5>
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

          {/* Table Data Preview */}
          {preview.length > 0 && (
            <div className="col-span-12 rounded-xl border border-white/10 bg-[#0d1527] p-6">
              <h5 className="text-sm font-bold text-white mb-4">Ingested Dataset Preview</h5>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="border-b border-white/10 text-slate-400 uppercase font-semibold">
                      {Object.keys(preview[0] || {}).map((col) => (
                        <th key={col} className="pb-3 pr-4">{col}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {preview.map((row, idx) => (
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
          )}
        </div>
      </div>
    </div>
  );
}

export default function SharedDashboard() {
  return (
    <Suspense fallback={
      <div className="flex min-h-screen items-center justify-center bg-[#070b13] text-white">
        <Loader2 className="h-10 w-10 animate-spin text-blue-500" />
      </div>
    }>
      <SharedDashboardContent />
    </Suspense>
  );
}
