import { useState } from "react";
import { API_URL, type ApiKey } from "../api";

type Props = { keys: ApiKey[]; newKey: string | null; isAdmin: boolean; onCreate: (name: string) => void; onRevoke: (id: string) => void };

function NewKey({ value }: { value: string }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    await navigator.clipboard.writeText(value);
    setCopied(true);
  };
  const snippet = `from promptfirewall import FirewallClient\n\nfw = FirewallClient(api_key="${value}", base_url="${API_URL}")\nresult = fw.inspect(tool_output, tool_name="read_inbox")\nprint(result.verdict, result.sanitized_content)`;
  return (
    <div className="card new-key">
      <b>Your new API key</b>
      <div className="key-row"><code>{value}</code>
        <button type="button" className="button secondary" onClick={copy}>{copied ? "Copied ✓" : "Copy key"}</button>
      </div>
      <p className="muted small">Copy it now. It won't be shown again.</p>
      <p className="small"><b>Use it from Python</b> (<code>pip install -e sdk</code>):</p>
      <pre className="snippet">{snippet}</pre>
    </div>
  );
}

export default function KeysPanel({ keys, newKey, isAdmin, onCreate, onRevoke }: Props) {
  const [name, setName] = useState("");
  const [confirming, setConfirming] = useState<string | null>(null);
  return (
    <div className="card">
      {newKey && <NewKey value={newKey} />}
      {isAdmin && (
        <form onSubmit={(e) => { e.preventDefault(); if (name.trim()) { onCreate(name.trim()); setName(""); } }} style={{ display: "flex", gap: 8 }}>
          <input aria-label="Key name" placeholder="Key name, e.g. production" value={name} onChange={(e) => setName(e.target.value)} />
          <button className="button" type="submit">Create key</button>
        </form>
      )}
      <table>
        <thead><tr><th>Name</th><th>Key</th><th>Created</th><th>Last used</th><th></th></tr></thead>
        <tbody>
          {keys.map((k) => (
            <tr key={k.id}>
              <td>{k.name}</td>
              <td><code>pf_live_{k.prefix}…</code></td>
              <td>{k.created_at.slice(0, 10)}</td>
              <td>{k.last_used_at ? k.last_used_at.slice(0, 10) : "never"}</td>
              <td>
                {k.revoked_at && <span className="muted">revoked</span>}
                {!k.revoked_at && isAdmin && confirming !== k.id && <button className="button secondary" onClick={() => setConfirming(k.id)}>Revoke</button>}
                {!k.revoked_at && isAdmin && confirming === k.id && (
                  <span className="confirm">
                    Revoke “{k.name}”? Apps using it will stop working.{" "}
                    <button className="button danger" onClick={() => { setConfirming(null); onRevoke(k.id); }}>Yes, revoke</button>{" "}
                    <button className="button secondary" onClick={() => setConfirming(null)}>Cancel</button>
                  </span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
