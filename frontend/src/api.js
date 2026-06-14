// Calls go through the Vite dev proxy (/api -> http://localhost:8000).
export async function scoreResume(file) {
  const form = new FormData();
  form.append("file", file);
  const resp = await fetch("/api/resume/score", { method: "POST", body: form });
  const data = await resp.json().catch(() => null);
  if (!resp.ok) {
    // Typed error contract (backend plan §6): { detail: { code, message } }
    const err = data?.detail ?? { code: "internal", message: "Request failed" };
    throw new Error(err.message || err.code);
  }
  return data;
}

export async function compareResumes(fileA, fileB) {
  const form = new FormData();
  form.append("file_a", fileA);
  form.append("file_b", fileB);
  const resp = await fetch("/api/resume/compare", { method: "POST", body: form });
  const data = await resp.json().catch(() => null);
  if (!resp.ok) {
    const err = data?.detail ?? { code: "internal", message: "Request failed" };
    throw new Error(err.message || err.code);
  }
  return data;
}
