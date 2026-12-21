import { useState } from "react";
import type { ApiKey } from "../api";

type Props = { keys: ApiKey[]; newKey: string | null; isAdmin: boolean; onCreate: (name: string) => void; onRevoke: (id: string) => void };

export default function KeysPanel({ keys, newKey, isAdmin, onCreate, onRevoke }: Props) {
  const [name, setName] = useState("");
  return (
    <div className="card">
      {newKey && (
        <div className="card" style={{ background: "#fff8e1", marginBottom: 12 }}>
          <b>Your new API key:</b> <code>{newKey}</code>
          <p className="muted">Copy it now. It won't be shown again.</p>
        </div>
      )}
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
              <td>{k.revoked_at ? <span className="muted">revoked</span> : isAdmin && <button className="button secondary" onClick={() => onRevoke(k.id)}>Revoke</button>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
