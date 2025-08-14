# CalMate Starter (Flask + FastAPI + MySQL)

## 1) Database
- Create MySQL database `calmate` and run `db/schema.sql`.
- Update backend `.env` with DB credentials.

## 2) Backend (FastAPI)
```bash
cd backend
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env  # edit values
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

## 3) Frontend (Flask)
```bash
cd frontend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # API_BASE points to FastAPI
flask --app app run --port 5000
```

- Login/Register through Flask forms. The JWT is stored in the Flask session.
- Calendar uses FullCalendar and talks to FastAPI with Authorization header.
- Chat endpoint responds using DB-only logic for now. Replace with your HF model call.

## Notes
- All datetimes are ISO8601 strings in the API. Store consistently in MySQL.
- CORS is enabled for `http://127.0.0.1:5000` by default.

## 4) LoRA 모델 병합 & 연동

### A. 환경변수
- `BASE_MODEL_ID` : LoRA가 얹힐 베이스 모델(HF repo id)
- `LORA_ADAPTER_ID` : LoRA 어댑터(HF repo id) — 예: `Seonghaa/CalMate-20B-KO-LoRA`
- `HF_TOKEN` : (필요 시) Hugging Face 토큰
- `MERGED_MODEL_DIR` : 병합 결과 저장 경로(기본: backend/models_store/merged)
- `LORA_MERGE_ON_START` : 백엔드 시작 시 자동 병합 여부(true/false)

### B. 단독 병합 스크립트
```bash
cd backend
export BASE_MODEL_ID=your/base-model
export LORA_ADAPTER_ID=Seonghaa/CalMate-20B-KO-LoRA
export HF_TOKEN=hf_xxx   # private이면 필요
python merge_lora.py
# 결과: backend/models_store/merged/
```

### C. 백엔드에서 바로 사용
```bash
cd backend
export BASE_MODEL_ID=your/base-model
export LORA_ADAPTER_ID=Seonghaa/CalMate-20B-KO-LoRA
export LORA_MERGE_ON_START=true   # 시작 시 병합 후 캐시
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```
`/chat` 라우트는 `backend/llm.py` 파이프라인을 통해 모델을 호출합니다.
