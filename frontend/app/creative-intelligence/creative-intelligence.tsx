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
type Direction = { direction_id: string; name: string; core_concept: string; intended_perception: string;
  rationale: string; visual_philosophy: string; colour_strategy: string; typography_strategy: string;
  layout_principles: string[]; advantages: string[]; disadvantages: string[]; assumptions: string[];
  unresolved_questions: string[] };
type Directions = { directions: Direction[]; comparison: { recommended_direction_id: string | null;
  recommendation_rationale: string; knowledge_gaps: string[] } };
type Blueprint = { selected_direction: Direction; blueprint: { schema_version: string; executive_summary: Record<string, unknown>;
  visual_strategy: Record<string, unknown>; color_system: { name: string; hex_value: string; role: string; provenance: string }[];
  typography_system: { family: string; role: string; weight: string; usage: string; licensing_status: string }[];
  pages: { name: string; slug: string; purpose: string; sections: { name: string; purpose: string; composition: string;
    mobile_behavior: string; actions: string[] }[] }[]; decisions: { recommendation: string; rationale: string; origin: string }[];
  completeness: { missing_information: string[]; assumptions: string[]; evidence_gaps: string[] } };
  quality_assessment?: { status: string; directly_supported_count: number; limitations: string[] } };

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
  const [directions, setDirections] = useState<Directions | null>(null);
  const [selectedDirectionId, setSelectedDirectionId] = useState("");
  const [blueprint, setBlueprint] = useState<Blueprint | null>(null);
  const [busy, setBusy] = useState(false);
  const [blueprintBusy, setBlueprintBusy] = useState(false);
  const [error, setError] = useState("");
  const [integrationNotice, setIntegrationNotice] = useState("");
  const [blueprintError, setBlueprintError] = useState("");
  const [brandName, setBrandName] = useState("Northstar Product");
  const [requirements, setRequirements] = useState("Clear product navigation and accessible enquiry form");

  function brandBrief() {
    return { name: brandName.trim(), business_description: description.trim(), industry: category.trim(),
      business_model: purpose.trim(), products_services: [description.trim()], target_audience: [audience.trim()],
      brand_personality: personality.split(",").map(value => value.trim()).filter(Boolean),
      objectives: [purpose.trim()], desired_action: conversion.trim(),
      preferences: [personality.trim(), requirements.trim()].filter(Boolean),
      restrictions: [reducedMotion ? "Respect reduced motion preference" : "", supports3d ? "" : "No interactive 3D renderer"].filter(Boolean) };
  }

  useEffect(() => {
    const preference = window.matchMedia("(prefers-reduced-motion: reduce)");
    setReducedMotion(preference.matches);
    const update = (event: MediaQueryListEvent) => setReducedMotion(event.matches);
    preference.addEventListener("change", update);
    return () => preference.removeEventListener("change", update);
  }, []);

  async function evaluate(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(""); setIntegrationNotice(""); setResult(null); setDirections(null); setBlueprint(null);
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
      const [experienceResult, directionResult] = await Promise.allSettled([
        fetch("/api/proxy/creative/experience", { method: "POST",
          headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }),
        fetch("/api/proxy/creative/directions", { method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ brand: brandBrief(), locale: "en" }) }),
      ]);
      if (directionResult.status === "rejected") {
        setError("The design direction service could not be reached."); return;
      }
      const directionResponse = directionResult.value;
      if (!directionResponse.ok) {
        setError(directionResponse.status === 422 ? "Check the required brief fields and try again." :
          `Direction request failed (${directionResponse.status}). Check the backend connection.`); return;
      }
      if (experienceResult.status === "fulfilled" && experienceResult.value.ok) {
        setResult(await experienceResult.value.json() as Result);
      } else if (experienceResult.status === "rejected") {
        setIntegrationNotice("The supplemental evidence panel could not be reached. Brief directions and blueprint generation remain available.");
      } else {
        const status = experienceResult.value.status;
        setIntegrationNotice(status === 401
          ? "The signed-in evidence recommendation panel is unavailable here. Brief directions and blueprint generation are still available."
          : `The supplemental evidence panel returned ${status}. Brief directions remain available.`);
      }
      const options = await directionResponse.json() as Directions;
      if (!Array.isArray(options.directions) || options.directions.length === 0) {
        setError("The service returned no design directions. Add more detail to the brief and try again."); return;
      }
      setDirections(options);
      setSelectedDirectionId(options.comparison.recommended_direction_id ?? options.directions[0].direction_id);
    } catch { setError("The creative intelligence service could not be reached."); }
    finally { setBusy(false); }
  }

  async function generateBlueprint() {
    if (!selectedDirectionId) return;
    setBlueprintBusy(true); setBlueprintError(""); setBlueprint(null);
    try {
      const response = await fetch("/api/proxy/creative/blueprint", { method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ brand: brandBrief(), selected_direction_id: selectedDirectionId,
          additional_instructions: requirements }) });
      if (!response.ok) {
        const failure = await response.json().catch(() => ({}));
        const detail = typeof failure.detail === "string" ? failure.detail :
          typeof failure.detail?.message === "string" ? failure.detail.message : `Request failed (${response.status})`;
        setBlueprintError(detail); return;
      }
      const generated = await response.json() as Blueprint;
      if (generated.selected_direction.direction_id !== selectedDirectionId) {
        setBlueprintError("The generated blueprint did not preserve the selected direction. Please retry.");
        return;
      }
      setBlueprint(generated);
    } catch { setBlueprintError("The blueprint service could not be reached."); }
    finally { setBlueprintBusy(false); }
  }

  function exportBlueprint() {
    if (!blueprint) return;
    const url = URL.createObjectURL(new Blob([JSON.stringify(blueprint, null, 2)], { type: "application/json" }));
    const link = document.createElement("a");
    link.href = url; link.download = "creative-directory-blueprint.v1.json"; link.click();
    URL.revokeObjectURL(url);
  }

  return <main className={styles.root}>
    <header className={styles.pageHeader}><a href="/">← Dashboard</a><h1>Design brief to blueprint</h1>
      <p>Describe a project, compare design directions, generate a structured blueprint and export it for implementation.</p></header>
    <form className={styles.form} onSubmit={evaluate}>
      <label>Brand or project name<input value={brandName} onChange={e => setBrandName(e.target.value)} required maxLength={240} /></label>
      <label>Business category<input value={category} onChange={e => setCategory(e.target.value)} required /></label>
      <label>Website purpose<input value={purpose} onChange={e => setPurpose(e.target.value)} required /></label>
      <label>Audience<input value={audience} onChange={e => setAudience(e.target.value)} required /></label>
      <label>Brand personality<input value={personality} onChange={e => setPersonality(e.target.value)} required /></label>
      <label>Business description<input value={description} onChange={e => setDescription(e.target.value)} required /></label>
      <label>Functional requirements<input value={requirements} onChange={e => setRequirements(e.target.value)} required maxLength={4000} /></label>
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
    {integrationNotice && <p role="status">{integrationNotice}</p>}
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
    {directions && <section className={styles.panel} aria-labelledby="direction-heading">
      <p className={styles.eyebrow}>Choose a direction</p><h2 id="direction-heading">Design directions</h2>
      <p>{directions.comparison.recommendation_rationale}</p>
      <div className={styles.directionGrid}>{directions.directions.map(direction => <label className={styles.directionCard}
        key={direction.direction_id}>
        <span><input type="radio" name="selected-direction" value={direction.direction_id}
          checked={selectedDirectionId === direction.direction_id} onChange={() => { setSelectedDirectionId(direction.direction_id); setBlueprint(null); }} />
          <strong>{direction.name}</strong></span>
        <p>{direction.core_concept}</p><p>{direction.rationale}</p>
        <dl><div><dt>Typography</dt><dd>{direction.typography_strategy}</dd></div>
          <div><dt>Colour</dt><dd>{direction.colour_strategy}</dd></div>
          <div><dt>Layout</dt><dd>{direction.layout_principles.join(" · ")}</dd></div></dl>
        <details><summary>Trade-offs and assumptions</summary><p>{direction.disadvantages.join(" · ")}</p>
          <p>{direction.assumptions.join(" · ")}</p></details>
      </label>)}</div>
      {!!directions.comparison.knowledge_gaps.length && <p><strong>Evidence gaps:</strong> {directions.comparison.knowledge_gaps.join(" · ")}</p>}
      <button type="button" disabled={blueprintBusy || !selectedDirectionId} onClick={generateBlueprint}>
        {blueprintBusy ? "Generating blueprint…" : "Generate selected blueprint"}
      </button>
    </section>}
    {blueprintError && <p role="alert">{blueprintError}</p>}
    {blueprint && <section className={styles.panel} aria-labelledby="blueprint-heading">
      <header className={styles.blueprintHeader}><div><p className={styles.eyebrow}>Selected direction</p>
        <h2 id="blueprint-heading">{blueprint.selected_direction.name} blueprint</h2>
        <p>{blueprint.blueprint.schema_version} · {blueprint.quality_assessment?.status ?? "quality status unavailable"}</p>
      </div><button type="button" onClick={exportBlueprint}>Export blueprint JSON</button></header>
      <h3>Visual preview</h3><p>Proposed design tokens from this blueprint. Provisional values need brand and implementation review.</p>
      <div className={styles.tokenPreview}>{blueprint.blueprint.color_system.map(token => <div key={token.name}>
        <span aria-hidden="true" style={{ backgroundColor: token.hex_value }} /><strong>{token.name}</strong>
        <small>{token.hex_value} · {token.provenance}</small></div>)}</div>
      {blueprint.blueprint.typography_system.map(role => <p key={role.role} className={styles.typePreview}
        style={{ fontFamily: `"${role.family}", sans-serif`, fontWeight: Number(role.weight) || 400 }}>
        {role.role}: The quick brown fox · {role.family} · {role.licensing_status}</p>)}
      <h3>Pages and structure</h3><div className={styles.pageGrid}>{blueprint.blueprint.pages.map(page => <article key={page.slug}>
        <h4>{page.name} <small>/{page.slug}</small></h4><p>{page.purpose}</p>
        {page.sections.map(section => <div className={styles.sectionPreview} key={section.name}>
          <strong>{section.name}</strong><p>{section.purpose}</p><p>{section.composition}</p>
          <small>Mobile: {section.mobile_behavior}</small></div>)}
      </article>)}</div>
      <h3>Decision rationale</h3><ul>{blueprint.blueprint.decisions.map((decision, i) =>
        <li key={i}><strong>{decision.origin.replaceAll("_", " ")}:</strong> {decision.recommendation} — {decision.rationale}</li>)}</ul>
      {!!blueprint.blueprint.completeness.missing_information.length && <p><strong>Still needed:</strong> {blueprint.blueprint.completeness.missing_information.join(" · ")}</p>}
      {!!blueprint.blueprint.completeness.evidence_gaps.length && <p><strong>Evidence gaps:</strong> {blueprint.blueprint.completeness.evidence_gaps.join(" · ")}</p>}
    </section>}
    <p className={styles.footer}><a href="/visual-preview">Open visual direction preview</a> · <a href="/typography-preview">Open typography preview</a></p>
  </main>;
}
