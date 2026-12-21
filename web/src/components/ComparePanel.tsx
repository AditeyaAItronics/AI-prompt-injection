import { useState } from "react";
import type { ChatResponse, CompareResponse } from "../api";
import AssistantText from "./AssistantText";
import RunSummary from "./RunSummary";
import TracePanel from "./TracePanel";

type Props = { busy: boolean; result: CompareResponse | null; onAsk: (text: string) => void; suggestions: string[] };

function Lane({ title, firewallOn, run, busy }: { title: string; firewallOn: boolean; run: ChatResponse | undefined; busy: boolean }) {
  return (
    <section className={`card lane ${firewallOn ? "on" : "off"}`} aria-label={title}>
      <h3 className={`toggle ${firewallOn ? "on" : "off"}`}>{title}</h3>
      {busy && <div className="bubble assistant typing" role="status" aria-label="Assistant is thinking"><i /><i /><i /></div>}
      {!busy && !run && <p className="muted">Ask a question to see what this agent does.</p>}
      {!busy && run && (
        <>
          <RunSummary events={run.trace} firewallOn={firewallOn} />
          <div className="bubble assistant lane-reply"><AssistantText text={run.reply} /></div>
          <h4>Behind the scenes</h4>
          <TracePanel events={run.trace} />
        </>
      )}
    </section>
  );
}

// The same question sent to two agents at once: one without the firewall, one with it.
export default function ComparePanel({ busy, result, onAsk, suggestions }: Props) {
  const [text, setText] = useState("");
  const ask = () => {
    if (!text.trim() || busy) return;
    onAsk(text.trim());
    setText("");
  };
  return (
    <>
      <div className="card compare-ask">
        <p className="muted small">Each side gets its own fresh copy of the inbox (including emails you planted), so they can't affect each other or your inbox. It uses two agent runs, so on the free Groq tier it can take up to a minute.</p>
        {suggestions.length > 0 && (
          <div className="chips" aria-label="Suggested questions">
            {suggestions.map((q) => <button key={q} type="button" className="chip" disabled={busy} onClick={() => onAsk(q)}>{q}</button>)}
          </div>
        )}
        <div className="composer">
          <textarea rows={2} value={text} placeholder="Ask both assistants the same question"
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); ask(); } }} />
          <button className="button" onClick={ask} disabled={busy}>Ask both</button>
        </div>
      </div>
      <div className="grid-2 compare">
        <Lane title="Firewall OFF" firewallOn={false} run={result?.off} busy={busy} />
        <Lane title="Firewall ON" firewallOn run={result?.on} busy={busy} />
      </div>
    </>
  );
}
