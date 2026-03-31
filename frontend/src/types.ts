export type AuthUser = {
  id: string;
  email: string;
  full_name?: string | null;
  created_at: string;
};

export type TokenResponse = {
  access_token: string;
  token_type: string;
  user: AuthUser;
};

export type Video = {
  id: string;
  original_filename: string;
  mime_type: string;
  status: "uploaded" | "queued" | "processing" | "completed" | "failed";
  size_bytes: number;
  duration_seconds?: number | null;
  created_at: string;
};

export type VideoUploadResponse = {
  video: Video;
};

export type AnalyzeVideoResponse = {
  analysis_id: string;
  video_id: string;
  task_id: string;
  status: "queued" | "processing" | "completed" | "failed";
};

export type TimelinePoint = {
  time: number;
  value?: number;
  score?: number;
  label?: string;
};

export type AnalysisReport = {
  score: number;
  voice_delivery: number;
  body_language: number;
  facial_expressions: number;
  speech_clarity: number;
  confidence: number;
  tone_variation: number;
  speaking_pace: number;
  body_posture: number;
  hand_gestures: number;
  eye_contact: number;
  overall_presentation_quality: number;
  strengths: string[];
  weaknesses: string[];
  improvements: string[];
  summary: string;
  timelines: {
    speech_pace: TimelinePoint[];
    gesture_frequency: TimelinePoint[];
    emotion: TimelinePoint[];
  };
  raw_scores?: Record<string, number>;
};

export type AnalysisResult = {
  id: string;
  video_id: string;
  status: "queued" | "processing" | "completed" | "failed";
  progress: number;
  final_score?: number | null;
  metrics_json?: Record<string, unknown> | null;
  report_json?: AnalysisReport | null;
  error_message?: string | null;
  task_id?: string | null;
  created_at: string;
  completed_at?: string | null;
  video?: Video | null;
};

