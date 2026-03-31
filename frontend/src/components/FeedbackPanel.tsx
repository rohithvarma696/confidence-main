import type { AnalysisReport } from "../types";

type FeedbackPanelProps = {
  report: AnalysisReport;
};

export function FeedbackPanel({ report }: FeedbackPanelProps) {
  return (
    <section className="feedback-grid">
      <article className="panel feedback-card">
        <div className="eyebrow">Strengths</div>
        <ul>
          {report.strengths.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </article>
      <article className="panel feedback-card">
        <div className="eyebrow">Weaknesses</div>
        <ul>
          {report.weaknesses.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </article>
      <article className="panel feedback-card">
        <div className="eyebrow">Improvements</div>
        <ul>
          {report.improvements.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </article>
    </section>
  );
}
