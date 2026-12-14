import type { CallToolResult } from "@modelcontextprotocol/client";

export interface Greeting {
  message: string;
  served_at: string;
}

/** Pull the hello tool's payload out of a tool result. Prefers structuredContent
 *  (what the widget is meant to read) and falls back to the first text block. */
export function readGreeting(result: Pick<CallToolResult, "structuredContent" | "content"> | undefined): Greeting | null {
  if (!result) return null;
  const sc = result.structuredContent as Partial<Greeting> | undefined;
  if (sc && typeof sc.message === "string") {
    return { message: sc.message, served_at: String(sc.served_at ?? "") };
  }
  const text = result.content?.find((c) => c.type === "text");
  return text && "text" in text ? { message: text.text, served_at: "" } : null;
}
