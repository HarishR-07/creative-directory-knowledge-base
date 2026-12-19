"use client";

import { useState } from "react";
import styles from "./visual-preview.module.css";

type Profile = { label: string; width: number };
const profiles: Profile[] = [{ label: "Desktop", width: 1440 }, { label: "Tablet", width: 768 }, { label: "Mobile", width: 390 }];
type Evidence = { id: string; path: string; basis: string; confidence: string; sources: { url: string; locator: string }[] };
type Candidate<A> = { record_id: string; payload: { name: string; summary: string; attributes: A;
  provenance: { limitations: string[]; confidence: string }; rights: { state: string; restrictions: string[] } };
  evidence: Evidence[]; limitations: string[] };
type Palette = { swatches: { id: string; value: string }[]; themes: { mode: string; roles: Record<string, string> }[] };
type Step = { min_width: number; columns: number; gap_px: number; navigation: string; image_placement: string;
  placements: { slot: string; span: number }[]; reading_order: string[]; max_width_px: number | null };
type Layout = { family: string; steps: Step[]; guidance: string[] };
type Art = { categories: string[]; lighting: string; perspective: string; depth: string; colour_treatment: string;
  background: string; sequencing: string[]; exclusions: string[] };
type Component = { component_type: string; treatment: string; semantic_purpose: string; responsive_rules: string[];
  accessibility: string[]; slots: { name: string; purpose: string }[] };
type Role = { key: string; font: { family_name: string; licensing: { state: string } }; interpolation: string; fallback: string;
  points: { width_px: number; size_px: number; line_height: number; tracking_em: number; measure_ch: number | null }[] };
type Direction = { id: string; name: string; palette: Candidate<Palette>; layout: Candidate<Layout>;
  composition: Candidate<{ balance: string; alignment: string; rhythm: string; grouping: string[] }> | null;
  spacing: Candidate<{ tokens: { name: string; px: number }[] }> | null;
  hierarchy: Candidate<{ priority: string[]; guidance: string[] }> | null;
  art_direction: Candidate<Art>; components: Candidate<Component>[]; image: { payload: { name: string; rights: { state: string } } } | null;
  typography: { decision: { system: { roles: Role[]; limitations: string[];
    explanations: { text: string; classification: string }[];
    evidence: { id: string; statement: string; classification: string }[] } | null } };
  checks: { rule: string; state: string; basis: string; explanation: string }[];
  ranking: { dimension: string; points: number; maximum: number; explanation: string }[];
  tradeoffs: string[]; limitations: string[] };
type Result = { status: string; capability_state: string; selected: Direction | null; alternatives: Direction[];
  missing: string[]; conflicts: string[]; typography_status: string | null };

function pointAt(role: Role, width: number) {
  const points = role.points;
  if (!points.length) return null;
  if (width <= points[0].width_px) return points[0];
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1], b = points[i];
    if (width < b.width_px) {
      if (role.interpolation === "step") return a;
      const t = (width - a.width_px) / (b.width_px - a.width_px);
      return { ...a, size_px: a.size_px + t * (b.size_px - a.size_px),
        line_height: a.line_height + t * (b.line_height - a.line_height),
        tracking_em: a.tracking_em + t * (b.tracking_em - a.tracking_em) };
    }
  }
  return points[points.length - 1];
}

function EvidencePanel({ candidate }: { candidate: Candidate<unknown> }) {
  return <details className={styles.evidence}><summary>Evidence and limitations · {candidate.payload.name}</summary>
    <p>{candidate.payload.summary}</p><p>Confidence: {candidate.payload.provenance.confidence} · Rights: {candidate.payload.rights.state}</p>
    <ul>{candidate.evidence.map(e => <li key={e.id}>{e.path} · {e.basis} · {e.confidence}
      <ul>{e.sources.map(s => <li key={s.url + s.locator}><a href={s.url} target="_blank" rel="noreferrer">{s.locator}</a></li>)}</ul>
    </li>)}</ul><ul>{[...candidate.payload.provenance.limitations, ...candidate.limitations,
      ...candidate.payload.rights.restrictions].map((s, i) => <li key={i}>{s}</li>)}</ul>
  </details>;
}

export default function VisualPreview() {
  const [category, setCategory] = useState("education");
  const [purpose, setPurpose] = useState("editorial");
  const [audience, setAudience] = useState("readers");
  const [personality, setPersonality] = useState("calm");
  const [description, setDescription] = useState("Community learning library");
  const [conversion, setConversion] = useState("Request information");
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const [profile, setProfile] = useState(0);
  const [choice, setChoice] = useState(0);
  const [domain, setDomain] = useState("direction");
  const [result, setResult] = useState<Result | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const directions = result?.selected ? [result.selected, ...result.alternatives] : [];
  const direction = directions[choice];
  const width = profiles[profile].width;
  const step = direction?.layout.payload.attributes.steps.filter(s => s.min_width <= width).at(-1);
  const palette = direction?.palette.payload.attributes;
  const activeTheme = palette?.themes.find(t => t.mode === theme);
  const swatches = Object.fromEntries((palette?.swatches ?? []).map(s => [s.id, s.value]));
  const tokens = Object.fromEntries(Object.entries(activeTheme?.roles ?? {}).map(([role, id]) => [role, swatches[id]]));
  const roles = direction?.typography.decision.system?.roles ?? [];
  const background = tokens.background ?? "#ffffff", foreground = tokens.text ?? "#111111";

  async function evaluate(event: React.FormEvent) {
    event.preventDefault(); setBusy(true); setError(""); setResult(null); setChoice(0);
    try {
      const response = await fetch("/api/proxy/visual/directions", { method: "POST",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify({
          context: { business_category: category, business_description: description || null, purpose,
            audience: audience ? [audience] : [], personality: personality ? [personality] : [] },
          primary_conversion: conversion || null, theme, component_types: ["button"],
          capabilities: { supported: ["colour-tokens", "art-direction", "component-patterns", "grid-layout",
            "responsive-layout", "collapsible-navigation"] },
          typography: { context: { usage: { commercial: true }, required_scripts: ["Latn"], required_languages: ["en"] },
            capabilities: { formats: ["woff2"], weights: [400], variable_fonts: true, scripts: ["Latn"],
              fluid_sizes: true, breakpoints: true, token_output: true, css_properties: true, generic_fallbacks: true,
              script_fallbacks: true, relative_units: true, text_resize: true, spacing_overrides: true },
            evaluation: { deployment: "self_hosted" } }
        }) });
      if (!response.ok) {
        setError(response.status === 401 ? "Sign in on the dashboard to use visual intelligence." :
          `Request failed (${response.status}). Check the brief and backend connection.`); return;
      }
      setResult(await response.json() as Result);
    } catch { setError("The visual intelligence service could not be reached."); }
    finally { setBusy(false); }
  }

  const samples: Record<string, string> = { display: "Design direction", h1: "A clear hierarchy", h2: "Supporting information",
    h3: "Section heading", body: "This sample demonstrates the selected scale using a generic font.",
    navigation: "Overview · Details · Contact", button: "Request information", numbers: "0123456789" };
  return <div className={styles.root}>
    <header><a href="/">← Dashboard</a><h1>Visual intelligence preview</h1>
      <p>Inspect approved design knowledge and responsive specifications. This is a schematic preview.</p></header>
    <form className={styles.form} onSubmit={evaluate}>
      <label>Business category<input value={category} required onChange={e => setCategory(e.target.value)} /></label>
      <label>Website purpose<input value={purpose} required onChange={e => setPurpose(e.target.value)} /></label>
      <label>Audience<input value={audience} onChange={e => setAudience(e.target.value)} /></label>
      <label>Personality<input value={personality} onChange={e => setPersonality(e.target.value)} /></label>
      <label>Business description<input required value={description} onChange={e => setDescription(e.target.value)} /></label>
      <label>Primary conversion<input value={conversion} onChange={e => setConversion(e.target.value)} /></label>
      <label>Theme<select value={theme} onChange={e => { setTheme(e.target.value as "light" | "dark"); setResult(null); }}>
        <option value="light">Light</option><option value="dark">Dark</option></select></label>
      <button disabled={busy} type="submit">{busy ? "Evaluating…" : "Evaluate brief"}</button>
    </form>
    {error && <p role="alert">{error}</p>}
    {!result && !error && <p role="status">Evaluate a brief to inspect the returned direction. Sign in on the dashboard first.</p>}
    {result && !direction && <section role="status"><h2>{result.status.replaceAll("_", " ")}</h2>
      <p>Capability state: {result.capability_state}</p><ul>{[...result.missing, ...result.conflicts].map((s, i) => <li key={i}>{s}</li>)}</ul>
    </section>}
    {direction && <>
      <div className={styles.controls}>
        <label>Direction<select value={choice} onChange={e => setChoice(Number(e.target.value))}>
          {directions.map((d, i) => <option key={d.id} value={i}>{i === 0 ? "Selected" : "Alternative"} · {d.name}</option>)}</select></label>
        <label>Inspection<select value={domain} onChange={e => setDomain(e.target.value)}>
          {["direction", "colour", "typography", "layout", "art", "components"].map(d => <option key={d}>{d}</option>)}</select></label>
        <div className={styles.buttons} aria-label="Viewport">{profiles.map((p, i) =>
          <button key={p.label} type="button" aria-pressed={profile === i} onClick={() => setProfile(i)}>{p.label}</button>)}</div>
      </div>
      <h2>{direction.name}</h2><p>Viewport {width}px · Generic type fallback · No licensed assets loaded</p>
      {(domain === "direction" || domain === "layout") && step &&
        <section><h3>Responsive layout</h3><p>{direction.layout.payload.attributes.family} · {step.columns} columns ·
          {" "}{step.gap_px}px gap · Navigation {step.navigation} · Image {step.image_placement}</p>
          <div className={styles.canvas} style={{ maxWidth: width, background, color: foreground }}>
            <div className={styles.grid} style={{ gridTemplateColumns: `repeat(${step.columns}, minmax(0, 1fr))`,
              gap: step.gap_px, maxWidth: step.max_width_px ?? undefined }}>
              {step.reading_order.map(slot => <div key={slot} className={styles.slot}
                style={{ gridColumn: `span ${step.placements.find(p => p.slot === slot)?.span ?? 1}` }}>{slot}</div>)}
            </div>
          </div><EvidencePanel candidate={direction.layout} />
          {direction.composition && <><h4>Composition</h4><p>{direction.composition.payload.attributes.alignment} ·
            {" "}{direction.composition.payload.attributes.balance} · {direction.composition.payload.attributes.rhythm}</p>
            <p>{direction.composition.payload.attributes.grouping.join(", ")}</p><EvidencePanel candidate={direction.composition} /></>}
          {direction.spacing && <><h4>Spacing</h4><p>{direction.spacing.payload.attributes.tokens.map(t => `${t.name}: ${t.px}px`).join(" · ")}</p>
            <EvidencePanel candidate={direction.spacing} /></>}
          {direction.hierarchy && <><h4>Reading priority</h4><p>{direction.hierarchy.payload.attributes.priority.join(" → ")}</p>
            <EvidencePanel candidate={direction.hierarchy} /></>}</section>}
      {(domain === "direction" || domain === "colour") && <section><h3>Semantic colours</h3>
        {activeTheme ? <div className={styles.swatches}>{Object.entries(tokens).map(([role, value]) =>
          <div key={role}><span style={{ background: value }} className={styles.chip} /><strong>{role}</strong> {value}</div>)}</div>
          : <p role="alert">The selected theme is unavailable.</p>}<EvidencePanel candidate={direction.palette} /></section>}
      {(domain === "direction" || domain === "typography") && <section><h3>Typography hierarchy</h3>
        <p>Sizes reflect the M18 system at {width}px. Typeface rendering uses a generic fallback.</p>
        {roles.map(role => { const point = pointAt(role, width); return <div className={styles.role} key={role.key}>
          <small>{role.key} · {role.font.family_name} · {point?.size_px.toFixed(1)}px</small>
          {point && <div style={{ fontSize: point.size_px, lineHeight: point.line_height, letterSpacing: `${point.tracking_em}em`,
            fontFamily: role.fallback }}>{samples[role.key] ?? role.key}</div>}</div>; })}
        <details><summary>Typography evidence and limitations</summary>
          <ul>{direction.typography.decision.system?.explanations.map((e, i) =>
            <li key={i}>{e.classification} · {e.text}</li>)}</ul>
          <ul>{direction.typography.decision.system?.evidence.map(e =>
            <li key={e.id}>{e.classification} · {e.statement}</li>)}</ul>
          <ul>{direction.typography.decision.system?.limitations.map((s, i) => <li key={i}>{s}</li>)}</ul>
        </details></section>}
      {(domain === "direction" || domain === "art") && <section><h3>Art direction</h3>
        <div className={styles.placeholder}>Treatment specification · No image rendered</div>
        <p>{direction.art_direction.payload.attributes.categories.join(", ")} · {direction.art_direction.payload.attributes.lighting} ·
          {" "}{direction.art_direction.payload.attributes.perspective} · {direction.art_direction.payload.attributes.depth}</p>
        <p>{direction.art_direction.payload.attributes.colour_treatment} · {direction.art_direction.payload.attributes.background}</p>
        <ul>{direction.art_direction.payload.attributes.sequencing.map(s => <li key={s}>{s}</li>)}</ul>
        <EvidencePanel candidate={direction.art_direction} /></section>}
      {(domain === "direction" || domain === "components") && <section><h3>Component patterns</h3>
        {direction.components.map(c => <article key={c.record_id}><h4>{c.payload.name}</h4>
          <p>{c.payload.attributes.component_type} · {c.payload.attributes.treatment} · {c.payload.attributes.semantic_purpose}</p>
          <ul>{[...c.payload.attributes.responsive_rules, ...c.payload.attributes.accessibility].map((s, i) => <li key={i}>{s}</li>)}</ul>
          <EvidencePanel candidate={c} /></article>)}</section>}
      {domain === "direction" && <section><h3>Checks and tradeoffs</h3>
        <ul>{direction.checks.map((c, i) => <li key={i}>{c.rule} · {c.state} · {c.basis} — {c.explanation}</li>)}</ul>
        <ul>{[...direction.tradeoffs, ...direction.limitations].map((s, i) => <li key={i}>{s}</li>)}</ul>
        {direction.image && <p>Image reference: {direction.image.payload.name} · {direction.image.payload.rights.state}. Asset not rendered.</p>}
      </section>}
      {!!result?.conflicts.length && <details><summary>Excluded combinations</summary><ul>{result.conflicts.map(c => <li key={c}>{c}</li>)}</ul></details>}
    </>}
    <p><a href="/typography-preview">Open typography preview</a></p>
  </div>;
}
