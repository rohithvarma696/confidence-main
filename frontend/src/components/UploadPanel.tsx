import { useMemo, useState } from "react";

import { analyzeVideo, uploadVideo } from "../api/client";
import type { AnalyzeVideoResponse, Video } from "../types";

type UploadPanelProps = {
  token: string;
  video: Video | null;
  onVideoUploaded: (video: Video) => void;
  onAnalysisQueued: (analysis: AnalyzeVideoResponse) => void;
};

function formatBytes(bytes: number) {
  if (!bytes) return "0 MB";
  const units = ["B", "KB", "MB", "GB"];
  const order = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  return `${(bytes / 1024 ** order).toFixed(order === 0 ? 0 : 1)} ${units[order]}`;
}

export function UploadPanel({ token, video, onVideoUploaded, onAnalysisQueued }: UploadPanelProps) {
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState<"upload" | "analyze" | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const fileSummary = useMemo(() => {
    if (!file) return null;
    return `${file.name} | ${formatBytes(file.size)}`;
  }, [file]);

  const handleUpload = async () => {
    if (!file) return;
    try {
      setBusy("upload");
      setError(null);
      const response = await uploadVideo(file, token);
      onVideoUploaded(response.video);
      setMessage("Video uploaded successfully. Start AI analysis when you're ready.");
    } catch (uploadError) {
      setError(uploadError instanceof Error ? uploadError.message : "Upload failed");
    } finally {
      setBusy(null);
    }
  };

  const handleAnalyze = async () => {
    if (!video) return;
    try {
      setBusy("analyze");
      setError(null);
      const response = await analyzeVideo(video.id, token);
      onAnalysisQueued(response);
      setMessage("Analysis job queued. The dashboard will keep polling until the report is ready.");
    } catch (analysisError) {
      setError(analysisError instanceof Error ? analysisError.message : "Analysis start failed");
    } finally {
      setBusy(null);
    }
  };

  return (
    <section className="panel upload-panel">
      <div className="eyebrow">Upload speech video</div>
      <h2>Bring in a phone recording</h2>
      <p className="muted">
        Accepted formats include MP4, MOV, M4V, AVI, and MKV. The backend compresses to 720p at 10 FPS before
        analysis.
      </p>

      <label className="file-drop">
        <input
          accept="video/mp4,video/quicktime,video/x-m4v,video/x-msvideo,video/x-matroska"
          onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          type="file"
        />
        <span>{fileSummary ?? "Choose a recorded speech video"}</span>
      </label>

      <div className="button-row">
        <button className="primary-button" disabled={!file || busy !== null} onClick={handleUpload} type="button">
          {busy === "upload" ? "Uploading..." : "Upload video"}
        </button>
        <button className="secondary-button" disabled={!video || busy !== null} onClick={handleAnalyze} type="button">
          {busy === "analyze" ? "Queueing..." : "Analyze video"}
        </button>
      </div>

      {video ? (
        <div className="info-badge">
          Current video: <strong>{video.original_filename}</strong>
        </div>
      ) : null}
      {message ? <p className="status ok">{message}</p> : null}
      {error ? <p className="status error">{error}</p> : null}
    </section>
  );
}
