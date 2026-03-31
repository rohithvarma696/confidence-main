# System Architecture

## Architecture Diagram

```mermaid
flowchart LR
    U[User with phone-recorded speech video] --> F[React Frontend]
    F -->|JWT login, upload, polling| A[FastAPI API]
    A -->|metadata and scores| P[(PostgreSQL)]
    A -->|enqueue job| R[(Redis)]
    R --> C[Celery Worker]
    A -->|store original upload| S[(S3-compatible object storage)]
    C -->|download source video| S
    C --> V[FFmpeg preprocessing]
    V --> AU[Audio analysis\nWhisper + SpeechBrain + pyAudioAnalysis]
    V --> PO[Pose analysis\nMediaPipe]
    V --> FA[Face analysis\nDeepFace + Face Mesh]
    AU --> SC[Scoring engine]
    PO --> SC
    FA --> SC
    SC --> LLM[Local reasoning model\nQwen or LLaMA]
    LLM --> P
    P --> A
    A --> F
```

## Processing Flow

1. The frontend authenticates the user and uploads a speech video.
2. The FastAPI service validates the file and stores it in S3-compatible storage.
3. A Celery task is queued in Redis and tracked in `analysis_results`.
4. The worker downloads the original video, compresses it with FFmpeg, extracts audio, and samples frames.
5. Audio, pose, and facial pipelines run independently on the preprocessed artifacts.
6. The scoring engine converts raw metrics into weighted category scores.
7. A local reasoning model or deterministic fallback produces strengths, weaknesses, and coaching suggestions.
8. The frontend polls for completion and renders the final dashboard with charts.

## Folder Structure

```text
confidence/
|- backend/
|  |- app/
|  |  |- api/
|  |  |- audio_analysis/
|  |  |- core/
|  |  |- db/
|  |  |- face_analysis/
|  |  |- llm_reasoning/
|  |  |- models/
|  |  |- pose_analysis/
|  |  |- schemas/
|  |  |- scoring_engine/
|  |  |- services/
|  |  |- tasks/
|  |  |- utils/
|  |  |- video_processing/
|  |  `- workers/
|  |- .env.example
|  |- Dockerfile
|  `- requirements.txt
|- frontend/
|  |- src/
|  |  |- api/
|  |  |- components/
|  |  |- hooks/
|  |  |- styles/
|  |  `- types.ts
|  |- Dockerfile
|  |- nginx.conf
|  `- package.json
|- docs/
|  `- system-architecture.md
|- sample_data/
|  |- expected_reports/
|  `- videos/
|- docker-compose.yml
`- README.md
```

## Performance Notes

- Video preprocessing forces 720p and 10 FPS to cap downstream inference cost.
- Frame sampling reduces the number of visual inference calls.
- Whisper uses configurable compute types so CPU deployments can run `int8` quantization and GPU deployments can switch to `float16`.
- The local LLM layer attempts 4-bit quantization when CUDA and bitsandbytes are available.
- Celery isolates heavy jobs from the request path, keeping uploads responsive.

