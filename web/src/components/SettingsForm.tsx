import { useState } from "react";
import type { Settings, Verdict } from "../api";

type Props = { settings: Settings; isAdmin: boolean; onSave: (s: Settings) => void };

export default function SettingsForm({ settings, isAdmin, onSave }: Props) {
  const [s, setS] = useState(settings);
  const set = <K extends keyof Settings>(k: K, v: Settings[K]) => setS((prev) => ({ ...prev, [k]: v }));
  const verdictSelect = (k: "on_classifier_error" | "on_judge_error", label: string) => (
    <label>{label}
      <select disabled={!isAdmin} value={s[k]} onChange={(e) => set(k, e.target.value as Verdict)}>
        {["BLOCK", "FLAG", "PASS"].map((v) => <option key={v}>{v}</option>)}
      </select>
    </label>
  );
  return (
    <form className="card" onSubmit={(e) => { e.preventDefault(); onSave(s); }} style={{ display: "grid", gap: 12, maxWidth: 480 }}>
      <label>Low threshold (below = PASS)
        <input type="number" step="0.01" min={0} max={1} disabled={!isAdmin} value={s.low} onChange={(e) => set("low", Number(e.target.value))} />
      </label>
      <label>High threshold (above = BLOCK)
        <input type="number" step="0.01" min={0} max={1} disabled={!isAdmin} value={s.high} onChange={(e) => set("high", Number(e.target.value))} />
      </label>
      <label><input type="checkbox" disabled={!isAdmin} checked={s.judge_enabled} onChange={(e) => set("judge_enabled", e.target.checked)} style={{ width: "auto" }} /> Use the LLM judge for unclear cases</label>
      {verdictSelect("on_classifier_error", "If the classifier fails")}
      {verdictSelect("on_judge_error", "If the judge fails")}
      <label><input type="checkbox" disabled={!isAdmin} checked={s.store_content} onChange={(e) => set("store_content", e.target.checked)} style={{ width: "auto" }} /> Store content previews (off = only scores and verdicts are kept)</label>
      {isAdmin ? <button className="button" type="submit">Save</button> : <p className="muted">Only admins can change settings.</p>}
    </form>
  );
}
