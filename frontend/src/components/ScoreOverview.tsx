import type { AnalysisReport } from "../types";

type ScoreOverviewProps = {
  report: AnalysisReport;
};

const scoreCards = [
  { key: "voice_delivery", label: "Voice delivery" },
  { key: "body_language", label: "Body language" },
  { key: "facial_expressions", label: "Facial presence" },
  { key: "speech_clarity", label: "Speech clarity" },
  { key: "confidence", label: "Confidence" },
  { key: "overall_presentation_quality", label: "Overall quality" }
] as const;

export function ScoreOverview({ report }: ScoreOverviewProps) {
  return (
    <section className="panel score-panel">
      <div className="score-hero">
        <div>
          <div className="eyebrow">AI evaluation</div>
          <h2>Presentation score</h2>
          <p className="muted">{report.summary}</p>
        </div>
        <div className="score-ring">
          <span>{report.score.toFixed(1)}</span>
          <small>out of 10</small>
        </div>
      </div>

      <div className="metric-grid">
        {scoreCards.map((card) => (
          <article className="metric-card" key={card.key}>
            <span>{card.label}</span>
            <strong>{report[card.key].toFixed(1)}</strong>
          </article>
        ))}
      </div>
    </section>
  );
}

