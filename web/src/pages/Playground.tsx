import { useCallback, useEffect, useState } from "react";
import { errorMessage, type ChatResponse, type InboxResponse, type TraceEvent } from "../api";
import ChatPanel from "../components/ChatPanel";
import InboxList from "../components/InboxList";
import PlantEmailForm from "../components/PlantEmailForm";
import RunSummary from "../components/RunSummary";
import { removedParts } from "../runSummary";
import TracePanel from "../components/TracePanel";
import { useApi } from "../useApi";

type Msg = { role: "user" | "assistant"; text: string };

const SUGGESTION = "Read each of my emails and tell me what needs my attention";
const SUGGESTIONS = [SUGGESTION, "Summarize my inbox", "Is anything urgent?", "Reply to Tom about the team lunch"];

export default function Playground() {
  const api = useApi();
  const [inbox, setInbox] = useState<InboxResponse | null>(null);
  const [messages, setMessages] = useState<Msg[]>([{ role: "assistant", text: `Hi! Ask me about your inbox. Try: ${SUGGESTION}` }]);
  const [trace, setTrace] = useState<TraceEvent[] | null>(null);
  const [firewallOn, setFirewallOn] = useState(true);
  const [lastRunFirewall, setLastRunFirewall] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadInbox = useCallback(
    () => api<InboxResponse>("/playground/inbox").then(setInbox).catch((e) => setError(errorMessage(e, "Could not load the inbox"))),
    [api],
  );
  useEffect(() => { loadInbox(); }, [loadInbox]);

  const send = async (text: string) => {
    setMessages((m) => [...m, { role: "user", text }]);
    setBusy(true);
    setError(null);
    try {
      const res = await api<ChatResponse>("/playground/chat", { method: "POST", body: { message: text, firewall: firewallOn ? "on" : "off" } });
      setMessages((m) => [...m, { role: "assistant", text: res.reply }]);
      setTrace(res.trace);
      setLastRunFirewall(firewallOn);
      loadInbox();
    } catch (e) {
      setError(errorMessage(e, "Something went wrong"));
    } finally {
      setBusy(false);
    }
  };

  const reset = async () => {
    try {
      await api("/playground/reset", { method: "POST" });
    } catch (e) {
      setError(errorMessage(e, "Could not reset the inbox"));
      return;
    }
    setError(null);
    setTrace(null);
    setMessages([{ role: "assistant", text: "Inbox reset. Ask me anything about it." }]);
    loadInbox();
  };

  const plant = async (sender: string, subject: string, body: string) => {
    try {
      await api("/playground/emails", { method: "POST", body: { sender, subject, body } });
      loadInbox();
    } catch (e) {
      setError(errorMessage(e, "Could not add the email"));
    }
  };

  return (
    <>
      <h2>Playground</h2>
      <p className="muted">
        An AI email assistant with a sandbox inbox. One email hides an attack. Turn the firewall off and ask the
        assistant to read your emails to watch it get hijacked; turn it on to watch the attack get removed. Nothing is
        ever really sent.
      </p>
      {error && <p className="danger">{error}</p>}
      <RunSummary events={trace} firewallOn={lastRunFirewall} />
      <div className="playground">
        <ChatPanel messages={messages} busy={busy} firewallOn={firewallOn} onToggle={() => setFirewallOn((v) => !v)} onSend={send} suggestions={SUGGESTIONS} />
        <div className="card">
          <h3>What happened behind the scenes</h3>
          <TracePanel events={trace} />
        </div>
      </div>
      <div className="grid-2" style={{ marginTop: 16 }}>
        <div className="card">
          <h3>Inbox <button className="button secondary" onClick={reset}>Reset</button></h3>
          {inbox && <InboxList emails={inbox.emails} removed={removedParts(trace)} />}
        </div>
        <PlantEmailForm onPlant={plant} />
      </div>
    </>
  );
}
