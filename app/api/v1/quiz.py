from fastapi import APIRouter, Depends, HTTPException

from app.schemas.quiz import (
    QuizCheckItemRequest,
    QuizCheckItemResponse,
    QuizGenerateRequest,
    QuizGenerateResponse,
    QuizSubmitRequest,
    QuizSubmitResponse,
)
from app.services.quiz import QuizService, get_quiz_service

router = APIRouter(prefix="/quiz", tags=["Active Recall Micro-Quiz"])


@router.post(
    "/generate",
    response_model=QuizGenerateResponse,
    summary="Tạo bộ câu hỏi Active Recall (mặc định 10 câu) trực tiếp từ chunks Qdrant của bài học",
)
async def generate_lesson_quiz(
    request: QuizGenerateRequest,
    quiz_service: QuizService = Depends(get_quiz_service),
):
    try:
        return await quiz_service.generate_quiz(request)
    except PermissionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        msg = str(exc)
        status_code = 404 if "Không tìm thấy Bài" in msg or "chưa có dữ liệu chunk" in msg else 422
        raise HTTPException(status_code=status_code, detail=msg) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Không thể kết nối tới máy chủ LLM hoặc Qdrant để tạo câu hỏi: {exc}",
        ) from exc


@router.post(
    "/check-item",
    response_model=QuizCheckItemResponse,
    summary="Kiểm tra từng câu trắc nghiệm với gợi ý Socratic khi chọn sai lượt đầu",
)
async def check_quiz_item(
    request: QuizCheckItemRequest,
    quiz_service: QuizService = Depends(get_quiz_service),
):
    try:
        return quiz_service.check_item(request)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post(
    "/submit",
    response_model=QuizSubmitResponse,
    summary="Nộp toàn bộ bài kiểm tra (10 câu), chấm điểm và tổng hợp mốc video cần ôn lại",
)
async def submit_lesson_quiz(
    request: QuizSubmitRequest,
    quiz_service: QuizService = Depends(get_quiz_service),
):
    try:
        return quiz_service.submit_quiz(request)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
