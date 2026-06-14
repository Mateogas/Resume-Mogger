import {
  Legend,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
} from "recharts";

const A_COLOR = "#818cf8"; // indigo
const B_COLOR = "#f472b6"; // pink

function nameOf(result, fallback) {
  return result.parsed?.contact?.name || fallback;
}

export default function ComparisonResults({ result, onReset }) {
  const { a, b, dimensions, a_wins, b_wins, overall_winner } = result;
  const nameA = nameOf(a, "Challenger A");
  const nameB = nameOf(b, "Challenger B");

  const radarData = dimensions.map((d) => ({
    dim: d.dimension,
    A: d.a_score,
    B: d.b_score,
  }));

  const winnerLabel =
    overall_winner === "tie" ? "Dead heat" : `${overall_winner === "a" ? nameA : nameB} mogs`;
  const winnerColor =
    overall_winner === "tie" ? "text-amber-400" : overall_winner === "a" ? "text-indigo-400" : "text-pink-400";

  return (
    <div className="space-y-6">
      <div className="rounded-2xl bg-slate-900 p-6 text-center">
        <div className="text-sm uppercase tracking-wide text-slate-400">Winner</div>
        <div className={`text-3xl font-black ${winnerColor}`}>{winnerLabel}</div>
        <div className="mt-1 text-sm text-slate-400">
          {a.scores.overall} vs {b.scores.overall} overall · dimensions {a_wins}–{b_wins}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        {[
          { r: a, name: nameA, color: "text-indigo-400" },
          { r: b, name: nameB, color: "text-pink-400" },
        ].map(({ r, name, color }) => (
          <div key={name} className="rounded-2xl bg-slate-900 p-4 text-center">
            <div className={`truncate font-semibold ${color}`}>{name}</div>
            <div className="text-4xl font-black">{r.scores.overall}</div>
            <div className="text-xs text-slate-400">{r.placement.tier_name}</div>
          </div>
        ))}
      </div>

      <div className="rounded-2xl bg-slate-900 p-4">
        <h3 className="mb-2 font-semibold">Head-to-head by dimension</h3>
        <ResponsiveContainer width="100%" height={300}>
          <RadarChart data={radarData}>
            <PolarGrid stroke="#334155" />
            <PolarAngleAxis dataKey="dim" tick={{ fill: "#94a3b8", fontSize: 12 }} />
            <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
            <Radar name={nameA} dataKey="A" stroke={A_COLOR} fill={A_COLOR} fillOpacity={0.4} />
            <Radar name={nameB} dataKey="B" stroke={B_COLOR} fill={B_COLOR} fillOpacity={0.4} />
            <Legend />
          </RadarChart>
        </ResponsiveContainer>

        <ul className="mt-3 space-y-1 text-sm">
          {dimensions.map((d) => (
            <li key={d.dimension} className="flex items-center justify-between">
              <span className="text-slate-300">{d.dimension}</span>
              <span className="flex items-center gap-2">
                <span className={d.winner === "a" ? "font-bold text-indigo-400" : "text-slate-400"}>
                  {d.a_score}
                </span>
                <span className="text-slate-600">·</span>
                <span className={d.winner === "b" ? "font-bold text-pink-400" : "text-slate-400"}>
                  {d.b_score}
                </span>
              </span>
            </li>
          ))}
        </ul>
      </div>

      <button
        onClick={onReset}
        className="rounded-lg bg-indigo-600 px-4 py-2 font-medium hover:bg-indigo-500"
      >
        New match
      </button>
    </div>
  );
}
