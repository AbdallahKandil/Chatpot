import { FormEvent, useEffect, useState } from "react";
import Documents from "./Documents";
import { createConversation, getMessages, Message, sendMessage } from "./api";

const STORAGE_KEY = "conversationId";

export default function App({ onLogout }: { onLogout: () => void }) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  // Runs once when the page opens: reload the saved chat.
  useEffect(() => {
    const id = localStorage.getItem(STORAGE_KEY);
    if (!id) return;
    setBusy(true);
    getMessages(id)
      .then(setMessages)
      .catch(() => localStorage.removeItem(STORAGE_KEY))
      .finally(() => setBusy(false));
  }, []);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault(); // stop the browser reloading the page
    const question = input.trim();
    if (!question || busy) return;

    const before = messages;
    let answer = "";
    const show = () =>
      setMessages([
        ...before,
        { role: "user", content: question },
        { role: "assistant", content: answer },
      ]);

    setBusy(true);
    setError("");
    setInput("");
    show();
    try {
      let id = localStorage.getItem(STORAGE_KEY);
      if (!id) {
        id = await createConversation();
        localStorage.setItem(STORAGE_KEY, id);
      }
      await sendMessage(id, question, (text) => {
        answer += text;
        show();
      });
    } catch (problem) {
      setMessages(before); // the backend did not save this turn
      setInput(question);
      setError(problem instanceof Error ? problem.message : "Unknown error");
    } finally {
      setBusy(false);
    }
  }

  function newChat() {
    localStorage.removeItem(STORAGE_KEY);
    setMessages([]);
    setError("");
  }

  return (
    <main>
      <header>
        <h1>Document Assistant</h1>
        <button onClick={newChat} disabled={busy}>New chat</button>
        <button onClick={onLogout} disabled={busy}>Log out</button>
      </header>

      <Documents />

      <section>
        {messages.map((message, index) => (
          <p key={index} className={message.role}>
            {message.content || "…"}
          </p>
        ))}
      </section>

      {error && <p role="alert">{error}</p>}

      <form onSubmit={handleSubmit}>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question"
          maxLength={4000}
        />
        <button disabled={busy || !input.trim()}>Send</button>
      </form>
    </main>
  );
}
