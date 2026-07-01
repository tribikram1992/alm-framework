import { useState, useCallback, useRef } from "react";

const API = "http://localhost:8000/api";

// ── Colour tokens (dark enterprise palette — Datadog/Linear register) ──
const C = {
  bg: "#0f1117",
  surface: "#181c25",
  surfaceHigh: "#1f2535",
  border: "#262d3f",
  borderHigh: "#3a4460",
  accent: "#4f7fff",
  accentDim: "#2a3f7a",
  success: "#22c55e",
  warning: "#f59e0b",
  danger: "#ef4444",
  textPrimary: "#e8ecf4",
  textSecondary: "#8b95b0",
  textMuted: "#4a5170",
};

// ── Utilities ──────────────────────────────────────────────────────────

function badge(label, color) {
  const colors = {
    green: { bg: "#14532d", text: "#4ade80", border: "#166534" },
    yellow: { bg: "#451a03", text: "#fbbf24", border: "#78350f" },
    red: { bg: "#450a0a", text: "#f87171", border: "#7f1d1d" },
    blue: { bg: "#1e3a5f", text: "#60a5fa", border: "#1d4ed8" },
    gray: { bg: "#1e2235", text: "#94a3b8", border: "#334155" },
  };
  const c = colors[color] || colors.gray;
  return (
    <span style={{
      background: c.bg, color: c.text, border: `1px solid ${c.border}`,
      borderRadius: 4, padding: "1px 7px", fontSize: 11, fontWeight: 600,
      letterSpacing: "0.03em", whiteSpace: "nowrap",
    }}>{label}</span>
  );
}

function statusColor(status) {
  if (!status) return "gray";
  const s = status.toLowerCase();
  if (["open", "active", "new", "not started"].some(k => s.includes(k))) return "blue";
  if (["closed", "fixed", "passed", "done", "completed"].some(k => s.includes(k))) return "green";
  if (["rejected", "failed", "error"].some(k => s.includes(k))) return "red";
  if (["in progress", "in review", "deferred"].some(k => s.includes(k))) return "yellow";
  return "gray";
}

function severityColor(sev) {
  if (!sev) return "gray";
  const s = sev.toLowerCase();
  if (s.includes("critical") || s.includes("urgent")) return "red";
  if (s.includes("high")) return "yellow";
  if (s.includes("medium")) return "blue";
  return "gray";
}

// ── Components ────────────────────────────────────────────────────────

function Spinner() {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 10, color: C.textSecondary, fontSize: 13 }}>
      <svg width="16" height="16" viewBox="0 0 24 24" style={{ animation: "spin 1s linear infinite" }}>
        <circle cx="12" cy="12" r="10" stroke={C.border} strokeWidth="3" fill="none" />
        <path d="M12 2a10 10 0 0 1 10 10" stroke={C.accent} strokeWidth="3" fill="none" strokeLinecap="round" />
      </svg>
      Fetching data…
    </div>
  );
}

function ErrorBanner({ message }) {
  return (
    <div style={{
      background: "#450a0a", border: `1px solid #7f1d1d`, borderRadius: 6,
      padding: "10px 14px", color: "#f87171", fontSize: 13, marginBottom: 12,
    }}>
      <strong>Error:</strong> {message}
    </div>
  );
}

function StatCard({ label, value, sub }) {
  return (
    <div style={{
      background: C.surface, border: `1px solid ${C.border}`, borderRadius: 8,
      padding: "16px 20px", minWidth: 140,
    }}>
      <div style={{ fontSize: 11, color: C.textMuted, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>{label}</div>
      <div style={{ fontSize: 28, fontWeight: 700, color: C.textPrimary, lineHeight: 1 }}>{value}</div>
      {sub && <div style={{ fontSize: 11, color: C.textSecondary, marginTop: 4 }}>{sub}</div>}
    </div>
  );
}

function Table({ columns, rows, emptyMessage = "No records found" }) {
  const [sortCol, setSortCol] = useState(null);
  const [sortDir, setSortDir] = useState("asc");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(0);
  const pageSize = 20;

  const filtered = rows.filter(row =>
    columns.some(col => String(row[col.key] ?? "").toLowerCase().includes(search.toLowerCase()))
  );

  const sorted = sortCol
    ? [...filtered].sort((a, b) => {
        const av = String(a[sortCol] ?? "");
        const bv = String(b[sortCol] ?? "");
        return sortDir === "asc" ? av.localeCompare(bv) : bv.localeCompare(av);
      })
    : filtered;

  const totalPages = Math.max(1, Math.ceil(sorted.length / pageSize));
  const paged = sorted.slice(page * pageSize, (page + 1) * pageSize);

  function handleSort(key) {
    if (sortCol === key) setSortDir(d => d === "asc" ? "desc" : "asc");
    else { setSortCol(key); setSortDir("asc"); }
    setPage(0);
  }

  return (
    <div>
      <div style={{ marginBottom: 10 }}>
        <input
          placeholder="Filter records…"
          value={search}
          onChange={e => { setSearch(e.target.value); setPage(0); }}
          style={{
            background: C.surfaceHigh, border: `1px solid ${C.border}`, borderRadius: 6,
            color: C.textPrimary, padding: "6px 12px", fontSize: 13, width: 260,
            outline: "none",
          }}
        />
        <span style={{ marginLeft: 12, fontSize: 12, color: C.textMuted }}>
          {filtered.length} of {rows.length} records
        </span>
      </div>
      <div style={{ overflowX: "auto" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
          <thead>
            <tr>
              {columns.map(col => (
                <th
                  key={col.key}
                  onClick={() => handleSort(col.key)}
                  style={{
                    textAlign: "left", padding: "8px 12px",
                    background: C.surfaceHigh, color: C.textSecondary,
                    borderBottom: `1px solid ${C.border}`, fontWeight: 600,
                    fontSize: 11, textTransform: "uppercase", letterSpacing: "0.06em",
                    cursor: "pointer", userSelect: "none", whiteSpace: "nowrap",
                  }}
                >
                  {col.label}
                  {sortCol === col.key && (sortDir === "asc" ? " ↑" : " ↓")}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {paged.length === 0 ? (
              <tr>
                <td colSpan={columns.length} style={{ padding: 24, textAlign: "center", color: C.textMuted }}>
                  {emptyMessage}
                </td>
              </tr>
            ) : paged.map((row, i) => (
              <tr key={i} style={{ borderBottom: `1px solid ${C.border}` }}
                onMouseEnter={e => e.currentTarget.style.background = C.surfaceHigh}
                onMouseLeave={e => e.currentTarget.style.background = "transparent"}
              >
                {columns.map(col => (
                  <td key={col.key} style={{ padding: "8px 12px", color: C.textPrimary, verticalAlign: "top" }}>
                    {col.render ? col.render(row[col.key], row) : (row[col.key] ?? "—")}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {totalPages > 1 && (
        <div style={{ display: "flex", gap: 8, alignItems: "center", marginTop: 12, fontSize: 13, color: C.textSecondary }}>
          <button onClick={() => setPage(p => Math.max(0, p - 1))} disabled={page === 0}
            style={{ ...btnStyle, opacity: page === 0 ? 0.3 : 1 }}>← Prev</button>
          <span>Page {page + 1} of {totalPages}</span>
          <button onClick={() => setPage(p => Math.min(totalPages - 1, p + 1))} disabled={page >= totalPages - 1}
            style={{ ...btnStyle, opacity: page >= totalPages - 1 ? 0.3 : 1 }}>Next →</button>
        </div>
      )}
    </div>
  );
}

const btnStyle = {
  background: C.surfaceHigh, border: `1px solid ${C.border}`,
  color: C.textPrimary, borderRadius: 5, padding: "4px 12px",
  cursor: "pointer", fontSize: 12,
};

// ── Tab views ─────────────────────────────────────────────────────────

function TestCasesView({ data }) {
  const cols = [
    { key: "id", label: "ID", render: v => <code style={{ color: C.accent, fontSize: 12 }}>{v}</code> },
    { key: "name", label: "Name" },
    { key: "folder_path", label: "Folder", render: v => <span style={{ color: C.textSecondary, fontSize: 12 }}>{v ?? "—"}</span> },
    { key: "status", label: "Status", render: v => v ? badge(v, statusColor(v)) : "—" },
    { key: "type", label: "Type", render: v => v ? badge(v, "gray") : "—" },
    { key: "owner", label: "Owner" },
    { key: "modified_at", label: "Modified", render: v => v ? <span style={{ fontSize: 12, color: C.textSecondary }}>{v}</span> : "—" },
  ];
  return <Table columns={cols} rows={data} emptyMessage="No test cases found in selected folder" />;
}

function RequirementsView({ data }) {
  const cols = [
    { key: "id", label: "ID", render: v => <code style={{ color: C.accent, fontSize: 12 }}>{v}</code> },
    { key: "name", label: "Name" },
    { key: "folder_path", label: "Folder", render: v => <span style={{ color: C.textSecondary, fontSize: 12 }}>{v ?? "—"}</span> },
    { key: "status", label: "Status", render: v => v ? badge(v, statusColor(v)) : "—" },
    { key: "priority", label: "Priority", render: v => v ? badge(v, severityColor(v)) : "—" },
    { key: "owner", label: "Owner" },
    { key: "reviewed", label: "Reviewed", render: v => badge(v === "Y" ? "Yes" : "No", v === "Y" ? "green" : "gray") },
    { key: "modified_at", label: "Modified", render: v => v ? <span style={{ fontSize: 12, color: C.textSecondary }}>{v}</span> : "—" },
  ];
  return <Table columns={cols} rows={data} emptyMessage="No requirements found in selected folder" />;
}

function DefectsView({ data }) {
  const cols = [
    { key: "id", label: "ID", render: v => <code style={{ color: C.accent, fontSize: 12 }}>{v}</code> },
    { key: "summary", label: "Summary" },
    { key: "status", label: "Status", render: v => v ? badge(v, statusColor(v)) : "—" },
    { key: "severity", label: "Severity", render: v => v ? badge(v, severityColor(v)) : "—" },
    { key: "priority", label: "Priority", render: v => v ? badge(v, severityColor(v)) : "—" },
    { key: "owner", label: "Owner" },
    { key: "detected_by", label: "Detected By" },
    { key: "target_release", label: "Target Release", render: v => <span style={{ fontSize: 12, color: C.textSecondary }}>{v ?? "—"}</span> },
    { key: "created_at", label: "Created", render: v => v ? <span style={{ fontSize: 12, color: C.textSecondary }}>{v}</span> : "—" },
  ];
  return <Table columns={cols} rows={data} emptyMessage="No defects found" />;
}

// ── Connection form ───────────────────────────────────────────────────

function ConnectionPanel({ onConnected }) {
  const [form, setForm] = useState({
    base_url: "", domain: "", project: "",
    username: "", password: "",
    test_root_folder: "Root", req_root_folder: "Root",
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  function update(k, v) { setForm(f => ({ ...f, [k]: v })); }

  async function handleConnect() {
    setLoading(true); setError(null);
    try {
      const res = await fetch(`${API}/connect`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail?.message || data.detail || "Connection failed");
      onConnected(form, data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  const field = (label, key, type = "text", placeholder = "") => (
    <div style={{ marginBottom: 14 }}>
      <label style={{ display: "block", fontSize: 12, color: C.textSecondary, marginBottom: 5, fontWeight: 600 }}>
        {label}
      </label>
      <input
        type={type} value={form[key]} placeholder={placeholder}
        onChange={e => update(key, e.target.value)}
        style={{
          width: "100%", background: C.surfaceHigh, border: `1px solid ${C.border}`,
          borderRadius: 6, color: C.textPrimary, padding: "8px 12px",
          fontSize: 13, outline: "none", boxSizing: "border-box",
        }}
      />
    </div>
  );

  return (
    <div style={{
      minHeight: "100vh", background: C.bg, display: "flex",
      alignItems: "center", justifyContent: "center", fontFamily: "Inter, system-ui, sans-serif",
    }}>
      <div style={{
        background: C.surface, border: `1px solid ${C.border}`, borderRadius: 12,
        padding: 36, width: 480, boxShadow: "0 8px 40px rgba(0,0,0,0.5)",
      }}>
        <div style={{ marginBottom: 28 }}>
          <div style={{ fontSize: 11, color: C.accent, fontWeight: 700, letterSpacing: "0.1em", textTransform: "uppercase", marginBottom: 6 }}>
            OpenText ALM 25.1
          </div>
          <div style={{ fontSize: 22, fontWeight: 700, color: C.textPrimary }}>Connect to Project</div>
          <div style={{ fontSize: 13, color: C.textSecondary, marginTop: 4 }}>
            Enter your ALM credentials and project details
          </div>
        </div>

        {error && <ErrorBanner message={error} />}

        {field("Server URL", "base_url", "text", "https://tenant.almcloud.opentext.com/qcbin")}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
          <div>{field("Domain", "domain", "text", "DEFAULT")}</div>
          <div>{field("Project", "project", "text", "MyProject")}</div>
        </div>
        {field("Username", "username", "text", "you@company.com")}
        {field("Password", "password", "password")}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
          <div>{field("Test Root Folder", "test_root_folder", "text", "Root")}</div>
          <div>{field("Req Root Folder", "req_root_folder", "text", "Root")}</div>
        </div>

        <button
          onClick={handleConnect} disabled={loading}
          style={{
            width: "100%", marginTop: 8, background: loading ? C.accentDim : C.accent,
            color: "#fff", border: "none", borderRadius: 7, padding: "10px 0",
            fontSize: 14, fontWeight: 600, cursor: loading ? "not-allowed" : "pointer",
            transition: "background 0.15s",
          }}
        >
          {loading ? "Connecting…" : "Connect"}
        </button>
      </div>
    </div>
  );
}

// ── Main App ──────────────────────────────────────────────────────────

const TABS = [
  { key: "test_cases", label: "Test Cases" },
  { key: "requirements", label: "Requirements" },
  { key: "defects", label: "Defects" },
];

export default function App() {
  const [conn, setConn] = useState(null);
  const [activeTab, setActiveTab] = useState("test_cases");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [fetched, setFetched] = useState(false);
  const [data, setData] = useState({ test_cases: [], requirements: [], defects: [] });
  const [stats, setStats] = useState(null);

  function handleConnected(form, info) {
    setConn({ ...form, ...info });
  }

  async function handleFetch() {
    setLoading(true); setError(null);
    const start = Date.now();
    try {
      const params = new URLSearchParams({
        test_folder: conn.test_root_folder || "Root",
        req_folder: conn.req_root_folder || "Root",
      });
      const res = await fetch(`${API}/fetch-all?${params}`);
      const json = await res.json();
      if (!res.ok) throw new Error(json.detail?.message || "Fetch failed");

      setData({
        test_cases: json.test_cases?.data || [],
        requirements: json.requirements?.data || [],
        defects: json.defects?.data || [],
      });
      setStats({
        test_cases: json.test_cases?.count || 0,
        requirements: json.requirements?.count || 0,
        defects: json.defects?.count || 0,
        test_folders: json.test_cases?.folder_count || 0,
        req_folders: json.requirements?.folder_count || 0,
        elapsed: ((Date.now() - start) / 1000).toFixed(1),
      });
      setFetched(true);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  if (!conn) return <ConnectionPanel onConnected={handleConnected} />;

  return (
    <div style={{ background: C.bg, minHeight: "100vh", fontFamily: "Inter, system-ui, sans-serif", color: C.textPrimary }}>
      <style>{`* { box-sizing: border-box; margin: 0; padding: 0; }
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        input:focus { border-color: ${C.accent} !important; }
        ::-webkit-scrollbar { width: 6px; height: 6px; }
        ::-webkit-scrollbar-track { background: ${C.bg}; }
        ::-webkit-scrollbar-thumb { background: ${C.border}; border-radius: 3px; }
      `}</style>

      {/* Header */}
      <div style={{ borderBottom: `1px solid ${C.border}`, background: C.surface, padding: "0 28px" }}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", height: 56 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
            <div style={{ fontSize: 15, fontWeight: 700, color: C.textPrimary }}>ALM Project Viewer</div>
            <div style={{ fontSize: 12, color: C.textMuted, borderLeft: `1px solid ${C.border}`, paddingLeft: 16 }}>
              {conn.domain} / {conn.project}
            </div>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            {conn && (
              <div style={{ fontSize: 12, color: C.success, display: "flex", alignItems: "center", gap: 5 }}>
                <span style={{ width: 6, height: 6, borderRadius: "50%", background: C.success, display: "inline-block" }} />
                Connected
              </div>
            )}
            <button
              onClick={() => { setConn(null); setFetched(false); setData({ test_cases: [], requirements: [], defects: [] }); }}
              style={{ ...btnStyle, fontSize: 12, color: C.textSecondary }}
            >
              Disconnect
            </button>
          </div>
        </div>
      </div>

      <div style={{ padding: "24px 28px" }}>

        {/* Fetch control */}
        {!fetched && (
          <div style={{
            background: C.surface, border: `1px solid ${C.border}`, borderRadius: 10,
            padding: 24, marginBottom: 24, display: "flex", alignItems: "center", justifyContent: "space-between",
          }}>
            <div>
              <div style={{ fontSize: 15, fontWeight: 600, marginBottom: 4 }}>Fetch project data</div>
              <div style={{ fontSize: 13, color: C.textSecondary }}>
                Recursively fetches all test cases from <code style={{ color: C.accent }}>/{conn.test_root_folder}</code> and requirements from <code style={{ color: C.accent }}>/{conn.req_root_folder}</code>
              </div>
            </div>
            <button
              onClick={handleFetch} disabled={loading}
              style={{
                background: C.accent, color: "#fff", border: "none", borderRadius: 7,
                padding: "9px 22px", fontSize: 13, fontWeight: 600,
                cursor: loading ? "not-allowed" : "pointer", flexShrink: 0, marginLeft: 24,
              }}
            >
              {loading ? "Fetching…" : "Fetch All"}
            </button>
          </div>
        )}

        {loading && <div style={{ marginBottom: 20 }}><Spinner /></div>}
        {error && <ErrorBanner message={error} />}

        {/* Stats row */}
        {stats && (
          <div style={{ display: "flex", gap: 12, marginBottom: 24, flexWrap: "wrap" }}>
            <StatCard label="Test Cases" value={stats.test_cases} sub={`${stats.test_folders} folders`} />
            <StatCard label="Requirements" value={stats.requirements} sub={`${stats.req_folders} folders`} />
            <StatCard label="Defects" value={stats.defects} />
            <StatCard label="Fetch Duration" value={`${stats.elapsed}s`} sub="total round-trip" />
            <div style={{ marginLeft: "auto", display: "flex", alignItems: "center" }}>
              <button
                onClick={() => { setFetched(false); handleFetch(); }}
                disabled={loading}
                style={{ ...btnStyle, padding: "7px 16px" }}
              >
                ↻ Refresh
              </button>
            </div>
          </div>
        )}

        {/* Tabs */}
        {fetched && (
          <>
            <div style={{ display: "flex", gap: 2, marginBottom: 0, borderBottom: `1px solid ${C.border}` }}>
              {TABS.map(tab => (
                <button
                  key={tab.key}
                  onClick={() => setActiveTab(tab.key)}
                  style={{
                    background: activeTab === tab.key ? C.surface : "transparent",
                    border: activeTab === tab.key ? `1px solid ${C.border}` : "1px solid transparent",
                    borderBottom: activeTab === tab.key ? `1px solid ${C.surface}` : "1px solid transparent",
                    color: activeTab === tab.key ? C.textPrimary : C.textSecondary,
                    padding: "9px 20px", fontSize: 13, fontWeight: 500,
                    cursor: "pointer", borderRadius: "6px 6px 0 0", marginBottom: -1,
                    transition: "color 0.15s",
                  }}
                >
                  {tab.label}
                  <span style={{
                    marginLeft: 8, background: C.surfaceHigh, borderRadius: 10,
                    padding: "1px 7px", fontSize: 11, color: C.textMuted,
                  }}>
                    {data[tab.key]?.length ?? 0}
                  </span>
                </button>
              ))}
            </div>

            <div style={{
              background: C.surface, border: `1px solid ${C.border}`,
              borderTop: "none", borderRadius: "0 6px 6px 6px", padding: 20,
            }}>
              {activeTab === "test_cases" && <TestCasesView data={data.test_cases} />}
              {activeTab === "requirements" && <RequirementsView data={data.requirements} />}
              {activeTab === "defects" && <DefectsView data={data.defects} />}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
