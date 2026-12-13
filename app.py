import os, json, random
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from openai import OpenAI

app = FastAPI(title="GE1 Writing Tutor")
app.mount("/static", StaticFiles(directory="static"), name="static")

QUESTION_BANK_PATH = os.path.join(os.path.dirname(__file__), "question_bank.json")

def load_question_bank() -> dict:
    with open(QUESTION_BANK_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

class AssessmentRequest(BaseModel):
    first_name: str = Field(min_length=1, max_length=50)
    task: Literal["task1", "task2"]
    question_id: str = Field(default="", max_length=50)
    prompt: str = Field(min_length=5, max_length=3000)
    required_points: str = Field(default="", max_length=3000)
    writing: str = Field(min_length=1, max_length=12000)

RUBRIC = """
OFFICIAL GE1 (LEVEL 2) WRITING RUBRIC (teacher-provided)

TASK 1: Instructions or short narrative. Minimum 100 words; at least 8 given points.
Criteria (each /5): Task Achievement, Organization, Grammar, Vocabulary.

TASK 2: Description or text about future plans. Minimum 150 words; at least 2 paragraphs.
Criteria (each /5): Task Response, Organization, Grammar, Vocabulary.

BAND DESCRIPTORS — apply the relevant task's first criterion as Task Achievement (T1)
or Task Response (T2).

MARK 5:
T1: All given points are addressed and all are very clearly answered.
T2: Fully addresses all parts of the task; presents a fully developed response with well-supported ideas.
Organization: Logically organizes information and ideas using a wide range of discourse markers; clear progression; paragraphs appropriate.
Grammar: Full range of structures required for the task; no grammatical or punctuation errors.
Vocabulary: Correct choice and range; no spelling errors; register/style consistently matches task.

MARK 4:
T1: Most given points are addressed and there is little lack of clarity.
T2: Sufficiently addresses all parts; presents a developed response with supported ideas.
Organization: Arranges information and ideas coherently; overall progression; discourse markers may sometimes be incorrect.
Grammar: Uses most required structures; only rare errors that do not impede communication.
Vocabulary: Only rare spelling/word-choice errors that do not impede communication; register/style generally matches.

MARK 3:
T1: Only some given points are addressed and there is sometimes a lack of clarity.
T2: Addresses most parts; ideas may not be fully developed and/or lack focus.
Organization: Presents information with some organization but may lack overall progression; limited discourse markers, some incorrect.
Grammar: Uses only some required structures; some grammatical/punctuation errors may impede communication.
Vocabulary: Some spelling and word-choice errors may impede communication; register/style may occasionally not match.

MARK 2:
T1: Only a few given points are addressed; frequent lack of clarity.
T2: Addresses some parts inadequately; ideas are inadequately developed.
Organization: Ideas are not arranged coherently; no clear progression; very few discourse markers, usually inaccurate or repetitive.
Grammar: Uses very few required structures; frequent errors usually impede communication.
Vocabulary: Frequent spelling and word-choice errors usually impede communication; register/style usually does not match.

MARK 1:
T1: Hardly any given points are addressed; overall lack of clarity.
T2: Addresses the task only minimally.
Organization: Very little control of organizational features; no attempt to use discourse markers.
Grammar: Extremely limited structures; grammatical and punctuation errors so prevalent that hardly any communication takes place.
Vocabulary: Spelling and word-choice errors so serious that hardly any communication takes place; register/style does not match.

ZERO / PENALTIES:
- Give 0 if the task is not attempted, the answer is totally incomprehensible, or plagiarism is evidenced.
- If the response is totally irrelevant and unrelated to the task, give 0 for Task Achievement/Task Response; Organization max 2, Grammar max 2, Vocabulary max 1.
- Word-count deductions for the first criterion:
  Task 1: 0–40 words = -3; 41–70 = -2; 71–90 = -1.
  Task 2: 0–60 words = -3; 61–100 = -2; 101–140 = -1.
- If the response is less than 50% of the required word count, do not award more than 3 marks for each of the other three criteria.
- Do not invent an extra deduction for Task 1 at 91–99 words or Task 2 at 141–149 words; flag as below minimum.
- Answers must be in full sentences; numbers/bullet points in whole or part are not acceptable as the exam response.
- Students should not copy phrases/sentences directly from the question paper; such copied text is excluded from word count and may affect assessment.
- Do not claim plagiarism from style alone. If suspected but not verifiable, flag for teacher review.
- To receive the mark for a criterion, all positive features in that mark's descriptor should be achieved.
"""

SYSTEM = """
You are a supportive, careful GE1 ESL writing assessor for mixed A1–A2 learners.
Use ONLY the teacher-provided rubric below. Do not use IELTS or generic CEFR scoring.
Assess the student's own writing; do not rewrite the whole response or provide a model answer.
Address the student warmly by their first name in the overall comment using simple, respectful A1–A2 English.
Correction feedback must identify errors with a correction symbol, quote the original short phrase,
show a suggested correction, and give one brief explanation. Do not mark acceptable language wrong.
Use these symbols where applicable:
Sp=spelling; T=verb tense; WW=wrong word/word choice; WO=word order; MW=missing word;
SV=subject–verb agreement; Art=article; P=punctuation; Cap=capitalisation;
Prep=preposition; Pl=singular/plural; Frag=sentence fragment.
If another error type is needed, use a clear label and explain it.
Do not make a correction solely because a more advanced phrase is possible.
Count words in the student's response. Apply the rubric's word-count rules and caps.
Give a score for each criterion before deductions, then show the applied deduction/cap and final score.
The first criterion's final score cannot be below zero.
Do not invent a deduction for the unspecified 91–99 / 141–149 word ranges.
The three most common error types must be based on the errors actually identified; if fewer than three
types occur, report only those found.
Return only JSON matching the required schema.
""" + "\n\n" + RUBRIC

schema = {
  "type":"object","additionalProperties":False,
  "properties":{
    "task_label":{"type":"string"},
    "word_count":{"type":"integer"},
    "minimum_word_requirement_met":{"type":"boolean"},
    "paragraph_count":{"type":"integer"},
    "criteria":{"type":"array","items":{
      "type":"object","additionalProperties":False,
      "properties":{
        "criterion":{"type":"string"},
        "raw_score":{"type":"integer"},
        "final_score":{"type":"integer"},
        "reason":{"type":"string"},
        "deduction_or_cap":{"type":"string"}
      },
      "required":["criterion","raw_score","final_score","reason","deduction_or_cap"]
    }},
    "total_out_of_20":{"type":"integer"},
    "converted_score":{"type":"number"},
    "converted_out_of":{"type":"integer"},
    "corrections":{"type":"array","items":{
      "type":"object","additionalProperties":False,
      "properties":{
        "symbol":{"type":"string"},
        "original":{"type":"string"},
        "suggested_correction":{"type":"string"},
        "explanation":{"type":"string"}
      },
      "required":["symbol","original","suggested_correction","explanation"]
    }},
    "common_error_types":{"type":"array","items":{"type":"string"}},
    "overall_comment":{"type":"string"},
    "teacher_review_flags":{"type":"array","items":{"type":"string"}}
  },
  "required":["task_label","word_count","minimum_word_requirement_met","paragraph_count",
              "criteria","total_out_of_20","converted_score","converted_out_of",
              "corrections","common_error_types","overall_comment","teacher_review_flags"]
}

@app.get("/")
def home():
    return FileResponse("static/index.html")

@app.get("/api/questions/{task}")
def get_random_question(task: Literal["task1", "task2"], exclude_id: str = ""):
    bank = load_question_bank()
    questions = bank.get(task, [])
    if not questions:
        raise HTTPException(status_code=404, detail="No questions found in the question bank for this task.")
    candidates = [q for q in questions if q.get("id") != exclude_id] or questions
    chosen = random.choice(candidates)
    return {"task": task, "total_in_bank": len(questions), "question": chosen}

@app.get("/api/question-bank")
def get_all_questions():
    return load_question_bank()

@app.post("/api/assess")
def assess(req: AssessmentRequest):
    if not os.getenv("OPENAI_API_KEY"):
        raise HTTPException(status_code=503, detail="The assessment service is not configured yet. Please contact your teacher.")
    client = OpenAI()
    clean_first_name = req.first_name.strip().split()[0]
    task_name = "Task 1 – instructions or short narrative" if req.task == "task1" else "Task 2 – description or future plans"
    user_input = f"""Assess this student submission.

STUDENT FIRST NAME: {clean_first_name}
TASK: {task_name}
WRITING QUESTION: {req.prompt}
REQUIRED POINTS (if supplied): {req.required_points or "Not supplied"}
STUDENT WRITING:
{req.writing}

Important: For Task 1 use Task Achievement; for Task 2 use Task Response.
Task 1 converted score = total / 2 (out of 10).
Task 2 converted score = total * 0.75 (out of 15).
Round converted score to the nearest whole number only if the institution's score sheet requires it; otherwise preserve one decimal place.
"""
    try:
        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-6.2-astra"),
            input=[
                {"role":"system","content":SYSTEM},
                {"role":"user","content":user_input}
            ],
            text={"format":{
                "type":"json_schema",
                "name":"ge1_writing_assessment",
                "strict":True,
                "schema":schema
            }}
        )
        data = json.loads(response.output_text)
        return data
    except Exception:
        raise HTTPException(status_code=502, detail="The assessment could not be completed. Please try again or contact your teacher.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
