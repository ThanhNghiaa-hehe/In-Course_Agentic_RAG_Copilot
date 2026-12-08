from typing import List, Optional, Literal, Dict, Any
from pydantic import BaseModel, Field, model_validator


class ChatRequest(BaseModel):
    prompt: str = Field(default="", description="Câu hỏi hoặc thắc mắc về bài học/code của học viên")
    course_id: str = Field(..., description="Mã khóa học hiện tại")
    lesson_seq: int = Field(..., ge=1, description="Thứ tự bài học hiện tại (dùng để pre-filter)")
    current_video_sec: Optional[int] = Field(default=None, ge=0, description="Mốc thời gian hiện tại của video trên player")
    session_id: Optional[str] = Field(default=None, description="Mã phiên hội thoại đa lượt của học viên (LangGraph thread_id)")
    student_code: Optional[str] = Field(
        default=None,
        max_length=4000,
        description="Đoạn mã nguồn C++ do học viên gửi để debug (E2 Structured Debug Mode)",
    )
    compiler_error: Optional[str] = Field(
        default=None,
        max_length=1500,
        description="Thông báo lỗi trình biên dịch hoặc runtime (tùy chọn)",
    )

    @model_validator(mode="after")
    def _validate_non_empty_payload(self) -> "ChatRequest":
        has_prompt = bool((self.prompt or "").strip())
        has_code = bool((self.student_code or "").strip())
        has_err = bool((self.compiler_error or "").strip())
        if not (has_prompt or has_code or has_err):
            raise ValueError("Cần nhập ít nhất một trong các trường: prompt, student_code hoặc compiler_error.")
        return self


class SuggestedTimestamp(BaseModel):
    sec: int = Field(..., ge=0)
    label: str = Field(..., description="Định dạng mm:ss")
    title: str = Field(..., description="Mô tả ngắn gọn nội dung giảng viên nói")
    lesson_seq: Optional[int] = Field(default=None, description="Bài học sở hữu mốc video này (hỗ trợ Cross-Lesson Video Alignment)")


class RouterClassification(BaseModel):
    intent: Literal["chit_chat", "out_of_scope", "course_query", "confirm_navigation"] = Field(
        ...,
        description="Ý định người dùng: chào hỏi xã giao, ngoài lề, câu hỏi bài học, hoặc xác nhận hành động đàm thoại"
    )
    direct_response: Optional[str] = Field(
        default=None,
        description="Câu trả lời phản hồi trực tiếp nếu là chit_chat hoặc out_of_scope"
    )
    is_course_query: bool = Field(
        default=True,
        description="True nếu cần đi tiếp vào pipeline RAG"
    )
    is_security_refusal: bool = Field(
        default=False,
        description="True nếu yêu cầu bị từ chối bởi SecurityInputGuardrail (OWASP LLM01)"
    )


class StreamMetadataEvent(BaseModel):
    session_id: Optional[str] = Field(default=None, description="Mã phiên hội thoại được đồng bộ với LangGraph Checkpointer")
    turn_count: int = Field(default=1, description="Thứ tự lượt đối thoại trong phiên hiện tại")
    intent: Literal["chit_chat", "out_of_scope", "course_query", "confirm_navigation", "rate_limited"] = "course_query"
    suggested_timestamps: List[SuggestedTimestamp] = Field(default_factory=list)
    retrieved_chunk_count: int = 0
    used_fast_path: bool = False
    is_approximate: bool = False
    retrieval_status: Literal["grounded", "out_of_lesson", "coverage_gap"] = "grounded"
    is_low_confidence: bool = False
    target_lesson_seq: Optional[int] = None
    auto_seek_sec: Optional[int] = Field(
        default=None,
        description="Mốc giây video để Frontend tự động nhảy (seekTo) ngay lập tức tại miligiây thứ 350 (Ưu tiên 2: Fast-Path Progressive Streaming)"
    )
    action: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Lệnh điều khiển tương tác (ví dụ: navigate_and_seek) do Agent kích hoạt khi học viên xác nhận đàm thoại"
    )
    sources: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Danh sách nguồn trích dẫn phục vụ hiển thị source cards trên UI"
    )
    is_curriculum_navigation: bool = False
    curriculum_matched_seq: Optional[int] = None
    scoring_source: Optional[str] = None
    skip_nav_rerank: bool = False
    is_socratic_reply: bool = False
    hint_level: int = 0
    is_debug_mode: bool = False
    ast_diagnostics: Optional[Dict[str, Any]] = None


class ChatExportLogRequest(BaseModel):
    session_id: Optional[str] = Field(default=None, description="Mã phiên hội thoại")
    course_id: Optional[str] = Field(default="cpp-core", description="Khóa học hiện tại")
    lesson_seq: Optional[int] = Field(default=1, description="Thứ tự bài học hiện tại")
    turns: List[Dict[str, Any]] = Field(default_factory=list, description="Danh sách các turn telemetry của phiên")
    client_timestamp: Optional[str] = Field(default=None, description="Thời điểm xuất phía client")


class TurnCritiqueModel(BaseModel):
    turn: int
    prompt: str
    intent: str
    retrieval_status: str
    target_lesson_seq: Optional[int] = None
    used_fast_path: bool = False
    is_intent_hijacked: bool = False
    multi_turn_intent_fidelity: float = 1.0
    latency: Dict[str, Any]
    socratic_compliance: bool
    socratic_violations: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    merits: List[str] = Field(default_factory=list)
    turn_score: int
    critique_summary: str


class ChatExportLogResponse(BaseModel):
    status: str
    message: str
    file_path: str
    relative_path: str
    critique_file_path: str
    relative_critique_path: str
    session_id: str
    total_turns: int
    overall_health_score: int
    rating_label: str
    socratic_compliance_rate: float
    intent_fidelity_rate: float = 100.0
    hijacked_turns: List[int] = Field(default_factory=list)
    avg_ttft_ms: int
    summary: str
    critique_markdown: str
    turn_critiques: List[TurnCritiqueModel]


