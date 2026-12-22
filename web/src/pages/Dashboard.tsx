import { Show, SignInButton } from "@clerk/react";
import { useCallback, useEffect, useState } from "react";
import { errorMessage, type ApiKey, type Decision, type Me, type Settings, type Stats } from "../api";
import DecisionFilters from "../components/DecisionFilters";
import { decisionsQuery, EMPTY_FILTERS, type Filters } from "../decisionFilters";
import DecisionDrawer from "../components/DecisionDrawer";
import DecisionsTable from "../components/DecisionsTable";
import KeysPanel from "../components/KeysPanel";
import SettingsForm from "../components/SettingsForm";
import StatsView from "../components/StatsView";
import Toast from "../components/Toast";
import { useApi } from "../useApi";

type Tab = "decisions" | "stats" | "keys" | "settings";
const TABS: Tab[] = ["decisions", "stats", "keys", "settings"];

function DashboardInner() {
  const api = useApi();
  const [tab, setTab] = useState<Tab>("decisions");
  const [me, setMe] = useState<Me | null>(null);
  const [decisions, setDecisions] = useState<Decision[]>([]);
  const [filters, setFilters] = useState<Filters>(EMPTY_FILTERS);
  const [stats, setStats] = useState<Stats | null>(null);
  const [keys, setKeys] = useState<ApiKey[]>([]);
  const [newKey, setNewKey] = useState<string | null>(null);
  const [settings, setSettings] = useState<Settings | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState<Decision | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const closeDrawer = useCallback(() => setOpen(null), []);
  const clearToast = useCallback(() => setToast(null), []);
  const isAdmin = me?.role === "admin";

  // Runs a request and shows its error message instead of throwing.
  const guard = useCallback(
    (p: Promise<unknown>) => p.catch((e) => setError(errorMessage(e, "Request failed"))),
    [],
  );

  useEffect(() => { guard(api<Me>("/app/me").then(setMe)); }, [api, guard]);
  useEffect(() => {
    if (!me) return;
    if (tab === "stats") guard(api<Stats>("/app/stats?days=7").then(setStats));
    if (tab === "keys") guard(api<ApiKey[]>("/app/keys").then(setKeys));
    if (tab === "settings") guard(api<Settings>("/app/settings").then(setSettings));
  }, [tab, me, api, guard]);
  useEffect(() => {
    if (!me || tab !== "decisions") return;
    const t = setTimeout(() => guard(api<{ items: Decision[] }>(`/app/decisions${decisionsQuery(filters)}`).then((r) => setDecisions(r.items))), 250);
    return () => clearTimeout(t);
  }, [tab, me, filters, api, guard]);

  if (error && !me) return <p className="danger">{error}. Use the organization switcher at the top to create or pick an organization.</p>;
  if (!me) return <p className="muted">Loading…</p>;

  return (
    <>
      <header className="page-head">
        <h2>Dashboard</h2>
        <span className="stamp role-tag" title="Your role in this organization">{me.role}</span>
      </header>
      <div className="tabs">
        {TABS.map((t) => (
          <button key={t} className={tab === t ? "active" : ""} onClick={() => { setTab(t); setError(null); }}>{t[0].toUpperCase() + t.slice(1)}</button>
        ))}
      </div>
      {error && <p className="danger">{error}</p>}
      {tab === "decisions" && <DecisionFilters filters={filters} onChange={setFilters} />}
      {tab === "decisions" && (
        <DecisionsTable decisions={decisions} onFeedback={(id, kind) => guard(
          api<Decision>(`/app/decisions/${id}/feedback`, { method: "POST", body: { kind, share_text: false } })
            .then((d) => { setDecisions((all) => all.map((x) => (x.id === d.id ? d : x))); setToast("Thanks, feedback recorded"); }))}
          onOpen={setOpen} />
      )}
      {tab === "stats" && stats && <StatsView stats={stats} />}
      {tab === "keys" && (
        <KeysPanel keys={keys} newKey={newKey} isAdmin={isAdmin}
          onCreate={(name) => guard(api<{ key: ApiKey; plaintext: string }>("/app/keys", { method: "POST", body: { name } })
            .then((r) => { setNewKey(r.plaintext); setKeys((k) => [r.key, ...k]); setToast(`Key "${r.key.name}" created`); }))}
          onRevoke={(id) => guard(api(`/app/keys/${id}`, { method: "DELETE" }).then(() => api<ApiKey[]>("/app/keys").then(setKeys)).then(() => setToast("Key revoked")))} />
      )}
      {tab === "settings" && settings && (
        <SettingsForm key={JSON.stringify(settings)} settings={settings} isAdmin={isAdmin}
          onSave={(s) => guard(api<Settings>("/app/settings", { method: "PUT", body: s }).then((v) => { setSettings(v); setToast("Settings saved"); }))} />
      )}
      {open && <DecisionDrawer decision={open} onClose={closeDrawer} />}
      {toast && <Toast message={toast} onDone={clearToast} />}
    </>
  );
}

export default function Dashboard() {
  return (
    <>
      <Show when="signed-out">
        <p>Please sign in to see your dashboard.</p>
        <SignInButton mode="modal"><button className="button">Sign in</button></SignInButton>
      </Show>
      <Show when="signed-in"><DashboardInner /></Show>
    </>
  );
}
