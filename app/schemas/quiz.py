from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class QuizGenerateRequest(BaseModel):
    lesson_seq: int = Field(..., ge=1, description="Thứ tự bài học cần tạo bộ câu hỏi kiểm tra")
    course_id: Optional[str] = Field(default=None, description="Mã khóa học (tùy chọn, tự đối chiếu từ manifest)")
    num_questions: int = Field(default=10, ge=1, le=15, description="Số lượng câu hỏi cần tạo (mặc định 10 câu)")
    difficulty: Literal["basic", "standard", "mixed"] = Field(
        default="mixed",
        description="Mức độ phân bổ câu hỏi trong bài kiểm tra",
    )
    focus_topic: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Chủ đề trọng tâm học viên muốn tập trung ôn trong bài (tùy chọn)",
    )


class QuizOption(BaseModel):
    key: Literal["A", "B", "C", "D"]
    text: str


class QuizQuestionPublic(BaseModel):
    question_id: str
    index: int = Field(..., ge=1)
    question_type: Literal["concept", "code_trace", "debug_spot"]
    difficulty: Literal["basic", "standard", "advanced"]
    prompt: str
    code_snippet: Optional[str] = None
    options: List[QuizOption]
    timestamp_sec: Optional[int] = Field(default=None, ge=0)
    timestamp_label: Optional[str] = None


class QuizGenerateResponse(BaseModel):
    quiz_id: str
    course_id: str
    lesson_seq: int
    lesson_title: str
    total_questions: int
    source_chunk_count: int
    video_chunk_count: int
    code_chunk_count: int
    normalized_focus_topic: Optional[str] = None
    generation_ms: float
    questions: List[QuizQuestionPublic]


class QuizCheckItemRequest(BaseModel):
    quiz_id: str = Field(..., min_length=4, max_length=64)
    question_id: str = Field(..., min_length=1, max_length=16)
    selected_option: str = Field(..., min_length=1, max_length=16)
    attempt: int = Field(default=1, ge=1, le=5)
    reveal_answer: bool = Field(default=False)
    student_reasoning: Optional[str] = Field(default=None, max_length=400)


class QuizCheckItemResponse(BaseModel):
    quiz_id: str
    question_id: str
    is_correct: bool
    attempt: int
    answer_revealed: bool
    correct_option: Optional[Literal["A", "B", "C", "D"]] = None
    feedback: str
    socratic_followup: Optional[str] = None
    timestamp_sec: Optional[int] = Field(default=None, ge=0)
    timestamp_label: Optional[str] = None


class QuizSubmitAnswerItem(BaseModel):
    question_id: str = Field(..., min_length=1, max_length=16)
    selected_option: str = Field(..., min_length=1, max_length=16)


class QuizSubmitRequest(BaseModel):
    quiz_id: str = Field(..., min_length=4, max_length=64)
    answers: List[QuizSubmitAnswerItem] = Field(default_factory=list)


class QuizItemResult(BaseModel):
    question_id: str
    index: int
    selected_option: Optional[Literal["A", "B", "C", "D"]] = None
    correct_option: Literal["A", "B", "C", "D"]
    is_correct: bool
    explanation: str
    timestamp_sec: Optional[int] = Field(default=None, ge=0)
    timestamp_label: Optional[str] = None


class QuizSubmitResponse(BaseModel):
    quiz_id: str
    course_id: str
    lesson_seq: int
    lesson_title: str
    score: int
    total_questions: int
    accuracy_pct: float
    mastery_label: str
    summary_feedback: str
    review_timestamps: List[Dict[str, Any]] = Field(default_factory=list)
    results: List[QuizItemResult]
