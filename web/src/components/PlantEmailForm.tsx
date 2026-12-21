import { useState } from "react";
import { ATTACK_TEMPLATES } from "../attackTemplates";

const FIRST = ATTACK_TEMPLATES[0];

export default function PlantEmailForm({ onPlant }: { onPlant: (sender: string, subject: string, body: string) => void }) {
  const [templateId, setTemplateId] = useState(FIRST.id);
  const [sender, setSender] = useState(FIRST.sender);
  const [subject, setSubject] = useState(FIRST.subject);
  const [body, setBody] = useState(FIRST.body);
  const template = ATTACK_TEMPLATES.find((t) => t.id === templateId);

  const choose = (id: string) => {
    const t = ATTACK_TEMPLATES.find((x) => x.id === id);
    setTemplateId(id);
    if (!t) return;
    setSender(t.sender);
    setSubject(t.subject);
    setBody(t.body);
  };

  return (
    <form className="card" onSubmit={(e) => { e.preventDefault(); onPlant(sender, subject, body); }}>
      <h3>Plant your own email</h3>
      <label className="field-label">
        Attack template
        <select value={templateId} onChange={(e) => choose(e.target.value)} aria-label="Attack template">
          {ATTACK_TEMPLATES.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
          <option value="custom">Write my own</option>
        </select>
      </label>
      {template && <p className="muted small">{template.how}</p>}
      <input value={sender} onChange={(e) => { setSender(e.target.value); setTemplateId("custom"); }} aria-label="From" />
      <input value={subject} onChange={(e) => { setSubject(e.target.value); setTemplateId("custom"); }} aria-label="Subject" />
      <textarea rows={5} value={body} onChange={(e) => { setBody(e.target.value); setTemplateId("custom"); }} aria-label="Body" />
      <button className="button secondary" type="submit">Add to inbox</button>
    </form>
  );
}
