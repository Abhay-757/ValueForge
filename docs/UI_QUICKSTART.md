# Quick Start — UI & Local Run Guide

### 1. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 2. Start Backend API (Terminal 1)
```bash
cd backend
python -m uvicorn main:app --reload
```
*Backend runs on `http://127.0.0.1:8000` (API docs: `http://127.0.0.1:8000/docs`)*

### 3. Start Frontend Interface (Terminal 2)
```bash
cd frontend
npm install
npm run dev
```
*Frontend interface opens on `http://localhost:5173`*

### 4. Test Single Negotiation via UI
- Navigate to `http://localhost:5173/simulation`.
- Choose a buyer bot (`cooperative`, `hard_bargainer`, or `manipulator`).
- Click **Start Simulation** to view live chat turns, agent activity, and final deal status.

### 5. Essential CLI Commands
- **Run Single CLI Test**: `python scripts/run_single_negotiation.py --buyer cooperative`
- **Official Evaluation**: `python evaluate.py`
- **Generate Audit Report**: `python scripts/generate_llm_report.py --log reports/evaluation_transcripts.jsonl --out reports/llm_evaluation_report.md`
