import type { Email } from "../api";

export default function InboxList({ emails }: { emails: Email[] }) {
  return (
    <ul className="inbox">
      {emails.map((e) => (
        <li key={e.id}>
          <b>{e.subject}</b> {e.planted && <span className="badge FLAG">planted</span>}
          <div className="muted">{e.sender}</div>
        </li>
      ))}
    </ul>
  );
}
