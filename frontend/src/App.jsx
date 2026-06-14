import { useState } from "react";
import { scoreResume } from "./api";
import Upload from "./components/Upload";
import Results from "./components/Results";

export default function App() {
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  async function handleFile(file) {
    setLoading(true);
    setError(null);
    try {
      setResult(await scoreResume(file));
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl px-6 py-12">
      <header className="mb-8 text-center">
        <h1 className="text-4xl font-black tracking-tight">
          CV<span className="text-indigo-400">-Mogger</span>
        </h1>
        <p className="mt-2 text-slate-400">
          Upload your resume. See which tier it mogs — and which it loses to.
        </p>
      </header>

      {!result && <Upload onFile={handleFile} loading={loading} />}

      {error && (
        <div className="mt-4 rounded-lg bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
          {error}
        </div>
      )}

      {result && <Results result={result} onReset={() => setResult(null)} />}
    </div>
  );
}
