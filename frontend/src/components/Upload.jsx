import { useRef, useState } from "react";

export default function Upload({ onFile, loading }) {
  const [drag, setDrag] = useState(false);
  const input = useRef(null);

  function pick(files) {
    const f = files?.[0];
    if (f && f.type === "application/pdf") onFile(f);
  }

  return (
    <div
      onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
      onDragLeave={() => setDrag(false)}
      onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files); }}
      onClick={() => input.current?.click()}
      className={`cursor-pointer rounded-2xl border-2 border-dashed p-12 text-center transition
        ${drag ? "border-indigo-400 bg-indigo-500/10" : "border-slate-700 hover:border-slate-500"}`}
    >
      <input
        ref={input}
        type="file"
        accept="application/pdf"
        className="hidden"
        onChange={(e) => pick(e.target.files)}
      />
      <p className="text-lg font-medium">
        {loading ? "Scoring your resume…" : "Drop your resume PDF here"}
      </p>
      <p className="mt-1 text-sm text-slate-400">
        {loading ? "Parsing + judging locally via Ollama" : "or click to browse · text-based PDFs only"}
      </p>
    </div>
  );
}
