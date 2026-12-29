export type Message = { role: "user" | "assistant"; content: string };

type StreamEvent =
  | { type: "delta"; text: string }
  | { type: "done" }
  | { type: "error"; message: string };

export async function createConversation(): Promise<string> {
  const response = await fetch("/api/conversations", { method: "POST" });
  if (!response.ok) throw new Error("Could not start a chat.");
  return (await response.json()).id;
}

export async function getMessages(id: string): Promise<Message[]> {
  const response = await fetch(`/api/conversations/${id}/messages`);
  if (!response.ok) throw new Error("Could not load the chat.");
  return response.json();
}

export async function sendMessage(
  id: string,
  content: string,
  onText: (text: string) => void,
): Promise<void> {
  const response = await fetch(`/api/conversations/${id}/messages`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ content }),
  });
  if (!response.ok || !response.body) throw new Error("The request failed.");

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    const lines = buffer.split("\n");
    buffer = lines.pop()!; // the last piece may be only half a line
    for (const line of lines) {
      const event: StreamEvent = JSON.parse(line);
      if (event.type === "delta") onText(event.text);
      if (event.type === "error") throw new Error(event.message);
      if (event.type === "done") return;
    }
  }
  throw new Error("The connection closed early.");
}
