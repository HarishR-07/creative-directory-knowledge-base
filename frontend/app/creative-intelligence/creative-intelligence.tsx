"use client";

import { useEffect, useState } from "react";
import type { CSSProperties, FormEvent } from "react";
import styles from "./creative-intelligence.module.css";

type Candidate = { record_id: string; review_status: string; payload: { name: string; summary: string; intended_use: string[]; attributes: Record<string, unknown>;
  provenance: { limitations: string[]; confidence: string; sources: { url: string; locator: string }[] } };
  score?: { dimension: string; matched: string[]; unknown: boolean }[];
  evidence: { id: string; path: string; basis: string; confidence: string; sources: { url: string; locator: string }[] }[] };
type Decision = { status: string; approach: string; selected: Candidate | null; alternatives: Candidate[];
  reasons: string[]; accessibility: string[]; performance: string[]; responsive: string[];
  limitations: string[]; alternative_text?: string };
type Result = { status: string; visual: { status: string; selected: { name: string } | null; conflicts: string[]; missing: string[] };
  motion: Decision; interaction: Decision; spatial_storytelling: Decision; composition: Decision;
  checks: { rule: string; state: string; explanation: string }[]; conflicts: string[] };

function Evidence({ candidate }: { candidate: Candidate }) {
  const sources = candidate.evidence.flatMap(item => item.sources);
  return <details className={styles.evidence}><summary>Evidence · {candidate.payload.name}</summary>
    <p>{candidate.payload.summary}</p><p>Review status: {candidate.review_status} · Confidence: {candidate.payload.provenance.confidence}</p>
    <ul>{candidate.evidence.map(item => <li key={item.id}>{item.path.replaceAll("_", " ")} · {item.basis.replaceAll("_", " ")}</li>)}</ul>
    {!!candidate.score?.length && <><h4>Context matches</h4><ul>{candidate.score.map(part =>
      <li key={part.dimension}>{part.dimension} · {part.unknown ? "Unknown" : part.matched.join(", ") || "No match"}</li>)}</ul></>}
    <ul>{sources.map((source, i) => <li key={`${source.url}-${i}`}><a href={source.url} target="_blank" rel="noreferrer">{source.locator}</a></li>)}</ul>
    <ul>{candidate.payload.provenance.limitations.map((item, i) => <li key={i}>{item}</li>)}</ul>
  </details>;
}

function DecisionPanel({ title, decision }: { title: string; decision: Decision }) {
  const attrs = decision.selected?.payload.attributes ?? {};
  const duration = Number(attrs.duration_ms ?? 180);
  const easing = String(attrs.easing ?? "ease-out");
  const [active, setActive] = useState(false);
  const [state, setState] = useState("initial");
  const transitions = Array.isArray(attrs.transitions) ? attrs.transitions as { from_state: string; action: string;
    to_state: string; feedback: string }[] : [];
  const spatial = title === "3D storytelling";
  const motion = title === "Motion";
  const contractFields = ["category", "purpose", "trigger", "duration_ms", "easing", "direction", "repetition",
    "user_intent", "states", "journey_role", "use_case", "presentation", "communication_value",
    "model_complexity", "loading_strategy", "fallback", "two_d_alternative", "text_equivalent",
    "reduced_motion_alternative"]
    .filter(key => attrs[key] !== undefined && attrs[key] !== null);
  const beats = Array.isArray(attrs.beats) ? attrs.beats as { phase: string; intent: string; motion_intensity: string }[] : [];
  return <section className={styles.panel}>
    <header><p className={styles.eyebrow}>{title}</p><h2>{decision.approach.replaceAll("_", " ")}</h2>
      <span className={styles.status}>{decision.status.replaceAll("_", " ")}</span></header>
    <ul>{decision.reasons.map((reason, i) => <li key={i}>{reason}</li>)}</ul>
    {!decision.selected && <p>No approved recommendation selected for this domain.</p>}
    {decision.alternative_text && <p><strong>2D alternative:</strong> {decision.alternative_text}</p>}
    {decision.selected && <><h3>{decision.selected.payload.name}</h3><p>{decision.selected.payload.summary}</p>
      <p>Suitable for: {decision.selected.payload.intended_use.join(", ") || "No narrower context declared"}</p>
      {!!contractFields.length && <dl className={styles.contract}>{contractFields.map(key => <div key={key}>
        <dt>{key.replaceAll("_", " ")}</dt><dd>{String(attrs[key])}</dd></div>)}</dl>}
      {motion && <div className={styles.preview}><button type="button" onClick={() => setActive(!active)}
        className={active ? styles.motionActive : ""} style={{ "--duration": `${duration}ms`, "--easing": easing } as CSSProperties}>
        {active ? "Action confirmed" : "Try the contract preview"}</button><small>Illustrative CSS preview from the selected contract · {duration} ms · {easing}</small></div>}
      {title === "Interaction" && <div className={styles.preview}><p>Current state: <strong>{state}</strong></p>
        <div className={styles.actions}>{transitions.filter(t => t.from_state === state).map(t => <button type="button" key={t.action}
          onClick={() => setState(t.to_state)}>{t.action.replaceAll("_", " ")}</button>)}</div>
        <p role="status">{transitions.filter(t => t.to_state === state).map(t => t.feedback).join(" ") || "Choose an available action."}</p>
      </div>}
      {spatial && <div className={styles.spatial} role="img" aria-label={decision.alternative_text || "Static spatial storytelling concept"}>
        <span aria-hidden="true">Spatial concept · no 3D renderer loaded</span></div>}
      {beats.length > 0 && <ol className={styles.beats}>{beats.map((beat, i) => <li key={`${beat.phase}-${i}`}>
        <strong>{beat.phase.replaceAll("_", " ")}</strong> · {beat.intent} <small>Motion: {beat.motion_intensity}</small></li>)}</ol>}
      <Evidence candidate={decision.selected} />
    </>}
    <div className={styles.columns}><div><h3>Accessibility</h3><ul>{decision.accessibility.map((item, i) => <li key={i}>{item}</li>)}</ul></div>
      <div><h3>Performance</h3><ul>{decision.performance.map((item, i) => <li key={i}>{item}</li>)}</ul></div>
      <div><h3>Responsive behavior</h3><ul>{decision.responsive.map((item, i) => <li key={i}>{item}</li>)}</ul></div></div>
    {!!decision.limitations.length && <details><summary>Limitations</summary><ul>{decision.limitations.map((item, i) => <li key={i}>{item}</li>)}</ul></details>}
  </section>;
}

export default function CreativeIntelligence() {
  const [category, setCategory] = useState("saas");
  const [purpose, setPurpose] = useState("product");
  const [audience, setAudience] = useState("product teams");
  const [personality, setPersonality] = useState("professional");
  const [description, setDescription] = useState("A product platform for distributed teams");
  const [conversion, setConversion] = useState("Start a trial");
  const [density, setDensity] = useState("medium");
  const [device, setDevice] = useState("desktop");
  const [budget, setBudget] = useState("standard");
  const [reducedMotion, setReducedMotion] = useState(false);
  const [supports3d, setSupports3d] = useState(false);
  const [result, setResult] = useState<Result | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const preference = window.matchMedia("(prefers-reduced-motion: reduce)");
    setReducedMotion(preference.matches);
    const update = (event: MediaQueryListEvent) => setReducedMotion(event.matches);
    preference.addEventListener("change", update);
    return () => preference.removeEventListener("change", update);
  }, []);

  async function evaluate(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(""); setResult(null);
    const context = { business_category: category, business_description: description, purpose,
      audience: [audience], personality: [personality], primary_conversion: conversion,
      content_density: density, product_complexity: "medium" };
    const payload = { visual: { context, primary_conversion: conversion, content_density: density,
      product_complexity: "medium", component_types: ["button"],
      capabilities: { supported: ["colour-tokens", "art-direction", "component-patterns", "grid-layout",
        "responsive-layout", "collapsible-navigation"] },
      typography: { context: { usage: { commercial: true }, required_scripts: ["Latn"], required_languages: ["en"] },
        capabilities: { formats: ["woff2"], weights: [400], variable_fonts: true, scripts: ["Latn"],
          fluid_sizes: true, breakpoints: true, token_output: true, css_properties: true, generic_fallbacks: true,
          script_fallbacks: true, relative_units: true, text_resize: true, spacing_overrides: true },
        evaluation: { deployment: "self_hosted" } } },
      experience: { context, reduced_motion: reducedMotion, target_device: device, performance_budget: budget,
        capabilities: { supported: supports3d ? ["interactive-3d"] : [] },
        interaction_needs: ["form", "navigation"] } };
    try {
      const response = await fetch("/api/proxy/creative/experience", { method: "POST",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
      if (!response.ok) { setError(response.status === 401 ? "Sign in on the dashboard to use creative intelligence." :
        `Request failed (${response.status}). Check the brief and backend connection.`); return; }
      setResult(await response.json() as Result);
    } catch { setError("The creative intelligence service could not be reached."); }
    finally { setBusy(false); }
  }

  return <main className={styles.root}>
    <header className={styles.pageHeader}><a href="/">← Dashboard</a><h1>Motion, interaction &amp; storytelling</h1>
      <p>Review approved, evidence-linked recommendations in the context of an M18/M19 visual direction.</p></header>
    <form className={styles.form} onSubmit={evaluate}>
      <label>Business category<input value={category} onChange={e => setCategory(e.target.value)} required /></label>
      <label>Website purpose<input value={purpose} onChange={e => setPurpose(e.target.value)} required /></label>
      <label>Audience<input value={audience} onChange={e => setAudience(e.target.value)} required /></label>
      <label>Brand personality<input value={personality} onChange={e => setPersonality(e.target.value)} required /></label>
      <label>Business description<input value={description} onChange={e => setDescription(e.target.value)} required /></label>
      <label>Primary conversion<input value={conversion} onChange={e => setConversion(e.target.value)} required /></label>
      <label>Content density<select value={density} onChange={e => setDensity(e.target.value)}>
        <option>low</option><option>medium</option><option>high</option></select></label>
      <label>Target device<select value={device} onChange={e => setDevice(e.target.value)}>
        <option>desktop</option><option>tablet</option><option>mobile</option></select></label>
      <label>Performance budget<select value={budget} onChange={e => setBudget(e.target.value)}>
        <option>constrained</option><option>standard</option><option>generous</option></select></label>
      <label className={styles.check}><input type="checkbox" checked={reducedMotion} onChange={e => setReducedMotion(e.target.checked)} />
        Reduced motion requested</label>
      <label className={styles.check}><input type="checkbox" checked={supports3d} onChange={e => setSupports3d(e.target.checked)} />
        Interactive 3D rendering is supported</label>
      <button disabled={busy} type="submit">{busy ? "Evaluating…" : "Evaluate creative direction"}</button>
    </form>
    {error && <p role="alert">{error}</p>}
    {!result && !error && <p role="status">Recommendations require approved records in the local knowledge base.</p>}
    {result && <><section className={styles.summary} aria-live="polite"><h2>{result.status.replaceAll("_", " ")}</h2>
      <p>M18/M19 direction: {result.visual.status.replaceAll("_", " ")}{result.visual.selected ? ` · ${result.visual.selected.name}` : ""}</p>
      {!!result.visual.missing.length && <p>Missing: {result.visual.missing.join(", ")}</p>}
      {!!result.conflicts.length && <ul>{result.conflicts.map((item, i) => <li key={i}>{item}</li>)}</ul>}
      <details><summary>Cross-domain consistency checks</summary><ul>{result.checks.map((check, i) =>
        <li key={i}>{check.rule} · {check.state} — {check.explanation}</li>)}</ul></details>
    </section>
    <div className={styles.grid}><DecisionPanel title="Motion" decision={result.motion} />
      <DecisionPanel title="Interaction" decision={result.interaction} />
      <DecisionPanel title="3D storytelling" decision={result.spatial_storytelling} />
      <DecisionPanel title="Experience composition" decision={result.composition} /></div>
    </>}
    <p className={styles.footer}><a href="/visual-preview">Open visual direction preview</a> · <a href="/typography-preview">Open typography preview</a></p>
  </main>;
}
