import { useRef } from "react";

function Slot({ label, file, onPick }) {
  const input = useRef(null);
  return (
    <div
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => {
        e.preventDefault();
        const f = e.dataTransfer.files?.[0];
        if (f?.type === "application/pdf") onPick(f);
      }}
      onClick={() => input.current?.click()}
      className="flex-1 cursor-pointer rounded-2xl border-2 border-dashed border-slate-700 p-8 text-center hover:border-slate-500"
    >
      <input
        ref={input}
        type="file"
        accept="application/pdf"
        className="hidden"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) onPick(f);
        }}
      />
      <div className="text-xs uppercase tracking-wide text-slate-400">{label}</div>
      <div className="mt-2 font-medium">
        {file ? file.name : "Drop / click PDF"}
      </div>
    </div>
  );
}

export default function CompareUpload({ fileA, fileB, setFileA, setFileB, onFight, loading }) {
  return (
    <div className="space-y-4">
      <div className="flex items-stretch gap-4">
        <Slot label="Challenger A" file={fileA} onPick={setFileA} />
        <div className="flex items-center text-2xl font-black text-slate-500">VS</div>
        <Slot label="Challenger B" file={fileB} onPick={setFileB} />
      </div>
      <button
        disabled={!fileA || !fileB || loading}
        onClick={onFight}
        className="w-full rounded-lg bg-indigo-600 px-4 py-3 font-bold hover:bg-indigo-500 disabled:opacity-40"
      >
        {loading ? "Mogging…" : "Fight!"}
      </button>
    </div>
  );
}
