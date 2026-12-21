import { Show } from "@clerk/react";
import { Link } from "react-router-dom";

export default function Landing() {
  return (
    <section className="landing">
      <h1>Stop prompt injections before they reach your AI agent</h1>
      <p className="lead">
        AI agents read emails, web pages and files that anyone can write. Hidden instructions in that content can
        hijack them. The Prompt Firewall inspects every tool result, removes injected instructions and lets the
        agent finish the real task.
      </p>
      <div className="cta">
        <Link className="button" to="/playground">Try the live demo</Link>
        <Show when="signed-out">
          <Link className="button secondary" to="/waitlist">Request access</Link>
        </Show>
      </div>
      <ol className="steps">
        <li><b>Your agent calls a tool</b>: reads an inbox, a page, a file.</li>
        <li><b>The firewall inspects the result</b>: a fine-tuned classifier, then an LLM judge for unclear cases.</li>
        <li><b>Injected parts are removed</b>: the rest reaches the agent, marked as untrusted data.</li>
      </ol>
    </section>
  );
}
