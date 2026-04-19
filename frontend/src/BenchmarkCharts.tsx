import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export type BenchmarkResponse = {
  strategies: Array<{
    strategy: string;
    avg_latency_ms: number;
    redis_hit_rate_pct: number;
    avg_preloaded_per_run: number;
    total_reads: number;
  }>;
  per_trial: Record<string, number[]>;
};

const tooltipStyle = {
  backgroundColor: "#141a24",
  border: "1px solid #2a3548",
  borderRadius: 8,
  color: "#e8edf4",
};

const axisStyle = { fill: "#8b9cb3", fontSize: 11 };

export function BenchmarkCharts({ data }: { data: BenchmarkResponse }) {
  const latencyRows = data.strategies.map((s) => ({
    name: s.strategy,
    ms: s.avg_latency_ms,
  }));
  const hitRows = data.strategies.map((s) => ({
    name: s.strategy,
    pct: s.redis_hit_rate_pct,
  }));

  const keys = Object.keys(data.per_trial);
  const n = keys.length ? data.per_trial[keys[0]]!.length : 0;
  const trialRows = Array.from({ length: n }, (_, i) => {
    const row: Record<string, string | number> = { trial: i + 1 };
    for (const k of keys) {
      row[k] = data.per_trial[k]![i] ?? 0;
    }
    return row;
  });

  return (
    <div className="charts-grid">
      <div className="chart-card">
        <h3 className="chart-title">Average latency (ms)</h3>
        <p className="chart-sub">Lower is better after cold start + burst reads</p>
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={latencyRows} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2a3548" />
            <XAxis dataKey="name" tick={axisStyle} />
            <YAxis tick={axisStyle} width={48} />
            <Tooltip contentStyle={tooltipStyle} />
            <Bar dataKey="ms" fill="#5eead4" radius={[6, 6, 0, 0]} name="ms" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="chart-card">
        <h3 className="chart-title">Redis hit rate (%)</h3>
        <p className="chart-sub">Share of burst reads served from cache</p>
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={hitRows} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2a3548" />
            <XAxis dataKey="name" tick={axisStyle} />
            <YAxis domain={[0, 100]} tick={axisStyle} width={40} />
            <Tooltip contentStyle={tooltipStyle} />
            <Bar dataKey="pct" fill="#a78bfa" radius={[6, 6, 0, 0]} name="%" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="chart-card chart-card--wide">
        <h3 className="chart-title">Avg latency per trial</h3>
        <p className="chart-sub">
          Each point is mean latency over one burst after a fresh cold start
        </p>
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={trialRows} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2a3548" />
            <XAxis dataKey="trial" tick={axisStyle} label={{ value: "Trial", fill: "#8b9cb3", fontSize: 11 }} />
            <YAxis tick={axisStyle} width={48} />
            <Tooltip contentStyle={tooltipStyle} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Line type="monotone" dataKey="none" name="none" stroke="#94a3b8" dot={false} strokeWidth={2} />
            <Line type="monotone" dataKey="static" name="static" stroke="#fbbf24" dot={false} strokeWidth={2} />
            <Line
              type="monotone"
              dataKey="predictive"
              name="predictive"
              stroke="#5eead4"
              dot={false}
              strokeWidth={2}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
