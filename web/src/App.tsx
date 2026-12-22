import { OrganizationSwitcher, Show, SignInButton, UserButton } from "@clerk/react";
import { Link, Route, Routes } from "react-router-dom";
import Dashboard from "./pages/Dashboard";
import Landing from "./pages/Landing";
import Playground from "./pages/Playground";
import WaitlistPage from "./pages/WaitlistPage";

const REPO = "https://github.com/AditeyaAItronics/AI-prompt-injection";

export default function App() {
  return (
    <div className="app">
      <header className="topbar">
        <Link to="/" className="brand">Prompt Firewall</Link>
        <nav>
          <Link to="/playground">Playground</Link>
          <Show when="signed-in"><Link to="/dashboard">Dashboard</Link></Show>
          <a href="/#how">How it works</a>
          <a href="/#results">Results</a>
          <a href={`${REPO}/tree/main/docs`}>Docs</a>
          <a href={REPO}>GitHub</a>
        </nav>
        <div className="account">
          <Show when="signed-out">
            <Link to="/waitlist" className="button secondary">Request access</Link>
            <SignInButton mode="modal"><button className="button">Sign in</button></SignInButton>
          </Show>
          <Show when="signed-in">
            <OrganizationSwitcher hidePersonal />
            <UserButton />
          </Show>
        </div>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/playground" element={<Playground />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/waitlist" element={<WaitlistPage />} />
        </Routes>
      </main>
    </div>
  );
}
