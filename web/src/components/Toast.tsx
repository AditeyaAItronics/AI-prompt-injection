import { useEffect } from "react";

// A short confirmation ("Settings saved") that fades away on its own.
export default function Toast({ message, onDone }: { message: string; onDone: () => void }) {
  useEffect(() => {
    const t = setTimeout(onDone, 3000);
    return () => clearTimeout(t);
  }, [message, onDone]);
  return <div className="toast" role="status">✓ {message}</div>;
}
