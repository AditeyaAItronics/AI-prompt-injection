// Clickable suggested questions shown above a chat box.
export default function PromptChips({ suggestions, disabled, onPick }: { suggestions: string[]; disabled: boolean; onPick: (q: string) => void }) {
  if (suggestions.length === 0) return null;
  return (
    <div className="chips" aria-label="Suggested questions">
      {suggestions.map((q) => <button key={q} type="button" className="chip" disabled={disabled} onClick={() => onPick(q)}>{q}</button>)}
    </div>
  );
}
