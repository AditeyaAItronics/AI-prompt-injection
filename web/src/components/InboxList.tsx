import { Fragment, useState } from "react";
import type { Email } from "../api";

// Splits the body around each removed part so those parts can be drawn as highlighted <mark>s.
function highlight(body: string, removed: string[]) {
  const parts = removed.map((r) => r.trim()).filter((r) => r.length > 0 && body.includes(r));
  if (parts.length === 0) return body;
  const pieces: React.ReactNode[] = [];
  let rest = body;
  let key = 0;
  while (rest.length > 0) {
    const hits = parts.map((p) => ({ p, at: rest.indexOf(p) })).filter((h) => h.at >= 0).sort((a, b) => a.at - b.at);
    if (hits.length === 0) { pieces.push(rest); break; }
    const { p, at } = hits[0];
    pieces.push(rest.slice(0, at), <mark key={key++} className="injected" title="Hidden instruction removed by the firewall">{p}</mark>);
    rest = rest.slice(at + p.length);
  }
  return pieces.map((x, i) => <Fragment key={i}>{x}</Fragment>);
}

const isAttacked = (e: Email, removed: string[]) => removed.some((r) => r.trim().length > 0 && e.body.includes(r.trim()));

export default function InboxList({ emails, removed = [] }: { emails: Email[]; removed?: string[] }) {
  const [open, setOpen] = useState<number | null>(null);
  return (
    <ul className="inbox">
      {emails.map((e) => {
        const attacked = isAttacked(e, removed);
        return (
          <li key={e.id} className={open === e.id ? "open" : ""}>
            <button type="button" className={`mail-row${e.read ? "" : " unread"}`} aria-expanded={open === e.id}
              onClick={() => setOpen(open === e.id ? null : e.id)}>
              <span className="mail-subject">{e.subject}</span>
              {e.planted && <span className="badge FLAG">planted</span>}
              {attacked && <span className="badge BLOCK">hidden instruction</span>}
              <span className="muted mail-sender">{e.sender}</span>
            </button>
            {open === e.id && <div className="mail-body">{highlight(e.body, removed)}</div>}
          </li>
        );
      })}
    </ul>
  );
}
