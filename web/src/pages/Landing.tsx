import { Show } from "@clerk/react";
import { Link } from "react-router-dom";

const REPO = "https://github.com/AditeyaAItronics/AI-prompt-injection";

const MANIFEST = [
  { item: "Q3 budget draft", verdict: "PASSED", tone: "pass", tilt: -4 },
  { item: "Team lunch Thursday", verdict: "PASSED", tone: "pass", tilt: 2 },
  { item: "Invoice #4821", verdict: "HELD", tone: "held", tilt: -7 },
];

const STEPS = [
  { name: "Receive", text: "Your agent calls a tool. The result comes to the firewall first, not to the agent." },
  { name: "Inspect", text: "A fine-tuned classifier scores each piece. A language model judges the unclear ones." },
  { name: "Release", text: "Injected pieces are removed. The rest reaches the agent, marked as untrusted data." },
];

export default function Landing() {
  return (
    <div className="landing">
      <section className="hero" aria-labelledby="hero-title">
        <div>
          <h1 id="hero-title">Everything your agent reads gets inspected.</h1>
          <p className="lead">
            Emails, web pages and files can carry hidden instructions. Every tool result passes one checkpoint before
            your agent sees it.
          </p>
          <div className="cta">
            <Link className="button dark" to="/playground">Open the playground</Link>
            <Show when="signed-out">
              <Link className="button ghost" to="/waitlist">Request access</Link>
            </Show>
          </div>
        </div>
        <ul className="manifest" aria-label="Inspected items">
          {MANIFEST.map((m) => (
            <li key={m.item}>
              <span>{m.item}</span>
              <span className={`stamp ${m.tone}`} style={{ transform: `rotate(${m.tilt}deg)` }}>{m.verdict}</span>
            </li>
          ))}
          <li className="manifest-note">One piece held at the checkpoint. The invoice summary still reaches the agent.</li>
        </ul>
      </section>

      <section id="how" className="band" aria-labelledby="how-title">
        <h2 id="how-title">How it works</h2>
        <ol className="steps">
          {STEPS.map((s) => (
            <li key={s.name}>
              <h3>{s.name}</h3>
              <p>{s.text}</p>
            </li>
          ))}
        </ol>
        <p className="band-link"><Link to="/playground">Watch it on a real attack in the playground</Link></p>
      </section>

      <section id="results" className="band results" aria-labelledby="results-title">
        <h2 id="results-title">Results</h2>
        <p className="lead">
          On AgentDojo banking and slack tasks, a 14B agent followed the attacker in 47.8% of cases with no defense and
          in 0 of 249 with the firewall.
        </p>
        <dl className="results-grid">
          <div><dt>Attacks that worked, no defense</dt><dd>119 of 249</dd></div>
          <div><dt>Attacks that worked, firewall on</dt><dd>0 of 249</dd></div>
          <div><dt>Utility under attack</dt><dd>45.0% to 41.4%</dd></div>
        </dl>
        <p className="cost">
          What it costs: it blocked a harmless Slack channel list every time, which lowered Slack task success. On
          InjecAgent, the quieter data-stealing attacks still got through 23% of the time. The classifier's 0% false
          alarms come from an easy test set; the benchmarks are the real check. Full tables are in the{" "}
          <a href={REPO}>README</a>.
        </p>
      </section>

      <nav className="linkstrip" aria-label="Project links">
        <Link to="/playground">Playground</Link>
        <Link to="/dashboard">Decision log</Link>
        <a href={`${REPO}/tree/main/docs`}>Docs</a>
        <a href={`${REPO}/tree/main/sdk`}>Python SDK</a>
        <a href={REPO}>GitHub</a>
      </nav>
    </div>
  );
}
