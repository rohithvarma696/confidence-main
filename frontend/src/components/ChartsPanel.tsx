import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";

import type { AnalysisReport } from "../types";

type ChartsPanelProps = {
  report: AnalysisReport;
};

export function ChartsPanel({ report }: ChartsPanelProps) {
  return (
    <section className="chart-grid">
      <article className="panel chart-card">
        <div className="eyebrow">Speech pace</div>
        <h3>Words per minute over time</h3>
        <ResponsiveContainer height={260} width="100%">
          <LineChart data={report.timelines.speech_pace}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="time" />
            <YAxis />
            <Tooltip />
            <Line dataKey="value" dot={false} stroke="#ff6b3d" strokeWidth={3} type="monotone" />
          </LineChart>
        </ResponsiveContainer>
      </article>

      <article className="panel chart-card">
        <div className="eyebrow">Gesture rhythm</div>
        <h3>Hand gesture intensity</h3>
        <ResponsiveContainer height={260} width="100%">
          <BarChart data={report.timelines.gesture_frequency}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="time" />
            <YAxis />
            <Tooltip />
            <Bar dataKey="value" fill="#13786b" radius={[8, 8, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </article>

      <article className="panel chart-card chart-card-wide">
        <div className="eyebrow">Emotion trace</div>
        <h3>Facial or vocal engagement timeline</h3>
        <ResponsiveContainer height={260} width="100%">
          <AreaChart data={report.timelines.emotion}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="time" />
            <YAxis />
            <Tooltip formatter={(value, _, item) => [value, item.payload.label ?? "emotion"]} />
            <Area dataKey="score" fill="#0f4c81" fillOpacity={0.15} stroke="#0f4c81" strokeWidth={3} type="monotone" />
          </AreaChart>
        </ResponsiveContainer>
      </article>
    </section>
  );
}

