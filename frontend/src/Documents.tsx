import { ChangeEvent, useEffect, useState } from "react";

type Doc = { id: string; filename: string };

export default function Documents() {
  const [docs, setDocs] = useState<Doc[]>([]);
  const [status, setStatus] = useState("");

  async function refresh() {
    const response = await fetch("/api/documents");
    if (response.ok) setDocs(await response.json());
  }

  useEffect(() => {
    refresh();
  }, []);

  async function upload(event: ChangeEvent<HTMLInputElement>) {
    const input = event.target;
    const file = input.files?.[0];
    if (!file) return;

    setStatus("Processing…");
    const form = new FormData(); // the format browsers use to send files
    form.append("file", file);
    try {
      const response = await fetch("/api/documents", { method: "POST", body: form });
      if (response.ok) {
        setStatus("");
        await refresh();
      } else {
        const body = await response.json().catch(() => null);
        setStatus(body?.detail ?? "Upload failed.");
      }
    } catch {
      setStatus("Could not reach the server.");
    }
    input.value = ""; // lets you pick the same file again
  }

  async function remove(id: string) {
    await fetch(`/api/documents/${id}`, { method: "DELETE" });
    await refresh();
  }

  return (
    <aside>
      <label>
        Upload PDF <input type="file" accept="application/pdf" onChange={upload} />
      </label>
      {status && <p>{status}</p>}
      <ul>
        {docs.map((doc) => (
          <li key={doc.id}>
            {doc.filename} <button onClick={() => remove(doc.id)}>Remove</button>
          </li>
        ))}
      </ul>
    </aside>
  );
}
