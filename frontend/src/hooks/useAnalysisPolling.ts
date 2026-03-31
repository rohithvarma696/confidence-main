import { useEffect, useState } from "react";

import { getAnalysisResult } from "../api/client";
import type { AnalysisResult } from "../types";

export function useAnalysisPolling(analysisId: string | null, token: string | null) {
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!analysisId || !token) {
      setResult(null);
      setError(null);
      setLoading(false);
      return;
    }

    let cancelled = false;
    let intervalId: number | undefined;

    const fetchLatest = async () => {
      try {
        setLoading(true);
        const payload = await getAnalysisResult(analysisId, token);
        if (cancelled) {
          return;
        }
        setResult(payload);
        setError(null);
        if (payload.status === "completed" || payload.status === "failed") {
          if (intervalId) {
            window.clearInterval(intervalId);
          }
        }
      } catch (fetchError) {
        if (!cancelled) {
          setError(fetchError instanceof Error ? fetchError.message : "Unable to fetch analysis result");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    };

    void fetchLatest();
    intervalId = window.setInterval(() => {
      void fetchLatest();
    }, 3000);

    return () => {
      cancelled = true;
      if (intervalId) {
        window.clearInterval(intervalId);
      }
    };
  }, [analysisId, token]);

  return { result, loading, error, setResult };
}
