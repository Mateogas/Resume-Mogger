// API base:
//  - dev: VITE_API_BASE_URL unset -> "/api" -> Vite dev proxy -> http://localhost:8000
//  - prod: VITE_API_BASE_URL = backend URL (e.g. https://cv-mogger.onrender.com)
const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";

async function postForm(path, form) {
  const resp = await fetch(`${API_BASE}${path}`, { method: "POST", body: form });
  const data = await resp.json().catch(() => null);
  if (!resp.ok) {
    // Typed error contract (backend plan §6): { detail: { code, message } }
    const err = data?.detail ?? { code: "internal", message: "Request failed" };
    throw new Error(err.message || err.code);
  }
  return data;
}

export async function scoreResume(file, cohort = "intern") {
  const form = new FormData();
  form.append("file", file);
  form.append("cohort", cohort);
  return postForm("/resume/score", form);
}

export async function compareResumes(fileA, fileB, cohort = "intern") {
  const form = new FormData();
  form.append("file_a", fileA);
  form.append("file_b", fileB);
  form.append("cohort", cohort);
  return postForm("/resume/compare", form);
}
