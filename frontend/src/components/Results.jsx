import {
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
} from "recharts";

const VERDICT_STYLE = {
  mogs: "text-emerald-400",
  matches: "text-amber-400",
  loses: "text-rose-400",
};

export default function Results({ result, onReset }) {
  const { scores, placement, feedback, flags } = result;
  const radarData = scores.dimensions.map((d) => ({
    dim: d.dimension,
    score: d.score,
  }));

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <div className="text-sm uppercase tracking-wide text-slate-400">Tier</div>
          <div className="text-3xl font-bold">{placement.tier_name}</div>
          <p className="mt-1 max-w-md text-sm text-slate-400">{placement.blurb}</p>
        </div>
        <div className="text-right">
          <div className="text-sm uppercase tracking-wide text-slate-400">Overall</div>
          <div className="text-5xl font-black text-indigo-400">{scores.overall}</div>
        </div>
      </div>

      {flags?.includes("judge_unavailable") && (
        <div className="rounded-lg bg-amber-500/10 px-4 py-2 text-sm text-amber-300">
          LLM judge unavailable — showing deterministic score only.
        </div>
      )}

      <div className="grid gap-6 md:grid-cols-2">
        <div className="rounded-2xl bg-slate-900 p-4">
          <h3 className="mb-2 font-semibold">Dimension breakdown</h3>
          <ResponsiveContainer width="100%" height={280}>
            <RadarChart data={radarData}>
              <PolarGrid stroke="#334155" />
              <PolarAngleAxis dataKey="dim" tick={{ fill: "#94a3b8", fontSize: 12 }} />
              <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
              <Radar dataKey="score" stroke="#818cf8" fill="#6366f1" fillOpacity={0.5} />
            </RadarChart>
          </ResponsiveContainer>
        </div>

        <div className="rounded-2xl bg-slate-900 p-4">
          <h3 className="mb-2 font-semibold">Head-to-head</h3>
          <ul className="space-y-2">
            {placement.verdicts.map((v) => (
              <li key={v.tier_id} className="flex justify-between text-sm">
                <span className="text-slate-300">{v.tier_name}</span>
                <span className={`font-semibold ${VERDICT_STYLE[v.result]}`}>{v.result}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="rounded-2xl bg-slate-900 p-4">
        <h3 className="mb-2 font-semibold">How to climb</h3>
        <ul className="list-disc space-y-1 pl-5 text-sm text-slate-300">
          {feedback.map((f, i) => (
            <li key={i}>{f}</li>
          ))}
        </ul>
      </div>

      <button
        onClick={onReset}
        className="rounded-lg bg-indigo-600 px-4 py-2 font-medium hover:bg-indigo-500"
      >
        Score another
      </button>
    </div>
  );
}
