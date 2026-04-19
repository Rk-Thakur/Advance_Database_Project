import { useCallback, useMemo, useState } from "react";
import { BenchmarkCharts, type BenchmarkResponse } from "./BenchmarkCharts";
import { apiRequest, docsUrl } from "./api";

type ProductResponse = {
  id: number;
  source: string;
  latency_ms: number;
  row: Record<string, unknown> | null;
};

type WorkloadResponse = {
  ok: boolean;
  profile: string;
  rounds: number;
  hot_ids: number[];
  hot_fraction: number;
  redis_hits: number;
  db_hits: number;
  seed: number | null;
};

type HistoryItem = {
  id: string;
  createdAt: string;
  data: BenchmarkResponse;
};

function parseHotIds(s: string): number[] {
  return s
    .split(/[, ]+/)
    .map((x) => parseInt(x.trim(), 10))
    .filter((n) => !Number.isNaN(n) && n > 0);
}

export default function App() {
  const [output, setOutput] = useState<string>("Run an action above…");
  const [outputErr, setOutputErr] = useState(false);
  const [idleSeconds, setIdleSeconds] = useState(0);
  const [preloadK, setPreloadK] = useState(20);
  const [productId, setProductId] = useState(1);
  const [busy, setBusy] = useState<string | null>(null);
  const [productHit, setProductHit] = useState<ProductResponse | null>(null);
  const [benchmarkTrials, setBenchmarkTrials] = useState(20);
  const [benchmarkBurst, setBenchmarkBurst] = useState(35);
  const [benchmarkHotIds, setBenchmarkHotIds] = useState("1,2,3,4,5");
  const [benchmarkSeed, setBenchmarkSeed] = useState("");
  const [benchmarkData, setBenchmarkData] = useState<BenchmarkResponse | null>(null);
  const [benchmarkHistory, setBenchmarkHistory] = useState<HistoryItem[]>([]);
  const [workloadProfile, setWorkloadProfile] = useState("burst_hot");
  const [workloadRounds, setWorkloadRounds] = useState(800);
  const [workloadHotFraction, setWorkloadHotFraction] = useState(0.82);
  const [workloadHotIds, setWorkloadHotIds] = useState("1,2,3,4,5");
  const [workloadSeed, setWorkloadSeed] = useState("");

  const kpi = useMemo(() => {
    if (!benchmarkData) return null;
    const byName = Object.fromEntries(
      benchmarkData.strategies.map((s) => [s.strategy, s])
    );
    const none = byName.none;
    const predictive = byName.predictive;
    if (!none || !predictive || none.avg_latency_ms <= 0) return null;
    const latencyDropPct = ((none.avg_latency_ms - predictive.avg_latency_ms) / none.avg_latency_ms) * 100;
    const hitGain = predictive.redis_hit_rate_pct - none.redis_hit_rate_pct;
    return {
      latencyDropPct,
      hitGain,
      noneLatency: none.avg_latency_ms,
      predictiveLatency: predictive.avg_latency_ms,
      predictiveHitRate: predictive.redis_hit_rate_pct,
    };
  }, [benchmarkData]);

  const run = useCallback(async (key: string, fn: () => Promise<unknown>) => {
    setBusy(key);
    setOutputErr(false);
    if (key !== "product") setProductHit(null);
    try {
      const data = await fn();
      setOutput(JSON.stringify(data, null, 2));
    } catch (e) {
      setOutput(String(e instanceof Error ? e.message : e));
      setOutputErr(true);
    } finally {
      setBusy(null);
    }
  }, []);

  const onHealth = () =>
    run("health", () => apiRequest("/health"));

  const onColdStart = () =>
    run("cold", () =>
      apiRequest("/simulate/cold_start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ idle_seconds: idleSeconds }),
      })
    );

  const onPreload = () =>
    run("preload", () =>
      apiRequest(`/preload/predictive?k=${encodeURIComponent(preloadK)}`, {
        method: "POST",
      })
    );

  const onProduct = () =>
    run("product", async () => {
      if (!productId || productId < 1) {
        throw new Error("Enter a valid product id (≥ 1).");
      }
      const data = (await apiRequest(`/product/${encodeURIComponent(productId)}`)) as ProductResponse;
      setProductHit(data);
      return data;
    });

  const onBenchmark = () =>
    run("benchmark", async () => {
      const hot = parseHotIds(benchmarkHotIds);
      if (hot.length === 0) {
        throw new Error("Enter at least one hot product id (e.g. 1,2,3,4,5).");
      }
      const seedStr = benchmarkSeed.trim();
      const seed = seedStr === "" ? null : parseInt(seedStr, 10);
      if (seedStr !== "" && Number.isNaN(seed!)) {
        throw new Error("Seed must be an integer or empty.");
      }
      const payload = {
        trials: benchmarkTrials,
        burst: benchmarkBurst,
        hot_ids: hot,
        k: preloadK,
        static_start_id: 150,
        idle_seconds: idleSeconds,
        seed,
      };
      const data = (await apiRequest("/benchmark/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      })) as BenchmarkResponse;
      setBenchmarkData(data);
      setBenchmarkHistory((prev) => [
        {
          id: `${Date.now()}`,
          createdAt: new Date().toLocaleTimeString(),
          data,
        },
        ...prev,
      ].slice(0, 5));
      return data;
    });

  const onGenerateWorkload = () =>
    run("workload", async () => {
      const hot = parseHotIds(workloadHotIds);
      if (hot.length === 0) {
        throw new Error("Enter valid hot ids for workload (e.g. 1,2,3,4,5).");
      }
      const seedStr = workloadSeed.trim();
      const seed = seedStr === "" ? null : parseInt(seedStr, 10);
      if (seedStr !== "" && Number.isNaN(seed!)) {
        throw new Error("Workload seed must be an integer or empty.");
      }
      const payload = {
        profile: workloadProfile,
        rounds: workloadRounds,
        hot_ids: hot,
        hot_fraction: workloadHotFraction,
        seed,
      };
      const data = (await apiRequest("/workload/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      })) as WorkloadResponse;
      return data;
    });

  const exportBenchmarkJson = () => {
    if (!benchmarkData) return;
    const blob = new Blob([JSON.stringify(benchmarkData, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `benchmark-${new Date().toISOString().replace(/[:.]/g, "-")}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const workflowSteps = [
    "1. Generate workload",
    "2. Simulate cold start",
    "3. Predictive preload",
    "4. Run benchmark",
    "5. Compare charts",
  ];

  const historyComparisons = useMemo(() => {
    return benchmarkHistory.map((item) => {
      const by = Object.fromEntries(item.data.strategies.map((s) => [s.strategy, s]));
      const none = by.none;
      const predictive = by.predictive;
      const improvement =
        none && predictive && none.avg_latency_ms > 0
          ? ((none.avg_latency_ms - predictive.avg_latency_ms) / none.avg_latency_ms) * 100
          : 0;
      return {
        ...item,
        improvement,
        predictiveHit: predictive?.redis_hit_rate_pct ?? 0,
      };
    });
  }, [benchmarkHistory]);

  return (
    <div className="layout">
      <header className="header">
        <div className="header__brand">
          <span className={"logo" + (busy === "benchmark" ? " logo--busy" : "")} aria-hidden="true">
            ◇
          </span>
          <div>
            <h1>Predictive preload demo</h1>
            <p className="tagline">
              Simulate idle → cold cache → optional preload → measure reads (Postgres + Redis)
            </p>
          </div>
        </div>
        <a className="header__docs" href={docsUrl()} target="_blank" rel="noopener noreferrer">
          OpenAPI docs
        </a>
      </header>

      <section className="workflow card card--wide">
        <h2 className="workflow__title">Recommended flow</h2>
        <div className="workflow__steps">
          {workflowSteps.map((s) => (
            <span key={s} className="workflow__step">
              {s}
            </span>
          ))}
        </div>
      </section>

      <main className="grid">
        <section className="card" aria-labelledby="health-title">
          <h2 id="health-title">Health</h2>
          <p className="card__hint">Check API and backing services from the browser.</p>
          <button
            type="button"
            className="btn btn--primary"
            disabled={busy !== null}
            onClick={onHealth}
          >
            Ping <code>/health</code>
          </button>
        </section>

        <section className="card" aria-labelledby="cold-title">
          <h2 id="cold-title">Cold start</h2>
          <p className="card__hint">
            Phase 3: optional idle wait, then drop all <code>warm:*</code> Redis keys.
          </p>
          <label className="field">
            <span className="field__label">Idle seconds (before cache clear)</span>
            <input
              type="number"
              min={0}
              step={0.5}
              value={idleSeconds}
              onChange={(e) => setIdleSeconds(Number(e.target.value))}
            />
          </label>
          <button
            type="button"
            className="btn btn--warn"
            disabled={busy !== null}
            onClick={onColdStart}
          >
            POST <code>/simulate/cold_start</code>
          </button>
        </section>

        <section className="card" aria-labelledby="preload-title">
          <h2 id="preload-title">Predictive preload</h2>
          <p className="card__hint">
            Top‑K hot products from <code>access_log</code> → load into Redis.
          </p>
          <label className="field">
            <span className="field__label">K (max items)</span>
            <input
              type="number"
              min={1}
              max={200}
              value={preloadK}
              onChange={(e) => setPreloadK(Number(e.target.value))}
            />
          </label>
          <button
            type="button"
            className="btn btn--accent"
            disabled={busy !== null}
            onClick={onPreload}
          >
            POST <code>/preload/predictive</code>
          </button>
        </section>

        <section className="card card--wide" aria-labelledby="product-title">
          <h2 id="product-title">Product read</h2>
          <p className="card__hint">Redis first, else Postgres. Access is logged for the predictor.</p>
          <div className="row">
            <label className="field field--inline">
              <span className="field__label">Product id</span>
              <input
                type="number"
                min={1}
                max={10000}
                value={productId}
                onChange={(e) => setProductId(Number(e.target.value))}
              />
            </label>
            <button
              type="button"
              className="btn btn--primary"
              disabled={busy !== null}
              onClick={onProduct}
            >
              GET <code>/product/{"{id}"}</code>
            </button>
          </div>
          {productHit && (
            <div className="result-inline">
              <span
                className={
                  "pill " +
                  (productHit.source === "redis" ? "pill--redis" : "pill--postgres")
                }
              >
                {productHit.source === "redis" ? "Redis" : "Postgres"}
              </span>
              <span className="muted">{productHit.latency_ms.toFixed(3)} ms</span>
            </div>
          )}
        </section>

        <section className="card card--wide" aria-labelledby="bench-title">
          <h2>Workload generator</h2>
          <p className="card__hint">
            Generate logged traffic from UI (same as script). Do this before running benchmark.
          </p>
          <div className="row" style={{ alignItems: "flex-end", marginBottom: "0.75rem" }}>
            <label className="field field--inline">
              <span className="field__label">Profile</span>
              <select
                className="select-input"
                value={workloadProfile}
                onChange={(e) => {
                  const next = e.target.value;
                  setWorkloadProfile(next);
                  if (next === "burst_hot") {
                    setWorkloadRounds(800);
                    setWorkloadHotFraction(0.82);
                    setWorkloadHotIds("1,2,3,4,5");
                  } else if (next === "mixed_catalog") {
                    setWorkloadRounds(600);
                    setWorkloadHotFraction(0.45);
                    setWorkloadHotIds("10,20,30,40,50");
                  }
                }}
              >
                <option value="burst_hot">burst_hot</option>
                <option value="mixed_catalog">mixed_catalog</option>
                <option value="custom">custom</option>
              </select>
            </label>
            <label className="field field--inline">
              <span className="field__label">Rounds</span>
              <input
                type="number"
                min={1}
                max={20000}
                value={workloadRounds}
                onChange={(e) => setWorkloadRounds(Number(e.target.value))}
              />
            </label>
            <label className="field field--inline">
              <span className="field__label">Hot fraction</span>
              <input
                type="number"
                min={0}
                max={1}
                step={0.01}
                value={workloadHotFraction}
                onChange={(e) => setWorkloadHotFraction(Number(e.target.value))}
              />
            </label>
            <label className="field field--inline" style={{ flex: 2, maxWidth: 220 }}>
              <span className="field__label">Hot ids</span>
              <input
                type="text"
                value={workloadHotIds}
                onChange={(e) => setWorkloadHotIds(e.target.value)}
                style={{ maxWidth: "100%" }}
              />
            </label>
            <label className="field field--inline">
              <span className="field__label">Seed (optional)</span>
              <input
                type="text"
                value={workloadSeed}
                onChange={(e) => setWorkloadSeed(e.target.value)}
              />
            </label>
            <button
              type="button"
              className="btn btn--primary"
              disabled={busy !== null}
              onClick={onGenerateWorkload}
            >
              {busy === "workload" ? "Generating…" : "Generate workload"}
            </button>
          </div>
        </section>

        <section className="card card--wide" aria-labelledby="bench-title">
          <h2 id="bench-title">Benchmark &amp; charts</h2>
          <p className="card__hint">
            Runs <strong>none</strong> vs <strong>static</strong> vs <strong>predictive</strong> (can take several
            seconds). Generate workload first so <code>access_log</code> has history for predictive preload.
          </p>
          <div className="row" style={{ alignItems: "flex-end", marginBottom: "0.75rem" }}>
            <label className="field field--inline">
              <span className="field__label">Trials / strategy</span>
              <input
                type="number"
                min={1}
                max={120}
                value={benchmarkTrials}
                onChange={(e) => setBenchmarkTrials(Number(e.target.value))}
              />
            </label>
            <label className="field field--inline">
              <span className="field__label">Burst reads / trial</span>
              <input
                type="number"
                min={1}
                max={200}
                value={benchmarkBurst}
                onChange={(e) => setBenchmarkBurst(Number(e.target.value))}
              />
            </label>
            <label className="field field--inline" style={{ flex: 2, maxWidth: 220 }}>
              <span className="field__label">Hot ids</span>
              <input
                type="text"
                value={benchmarkHotIds}
                onChange={(e) => setBenchmarkHotIds(e.target.value)}
                style={{ maxWidth: "100%" }}
              />
            </label>
            <label className="field field--inline">
              <span className="field__label">Seed (optional)</span>
              <input
                type="text"
                placeholder="random"
                value={benchmarkSeed}
                onChange={(e) => setBenchmarkSeed(e.target.value)}
              />
            </label>
            <button
              type="button"
              className="btn btn--accent"
              disabled={busy !== null}
              onClick={onBenchmark}
            >
              {busy === "benchmark" ? "Running benchmark…" : "Run benchmark"}
            </button>
          </div>
          <p className="card__hint" style={{ marginBottom: 0 }}>
            Uses <strong>K</strong> from Predictive preload above and <strong>idle</strong> from Cold start for each
            trial.
          </p>
          {busy === "benchmark" && (
            <>
              <p className="card__hint benchmark-running">
                Running full comparison. Keep this tab open; results and charts will appear automatically.
              </p>
              <div className="progress-anim" aria-hidden="true">
                <span className="progress-anim__bar" />
              </div>
            </>
          )}
        </section>
      </main>

      {benchmarkData && (
        <section className="card card--wide" style={{ marginTop: "1rem", borderStyle: "solid" }}>
          <div className="results-head">
            <h2 style={{ marginTop: 0 }}>Results</h2>
            <button type="button" className="btn btn--ghost btn--sm" onClick={exportBenchmarkJson}>
              Export JSON
            </button>
          </div>
          {kpi && (
            <div className="kpi-grid">
              <div className="kpi-card">
                <span className="kpi-label">Latency improvement</span>
                <strong className="kpi-value">{kpi.latencyDropPct.toFixed(1)}%</strong>
                <span className="kpi-note">
                  none {kpi.noneLatency.toFixed(3)} ms → predictive {kpi.predictiveLatency.toFixed(3)} ms
                </span>
              </div>
              <div className="kpi-card">
                <span className="kpi-label">Predictive hit rate</span>
                <strong className="kpi-value">{kpi.predictiveHitRate.toFixed(1)}%</strong>
                <span className="kpi-note">gain vs none: +{kpi.hitGain.toFixed(1)} points</span>
              </div>
            </div>
          )}
          <BenchmarkCharts data={benchmarkData} />
        </section>
      )}

      {historyComparisons.length > 0 && (
        <section className="card card--wide" style={{ marginTop: "1rem" }}>
          <h2 style={{ marginTop: 0 }}>Recent benchmark runs</h2>
          <p className="card__hint">Keeps last 5 runs so you can compare parameter changes.</p>
          <div className="history-grid">
            {historyComparisons.map((h) => (
              <button
                type="button"
                key={h.id}
                className="history-card"
                onClick={() => {
                  setBenchmarkData(h.data);
                  setOutput(JSON.stringify(h.data, null, 2));
                }}
              >
                <span className="history-time">{h.createdAt}</span>
                <strong className="history-main">{h.improvement.toFixed(1)}% faster</strong>
                <span className="history-sub">predictive hit {h.predictiveHit.toFixed(1)}%</span>
                <span className="history-sub">click to load this run</span>
              </button>
            ))}
          </div>
        </section>
      )}

      <section className="panel" aria-labelledby="out-title">
        <div className="panel__head">
          <h2 id="out-title">Last response</h2>
          <button
            type="button"
            className="btn btn--ghost btn--sm"
            title="Clear output"
            onClick={() => {
              setOutput("Run an action above…");
              setOutputErr(false);
              setProductHit(null);
              setBenchmarkData(null);
            }}
          >
            Clear
          </button>
        </div>
        <pre className={"panel__body" + (outputErr ? " err" : "")}>{output}</pre>
      </section>

      <footer className="footer">
        <span>Advance Database Project · React + FastAPI + Postgres + Redis</span>
      </footer>
    </div>
  );
}
