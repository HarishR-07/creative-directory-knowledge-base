"use client";

import { useEffect, useRef, useState } from "react";
import styles from "./typography-preview.module.css";

type Point = { width_px: number; size_px: number; size_rem: number; line_height: number; tracking_em: number; measure_ch: number | null };
type Profile = { name: string; width: number; height: number };
type Sample = { role: string; text: string; script: string };
type Check = { rule: string; state: string; kind: string; detail: string };
type Preview = {
  mode: "system_generic_fallback" | "illustrative_generic";
  decision: { status: string; issues: string[]; decision: { system: null | {
    roles: { key: string; points: Point[]; interpolation: string; font: { family_name: string; asset_key: string };
      explanation: { text: string; classification: string }[]; fallback: string; script_fonts: { scripts: string[] }[] }[];
    explanations: { text: string; classification: string }[] } } };
  assessment: { dimensions: { name: string; checks: Check[] }[]; viewports: { profile: Profile; checks: Check[] }[] };
  samples: Sample[]; illustrative_points: Record<string, Point[]>; unrendered_assets: string[]; profiles: Profile[];
};
const profiles: Profile[] = [
  { name: "Desktop", width: 1440, height: 900 }, { name: "Tablet", width: 768, height: 1024 },
  { name: "Mobile", width: 390, height: 844 },
];
const samples: Sample[] = [
  { role: "display", text: "Community health and everyday care", script: "Latn" },
  { role: "h1", text: "Care that fits your day", script: "Latn" },
  { role: "h2", text: "Services and appointments", script: "Latn" },
  { role: "h3", text: "Before your visit", script: "Latn" },
  { role: "h4", text: "Opening hours", script: "Latn" },
  { role: "h5", text: "Accessibility information", script: "Latn" },
  { role: "h6", text: "Additional details", script: "Latn" },
  { role: "body", text: "Our fictional clinic offers routine appointments. Please bring a list of questions and allow enough time for your visit.", script: "Latn" },
  { role: "navigation", text: "Services · About · Contact", script: "Latn" },
  { role: "button", text: "Request an appointment", script: "Latn" },
  { role: "label", text: "Preferred appointment date", script: "Latn" },
  { role: "caption", text: "Illustrative information for review", script: "Latn" },
  { role: "numbers", text: "0123456789 · 10:30 · 24.50", script: "Latn" },
  { role: "body", text: "स्वास्थ्य सेवाओं की जानकारी और अपॉइंटमेंट का अनुरोध", script: "Deva" },
  { role: "body", text: "சுகாதார சேவைகள் மற்றும் சந்திப்பு விவரங்கள்", script: "Taml" },
];
const steps: Record<string, [number, number, number, number, number]> = {
  display: [4,28,96,1.1,-.02], h1: [3,26,72,1.15,-.015], h2: [2,22,56,1.2,-.01],
  h3: [1,20,40,1.25,0], h4: [1,18,32,1.3,0], h5: [0,16,26,1.35,0], h6: [0,16,22,1.4,0],
  body: [0,16,24,1.55,0], navigation: [0,16,22,1.4,0], button: [0,16,22,1.35,.01],
  label: [-1,14,20,1.4,.01], caption: [-1,14,20,1.45,0], numbers: [0,16,24,1.4,0],
};
function illustrativePoints(): Record<string, Point[]> {
  return Object.fromEntries(Object.entries(steps).map(([key, [step, min, max, lh, tracking]]) =>
    [key, [[360,16],[768,17],[1200,18]].map(([width, base]) => {
      const size = Math.max(min, Math.min(max, base * Math.pow(1.25, step)));
      return { width_px: width, size_px: size, size_rem: size / 16, line_height: lh, tracking_em: tracking,
        measure_ch: key === "body" ? 65 : null };
    })]));
}
function pointAt(points: Point[], width: number, step = false): Point {
  if (width <= points[0].width_px) return points[0];
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1], b = points[i];
    if (width <= b.width_px) {
      if (step) return width === b.width_px ? b : a;
      const t = (width - a.width_px) / (b.width_px - a.width_px);
      return { ...a, size_rem: a.size_rem + (b.size_rem - a.size_rem) * t };
    }
  }
  return points[points.length - 1];
}

export default function TypographyPreview() {
  const [profile, setProfile] = useState(2);
  const [result, setResult] = useState<Preview | null>(null);
  const [purpose, setPurpose] = useState("editorial");
  const [deployment, setDeployment] = useState("self_hosted");
  const [commercial, setCommercial] = useState(true);
  const [scripts, setScripts] = useState("Latn");
  const [longText, setLongText] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [overflow, setOverflow] = useState(false);
  const canvas = useRef<HTMLDivElement>(null);
  const viewport = (result?.profiles ?? profiles)[profile] ?? profiles[0];
  const system = result?.decision.decision.system;
  const roles = system?.roles ?? [];
  const points = result?.illustrative_points && Object.keys(result.illustrative_points).length ?
    result.illustrative_points : illustrativePoints();
  useEffect(() => {
    const node = canvas.current;
    if (!node) return;
    const measure = () => setOverflow(node.scrollWidth > node.clientWidth + 1);
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(node);
    return () => observer.disconnect();
  }, [viewport.width, result, longText]);
  async function evaluate() {
    setBusy(true); setError("");
    try {
      const response = await fetch("/api/proxy/creative/typography/preview", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ engine: {
          context: { website_purpose: purpose || null, required_scripts: scripts.split(",").map(s => s.trim()).filter(Boolean),
            usage: { commercial }, deployment_context: deployment },
          capabilities: { formats: ["woff2"], weights: [400], variable_fonts: true, scripts: ["Latn", "Deva", "Taml", "Cyrl", "Grek"],
            fluid_sizes: true, breakpoints: true, token_output: true, css_properties: true, generic_fallbacks: true,
            script_fallbacks: true, relative_units: true, text_resize: true, spacing_overrides: true },
          evaluation: { deployment, supported_formats: ["woff2"] }, output_format: "tokens"
        } }), cache: "no-store",
      });
      const data = await response.json();
      if (!response.ok) throw new Error(response.status === 401 ? "Sign in to evaluate approved knowledge." : `Evaluation failed (${response.status}). Check the request and connection.`);
      setResult(data as Preview); setProfile(2);
    } catch (e) { setError(e instanceof Error ? e.message : "Evaluation failed."); }
    finally { setBusy(false); }
  }
  const list = result?.samples ?? samples;
  return <section className={styles.panel}>
    <header><h2>Typography preview</h2><p>Inspect responsive tokens with generic fonts. No font files are loaded.</p></header>
    <div className={styles.controls}>
      <label>Website purpose<input value={purpose} onChange={e => setPurpose(e.target.value)} maxLength={4000}/></label>
      <label>Scripts, comma separated<input value={scripts} onChange={e => setScripts(e.target.value)}/></label>
      <label>Deployment<select value={deployment} onChange={e => setDeployment(e.target.value)}>
        <option value="self_hosted">Self-hosted</option><option value="hosted_service">Hosted service</option>
        <option value="bundled_distribution">Bundled distribution</option></select></label>
      <label className={styles.inline}><input type="checkbox" checked={commercial} onChange={e => setCommercial(e.target.checked)}/> Commercial use</label>
      <button onClick={evaluate} disabled={busy}>{busy ? "Evaluating…" : "Evaluate catalogue"}</button>
    </div>
    {error && <p role="alert" className={styles.alert}>{error}</p>}
    <div className={styles.notice} role="status">
      <strong>{system ? "System preview · generic fallback" : "Illustrative generic preview"}</strong>
      <p>{result ? `Decision: ${result.decision.status.replaceAll("_", " ")}.` : "No catalogue decision has been requested."}
        {" "}Displayed text uses the browser’s system font.</p>
      {result?.unrendered_assets.length ? <p>Selected assets not rendered: {result.unrendered_assets.join(", ")}.</p> : null}
      {result?.decision.issues.map(issue => <p key={issue}>{issue}</p>)}
    </div>
    <div className={styles.toolbar}>
      <div className={styles.tabs} aria-label="Viewport profiles">
        {(result?.profiles ?? profiles).map((p, i) => <button key={p.name} aria-pressed={profile === i}
          onClick={() => setProfile(i)}>{p.name} · {p.width}</button>)}
      </div>
      <label className={styles.inline}><input type="checkbox" checked={longText} onChange={e => setLongText(e.target.checked)}/> Long text</label>
    </div>
    <p className={styles.small}>Simulated viewport {viewport.width} × {viewport.height}. Scroll horizontally to inspect wider profiles. {overflow ? "Horizontal overflow detected." : "No horizontal overflow detected in this preview."}</p>
    <div className={styles.scroller}>
      <div className={styles.canvas} style={{ width: viewport.width }} ref={canvas}>
        {list.map((sample, i) => {
          const role = roles.find(r => r.key === sample.role);
          const ps = role?.points ?? points[sample.role] ?? points.body;
          if (!ps?.length) return null;
          const p = pointAt(ps, viewport.width, role?.interpolation === "step");
          const text = longText ? (sample.text + " ").repeat(5).trim() : sample.text;
          return <div className={styles.sample} key={sample.role + sample.script + i}>
            <div className={styles.meta}>{sample.role} · {sample.script} · {Math.round(p.size_rem * 1600) / 100}px</div>
            <div role={/^h[1-6]$/.test(sample.role) ? "heading" : undefined}
              aria-level={/^h[1-6]$/.test(sample.role) ? Number(sample.role[1]) : undefined}
              style={{ fontSize: `${p.size_rem}rem`, lineHeight: p.line_height, letterSpacing: `${p.tracking_em}em`,
                maxWidth: p.measure_ch ? `${p.measure_ch}ch` : undefined }}>{text}</div>
          </div>;
        })}
      </div>
    </div>
    {result && <div className={styles.assessment}><h3>Evaluation</h3>
      {system && <details><summary>System explanations and script coverage</summary>
        {system.explanations.map((e, i) => <p key={i}><strong>{e.classification}</strong> · {e.text}</p>)}
        {roles.map(r => <details key={r.key}><summary>{r.key} · {r.font.family_name} / {r.font.asset_key}</summary>
          <p>Generic fallback: {r.fallback}. Recorded script overrides: {r.script_fonts.flatMap(s => s.scripts).join(", ") || "None"}.</p>
          {r.explanation.map((e, i) => <p key={i}><strong>{e.classification}</strong> · {e.text}</p>)}
        </details>)}
      </details>}
      {result.assessment.dimensions.map(d => <details key={d.name}><summary>{d.name}</summary>
        {d.checks.map(c => <p key={c.rule}><strong>{c.state}</strong> · {c.detail}</p>)}</details>)}
      {result.assessment.viewports.map(v => <details key={v.profile.name}><summary>{v.profile.name} checks</summary>
        {v.checks.map(c => <p key={c.rule}><strong>{c.state}</strong> · {c.detail}</p>)}</details>)}
    </div>}
  </section>;
}
