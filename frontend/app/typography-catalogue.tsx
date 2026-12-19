"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";

type Kind = "font_family" | "classification" | "pairing" | "role" | "system";
type Entry = { id: string; title: string; kind: Kind; review_status: string; summary: string; code?: string };
type Source = { key: string; url: string; locator: string; source_kind: string };
type Asset = { key: string; asset_reference: string; kind: string; format: string; weights: number[]; styles: string[]; axes: { tag: string; minimum: number; maximum: number }[] };
type Payload = {
  kind: Kind; canonical_name?: string; classifications?: string[]; intended_usage?: string[];
  family_coverage?: { script: string; subset: string | null; coverage: string }[];
  assets?: Asset[]; characteristics?: { dimension: string; value: string; basis: string }[];
  licensing?: Record<string, { state: string } | unknown>;
  preview?: { heading: string; body: string; navigation: string; button: string; numbers: string };
  primary?: { family_id: string; roles: string[] }; secondary?: { family_id: string; roles: string[] };
  compatibility_rationale?: string; contrast_characteristics?: string[]; suitable_contexts?: string[];
  judgment_basis?: string; style?: unknown; roles?: unknown[]; scale?: string; usage_notes?: string[];
  accessibility_notes?: string[]; provenance: { sources: Source[]; limitations: string[]; claims: { field_path: string; basis: string }[] };
  [key: string]: unknown;
};
type Detail = Entry & { payload: Payload };
type Page = { items: Entry[]; total: number };
type ReviewTarget = Pick<Entry, "id" | "title" | "review_status">;
const labels: Record<Kind, string> = { font_family: "Font family", classification: "Classification", pairing: "Pairing", role: "Role", system: "Scale system" };

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch("/api/proxy/" + path, { ...init, cache: "no-store" });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : `Request failed (${response.status})`);
  return data as T;
}
function sourceUrl(value: string) {
  try { const u = new URL(value); return ["https:", "http:"].includes(u.protocol) ? u.href : undefined; }
  catch { return undefined; }
}
function format(value: string) { return value.replaceAll("_", " ").replaceAll("-", " "); }

export default function TypographyCatalogue({ onReview }: { onReview: (entry: ReviewTarget) => void }) {
  const [query, setQuery] = useState("");
  const [kind, setKind] = useState("");
  const [classification, setClassification] = useState("");
  const [script, setScript] = useState("");
  const [variable, setVariable] = useState("");
  const [permission, setPermission] = useState("");
  const [permissionState, setPermissionState] = useState("verified_permitted");
  const [page, setPage] = useState(1);
  const [items, setItems] = useState<Entry[]>([]);
  const [total, setTotal] = useState(0);
  const [selected, setSelected] = useState<string | null>(null);
  const [detail, setDetail] = useState<Detail | null>(null);
  const detailPanel = useRef<HTMLElement>(null);
  const [families, setFamilies] = useState<Record<string, string>>({});
  const [classifications, setClassifications] = useState<{ code: string; label: string }[]>([]);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(true);
  const [revision, setRevision] = useState(0);
  const [legacy, setLegacy] = useState<Record<string, unknown>[]>([]);
  useEffect(() => {
    let active = true;
    const params = new URLSearchParams({ page_size: "30", page: String(page) });
    if (permission) params.set("permission_state", permissionState);
    for (const [key, value] of Object.entries({ q: query, kind, classification, script, variable, permission })) if (value) params.set(key, value);
    setLoading(true); setError("");
    request<Page>("typography?" + params).then(p => { if (active) { setItems(p.items); setTotal(p.total); } })
      .catch(e => { if (active) setError(e.message); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [query, kind, classification, script, variable, permission, permissionState, page, revision]);
  useEffect(() => {
    let active = true;
    setDetail(null);
    if (selected) request<Detail>("typography/" + selected).then(d => { if (active) setDetail(d); })
      .catch(e => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [selected, revision]);
  useEffect(() => {
    if (detail) detailPanel.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [detail]);
  useEffect(() => {
    let active = true;
    request<Page>("typography?kind=font_family&page_size=100").then(p => {
      if (active) setFamilies(Object.fromEntries(p.items.map(x => [x.id, x.title])));
    }).catch(() => {});
    request<Page>("typography?kind=classification&page_size=100").then(p => {
      if (active) setClassifications(p.items.filter(x => x.code).map(x => ({ code: String(x.code), label: x.title })));
    }).catch(() => {});
    request<Record<string, unknown>[]>("dashboard/catalogue?collection=typography").then(p => { if (active) setLegacy(p); }).catch(() => {});
    return () => { active = false; };
  }, [revision]);
  async function exportData() {
    try {
      const data = await request<unknown>("typography/export");
      const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
      const link = document.createElement("a"); link.href = url; link.download = "typography-catalogue.v1.json"; link.click(); URL.revokeObjectURL(url);
    } catch (e) { setError((e as Error).message); }
  }
  async function importFile(file?: File) {
    if (!file) return;
    try {
      if (file.size > 2_000_000) throw new Error("File exceeds the 2 MB limit");
      const body: unknown = JSON.parse(await file.text());
      const result = await request<{ created: string[]; unchanged: string[] }>("typography/import", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
      });
      setMessage(`Created ${result.created.length} pending records. ${result.unchanged.length} unchanged.`); setRevision(v => v + 1);
    } catch (e) { setError((e as Error).message); }
  }
  const p = detail?.payload;
  return <div className="typography-catalogue">
    <section className="panel">
      <div className="panel-heading"><div><h2>Typography catalogue</h2><p>Browse sourced families and editorial proposals.</p></div>
        <div><Link href="/typography-preview">Open typography preview</Link>{" · "}
          <Link href="/visual-preview">Open visual intelligence preview</Link></div></div>
      <div className="type-filters" onChange={() => setPage(1)}>
        <label>Search<input value={query} onChange={e => setQuery(e.target.value)} placeholder="Family, role or keyword" /></label>
        <label>Record type<select value={kind} onChange={e => setKind(e.target.value)}><option value="">All types</option>{Object.entries(labels).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
        <label>Classification<select value={classification} onChange={e => setClassification(e.target.value)}><option value="">All classifications</option>{classifications.map(v => <option key={v.code} value={v.code}>{v.label}</option>)}</select></label>
        <label>Family script<select value={script} onChange={e => setScript(e.target.value)}><option value="">All scripts</option>{["Latn", "Taml", "Deva", "Cyrl", "Grek"].map(v => <option key={v}>{v}</option>)}</select></label>
        <label>Font capability<select value={variable} onChange={e => setVariable(e.target.value)}><option value="">All assets</option><option value="true">Variable</option><option value="false">Static</option></select></label>
        <label>License permission<select value={permission} onChange={e => setPermission(e.target.value)}><option value="">Any permission</option>{["website", "commercial_website", "self_hosting", "redistribution", "modification"].map(v => <option key={v} value={v}>{format(v)}</option>)}</select></label>
        {permission && <label>Permission state<select value={permissionState} onChange={e => setPermissionState(e.target.value)}>{["verified_permitted", "verified_restricted", "unknown"].map(v => <option key={v} value={v}>{format(v)}</option>)}</select></label>}
      </div>
      <p className="fine-print">Family script coverage is recorded separately from individual asset coverage.</p>
      {error && <p className="review-error" role="alert">{error}</p>}{message && <p role="status">{message}</p>}
      <p className="fine-print" role="status">{loading ? "Loading catalogue…" : `${total} records`}</p>
      <div className="type-grid">{items.map(item => <button className={"type-card" + (selected === item.id ? " chosen" : "")} key={item.id} onClick={() => setSelected(item.id)}>
        <span className="subtle">{labels[item.kind]}</span><strong>{item.title}</strong><span>{item.summary}</span>
        <span className={`badge ${item.review_status}`}>{format(item.review_status)}</span>
      </button>)}</div>
      {!loading && !items.length && <p>No matching records.</p>}
      {total > 30 && <div className="review-pagination"><button className="button quiet" disabled={page <= 1} onClick={() => setPage(p => p - 1)}>Previous</button><span>Page {page}</span><button className="button quiet" disabled={page * 30 >= total} onClick={() => setPage(p => p + 1)}>Next</button></div>}
    </section>
    {selected && <section className="panel type-detail" ref={detailPanel}>
      {!detail || !p ? <p>Loading details…</p> : <>
        <div className="panel-heading"><div><p className="subtle">{labels[detail.kind]}</p><h2>{detail.title}</h2><p>{detail.summary}</p></div><button className="button quiet" onClick={() => setSelected(null)}>Close</button></div>
        <button className="button primary" onClick={() => onReview(detail)}>Open evidence review</button>
        {p.classifications && <p><b>Classification</b> {p.classifications.map(format).join(", ")}</p>}
        {p.intended_usage && <p><b>Suggested usage</b> {p.intended_usage.map(format).join(", ")}</p>}
        {p.family_coverage && <p><b>Family coverage</b> {p.family_coverage.map(c => `${c.script} (${c.subset ?? c.coverage})`).join(", ")}</p>}
        {p.characteristics?.map((c, i) => <p key={i}><b>{format(c.dimension)}</b> {c.value} · {format(c.basis)}</p>)}
        {p.assets && <><h3>Font assets</h3><div className="type-grid">{p.assets.map(a => <article className="type-card" key={a.key}>
          <strong>{a.asset_reference}</strong><span>{a.kind} · {a.format}</span><span>Weights {a.weights.join(", ")} · {a.styles.join(", ")}</span>
          {a.axes.map(axis => <span key={axis.tag}>{axis.tag} {axis.minimum}–{axis.maximum}</span>)}
        </article>)}</div></>}
        {p.licensing && <><h3>Permissions</h3>{Object.entries(p.licensing).map(([key, val]) => {
          if (!val || typeof val !== "object" || !("state" in val)) return null;
          return <p key={key}><b>{format(key)}</b> {format(String(val.state))}</p>;
        })}</>}
        {p.preview && <div className="callout"><b>Generic fallback sample</b><p>{p.preview.heading}</p><p>{p.preview.body}</p><p>{p.preview.navigation} · {p.preview.button} · {p.preview.numbers}</p></div>}
        {p.primary && p.secondary && <><h3>Pairing</h3><p>{families[p.primary.family_id] ?? p.primary.family_id} ({p.primary.roles.join(", ")}) + {families[p.secondary.family_id] ?? p.secondary.family_id} ({p.secondary.roles.join(", ")})</p><p>{p.compatibility_rationale}</p><p>{p.contrast_characteristics?.join(" · ")} · {p.judgment_basis && format(p.judgment_basis)}</p></>}
        {(p.style || p.roles || p.scale) && <><h3>Role and scale values</h3><pre>{JSON.stringify({ style: p.style, roles: p.roles, scale: p.scale, usage_notes: p.usage_notes, accessibility_notes: p.accessibility_notes }, null, 2)}</pre></>}
        <h3>Evidence and provenance</h3>
        {p.provenance.sources.map(s => <p key={s.key}><a href={sourceUrl(s.url)} target="_blank" rel="noreferrer">{s.key} ↗</a> · {s.locator} · {format(s.source_kind)}</p>)}
        {p.provenance.claims.map(c => <p className="fine-print" key={c.field_path}>{c.field_path} · {format(c.basis)}</p>)}
        {p.provenance.limitations.map(l => <p key={l}>{l}</p>)}
      </>}
    </section>}
    <section className="panel"><h2>Catalogue transfer</h2><p className="fine-print">Imports create pending records and preserve existing records.</p>
      <div className="type-filters"><button className="button quiet" onClick={exportData}>Export JSON</button>
      <label>Import JSON<input type="file" accept=".json,application/json" onChange={e => void importFile(e.target.files?.[0])} /></label></div>
    </section>
    {legacy.length > 0 && <section className="panel"><details><summary>Existing typography topics ({legacy.length})</summary>
      {legacy.map(row => <article key={String(row.id)}><p><b>{String(row.name)}</b> · {format(String(row.review_status))}</p>
        {typeof row.summary === "string" && <p>{row.summary}</p>}
        {Array.isArray(row.source_urls) && row.source_urls.filter((v): v is string => typeof v === "string").map(url =>
          <p key={url}><a href={sourceUrl(url)} target="_blank" rel="noreferrer">Source ↗</a></p>)}
      </article>)}
    </details></section>}
  </div>;
}
