from fastapi import APIRouter, Depends
from sse_starlette.sse import EventSourceResponse

from app.schemas.chat import ChatRequest, ChatExportLogRequest, ChatExportLogResponse
from app.services.chat import ChatService, get_chat_service
from app.services.telemetry_critic import get_telemetry_critic_service
from app.agent.guardrails import normalize_user_input

router = APIRouter(prefix="/chat", tags=["Socratic Chat"])


@router.post(
    "/stream",
    summary="Phát luồng hội thoại Socratic thời gian thực (SSE Stream)",
    description="""
    Nhận câu hỏi của học viên, phân loại ý định (Chit-chat / Out-of-Scope / Course Query),
    truy xuất tài liệu đa phương thức (AST Code + Video Transcript),
    và phát luồng sự kiện SSE:
    - Event 1: `metadata` (chứa danh sách sources, mốc timestamp video, cờ approximate fallback)
    - Event 2..N: `delta` (chứa từng token văn bản Socratic từ LLM)
    - Event N+1: `done` (kết thúc truyền phát)
    """,
    response_class=EventSourceResponse
)
async def stream_socratic_chat(
    request: ChatRequest,
    chat_service: ChatService = Depends(get_chat_service)
):
    """
    Endpoint phát luồng Server-Sent Events (SSE) theo chuẩn W3C EventSource.
    """
    request.prompt = normalize_user_input(request.prompt)
    if request.student_code is not None:
        cleaned_code = normalize_user_input(request.student_code, preserve_newlines=True)
        request.student_code = cleaned_code or None
    if request.compiler_error is not None:
        cleaned_err = normalize_user_input(request.compiler_error, preserve_newlines=True)
        request.compiler_error = cleaned_err or None
    if not request.prompt and (request.student_code or request.compiler_error):
        request.prompt = "Giúp mình kiểm tra lỗi trong đoạn code C++ này theo kiến thức bài học."
    event_generator = chat_service.stream_chat(request)
    return EventSourceResponse(
        event_generator,
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.post(
    "/reset",
    summary="Đặt lại trạng thái phiên hội thoại đa lượt và Rate Limiter",
    description="Xóa toàn bộ lịch sử hội thoại trong LangGraph Checkpointer và đặt lại hạn mức tần suất cho session_id."
)
async def reset_chat_session(session_id: str):
    from app.services.chat_graph import reset_session_state
    reset_session_state(session_id)
    return {
        "status": "success",
        "session_id": session_id,
        "message": "Đã đặt lại trạng thái phiên hội thoại và bộ nhớ đa lượt thành công."
    }


@router.post(
    "/export-log",
    summary="Xuất log phiên hội thoại Playground ra thư mục máy chủ và đánh giá nhận xét",
    description="""
    Nhận telemetry log của toàn bộ phiên từ Playground, tự động lưu file JSON & Markdown Report
    vào thư mục logs/playground_debug/, đồng thời trả về đánh giá nhận xét Socratic & RAG chi tiết.
    """,
    response_model=ChatExportLogResponse
)
async def export_chat_log(request: ChatExportLogRequest):
    critic_service = get_telemetry_critic_service()
    session_id = request.session_id or "session_unknown"
    result = critic_service.export_and_critique_session(
        session_id=session_id,
        course_id=request.course_id or "cpp-core",
        lesson_seq=request.lesson_seq or 1,
        turns=request.turns,
        client_timestamp=request.client_timestamp
    )
    return result
