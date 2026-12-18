"use client";

import { useEffect, useState } from "react";
import type { FormEvent } from "react";

type Kind = "knowledge" | "design" | "technology" | "industry";
type Entry = { kind: Kind; id: string; title: string; review_status: string };
type Detail = Entry & { evidence: Record<string, unknown>; source: { id: string; name: string; url: string } | null };
type History = { id: string; actor: string; action: string; previous_status: string; new_status: string; note: string | null; created_at: string };
const labels: Record<Kind, string> = { knowledge: "Knowledge", design: "Design intelligence", technology: "Technology", industry: "Industry profile" };
const checks = [
  ["source_inspected", "I inspected the cited source and references."],
  ["claim_supported", "The evidence supports the claims in this context."],
  ["classification_appropriate", "The evidence type and scope are appropriate."],
  ["limitations_accurate", "The stated limitations are accurate."],
] as const;

async function request<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch("/api/proxy/reviews" + path, {
    cache: "no-store", method: body === undefined ? "GET" : "POST",
    headers: { "Content-Type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : `Review request failed (${response.status})`);
  return data as T;
}

async function saveEvidence(path: string, body: unknown) {
  const response = await fetch("/api/proxy/reviews" + path + "/evidence", {
    method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Could not save evidence");
}

function safeLink(value: unknown): string | null {
  if (typeof value !== "string") return null;
  try {
    const url = new URL(value);
    return ["https:", "http:"].includes(url.protocol) ? url.href : null;
  } catch { return null; }
}

function EvidenceValue({ value }: { value: unknown }) {
  const link = safeLink(value);
  if (link) return <a href={link} target="_blank" rel="noreferrer">{link} ↗</a>;
  if (Array.isArray(value)) return <ul>{value.map((item, index) => <li key={index}><EvidenceValue value={item} /></li>)}</ul>;
  if (value && typeof value === "object") return <dl>{Object.entries(value).map(([key, item]) =>
    <div key={key}><dt>{key.replaceAll("_", " ")}</dt><dd><EvidenceValue value={item} /></dd></div>)}</dl>;
  return <>{value == null || value === "" ? "Not recorded" : String(value)}</>;
}

export default function ReviewWorkbench({ initialDesign }: { initialDesign?: Pick<Entry, "id" | "title" | "review_status"> | null }) {
  const [kind, setKind] = useState(initialDesign ? "design" : "");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [queue, setQueue] = useState<Entry[]>([]);
  const [total, setTotal] = useState(0);
  const [selected, setSelected] = useState<Entry | null>(initialDesign ? { ...initialDesign, kind: "design" } : null);
  const [detail, setDetail] = useState<Detail | null>(null);
  const [history, setHistory] = useState<History[]>([]);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [note, setNote] = useState("");
  const [confirmed, setConfirmed] = useState<Record<string, boolean>>({});
  const [revision, setRevision] = useState(0);
  const [editing, setEditing] = useState(false);
  const [sources, setSources] = useState<{ id: string; name: string }[]>([]);
  const [sourceId, setSourceId] = useState("");
  const [locator, setLocator] = useState("");
  const [classification, setClassification] = useState("");
  const [officialUrl, setOfficialUrl] = useState("");
  const [evidenceText, setEvidenceText] = useState("");
  const [editNote, setEditNote] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true); setError("");
    const params = new URLSearchParams({ page: String(page), page_size: "30" });
    if (kind) params.set("kind", kind);
    if (status) params.set("status", status);
    request<{ items: Entry[]; total: number }>("?" + params.toString()).then((result) => {
      if (active) { setQueue(result.items); setTotal(result.total); }
    }).catch((cause: Error) => { if (active) setError(cause.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [kind, status, page, revision]);

  useEffect(() => {
    let active = true;
    setDetail(null); setHistory([]); setNote(""); setConfirmed({}); setEditing(false);
    if (!selected) { setDetailLoading(false); return; }
    setDetailLoading(true); setError("");
    const path = `/${selected.kind}/${encodeURIComponent(selected.id)}`;
    Promise.all([request<Detail>(path), request<{ items: History[] }>(path + "/history")])
      .then(([record, events]) => { if (active) { setDetail(record); setHistory(events.items); } })
      .catch((cause: Error) => { if (active) setError(cause.message); })
      .finally(() => { if (active) setDetailLoading(false); });
    return () => { active = false; };
  }, [selected, revision]);

  async function openEditor() {
    if (!detail) return;
    setError("");
    try {
      const response = await fetch("/api/proxy/sources", { cache: "no-store" });
      if (!response.ok) throw new Error("Could not load sources");
      setSources(await response.json());
      setSourceId(detail.source?.id ?? "");
      setLocator(String(detail.evidence.source_locator ?? ""));
      setClassification(String(detail.evidence.evidence_classification ?? ""));
      setOfficialUrl(String(detail.evidence.official_documentation_url ?? ""));
      const data = { ...detail.evidence };
      for (const key of ["domain", "official_documentation_url", "referenced_knowledge"]) delete data[key];
      setEvidenceText(JSON.stringify(data, null, 2)); setEditNote(""); setEditing(true);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not open editor"); }
  }

  async function submitEvidence(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!detail) return;
    setBusy(true); setError("");
    try {
      const body: Record<string, unknown> = { note: editNote };
      if (detail.kind !== "industry") body.source_id = sourceId || null;
      if (detail.kind === "knowledge") {
        body.source_locator = locator || null; body.evidence_classification = classification || null;
      } else {
        body.evidence = JSON.parse(evidenceText);
        if (detail.kind === "technology") body.official_documentation_url = officialUrl || null;
      }
      await saveEvidence(`/${detail.kind}/${encodeURIComponent(detail.id)}`, body);
      setMessage("Evidence saved for review."); setEditing(false); setRevision((value) => value + 1);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not save evidence"); }
    finally { setBusy(false); }
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selected || !detail) return;
    const decision = (event.nativeEvent as SubmitEvent).submitter as HTMLButtonElement | null;
    const next = decision?.value;
    if (!next) return;
    setBusy(true); setError(""); setMessage("");
    try {
      await request(`/${selected.kind}/${encodeURIComponent(selected.id)}/decision`, { status: next, note, ...confirmed });
      setMessage("Review saved."); setSelected(null); setRevision((value) => value + 1);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Review failed"); }
    finally { setBusy(false); }
  }

  const current = detail?.review_status;
  const actions = current === "approved" ? ["archived"] :
    current === "archived" || current === "rejected" || current === "research_required" ? ["pending_review", ...(current === "archived" ? [] : ["archived"])] :
    current === "draft" ? ["pending_review", "rejected", "research_required", "archived"] :
    ["approved", "rejected", "research_required", "archived"];

  return <section className="panel review-workbench">
    {error && <p role="alert" className="review-error">{error}</p>}
    {message && <p role="status">{message}</p>}
    <div className="toolbar">
      <select aria-label="Filter entity type" value={kind} onChange={(e) => { setKind(e.target.value); setPage(1); setSelected(null); }}>
        <option value="">All entity types</option>{Object.entries(labels).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select>
      <select aria-label="Filter review status" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); setSelected(null); }}>
        <option value="">Pending and research</option>{["pending_review", "pending_research", "research_required", "approved", "rejected", "archived", "draft"].map((value) =>
          <option key={value} value={value}>{value.replaceAll("_", " ")}</option>)}
      </select>
    </div>
    {!selected && <>
    {loading ? <p role="status">Loading review queue…</p> : queue.length === 0 ? <p>No records match these filters.</p> :
      <div className="review-queue">{queue.map((entry) => <button className="review-entry" key={entry.kind + entry.id}
        onClick={() => { setSelected(entry); setMessage(""); }}>
        <strong>{entry.title}</strong><span>{labels[entry.kind]} · {entry.review_status.replaceAll("_", " ")}</span>
      </button>)}</div>}
    <div className="review-pagination"><button className="button quiet" disabled={page <= 1} onClick={() => { setPage(page - 1); setSelected(null); }}>Previous</button>
      <span>Page {page} · {total} records</span><button className="button quiet" disabled={page * 30 >= total}
        onClick={() => { setPage(page + 1); setSelected(null); }}>Next</button></div>
    </>}
    {selected && <div className="detail-editor">
      <div className="panel-heading"><h2>{selected.title}</h2><button className="button quiet" onClick={() => setSelected(null)}>Close</button></div>
      {detailLoading ? <p role="status">Loading evidence and history…</p> : detail && <>
        <p>{labels[detail.kind]} · {detail.review_status.replaceAll("_", " ")}</p>
        <h3>Evidence and provenance</h3>
        {detail.source && <p>Linked source <EvidenceValue value={detail.source.url} /> · {detail.source.name}</p>}
        <div className="review-evidence"><EvidenceValue value={detail.evidence} /></div>
        {detail.review_status !== "approved" && !editing && <button className="button quiet" onClick={() => void openEditor()}>Edit evidence</button>}
        {editing && <form className="stack" onSubmit={submitEvidence}>
          {detail.kind !== "industry" && <label>Linked source<select value={sourceId} onChange={(e) => setSourceId(e.target.value)}>
            <option value="">No linked source</option>{sources.map((source) => <option key={source.id} value={source.id}>{source.name}</option>)}
          </select></label>}
          {detail.kind === "knowledge" ? <>
            <label>Source locator<input value={locator} onChange={(e) => setLocator(e.target.value)} maxLength={500} /></label>
            <label>Evidence classification<select value={classification} onChange={(e) => setClassification(e.target.value)}>
              <option value="">Unclassified</option>{["standard_or_regulation", "technical_fact", "research_finding", "design_pattern", "case_observation", "expert_recommendation", "hypothesis"].map((value) => <option key={value} value={value}>{value}</option>)}
            </select></label>
          </> : <>
            {detail.kind === "technology" && <label>Official documentation URL<input type="url" value={officialUrl} onChange={(e) => setOfficialUrl(e.target.value)} /></label>}
            <label>Structured evidence (JSON)<textarea rows={10} value={evidenceText} onChange={(e) => setEvidenceText(e.target.value)} /></label>
          </>}
          <label>Edit rationale<textarea required minLength={8} maxLength={4000} value={editNote} onChange={(e) => setEditNote(e.target.value)} /></label>
          <div className="review-actions"><button className="button primary" disabled={busy}>Save evidence</button>
            <button type="button" className="button quiet" onClick={() => setEditing(false)}>Cancel</button></div>
        </form>}
        <h3>Review history</h3>
        {history.length ? <ol>{history.map((item) => <li key={item.id}>{item.previous_status} → {item.new_status} · {item.actor} · {item.created_at}<p>{item.note || "No note recorded"}</p></li>)}</ol> : <p>No previous reviews.</p>}
        <form className="stack" onSubmit={submit}>
          <label>Review rationale<textarea required minLength={8} maxLength={4000} value={note} onChange={(e) => setNote(e.target.value)} /></label>
          {actions.includes("approved") && <fieldset><legend>Approval checks</legend>{checks.map(([key, label]) =>
            <label className="review-check" key={key}><input type="checkbox" checked={Boolean(confirmed[key])}
              onChange={(e) => setConfirmed({ ...confirmed, [key]: e.target.checked })} />{label}</label>)}</fieldset>}
          <div className="review-actions">{actions.map((action) => <button className="button quiet" key={action} type="submit" value={action}
            disabled={busy || (action === "approved" && !checks.every(([key]) => confirmed[key]))}>{action.replaceAll("_", " ")}</button>)}</div>
        </form>
      </>}
    </div>}
  </section>;
}
