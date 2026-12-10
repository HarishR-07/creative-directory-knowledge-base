"use client";

import { useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";

type View =
  | "overview" | "knowledge" | "review" | "sources" | "industries" | "colors"
  | "typography" | "layouts" | "ux" | "accessibility" | "brand" | "motion" | "technologies" | "examples"
  | "imports" | "ingestion" | "search";
type Row = Record<string, unknown>;
type KnowledgePage = { items: Row[]; total: number; page: number; page_size: number; pages: number };
type KnowledgeForm = { title: string; category: string; summary: string; details: string; source_id: string };
const emptyKnowledge: KnowledgeForm = { title: "", category: "", summary: "", details: "", source_id: "" };
const nav: { group: string; items: { id: View; label: string; icon: string }[] }[] = [
  { group: "WORKSPACE", items: [{ id: "overview", label: "Overview", icon: "◫" }, { id: "knowledge", label: "Knowledge library", icon: "▤" }, { id: "review", label: "Review queue", icon: "✓" }] },
  { group: "INTELLIGENCE", items: [{ id: "industries", label: "Industries", icon: "◉" }, { id: "colors", label: "Colour intelligence", icon: "◒" }, { id: "typography", label: "Typography", icon: "Aa" }, { id: "layouts", label: "Layouts & patterns", icon: "▦" }, { id: "ux", label: "UX patterns", icon: "⌘" }, { id: "accessibility", label: "Accessibility", icon: "✓" }, { id: "brand", label: "Brand patterns", icon: "✳" }, { id: "motion", label: "Motion & animation", icon: "↝" }, { id: "technologies", label: "Technologies", icon: "⌘" }, { id: "examples", label: "Design examples", icon: "▧" }] },
  { group: "OPERATIONS", items: [{ id: "sources", label: "Source catalogue", icon: "↗" }, { id: "imports", label: "Import / export", icon: "⇅" }, { id: "ingestion", label: "Ingestion jobs", icon: "◷" }, { id: "search", label: "Search lab", icon: "⌕" }] },
];
const headings: Record<View, { title: string; description: string }> = {
  overview: { title: "Overview", description: "A live view of the Creative Intelligence Library." },
  knowledge: { title: "Knowledge library", description: "Browse, inspect, add and edit sourced knowledge records." },
  review: { title: "Review queue", description: "Check pending records before they become approved knowledge." },
  sources: { title: "Source catalogue", description: "Registered sources and their use notes." },
  industries: { title: "Industry profiles", description: "Research status and profile data stored in the catalogue." },
  colors: { title: "Colour intelligence", description: "Colour topics and palette records. No unverified swatches are invented." },
  typography: { title: "Typography", description: "Stored typography topics and their evidence notes." },
  layouts: { title: "Layouts & patterns", description: "Reusable layout patterns with limits and source references." },
  ux: { title: "UX & accessibility", description: "Principles and guidance kept in the knowledge base." },
  accessibility: { title: "Accessibility", description: "Standards and accessible interaction guidance stored in the catalogue." },
  brand: { title: "Brand patterns", description: "Contextual brand direction and visual identity guidance." },
  motion: { title: "Motion & animation", description: "Motion patterns with purpose, user control, and reduced-motion considerations." },
  technologies: { title: "Technology catalogue", description: "The initial 20-tool catalogue, with research status and official documentation links." },
  examples: { title: "Design examples", description: "Manually curated examples and their recorded observations." },
  imports: { title: "Import / export", description: "Import JSON or CSV into pending review, or export approved knowledge." },
  ingestion: { title: "Ingestion jobs", description: "Manual ingestion jobs currently recorded by the backend." },
  search: { title: "Search lab", description: "Try the configured keyword or hybrid retrieval over approved knowledge." },
};

function text(row: Row, key: string, fallback = "—"): string {
  const value = row[key];
  return typeof value === "string" && value ? value : fallback;
}
function count(value: unknown): number { return typeof value === "number" ? value : 0; }
function object(value: unknown): Row { return value && typeof value === "object" ? value as Row : {}; }
function safeHttpUrl(value: unknown): string | null {
  if (typeof value !== "string") return null;
  try {
    const url = new URL(value);
    return url.protocol === "https:" || url.protocol === "http:" ? url.toString() : null;
  } catch { return null; }
}
function safeHex(value: string): string { return /^#[0-9a-f]{6}$/i.test(value) ? value : "#dddddd"; }
async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  if (!headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  const response = await fetch(`/api/proxy/${path}`, { ...init, cache: "no-store", headers });
  if (!response.ok) {
    if (response.status === 401 && typeof window !== "undefined") window.location.assign("/");
    const failure = await response.json().catch(() => ({}));
    throw new Error(typeof failure.detail === "string" ? failure.detail : `Request failed (${response.status})`);
  }
  if (response.headers.get("content-type")?.includes("application/json")) return response.json() as Promise<T>;
  return response as unknown as T;
}

export default function Home() {
  const [authenticated, setAuthenticated] = useState(false);
  const [checkingSession, setCheckingSession] = useState(true);
  const [view, setView] = useState<View>("overview");
  const [overview, setOverview] = useState<Row>({});
  const [auditRows, setAuditRows] = useState<Row[]>([]);
  const [rows, setRows] = useState<Row[]>([]);
  const [sources, setSources] = useState<Row[]>([]);
  const [selected, setSelected] = useState<Row | null>(null);
  const [editorOpen, setEditorOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [industryFilter, setIndustryFilter] = useState("");
  const [sourceFilter, setSourceFilter] = useState("");
  const [page, setPage] = useState(1);
  const [pageInfo, setPageInfo] = useState({ total: 0, pages: 0 });
  const [detail, setDetail] = useState<Row | null>(null);
  const [loading, setLoading] = useState(false);
  const [motionCategory, setMotionCategory] = useState("");
  const [motionTechnology, setMotionTechnology] = useState("");
  const [form, setForm] = useState<KnowledgeForm>(emptyKnowledge);
  const [editingId, setEditingId] = useState("");
  const [sourceForm, setSourceForm] = useState({ name: "", url: "", source_type: "documentation", usage_notes: "" });
  const [searchText, setSearchText] = useState("");
  const [searchCategory, setSearchCategory] = useState("");
  const [searchIndustry, setSearchIndustry] = useState("");
  const [searchTechnology, setSearchTechnology] = useState("");
  const [searchResults, setSearchResults] = useState<Row[]>([]);
  const [importText, setImportText] = useState("");
  const [importKind, setImportKind] = useState<"json" | "csv">("json");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetch("/api/session", { cache: "no-store" }).then((response) => response.json()).then((data) => setAuthenticated(Boolean(data.authenticated))).finally(() => setCheckingSession(false));
  }, []);

  async function refresh() {
    setError(""); setLoading(true);
    try {
      if (view === "overview") {
        const [summary, recentAudit] = await Promise.all([
          api<Row>("dashboard/overview"),
          api<Row[]>("dashboard/recent-audit"),
        ]);
        setOverview(summary);
        setAuditRows(recentAudit);
        return;
      }
      if (view === "knowledge" || view === "review") {
        const params = new URLSearchParams();
        const status = statusFilter || (view === "review" ? "pending_review" : "");
        if (status) params.set("review_status", status);
        if (categoryFilter) params.set("category", categoryFilter);
        if (industryFilter) params.set("industry", industryFilter);
        if (sourceFilter) params.set("source_id", sourceFilter);
        if (query) params.set("q", query);
        params.set("page", String(page)); params.set("page_size", "25");
        const result = await api<KnowledgePage>(`knowledge?${params.toString()}`);
        setRows(result.items); setPageInfo({ total: result.total, pages: result.pages });
        setSources(await api<Row[]>("sources"));
        return;
      }
      if (view === "sources") { setSources(await api<Row[]>("sources")); return; }
      if (view === "search") { setSources(await api<Row[]>("sources")); return; }
      if (view === "ingestion") { setRows(await api<Row[]>("dashboard/jobs")); return; }
      const catalogue: Partial<Record<View, string>> = {
        industries: "industries", colors: "colors", typography: "typography", layouts: "layouts", ux: "ux", accessibility: "accessibility", brand: "brand", motion: "motion", technologies: "technologies", examples: "examples",
      };
      const collection = catalogue[view];
      if (collection) {
        const params = new URLSearchParams({ collection });
        if (collection === "motion") {
          if (motionCategory) params.set("category", motionCategory);
          if (motionTechnology) params.set("technology", motionTechnology);
        }
        setRows(await api<Row[]>(`dashboard/catalogue?${params.toString()}`));
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load this section");
    } finally { setLoading(false); }
  }

  useEffect(() => { if (authenticated) void refresh(); }, [authenticated, view, query, statusFilter, categoryFilter, industryFilter, sourceFilter, page, motionCategory, motionTechnology]);

  const title = headings[view];
  const pendingCount = count(object(overview.knowledge_by_status).pending_review);
  const categories = useMemo(() => Array.isArray(overview.categories) ? overview.categories as Row[] : [], [overview.categories]);

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    const data = new FormData(event.currentTarget);
    try {
      const response = await fetch("/api/session", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ username: data.get("username"), password: data.get("password") }) });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail ?? "Sign in failed");
      setAuthenticated(true); setMessage("Signed in successfully.");
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Sign in failed"); }
    finally { setBusy(false); }
  }

  async function signOut() {
    await fetch("/api/session", { method: "DELETE" });
    setAuthenticated(false); setSelected(null); setEditorOpen(false); setMessage("You have signed out.");
  }

  async function saveKnowledge(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setMessage("");
    const payload = { ...form, source_id: form.source_id || null };
    try {
      await api(editingId ? `knowledge/${editingId}` : "knowledge", { method: editingId ? "PATCH" : "POST", body: JSON.stringify(payload) });
      setMessage(editingId ? "Knowledge record updated. It may need review again." : "Knowledge record added to the review workflow.");
      setForm(emptyKnowledge); setEditingId(""); setSelected(null); setEditorOpen(false); await refresh();
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not save the record"); }
    finally { setBusy(false); }
  }

  async function reviewItem(id: string, status: "approved" | "rejected" | "research_required" | "archived" | "pending_review") {
    const note = window.prompt(`Required reviewer rationale for ${status}:`) ?? "";
    if (note.trim().length < 8) { setError("Enter a reviewer note of at least 8 characters."); return; }
    const approval = status === "approved" ? { source_inspected: window.confirm("Have you inspected the source?"), claim_supported: window.confirm("Does the source support the claim?"), classification_appropriate: window.confirm("Is the evidence classification appropriate?"), limitations_accurate: window.confirm("Are limitations accurately described?") } : {};
    if (status === "approved" && !Object.values(approval).every(Boolean)) { setError("Approval requires confirming every evidence check."); return; }
    setError("");
    try {
      await api(`knowledge/${id}/review`, { method: "POST", body: JSON.stringify({ status, note, ...approval }) });
      setMessage(`Record ${status}.`); setSelected(null); setEditorOpen(false); await refresh();
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Review action failed"); }
  }

  async function reviewMotion(id: string, status: "approved" | "rejected") {
    setBusy(true); setError("");
    try {
      await api(`dashboard/motion/${encodeURIComponent(id)}/review`, { method: "POST", body: JSON.stringify({ status }) });
      setMessage(`Motion draft ${status}.`); await refresh();
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not review motion draft"); }
    finally { setBusy(false); }
  }

  async function createSource(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      await api("sources", { method: "POST", body: JSON.stringify({ ...sourceForm, url: sourceForm.url || null, usage_notes: sourceForm.usage_notes || null }) });
      setSourceForm({ name: "", url: "", source_type: "documentation", usage_notes: "" });
      setMessage("Source registered."); await refresh();
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not register source"); }
    finally { setBusy(false); }
  }

  async function runImport(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setMessage("");
    try {
      const result = await api<Row>(`import/${importKind}`, {
        method: "POST",
        headers: importKind === "csv" ? { "Content-Type": "text/csv; charset=utf-8" } : { "Content-Type": "application/json" },
        body: importText,
      });
      setMessage(`Imported ${String(result.imported ?? 0)} record(s); skipped ${String(result.skipped ?? 0)}.`);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Import failed"); }
    finally { setBusy(false); }
  }

  async function exportApproved() {
    setBusy(true); setError("");
    try {
      const response = await api<Response>("export/approved.csv");
      const blob = await response.blob(); const url = URL.createObjectURL(blob);
      const link = document.createElement("a"); link.href = url; link.download = "approved-knowledge.csv"; link.click(); URL.revokeObjectURL(url);
      setMessage("Approved knowledge exported.");
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Export failed"); }
    finally { setBusy(false); }
  }

  async function runSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError("");
    try {
      const params = new URLSearchParams({ q: searchText, limit: "50" });
      if (searchCategory) params.set("category", searchCategory);
      if (searchIndustry) params.set("industry", searchIndustry);
      if (searchTechnology) params.set("technology", searchTechnology);
      const result = await api<Row>(`search?${params.toString()}`);
      setSearchResults(Array.isArray(result.results) ? result.results as Row[] : []);
      setMessage(`Search mode: ${String(result.retrieval_mode ?? "unknown")}`);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Search failed"); }
  }

  function openKnowledge(row: Row) {
    setSelected(row); setDetail(null); setEditorOpen(true);
    setEditingId(text(row, "id", ""));
    setForm({ title: text(row, "title", ""), category: text(row, "category", ""), summary: text(row, "summary", ""), details: text(row, "details", ""), source_id: text(row, "source_id", "") === "—" ? "" : text(row, "source_id", "") });
    void api<Row>(`knowledge/${encodeURIComponent(text(row, "id", ""))}`).then(setDetail).catch((cause) => setError(cause instanceof Error ? cause.message : "Could not load record details"));
  }

  if (checkingSession) return <div className="loading-screen">Opening your workspace…</div>;
  if (!authenticated) return <main className="login-screen"><div className="login-card"><div className="brand-mark">CD</div><p className="eyebrow">CREATIVE DIRECTORY</p><h1>Intelligence Library</h1><p className="muted">Sign in to manage sources, knowledge and research review.</p><form className="stack" onSubmit={signIn}><label>Administrator name<input name="username" autoComplete="username" required maxLength={120} /></label><label>Password<input name="password" type="password" autoComplete="current-password" required maxLength={1024} /></label><button className="button primary full" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button></form>{error && <p className="notice error">{error}</p>}<p className="fine-print">Local dashboard session uses a secure, HTTP-only token cookie.</p></div></main>;

  return <div className="shell">
    <aside className="sidebar">
      <div className="brand-lockup"><div className="brand-mark">CD</div><div><strong>Creative Directory</strong><small>INTELLIGENCE LIBRARY</small></div></div>
      <nav aria-label="Main navigation">{nav.map((group) => <div className="nav-group" key={group.group}><span className="nav-label">{group.group}</span>{group.items.map((item) => <button key={item.id} className={`nav-item ${view === item.id ? "active" : ""}`} onClick={() => { setView(item.id); setSelected(null); setEditorOpen(false); setError(""); }}><span className="nav-icon">{item.icon}</span>{item.label}{item.id === "review" && pendingCount > 0 && <span className="nav-count">{pendingCount}</span>}</button>)}</div>)}</nav>
      <div className="sidebar-foot"><span className="status-dot" /> Connected workspace <small>Admin session</small><button onClick={signOut}>Sign out ↗</button></div>
    </aside>
    <main className="main-area">
      <header className="topbar"><div className="breadcrumb">Workspace <span>/</span> {title.title}</div><div className="top-actions"><span className="live-pill"><i /> Local knowledge base</span><button className="avatar" aria-label="Sign out" onClick={signOut}>A</button></div></header>
      <div className="page-wrap">
        <div className="page-heading"><div><p className="eyebrow">CREATIVE INTELLIGENCE / {view.replaceAll("_", " ").toUpperCase()}</p><h1>{title.title}</h1><p className="muted">{title.description}</p></div>{(view === "knowledge" || view === "review") && <button className="button primary" onClick={() => { setSelected(null); setEditorOpen(true); setEditingId(""); setForm(emptyKnowledge); }}>＋ New knowledge</button>}</div>
        {message && <div className="notice success" role="status">{message}<button onClick={() => setMessage("")}>×</button></div>}
        {error && <div className="notice error" role="alert">{error}<button onClick={() => setError("")}>×</button></div>}
        {view === "overview" && <section className="content-grid">
          <div className="stat-grid">
            {[["Knowledge records", count(overview.knowledge_total), "Across all review states"], ["Pending review", pendingCount, "Human verification required"], ["Sources", count(overview.source_total), "Registered references"], ["Technologies", count(overview.technology_total), "Initial tool catalogue"], ["Industries", count(overview.industry_total), "Research profiles"], ["Embeddings", count(overview.embedding_total), "Generated for approved records"]].map(([label, value, note]) => <article className="stat-card" key={String(label)}><div className="stat-top"><span>{label}</span><span className="stat-glyph">↗</span></div><strong>{String(value)}</strong><small>{note}</small></article>)}
          </div>
          <div className="panel overview-panel"><div className="panel-heading"><div><h2>Knowledge by category</h2><p>Live counts from the database</p></div><button className="text-button" onClick={() => setView("knowledge")}>Browse library →</button></div>{categories.length ? <div className="category-list">{categories.map((item) => <div className="category-row" key={text(item, "category")}><span>{text(item, "category")}</span><div className="bar-track"><i style={{ width: `${Math.max(4, Math.round(count(item.count) / Math.max(1, count(overview.knowledge_total)) * 100))}%` }} /></div><b>{count(item.count)}</b></div>)}</div> : <Empty>No categorized records yet.</Empty>}</div>
          <div className="panel"><div className="panel-heading"><div><h2>Review status</h2><p>Drafts remain excluded from retrieval until approved.</p></div></div><div className="status-cards">{Object.entries(object(overview.knowledge_by_status)).map(([key, value]) => <button key={key} onClick={() => { setStatusFilter(key); setView("knowledge"); }}><span className={`badge ${key}`}>{key.replaceAll("_", " ")}</span><b>{count(value)}</b></button>)}</div></div>
          <div className="panel"><div className="panel-heading"><div><h2>Recent activity</h2><p>Audited administrative actions</p></div></div><div className="source-list">{auditRows.map((entry) => <article className="source-row" key={text(entry, "id")}><div className="source-icon">↻</div><div><strong>{text(entry, "action").replaceAll(".", " ")}</strong><small>{text(entry, "actor")} · {text(entry, "entity_type")} · {text(entry, "created_at").slice(0, 16).replace("T", " ")}</small></div></article>)}{auditRows.length === 0 && <Empty>No audit events recorded yet.</Empty>}</div></div>
        </section>}

        {(view === "knowledge" || view === "review") && <section className="panel">
          <div className="toolbar"><input aria-label="Search knowledge" placeholder="Search titles and summaries…" value={query} onChange={(e) => { setQuery(e.target.value); setPage(1); }} /><select aria-label="Filter status" value={statusFilter || (view === "review" ? "pending_review" : "")} onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}><option value="">All statuses</option><option value="draft">Draft</option><option value="pending_review">Pending review</option><option value="research_required">Research required</option><option value="approved">Approved</option><option value="rejected">Rejected</option><option value="archived">Archived</option></select><input aria-label="Filter category" placeholder="Category" value={categoryFilter} onChange={(e) => { setCategoryFilter(e.target.value); setPage(1); }} /><input aria-label="Filter industry" placeholder="Industry" value={industryFilter} onChange={(e) => { setIndustryFilter(e.target.value); setPage(1); }} /><select aria-label="Filter source" value={sourceFilter} onChange={(e) => { setSourceFilter(e.target.value); setPage(1); }}><option value="">All sources</option>{sources.map((source) => <option key={text(source, "id")} value={text(source, "id")}>{text(source, "name")}</option>)}</select></div>
          {loading ? <p role="status">Loading knowledge…</p> : <div className="table-wrap"><table><thead><tr><th>Knowledge item</th><th>Category</th><th>Source</th><th>Status</th><th>Updated</th><th /></tr></thead><tbody>{rows.map((row) => { const sourceId = text(row, "source_id", ""); const source = sources.find((entry) => text(entry, "id", "") === sourceId); const sourceUrl = safeHttpUrl(source?.url); return <tr key={text(row, "id")}><td><button className="record-link" onClick={() => openKnowledge(row)}><strong>{text(row, "title")}</strong><small>{text(row, "summary").slice(0, 100)}</small></button></td><td>{text(row, "category")}</td><td>{source ? sourceUrl ? <a href={sourceUrl} target="_blank" rel="noreferrer">{text(source, "name")}</a> : text(source, "name") : "Unlinked"}</td><td><span className={`badge ${text(row, "review_status")}`}>{text(row, "review_status").replaceAll("_", " ")}</span></td><td>{text(row, "updated_at", text(row, "created_at")).slice(0, 10)}</td><td><button className="small-button" onClick={() => openKnowledge(row)}>Open</button></td></tr>; })}</tbody></table>{rows.length === 0 && <Empty>No knowledge records match this view.</Empty>}</div>}
          <div className="toolbar"><span>{pageInfo.total} records · page {page} of {Math.max(1, pageInfo.pages)}</span><button className="small-button" disabled={page <= 1 || loading} onClick={() => setPage(page - 1)}>Previous</button><button className="small-button" disabled={page >= pageInfo.pages || loading} onClick={() => setPage(page + 1)}>Next</button></div>
          {editorOpen && <div className="detail-editor"><div className="panel-heading"><div><h2>{editingId ? text(object(detail?.item), "title", text(selected ?? {}, "title")) : "Add knowledge"}</h2><p>Changes to approved records return them to pending review.</p></div><button className="icon-button" aria-label="Close details" onClick={() => { setSelected(null); setDetail(null); setEditorOpen(false); setEditingId(""); setForm(emptyKnowledge); }}>×</button></div>{editingId && <><button className="text-button" onClick={() => { setEditorOpen(false); setDetail(null); }}>← Back to queue</button>{detail ? <><p><span className={`badge ${text(object(detail.item), "review_status")}`}>{text(object(detail.item), "review_status").replaceAll("_", " ")}</span></p><p>{text(object(detail.item), "summary")}</p><p>{text(object(detail.item), "details", "No additional details stored.")}</p><p>Evidence: {text(object(detail.item), "evidence_classification", "Not classified")} · Locator: {text(object(detail.item), "source_locator", "Not recorded")}</p><p>Source: {text(object(detail.source), "name", "No source linked")} {safeHttpUrl(detail.source && object(detail.source).url) && <a href={safeHttpUrl(object(detail.source).url) ?? undefined} target="_blank" rel="noreferrer">Open source ↗</a>}</p><p>Industry: {Array.isArray(detail.facets) ? (detail.facets as Row[]).filter((facet) => facet.type === "industry").map((facet) => text(facet, "value")).join(", ") || "Not specified" : "Not specified"}</p><h3>Review history</h3>{Array.isArray(detail.reviews) && (detail.reviews as Row[]).length ? (detail.reviews as Row[]).map((review, index) => <p key={index}>{text(review, "previous_status")} → {text(review, "new_status")} · {text(review, "actor")} · {text(review, "created_at")}<br />{text(review, "note", "No note recorded")}</p>) : <p>No review history.</p>}</> : <p>Loading record details…</p>}</>}{!editingId || detail ? <form className="form-grid" onSubmit={saveKnowledge}><label>Title<input required maxLength={300} value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></label><label>Category<input required maxLength={120} value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} /></label><label>Source<select value={form.source_id} onChange={(e) => setForm({ ...form, source_id: e.target.value })}><option value="">No source linked</option>{sources.map((source) => <option value={text(source, "id")} key={text(source, "id")}>{text(source, "name")}</option>)}</select></label><label className="wide">Summary<textarea required maxLength={8000} rows={3} value={form.summary} onChange={(e) => setForm({ ...form, summary: e.target.value })} /></label><label className="wide">Details<textarea maxLength={50000} rows={5} value={form.details} onChange={(e) => setForm({ ...form, details: e.target.value })} /></label><div className="form-actions"><button className="button primary" disabled={busy}>{busy ? "Saving…" : editingId ? "Edit and resubmit" : "Create pending record"}</button><button className="button quiet" type="button" onClick={() => { setSelected(null); setEditorOpen(false); setEditingId(""); }}>Cancel</button></div></form> : null}{editingId && detail && <div className="review-actions"><span>Review actions</span>{text(object(detail.item), "review_status") === "pending_review" && <><button disabled={busy} className="button success-button" onClick={() => void reviewItem(editingId, "approved")}>Approve</button><button disabled={busy} className="button danger-button" onClick={() => void reviewItem(editingId, "rejected")}>Reject</button><button disabled={busy} className="button quiet" onClick={() => void reviewItem(editingId, "research_required")}>Request research</button></>}{text(object(detail.item), "review_status") === "approved" && <button disabled={busy} className="button danger-button" onClick={() => void reviewItem(editingId, "archived")}>Revoke approval</button>}{["research_required", "rejected", "archived"].includes(text(object(detail.item), "review_status")) && <button disabled={busy} className="button quiet" onClick={() => void reviewItem(editingId, "pending_review")}>Return to pending review</button>}</div>}</div>}
        </section>}

        {view === "sources" && <div className="split-layout"><section className="panel"><div className="panel-heading"><div><h2>Registered sources</h2><p>{sources.length} records in the database</p></div></div><div className="source-list">{sources.map((source) => <article className="source-row" key={text(source, "id")}><div className="source-icon">↗</div><div><strong>{text(source, "name")}</strong><small>{text(source, "source_type")} · {text(source, "usage_notes", "No use notes recorded")}</small>{typeof source.license === "string" && <small>Licence: {text(source, "license")}</small>}{typeof source.repository_revision === "string" && <small>Revision: <code>{text(source, "repository_revision")}</code></small>}{typeof source.last_verified_date === "string" && <small>Checked: {text(source, "last_verified_date")}</small>}{typeof source.url === "string" && <a href={source.url} target="_blank" rel="noreferrer">{source.url}</a>}</div></article>)}{sources.length === 0 && <Empty>No registered sources.</Empty>}</div></section><section className="panel"><div className="panel-heading"><div><h2>Register a source</h2><p>Registration records provenance; it does not verify the source.</p></div></div><form className="stack" onSubmit={createSource}><label>Name<input required maxLength={240} value={sourceForm.name} onChange={(e) => setSourceForm({ ...sourceForm, name: e.target.value })} /></label><label>URL<input type="url" value={sourceForm.url} onChange={(e) => setSourceForm({ ...sourceForm, url: e.target.value })} /></label><label>Type<input required maxLength={64} value={sourceForm.source_type} onChange={(e) => setSourceForm({ ...sourceForm, source_type: e.target.value })} /></label><label>Use notes<textarea maxLength={4000} rows={4} value={sourceForm.usage_notes} onChange={(e) => setSourceForm({ ...sourceForm, usage_notes: e.target.value })} /></label><button className="button primary" disabled={busy}>Register source</button></form></section></div>}

        {view === "motion" && <div className="toolbar"><select aria-label="Filter motion category" value={motionCategory} onChange={(event) => setMotionCategory(event.target.value)}><option value="">All motion categories</option>{["micro_interaction", "hover", "click_feedback", "page_transition", "shared_element", "scroll_triggered", "scroll_linked", "spring_physics", "cursor_responsive", "morphing", "liquid_glass", "interactive_3d", "product_storytelling", "data_visualisation", "ai_streaming", "loading_progress", "navigation_transition", "reduced_motion"].map((value) => <option key={value} value={value}>{value.replaceAll("_", " ")}</option>)}</select><input aria-label="Filter motion technology" placeholder="Technology, e.g. CSS" value={motionTechnology} onChange={(event) => setMotionTechnology(event.target.value)} /></div>}
        {(["industries", "colors", "typography", "layouts", "ux", "accessibility", "brand", "motion", "technologies", "examples"] as View[]).includes(view) && <section className="catalogue-grid">{rows.map((row) => { const docUrl = safeHttpUrl(row.documentation_url); const sourceUrls = Array.isArray(row.source_urls) ? row.source_urls.map(safeHttpUrl).filter((url): url is string => Boolean(url)) : []; return <article className="panel catalogue-card" key={text(row, "id", text(row, "name"))}><div className="card-topline"><span className={`badge ${text(row, "review_status", "pending_research")}`}>{text(row, "review_status", "catalogue")}</span>{(view === "technologies" || view === "colors") && <span className="subtle">{text(row, "category", text(row, "domain", text(row, "kind")))}</span>}</div><h2>{text(row, "name")}</h2>{view === "technologies" && docUrl && <a href={docUrl} target="_blank" rel="noreferrer">Official documentation ↗</a>}{view === "technologies" && Object.keys(object(row.research)).length > 0 && <><p>{text(object(row.research), "summary", "Research summary pending")}</p><p>{text(object(row.research), "tradeoffs", "Trade-offs pending")}</p>{Array.isArray(object(row.research).source_urls) && (object(row.research).source_urls as string[]).map((url) => <a key={url} href={safeHttpUrl(url) ?? "#"} target="_blank" rel="noreferrer">Verified documentation ↗</a>)}</>}{view === "industries" && <p className="muted">{Object.keys(object(row.profile)).length ? JSON.stringify(row.profile, null, 2) : "Profile fields are awaiting research."}</p>}{view === "colors" && <><p>{text(row, "description", text(row, "summary", "No palette data recorded."))}</p>{Array.isArray(row.swatches) && row.swatches.length > 0 && <div className="swatches">{(row.swatches as Row[]).map((swatch, index) => <span key={index} title={text(swatch, "role")} style={{ background: safeHex(text(swatch, "hex", "#dddddd")) }} />)}</div>}</>}{view !== "industries" && view !== "colors" && <p>{text(row, "summary", text(row, "limitations", "Details are awaiting research and review."))}</p>}{view === "motion" && <><p><b>Objective:</b> {text(row, "user_experience_objective", "Pending research")}</p><p><b>Trigger / states:</b> {text(row, "trigger", "Pending research")} · {text(row, "beginning_state", "—")} → {text(row, "ending_state", "—")}</p><p><b>Implementation:</b> {Array.isArray(row.recommended_technologies) ? (row.recommended_technologies as string[]).join(", ") : "Pending research"}</p><p><b>Accessibility:</b> {text(row, "accessibility_considerations", "Pending research")}</p><p><b>Reduced motion:</b> {text(row, "reduced_motion_behavior", "Pending research")}</p><p><b>Mobile / performance:</b> {text(row, "mobile_considerations", "—")} / {text(row, "performance_considerations", "—")}</p><p><b>Confidence:</b> {text(row, "confidence", "Not independently tested")}</p></>}{typeof row.evidence_type === "string" && <small className="evidence">Evidence: {row.evidence_type}</small>}{sourceUrls.length > 0 && <div className="source-links">{sourceUrls.map((url) => <a key={url} href={url} target="_blank" rel="noreferrer">Source ↗</a>)}</div>}{view === "motion" && text(row, "review_status") === "pending_review" && <div className="review-actions"><button className="button success-button" disabled={busy} onClick={() => void reviewMotion(text(row, "id"), "approved")}>Approve</button><button className="button danger-button" disabled={busy} onClick={() => void reviewMotion(text(row, "id"), "rejected")}>Reject</button></div>}{Array.isArray(row.observations) && <div className="observations">{(row.observations as Row[]).map((observation, index) => <p key={index}>{text(observation, "text")}</p>)}</div>}</article>; })}{rows.length === 0 && <div className="panel"><Empty>No records stored in this collection yet. The interface is showing the database state as it is.</Empty></div>}</section>}

        {view === "imports" && <div className="split-layout"><section className="panel"><div className="panel-heading"><div><h2>Import knowledge</h2><p>New records remain pending review. JSON accepts {`{ "items": [...] }`}.</p></div></div><form className="stack" onSubmit={runImport}><label>Format<select value={importKind} onChange={(e) => setImportKind(e.target.value as "json" | "csv")}><option value="json">JSON</option><option value="csv">CSV</option></select></label><label>Choose a {importKind.toUpperCase()} file<input type="file" accept={importKind === "json" ? ".json,application/json" : ".csv,text/csv"} onChange={async (e) => { const file = e.target.files?.[0]; if (!file) return; if (file.size > 2_000_000) { setError("Import file must be 2 MB or smaller."); return; } setError(""); setImportText(await file.text()); }} /></label><label>Or paste data<textarea required rows={12} value={importText} onChange={(e) => setImportText(e.target.value)} placeholder={importKind === "json" ? '{"items":[{"title":"…","category":"…","summary":"…"}]}' : "title,category,summary\n…"} /></label><button className="button primary" disabled={busy}>Import {importKind.toUpperCase()}</button></form></section><section className="panel"><div className="panel-heading"><div><h2>Export approved knowledge</h2><p>Only approved records are included. Spreadsheet formulas are neutralized.</p></div></div><div className="export-tile"><div className="export-icon">⇩</div><div><strong>Approved knowledge CSV</strong><small>Download the current approved dataset.</small></div><button className="button primary" onClick={exportApproved} disabled={busy}>Export CSV</button></div><div className="callout">Use this export for review and portability. It does not include pending drafts or source content beyond stored record fields.</div></section></div>}

        {view === "ingestion" && <section className="panel"><div className="panel-heading"><div><h2>Recent ingestion jobs</h2><p>These are the real jobs recorded by the backend. Automated URL fetching is not enabled.</p></div><button className="text-button" onClick={() => void refresh()}>Refresh ↻</button></div><div className="table-wrap"><table><thead><tr><th>Job</th><th>Type</th><th>Status</th><th>Created by</th><th>Created</th><th>Result</th></tr></thead><tbody>{rows.map((row) => <tr key={text(row, "id")}><td><code>{text(row, "id").slice(0, 8)}</code></td><td>{text(row, "job_type")}</td><td><span className={`badge ${text(row, "status")}`}>{text(row, "status")}</span></td><td>{text(row, "created_by")}</td><td>{text(row, "created_at").slice(0, 19).replace("T", " ")}</td><td><code>{JSON.stringify(row.result ?? {})}</code></td></tr>)}</tbody></table>{rows.length === 0 && <Empty>No ingestion jobs recorded.</Empty>}</div></section>}

        {view === "search" && <section className="panel"><form className="search-form" onSubmit={runSearch}><label>Search approved knowledge<input value={searchText} onChange={(e) => setSearchText(e.target.value)} placeholder="e.g. reduced motion for product interfaces" required minLength={1} maxLength={1000} /></label><label>Category<select value={searchCategory} onChange={(e) => setSearchCategory(e.target.value)}><option value="">All categories</option>{categories.map((category) => <option key={text(category, "category")} value={text(category, "category")}>{text(category, "category")}</option>)}</select></label><label>Industry<input value={searchIndustry} onChange={(e) => setSearchIndustry(e.target.value)} placeholder="Optional" maxLength={180} /></label><label>Technology<input value={searchTechnology} onChange={(e) => setSearchTechnology(e.target.value)} placeholder="Optional" maxLength={180} /></label><button className="button primary">Run search</button></form><p className="fine-print">Search uses the configured backend path. Without a registered embedding provider, it reports keyword mode.</p><div className="search-results">{searchResults.map((result, index) => { const item = object(result.item); const source = sources.find((entry) => text(entry, "id", "") === text(item, "source_id", "")); const sourceUrl = safeHttpUrl(source?.url); return <article className="search-result" key={text(item, "id", String(index))}><div className="result-score">{String(index + 1).padStart(2, "0")}</div><div><div className="result-meta"><span className="badge approved">{text(item, "review_status", "approved")}</span><span>{text(item, "category")}</span><span>{text(result, "match_type")}</span></div><h2>{text(item, "title")}</h2><p>{text(item, "summary")}</p><small>Source: {source ? sourceUrl ? <a href={sourceUrl} target="_blank" rel="noreferrer">{text(source, "name")}</a> : text(source, "name") : "not linked"} · match score {text(result, "score")}</small></div></article>; })}{searchResults.length === 0 && <Empty>Run a search to inspect approved results.</Empty>}</div></section>}
      </div>
    </main>
  </div>;
}

function Empty({ children }: { children: import("react").ReactNode }) { return <div className="empty-state"><span>◌</span><p>{children}</p></div>; }
