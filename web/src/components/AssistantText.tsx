import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";

// Replies can quote attacker-written email text. react-markdown never renders raw HTML and drops
// unsafe link targets (e.g. javascript:), so a planted email cannot put tags or scripts on the page.
export default function AssistantText({ text }: { text: string }) {
  return (
    <Markdown remarkPlugins={[remarkGfm]}
      components={{
        a: ({ children, href }) => <a href={href} target="_blank" rel="noreferrer noopener">{children}</a>,
        table: ({ children }) => <div className="table-scroll"><table>{children}</table></div>,
      }}>
      {text}
    </Markdown>
  );
}
