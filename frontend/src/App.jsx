import { useState } from "react";
import { compareResumes, scoreResume } from "./api";
import Upload from "./components/Upload";
import Results from "./components/Results";
import CompareUpload from "./components/CompareUpload";
import ComparisonResults from "./components/ComparisonResults";

export default function App() {
  const [mode, setMode] = useState("single"); // "single" | "1v1"
  const [cohort, setCohort] = useState("intern"); // "intern" | "job" — target you're benchmarked against
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // single
  const [result, setResult] = useState(null);
  // 1v1
  const [fileA, setFileA] = useState(null);
  const [fileB, setFileB] = useState(null);
  const [comparison, setComparison] = useState(null);

  function resetAll() {
    setResult(null);
    setComparison(null);
    setError(null);
  }

  function switchMode(m) {
    setMode(m);
    setFileA(null);
    setFileB(null);
    resetAll();
  }

  async function run(fn) {
    setLoading(true);
    setError(null);
    try {
      return await fn();
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  const handleScore = (file) => run(async () => setResult(await scoreResume(file, cohort)));
  const handleFight = () =>
    run(async () => setComparison(await compareResumes(fileA, fileB, cohort)));

  const showingResult = result || comparison;

  return (
    <div className="mx-auto max-w-3xl px-6 py-12">
      <header className="mb-6 text-center">
        <h1 className="text-4xl font-black tracking-tight">
          CV<span className="text-indigo-400">-Mogger</span>
        </h1>
        <p className="mt-2 text-slate-400">
          Score your resume against the mog tiers — or pit two head-to-head.
        </p>
      </header>

      {!showingResult && (
        <>
          <div className="mb-3 flex justify-center gap-2">
            {[
              ["intern", "🎓 Intern"],
              ["job", "💼 Job"],
            ].map(([c, label]) => (
              <button
                key={c}
                onClick={() => setCohort(c)}
                className={`rounded-full px-4 py-1.5 text-sm font-medium ${
                  cohort === c ? "bg-emerald-600" : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
          <div className="mb-6 flex justify-center gap-2">
            {[
              ["single", "Score (vs tiers)"],
              ["1v1", "1v1 Mogging"],
            ].map(([m, label]) => (
              <button
                key={m}
                onClick={() => switchMode(m)}
                className={`rounded-full px-4 py-1.5 text-sm font-medium ${
                  mode === m ? "bg-indigo-600" : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </>
      )}

      {mode === "single" && !result && <Upload onFile={handleScore} loading={loading} />}
      {mode === "1v1" && !comparison && (
        <CompareUpload
          fileA={fileA}
          fileB={fileB}
          setFileA={setFileA}
          setFileB={setFileB}
          onFight={handleFight}
          loading={loading}
        />
      )}

      {error && (
        <div className="mt-4 rounded-lg bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
          {error}
        </div>
      )}

      {result && <Results result={result} onReset={resetAll} />}
      {comparison && <ComparisonResults result={comparison} onReset={resetAll} />}
    </div>
  );
}
