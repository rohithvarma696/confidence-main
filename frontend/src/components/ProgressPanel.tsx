import type { AnalysisResult } from "../types";

type ProgressPanelProps = {
  result: AnalysisResult | null;
};

function progressLabel(progress: number) {
  if (progress < 0.2) return "Preparing assets";
  if (progress < 0.45) return "Preprocessing video";
  if (progress < 0.65) return "Analyzing audio";
  if (progress < 0.85) return "Reading body language";
  if (progress < 1) return "Composing final report";
  return "Finished";
}

export function ProgressPanel({ result }: ProgressPanelProps) {
  if (!result) {
    return null;
  }

  const percentage = Math.round(result.progress * 100);

  return (
    <section className="panel progress-panel">
      <div className="eyebrow">Pipeline status</div>
      <div className="progress-header">
        <h2>{result.status === "failed" ? "Analysis failed" : progressLabel(result.progress)}</h2>
        <span>{percentage}%</span>
      </div>
      <div className="progress-bar">
        <span style={{ width: `${percentage}%` }} />
      </div>
      <p className="muted">
        Status: <strong>{result.status}</strong>
      </p>
      {result.error_message ? <p className="status error">{result.error_message}</p> : null}
    </section>
  );
}

