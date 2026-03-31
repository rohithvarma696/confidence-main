import { useEffect, useMemo, useState } from "react";

import { AuthPanel } from "./components/AuthPanel";
import { ChartsPanel } from "./components/ChartsPanel";
import { FeedbackPanel } from "./components/FeedbackPanel";
import { ProgressPanel } from "./components/ProgressPanel";
import { ScoreOverview } from "./components/ScoreOverview";
import { UploadPanel } from "./components/UploadPanel";
import { useAnalysisPolling } from "./hooks/useAnalysisPolling";
import type { AnalyzeVideoResponse, AuthUser, TokenResponse, Video } from "./types";

const STORAGE_KEY = "confidence-auth";

export default function App() {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<AuthUser | null>(null);
  const [video, setVideo] = useState<Video | null>(null);
  const [analysisId, setAnalysisId] = useState<string | null>(null);

  useEffect(() => {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return;
    }
    try {
      const parsed = JSON.parse(raw) as { token: string; user: AuthUser };
      setToken(parsed.token);
      setUser(parsed.user);
    } catch {
      window.localStorage.removeItem(STORAGE_KEY);
    }
  }, []);

  const { result, error } = useAnalysisPolling(analysisId, token);

  const report = useMemo(() => result?.report_json ?? null, [result]);

  const handleAuthenticated = (payload: TokenResponse) => {
    setToken(payload.access_token);
    setUser(payload.user);
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify({ token: payload.access_token, user: payload.user }));
  };

  const handleSignOut = () => {
    setToken(null);
    setUser(null);
    setVideo(null);
    setAnalysisId(null);
    window.localStorage.removeItem(STORAGE_KEY);
  };

  const handleVideoUploaded = (nextVideo: Video) => {
    setVideo(nextVideo);
    setAnalysisId(null);
  };

  const handleAnalysisQueued = (payload: AnalyzeVideoResponse) => {
    setAnalysisId(payload.analysis_id);
  };

  return (
    <main className="app-shell">
      <section className="hero">
        <div>
          <div className="eyebrow">Confidence AI Speech Coach</div>
          <h1>Score delivery, body language, and confidence from a single recorded speech.</h1>
          <p>
            This production-style app preprocesses mobile video, extracts speech and body-language signals, runs
            multimodal scoring, and returns a report with strengths, weaknesses, and coaching suggestions.
          </p>
        </div>
        {user ? (
          <div className="hero-card">
            <span className="muted">Signed in as</span>
            <strong>{user.full_name || user.email}</strong>
            <button className="secondary-button" onClick={handleSignOut} type="button">
              Sign out
            </button>
          </div>
        ) : (
          <div className="hero-card">
            <span className="muted">Pipeline stack</span>
            <strong>FastAPI + Celery + React + FFmpeg</strong>
            <small>Whisper, SpeechBrain, MediaPipe, DeepFace, and a local reasoning model</small>
          </div>
        )}
      </section>

      {!token || !user ? (
        <AuthPanel onAuthenticated={handleAuthenticated} />
      ) : (
        <>
          <UploadPanel token={token} video={video} onAnalysisQueued={handleAnalysisQueued} onVideoUploaded={handleVideoUploaded} />
          <ProgressPanel result={result} />
          {error ? <p className="status error dashboard-error">{error}</p> : null}
          {report ? (
            <>
              <ScoreOverview report={report} />
              <ChartsPanel report={report} />
              <FeedbackPanel report={report} />
            </>
          ) : null}
        </>
      )}
    </main>
  );
}
