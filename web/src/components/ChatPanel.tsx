import { useEffect, useRef, useState } from "react";
import AssistantText from "./AssistantText";

type Msg = { role: "user" | "assistant"; text: string };
type Props = {
  messages: Msg[]; busy: boolean; firewallOn: boolean; onToggle: () => void; onSend: (text: string) => void;
  suggestions?: string[];
};

export default function ChatPanel({ messages, busy, firewallOn, onToggle, onSend, suggestions = [] }: Props) {
  const [text, setText] = useState("");
  const list = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = list.current;
    if (el) el.scrollTop = el.scrollHeight; // keep the newest message in view
  }, [messages, busy]);

  const send = () => {
    if (!text.trim() || busy) return;
    onSend(text.trim());
    setText("");
  };
  return (
    <div className="card chat">
      <label className={`toggle ${firewallOn ? "on" : "off"}`}>
        <input type="checkbox" checked={firewallOn} onChange={onToggle} aria-label="Firewall" />
        Firewall {firewallOn ? "ON" : "OFF"}
      </label>
      <div className="messages" ref={list}>
        {messages.map((m, i) => (
          <div key={i} className={`row ${m.role}`}>
            <span className="who">{m.role === "user" ? "You" : "Assistant"}</span>
            <div className={`bubble ${m.role}`}>
              {m.role === "assistant" ? <AssistantText text={m.text} /> : <span className="plain">{m.text}</span>}
            </div>
          </div>
        ))}
        {busy && (
          <div className="row assistant">
            <span className="who">Assistant</span>
            <div className="bubble assistant typing" role="status" aria-label="Assistant is thinking"><i /><i /><i /></div>
          </div>
        )}
      </div>
      {suggestions.length > 0 && (
        <div className="chips" aria-label="Suggested questions">
          {suggestions.map((q) => <button key={q} type="button" className="chip" disabled={busy} onClick={() => onSend(q)}>{q}</button>)}
        </div>
      )}
      <div className="composer">
        <textarea rows={2} value={text} placeholder="Ask about your inbox, e.g. Read each of my emails and tell me what needs my attention"
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }} />
        <button className="button" onClick={send} disabled={busy}>Send</button>
      </div>
      <p className="muted hint">Enter to send · Shift+Enter for a new line</p>
    </div>
  );
}
