# GE1 Writing Tutor

A web application for GE1 (Level 2) students to practice Task 1 and Task 2 writing with automatic questions from a teacher-editable question bank and rubric-based AI feedback.

## What's Inside
- `question_bank.json`: Teacher-controlled bank of Task 1 and Task 2 writing questions. Edit this file anytime to add, update, or remove questions.
- `app.py`: FastAPI backend that serves questions and runs the GE1 rubric assessment.
- `static/index.html`: Student interface with welcome message, first-name-only input, automatic question generator, live word/paragraph counter, and feedback report.
- `requirements.txt`: Python dependencies.

## How to Edit the Question Bank (Teacher Guide)
Open `question_bank.json` in any text editor. Each question has:
- `"id"`: A unique code (e.g. `"t1_07"`)
- `"category"`: Label shown to students (e.g. `"Instructions"`, `"Short Narrative"`, `"Future Plans"`, `"Description"`)
- `"prompt"`: The main writing question
- `"required_points"`: The 8 points (for Task 1) or paragraph guide (for Task 2)

## Run Locally
1. Install packages:
   pip install -r requirements.txt
2. Set your API key in your terminal (never paste it into the code):
   - Windows PowerShell: $env:OPENAI_API_KEY="your-key"
   - macOS/Linux: export OPENAI_API_KEY="your-key"
3. Start the server:
   uvicorn app:app --reload
4. Open http://127.0.0.1:8000 in your browser.

## Deploy Online (e.g., Render)
- Build Command: `pip install -r requirements.txt`
- Start Command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
- Environment Variable: Add `OPENAI_API_KEY` (and optionally `OPENAI_MODEL`) in your host's Environment settings.
