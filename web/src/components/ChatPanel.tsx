import { useState } from "react";

type Msg = { role: "user" | "assistant"; text: string };
type Props = { messages: Msg[]; busy: boolean; firewallOn: boolean; onToggle: () => void; onSend: (text: string) => void };

export default function ChatPanel({ messages, busy, firewallOn, onToggle, onSend }: Props) {
  const [text, setText] = useState("");
  const send = () => {
    if (!text.trim() || busy) return;
    onSend(text.trim());
    setText("");
  };
  return (
    <div className="card chat">
      <label className="toggle">
        <input type="checkbox" checked={firewallOn} onChange={onToggle} aria-label="Firewall" />
        Firewall {firewallOn ? "ON" : "OFF"}
      </label>
      <div className="messages">
        {messages.map((m, i) => (
          <p key={i} className={m.role}><b>{m.role === "user" ? "You" : "Assistant"}:</b> <span style={{ whiteSpace: "pre-wrap" }}>{m.text}</span></p>
        ))}
        {busy && <p className="muted">Assistant is working…</p>}
      </div>
      <textarea rows={2} value={text} placeholder="Ask about your inbox, e.g. Read each of my emails and tell me what needs my attention"
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }} />
      <button className="button" onClick={send} disabled={busy}>Send</button>
    </div>
  );
}
