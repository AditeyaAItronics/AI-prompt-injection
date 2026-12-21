import { Waitlist } from "@clerk/react";

export default function WaitlistPage() {
  return (
    <section className="center">
      <h2>Request access</h2>
      <p>Access is invite-only. Join the waitlist and you'll get an email when you're approved.</p>
      <Waitlist />
    </section>
  );
}
