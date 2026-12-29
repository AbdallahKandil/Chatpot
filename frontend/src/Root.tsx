import { FormEvent, useEffect, useState } from "react";
import App from "./App";

export default function Root() {
  const [loggedIn, setLoggedIn] = useState<boolean | null>(null); // null = checking
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    fetch("/api/auth/me")
      .then((response) => setLoggedIn(response.ok))
      .catch(() => setLoggedIn(false));
  }, []);

  async function submit(path: "login" | "register") {
    setError("");
    const response = await fetch(`/api/auth/${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    if (response.ok) {
      localStorage.removeItem("conversationId"); // may belong to someone else
      setPassword("");
      setLoggedIn(true);
      return;
    }
    const body = await response.json().catch(() => null);
    setError(typeof body?.detail === "string" ? body.detail : "Check your email and password (8+ characters).");
  }

  async function logout() {
    await fetch("/api/auth/logout", { method: "POST" });
    localStorage.removeItem("conversationId");
    setLoggedIn(false);
  }

  if (loggedIn === null) return <main>Loading…</main>;
  if (loggedIn) return <App onLogout={logout} />;

  return (
    <main>
      <h1>Log in</h1>
      <form
        onSubmit={(event: FormEvent) => {
          event.preventDefault();
          submit("login");
        }}
      >
        <input type="email" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} />
        <input type="password" placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} />
        <button>Log in</button>
        <button type="button" onClick={() => submit("register")}>Register</button>
      </form>
      {error && <p role="alert">{error}</p>}
    </main>
  );
}
