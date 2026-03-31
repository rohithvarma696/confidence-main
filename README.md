# Confidence AI Speech Coach

Confidence AI Speech Coach is a production-style full-stack application that evaluates recorded speech videos and returns a score out of 10 with coaching feedback. It combines FFmpeg preprocessing, audio analysis, body-language analysis, facial-expression analysis, weighted scoring, and a local reasoning layer behind a FastAPI + Celery backend and a React dashboard.

## What the system evaluates

- Voice delivery
- Tone variation
- Speech clarity
- Speaking pace
- Body posture
- Hand gestures
- Facial expressions
- Eye contact
- Confidence
- Overall presentation quality

## Tech stack

- Backend: FastAPI, Celery, Redis, PostgreSQL, boto3, JWT auth, slowapi rate limiting
- AI pipeline: FFmpeg, Whisper, SpeechBrain, pyAudioAnalysis, MediaPipe, DeepFace, Qwen or LLaMA style local reasoning
- Frontend: React, TypeScript, Vite, Recharts
- Deployment: Docker, Docker Compose, MinIO as S3-compatible storage

## Architecture and structure

- Architecture diagram and folder tree: [docs/system-architecture.md](/c:/Users/M Rohith/Documents/confidence/docs/system-architecture.md)
- Backend entrypoint: [backend/app/main.py](/c:/Users/M Rohith/Documents/confidence/backend/app/main.py)
- Celery task orchestration: [backend/app/tasks/analyze_video.py](/c:/Users/M Rohith/Documents/confidence/backend/app/tasks/analyze_video.py)
- Frontend app shell: [frontend/src/App.tsx](/c:/Users/M Rohith/Documents/confidence/frontend/src/App.tsx)

## Quick start with Docker

1. Set an application secret:

   ```bash
   set JWT_SECRET_KEY=replace-this-in-production
   ```

2. Start the full stack:

   ```bash
   docker compose up --build
   ```

3. Open the UI:

   - Frontend: `http://localhost:3000`
   - Backend API: `http://localhost:8000`
   - MinIO console: `http://localhost:9001`

## Local backend setup

1. Create a virtual environment and install dependencies:

   ```bash
   cd backend
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Copy the environment template:

   ```bash
   copy .env.example .env
   ```

3. Run the API:

   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

4. Run the worker in a second shell:

   ```bash
   celery -A app.tasks.celery_app.celery_app worker --loglevel=info --concurrency=1
   ```

## Local frontend setup

```bash
cd frontend
npm install
npm run dev
```

The frontend expects `VITE_API_URL` to point at the FastAPI prefix, for example `http://localhost:8000/api`.

## API usage example

Register:

```bash
curl -X POST http://localhost:8000/api/auth/register ^
  -H "Content-Type: application/json" ^
  -d "{\"email\":\"speaker@example.com\",\"password\":\"StrongPassword123\",\"full_name\":\"Alex Speaker\"}"
```

Login:

```bash
curl -X POST http://localhost:8000/api/auth/login ^
  -H "Content-Type: application/json" ^
  -d "{\"email\":\"speaker@example.com\",\"password\":\"StrongPassword123\"}"
```

Upload video:

```bash
curl -X POST http://localhost:8000/api/upload_video ^
  -H "Authorization: Bearer <TOKEN>" ^
  -F "file=@sample_data/videos/demo_speech_01.mp4"
```

Queue analysis:

```bash
curl -X POST http://localhost:8000/api/analyze_video ^
  -H "Authorization: Bearer <TOKEN>" ^
  -H "Content-Type: application/json" ^
  -d "{\"video_id\":\"<VIDEO_ID>\"}"
```

Fetch result:

```bash
curl -X GET http://localhost:8000/api/analysis_result/<ANALYSIS_ID> ^
  -H "Authorization: Bearer <TOKEN>"
```

## Scoring model

The weighted scoring engine follows the requested distribution:

- Voice Delivery: 25%
- Body Language: 25%
- Facial Expressions: 20%
- Speech Clarity: 15%
- Confidence: 15%

The final score is normalized to a 0-10 range and returned alongside category scores, strengths, weaknesses, and improvements.

## Security features

- JWT authentication for all protected endpoints
- File extension and content-type validation on upload
- Request rate limiting on upload and analysis endpoints
- User-scoped access to videos and analysis results

## Sample dataset

- Dataset manifest: [sample_data/dataset_manifest.json](/c:/Users/M Rohith/Documents/confidence/sample_data/dataset_manifest.json)
- Recording prompt: [sample_data/videos/demo_speech_01_script.txt](/c:/Users/M Rohith/Documents/confidence/sample_data/videos/demo_speech_01_script.txt)
- Example expected result: [sample_data/expected_reports/demo_speech_01.json](/c:/Users/M Rohith/Documents/confidence/sample_data/expected_reports/demo_speech_01.json)

## Notes for production rollout

- Set `WHISPER_DEVICE=cuda` and `WHISPER_COMPUTE_TYPE=float16` on GPU hosts.
- The reasoning layer attempts quantized loading when CUDA support is available.
- MinIO is used locally, but any S3-compatible object storage can replace it in production.
- The AI modules degrade gracefully when a heavyweight dependency is unavailable, which helps local development but should be replaced with full model installs in production.
