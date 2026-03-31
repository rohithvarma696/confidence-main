import type { AnalyzeVideoResponse, AnalysisResult, TokenResponse, VideoUploadResponse } from "../types";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api";

async function request<T>(path: string, options: RequestInit = {}, token?: string): Promise<T> {
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers
  });

  if (!response.ok) {
    const payload = await response.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(payload.detail ?? "Request failed");
  }

  return (await response.json()) as T;
}

export function register(payload: { email: string; password: string; full_name?: string }) {
  return request("/auth/register", { method: "POST", body: JSON.stringify(payload) });
}

export function login(payload: { email: string; password: string }) {
  return request<TokenResponse>("/auth/login", { method: "POST", body: JSON.stringify(payload) });
}

export function uploadVideo(file: File, token: string) {
  const formData = new FormData();
  formData.append("file", file);
  return request<VideoUploadResponse>("/upload_video", { method: "POST", body: formData }, token);
}

export function analyzeVideo(videoId: string, token: string) {
  return request<AnalyzeVideoResponse>(
    "/analyze_video",
    { method: "POST", body: JSON.stringify({ video_id: videoId }) },
    token
  );
}

export function getAnalysisResult(analysisId: string, token: string) {
  return request<AnalysisResult>(`/analysis_result/${analysisId}`, { method: "GET" }, token);
}

