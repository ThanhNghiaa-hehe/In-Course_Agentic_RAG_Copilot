import asyncio
import json
import logging
import time
import unicodedata
import uuid
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from openai import AsyncOpenAI
from qdrant_client.models import FieldCondition, Filter, MatchValue

from app.agent.guardrails import get_security_input_guardrail, normalize_user_input
from app.agent.prompts import get_academic_glossary_prompt_extension
from app.config import settings
from app.schemas.quiz import (
    QuizCheckItemRequest,
    QuizCheckItemResponse,
    QuizGenerateRequest,
    QuizGenerateResponse,
    QuizItemResult,
    QuizOption,
    QuizQuestionPublic,
    QuizSubmitRequest,
    QuizSubmitResponse,
)
from app.services.chat import sanitize_cjk_tokens
from app.services.chat_graph import _sanitize_context_code_ast
from app.services.curriculum import get_curriculum_service
from app.services.qdrant import get_async_qdrant_client

logger = logging.getLogger("uvicorn.error")

_VALID_OPTION_KEYS = ("A", "B", "C", "D")
_QUIZ_TTL_SECONDS = 7200.0
_MAX_STORED_QUIZZES = 100


@dataclass
class StoredQuizQuestion:
    question_id: str
    index: int
    question_type: str
    difficulty: str
    prompt: str
    code_snippet: Optional[str]
    options: List[QuizOption]
    correct_option: str
    socratic_hint: str
    explanation: str
    timestamp_sec: Optional[int]
    timestamp_label: Optional[str]


@dataclass
class StoredQuizSession:
    quiz_id: str
    course_id: str
    lesson_seq: int
    lesson_title: str
    created_at: float
    questions: List[StoredQuizQuestion]


def normalize_option_key(raw: str) -> str:
    """Chuẩn hóa đáp án chọn của học viên (' a. ', 'b)') về 'A'..'D' (Zero Regex)."""
    clean = unicodedata.normalize("NFC", (raw or "").strip())
    filtered = [ch.upper() for ch in clean if ch.isalnum()]
    if len(filtered) == 1 and filtered[0] in _VALID_OPTION_KEYS:
        return filtered[0]
    raise ValueError(f"Đáp án không hợp lệ '{raw}'. Vui lòng chọn một trong A, B, C hoặc D.")


def _format_sec_label(sec: Optional[int]) -> Optional[str]:
    if sec is None:
        return None
    s = max(0, int(sec))
    return f"{s // 60:02d}:{s % 60:02d}"


def _contains_full_program_markers(text: str) -> bool:
    if not text:
        return False
    low = text.lower()
    return (
        "#include" in low
        or "int main(" in low
        or "int main (" in low
        or "void main(" in low
        or "signed main(" in low
    )


def _extract_json_object(raw_text: str) -> Optional[Dict[str, Any]]:
    """
    Trích xuất đối tượng JSON đầu tiên chứa 'questions' từ phản hồi LLM bằng quét dấu ngoặc cân bằng (Zero Regex).
    """
    if not raw_text:
        return None
    text = raw_text.strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass

    n = len(text)
    idx = 0
    while idx < n:
        start = text.find("{", idx)
        if start == -1:
            break
        depth = 0
        in_str = False
        escaped = False
        for pos in range(start, n):
            ch = text[pos]
            if in_str:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    in_str = False
                continue
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    candidate = text[start : pos + 1]
                    try:
                        obj = json.loads(candidate)
                        if isinstance(obj, dict) and ("questions" in obj or len(obj) > 0):
                            return obj
                    except Exception:
                        pass
                    break
        idx = start + 1
    return None


def _snap_timestamp_to_whitelist(
    raw_sec: Any,
    valid_secs: Sequence[int],
    fallback_sec: Optional[int],
) -> Optional[int]:
    """Khóa mốc thời gian về danh sách whitelist hợp lệ trích từ Qdrant (0% mốc ảo giác)."""
    if not valid_secs:
        return None
    parsed: Optional[int] = None
    if isinstance(raw_sec, (int, float)) and not isinstance(raw_sec, bool):
        parsed = int(raw_sec)
    elif isinstance(raw_sec, str):
        digits = "".join(ch for ch in raw_sec.strip() if ch.isdigit())
        if digits:
            parsed = int(digits)

    if parsed is not None:
        if parsed in valid_secs:
            return parsed
        nearest = min(valid_secs, key=lambda v: abs(v - parsed))
        if abs(nearest - parsed) <= 90:
            return nearest
    return fallback_sec if fallback_sec in valid_secs else valid_secs[0]


def _pick_evenly_spaced(items: Sequence[Dict[str, Any]], max_items: int) -> List[Dict[str, Any]]:
    if len(items) <= max_items or max_items <= 0:
        return list(items)
    if max_items == 1:
        return [items[0]]
    step = (len(items) - 1) / (max_items - 1)
    chosen: List[Dict[str, Any]] = []
    seen_indices = set()
    for i in range(max_items):
        idx = round(i * step)
        if idx not in seen_indices:
            seen_indices.add(idx)
            chosen.append(items[idx])
    return chosen


class QuizService:
    """
    Dịch vụ E5 Active Recall Micro-Quiz (Stateless, decoupled khỏi ChatGraph/Router):
    - Kéo trực tiếp chunks bài học hiện tại từ Qdrant (`client.scroll`).
    - Chuẩn hóa toàn bộ input đầu vào & kiểm duyệt bảo mật OWASP LLM01.
    - Sinh bộ 10 câu hỏi theo phân tầng thời gian bài giảng và chấm theo phong cách Socratic.
    """

    def __init__(
        self,
        qdrant_client: Optional[Any] = None,
        openai_client: Optional[AsyncOpenAI] = None,
    ) -> None:
        self._qdrant_client = qdrant_client
        self._openai_client = openai_client
        self._curriculum = get_curriculum_service()
        self._security = get_security_input_guardrail()
        self._quiz_store: Dict[str, StoredQuizSession] = {}
        self._resolved_quiz_model: Optional[str] = None

    def _get_qdrant(self) -> Any:
        return self._qdrant_client if self._qdrant_client is not None else get_async_qdrant_client()

    def _get_llm_client(self) -> AsyncOpenAI:
        if self._openai_client is None:
            self._openai_client = AsyncOpenAI(
                base_url=settings.LLM_BASE_URL,
                api_key=settings.OPENAI_API_KEY or "vllm",
                default_headers={"ngrok-skip-browser-warning": "true"},
                timeout=110.0,
                max_retries=0,
            )
        return self._openai_client

    async def _resolve_quiz_model_name(self) -> str:
        """
        Chọn model sinh JSON nhanh nhất trên vLLM:
        Nếu model cấu hình (`socratic-lora`) có base `parent` model trên vLLM,
        ưu tiên model nền để sinh JSON nhanh gấp ~1.75x (không cần adapter chat).
        """
        if self._resolved_quiz_model is not None:
            return self._resolved_quiz_model

        chosen = settings.LLM_MODEL_NAME
        client = self._get_llm_client()
        models_api = getattr(client, "models", None)
        if models_api is not None and hasattr(models_api, "list"):
            try:
                model_list = await models_api.list(timeout=8.0)
                for item in getattr(model_list, "data", None) or []:
                    if getattr(item, "id", None) == settings.LLM_MODEL_NAME:
                        parent = getattr(item, "parent", None)
                        if not parent:
                            extra = getattr(item, "model_extra", None)
                            if isinstance(extra, dict):
                                parent = extra.get("parent")
                        if isinstance(parent, str) and parent.strip():
                            chosen = parent.strip()
                        break
            except Exception as exc:
                logger.debug(f"[QuizService] Không truy vấn được /models ({exc}), dùng {chosen}.")

        self._resolved_quiz_model = chosen
        logger.info(f"[QuizService] Chọn model sinh E5 Micro-Quiz: {chosen}")
        return chosen

    def _prune_quiz_store(self) -> None:
        now = time.time()
        expired = [k for k, v in self._quiz_store.items() if (now - v.created_at) > _QUIZ_TTL_SECONDS]
        for k in expired:
            self._quiz_store.pop(k, None)
        while len(self._quiz_store) >= _MAX_STORED_QUIZZES:
            oldest_key = min(self._quiz_store.keys(), key=lambda k: self._quiz_store[k].created_at)
            self._quiz_store.pop(oldest_key, None)

    def normalize_and_validate_request(
        self, request: QuizGenerateRequest
    ) -> Tuple[str, int, str, Optional[str]]:
        """
        Chuẩn hóa input đầu vào (Unicode NFC, trim, chặn prompt injection)
        và xác thực lesson_seq + course_id qua CurriculumService.
        """
        raw_course = normalize_user_input(request.course_id or "", preserve_newlines=False).lower() or None
        if raw_course and raw_course not in ("cpp-core", "cpp-oop"):
            raise ValueError(
                f"Mã khóa học '{request.course_id}' không hợp lệ. Hệ thống chỉ hỗ trợ 'cpp-core' hoặc 'cpp-oop'."
            )

        lesson_obj = self._curriculum.get_lesson_by_seq(request.lesson_seq, course_id=raw_course)
        if lesson_obj is None and raw_course is not None:
            # Nếu người dùng truyền nhầm course_id nhưng lesson_seq tồn tại ở khóa còn lại, tra theo seq chuẩn xác
            lesson_obj = self._curriculum.get_lesson_by_seq(request.lesson_seq)
        if lesson_obj is None:
            min_seq, max_seq = self._curriculum.get_lesson_seq_bounds()
            raise ValueError(
                f"Không tìm thấy Bài {request.lesson_seq} trong giáo trình (phạm vi hợp lệ: Bài {min_seq}..{max_seq})."
            )

        auth_course_id = str(lesson_obj.get("course_id") or raw_course or "cpp-core")
        lesson_title = normalize_user_input(
            str(lesson_obj.get("title") or f"Bài {request.lesson_seq}"),
            preserve_newlines=False,
        )

        focus_clean: Optional[str] = None
        if request.focus_topic:
            cand_focus = normalize_user_input(request.focus_topic, preserve_newlines=False)
            if cand_focus:
                is_safe, refusal = self._security.validate_input(cand_focus)
                if not is_safe:
                    raise PermissionError(
                        refusal or "Chủ đề trọng tâm chứa nội dung không phù hợp chuẩn bảo mật sư phạm."
                    )
                focus_clean = cand_focus[:160]

        return auth_course_id, int(request.lesson_seq), lesson_title, focus_clean

    async def fetch_lesson_chunks(
        self, course_id: str, lesson_seq: int
    ) -> Dict[str, Any]:
        """
        Kéo trực tiếp toàn bộ chunks (video_transcript & code_ast) của bài học từ Qdrant Cloud.
        """
        client = self._get_qdrant()
        scroll_filter = Filter(
            must=[
                FieldCondition(key="course_id", match=MatchValue(value=course_id)),
                FieldCondition(key="lesson_seq", match=MatchValue(value=lesson_seq)),
            ]
        )
        points, _ = await client.scroll(
            collection_name=settings.QDRANT_COLLECTION_NAME,
            scroll_filter=scroll_filter,
            limit=200,
            with_payload=True,
            with_vectors=False,
        )

        video_chunks: List[Dict[str, Any]] = []
        code_chunks: List[Dict[str, Any]] = []
        valid_sec_set = set()

        for pt in points:
            payload = dict(getattr(pt, "payload", None) or {})
            c_type = str(payload.get("content_type") or "video_transcript")
            if c_type == "code_ast":
                code_scope = normalize_user_input(str(payload.get("code_scope") or ""), preserve_newlines=False)
                if code_scope == "header_preamble":
                    continue
                raw_code = str(payload.get("context_code") or payload.get("raw_text") or "").strip()
                sanitized_code = _sanitize_context_code_ast(raw_code)
                if not sanitized_code or _contains_full_program_markers(sanitized_code):
                    continue
                approx_sec = payload.get("approx_video_sec")
                sec_int = int(approx_sec) if isinstance(approx_sec, (int, float)) else None
                if sec_int is not None and sec_int >= 0:
                    valid_sec_set.add(sec_int)
                code_chunks.append(
                    {
                        "content_type": "code_ast",
                        "code_scope": code_scope,
                        "text": unicodedata.normalize("NFC", sanitized_code[:550]),
                        "sec": sec_int,
                        "label": _format_sec_label(sec_int),
                    }
                )
            else:
                raw_txt = normalize_user_input(str(payload.get("raw_text") or ""), preserve_newlines=False)
                if not raw_txt:
                    continue
                start_sec = payload.get("start_sec")
                sec_int = int(start_sec) if isinstance(start_sec, (int, float)) else None
                if sec_int is not None and sec_int >= 0:
                    valid_sec_set.add(sec_int)
                video_chunks.append(
                    {
                        "content_type": "video_transcript",
                        "text": raw_txt[:520],
                        "sec": sec_int,
                        "label": str(payload.get("start_label") or _format_sec_label(sec_int) or "00:00"),
                    }
                )

        video_chunks.sort(key=lambda c: (c["sec"] if c["sec"] is not None else 10**9))
        code_chunks.sort(key=lambda c: (c["sec"] if c["sec"] is not None else 10**9))
        valid_secs = sorted(valid_sec_set)

        return {
            "video_chunks": video_chunks,
            "code_chunks": code_chunks,
            "valid_secs": valid_secs,
            "total_chunks": len(video_chunks) + len(code_chunks),
        }

    def build_batch_contexts(
        self,
        chunks_bundle: Dict[str, Any],
        num_questions: int,
    ) -> List[Tuple[int, str, Optional[int]]]:
        """
        Chia đều số câu hỏi thành các batch <= 5 câu phủ từ đầu đến cuối bài học
        (Stratified Chronological Packing) để vừa khớp ngân sách 8K token vừa không bỏ sót phần cuối bài.
        """
        video_chunks: List[Dict[str, Any]] = chunks_bundle["video_chunks"]
        code_chunks: List[Dict[str, Any]] = chunks_bundle["code_chunks"]
        valid_secs: List[int] = chunks_bundle["valid_secs"]

        if num_questions <= 5:
            batch_counts = [num_questions]
        else:
            num_batches = (num_questions + 4) // 5
            base = num_questions // num_batches
            rem = num_questions % num_batches
            batch_counts = [base + (1 if i < rem else 0) for i in range(num_batches)]

        n_batches = len(batch_counts)
        batches: List[Tuple[int, str, Optional[int]]] = []
        max_chars_per_batch = 1800

        for b_idx, q_count in enumerate(batch_counts):
            if video_chunks:
                start_pos = (b_idx * len(video_chunks)) // n_batches
                end_pos = ((b_idx + 1) * len(video_chunks)) // n_batches
                slice_v = video_chunks[start_pos:end_pos] or video_chunks
                selected_v = _pick_evenly_spaced(slice_v, max_items=5)
            else:
                selected_v = []

            if code_chunks:
                c_start = (b_idx * len(code_chunks)) // n_batches
                c_end = ((b_idx + 1) * len(code_chunks)) // n_batches
                slice_c = code_chunks[c_start:c_end] or code_chunks
                selected_c = _pick_evenly_spaced(slice_c, max_items=1)
            else:
                selected_c = []

            lines: List[str] = []
            cur_len = 0
            for vc in selected_v:
                lbl = vc.get("label") or "00:00"
                sec_v = vc.get("sec")
                entry = f"[Video sec={sec_v if sec_v is not None else 0} ({lbl})]: {vc['text'][:360]}"
                if cur_len + len(entry) > max_chars_per_batch and lines:
                    break
                lines.append(entry)
                cur_len += len(entry)

            for cc in selected_c:
                sec_c = cc.get("sec")
                lbl_c = cc.get("label") or "00:00"
                scope = cc.get("code_scope") or "code"
                entry = f"[Code AST {scope} | approx_sec={sec_c if sec_c is not None else 0} ({lbl_c})]:\n```cpp\n{cc['text'][:360]}\n```"
                if cur_len + len(entry) > max_chars_per_batch + 420 and lines:
                    break
                lines.append(entry)
                cur_len += len(entry)

            fallback_sec = None
            if selected_v and selected_v[0].get("sec") is not None:
                fallback_sec = selected_v[0]["sec"]
            elif selected_c and selected_c[0].get("sec") is not None:
                fallback_sec = selected_c[0]["sec"]
            elif valid_secs:
                fallback_sec = valid_secs[0]

            batches.append((q_count, "\n\n".join(lines), fallback_sec))

        return batches

    async def _call_llm_quiz_batch(
        self,
        *,
        course_id: str,
        lesson_seq: int,
        lesson_title: str,
        batch_index: int,
        total_batches: int,
        q_count: int,
        context_text: str,
        difficulty: str,
        focus_topic: Optional[str],
        avoid_prompts: Optional[List[str]] = None,
    ) -> str:
        client = self._get_llm_client()
        sys_msg = (
            "Bạn là Giảng viên Socratic C++ tại HUFLIT. "
            "Nhiệm vụ: Tạo câu hỏi trắc nghiệm Active Recall bám sát 100% học liệu bài giảng được cung cấp. "
            "TUYỆT ĐỐI CHỈ trả về JSON hợp lệ theo schema yêu cầu, KHÔNG viết văn bản thừa bên ngoài JSON, "
            "100% Tiếng Việt chuẩn mực (cấm chữ Hán/CJK). "
            "TUYỆT ĐỐI CẤM dùng `#include`, `using namespace std;`, `int main()` trong câu hỏi hoặc code_snippet."
        )

        focus_line = f"- Chủ đề trọng tâm cần nhấn mạnh: {focus_topic}\n" if focus_topic else ""
        avoid_line = ""
        if avoid_prompts:
            short_avoids = [p[:80] for p in avoid_prompts[:8]]
            avoid_line = f"- KHÔNG trùng ý với các câu đã có sau: {json.dumps(short_avoids, ensure_ascii=False)}\n"

        diff_desc = {
            "basic": "Ưu tiên câu hỏi nắm khái niệm nền tảng và cú pháp cơ bản.",
            "standard": "Ưu tiên câu hỏi phân tích code_trace, lỗi thường gặp và tư duy biên.",
            "mixed": "Kết hợp đa dạng: 50% khái niệm/bản chất (`concept`), 30% đọc hiểu/đoán output đoạn code ngắn (`code_trace`), 20% phát hiện lỗi sai (`debug_spot`).",
        }.get(difficulty, "Kết hợp đa dạng khái niệm, trace code ngắn và phát hiện lỗi.")

        glossary_ext = get_academic_glossary_prompt_extension(context_text)
        glossary_block = f"{glossary_ext.strip()}\n\n" if glossary_ext else ""

        user_msg = (
            f"Hãy tạo ĐÚNG {q_count} câu hỏi trắc nghiệm cho:\n"
            f"- Khóa học: {course_id} | Bài {lesson_seq}: {lesson_title} (Phần {batch_index + 1}/{total_batches})\n"
            f"- Phân bổ mức độ ({difficulty}): {diff_desc}\n"
            f"{focus_line}"
            f"{avoid_line}"
            f"\n[HỌC LIỆU BÀI GIẢNG TRÍCH TỪ QDRANT]:\n{context_text}\n\n"
            f"{glossary_block}"
            "YÊU CẦU JSON ĐẦU RA (KHÔNG BỎ SÓT TRƯỜNG NÀO):\n"
            "{\n"
            '  "questions": [\n'
            "    {\n"
            '      "question_type": "concept | code_trace | debug_spot",\n'
            '      "difficulty": "basic | standard | advanced",\n'
            '      "prompt": "Câu hỏi rõ ràng bằng tiếng Việt",\n'
            '      "code_snippet": "Đoạn code ngắn 2-5 dòng nếu cần (hoặc null, CẤM #include/int main)",\n'
            '      "options": {"A": "...", "B": "...", "C": "...", "D": "..."},\n'
            '      "correct_option": "A",\n'
            '      "socratic_hint": "1 gợi ý Socratic ngắn kết thúc bằng dấu ? giúp học viên tự suy nghĩ nếu chọn sai (không tiết lộ đáp án A/B/C/D)",\n'
            '      "explanation": "Giải thích ngắn gọn 1-2 câu tại sao đáp án đúng chính xác theo bài giảng",\n'
            '      "timestamp_sec": 120\n'
            "    }\n"
            "  ]\n"
            "}\n"
            "Lưu ý: `timestamp_sec` phải lấy đúng số giây `sec=...` xuất hiện trong `[HỌC LIỆU BÀI GIẢNG]` ở trên. "
            "Giữ prompt, options, socratic_hint và explanation thật súc tích (mỗi socratic_hint và explanation chỉ 1 câu ngắn <= 22 từ) để sinh JSON nhanh và rõ."
        )

        messages = [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": user_msg},
        ]
        quiz_model = await self._resolve_quiz_model_name()

        try:
            resp = await client.chat.completions.create(
                model=quiz_model,
                messages=messages,
                temperature=0.3,
                max_tokens=1900,
                response_format={"type": "json_object"},
                timeout=110.0,
            )
            return resp.choices[0].message.content or ""
        except Exception as exc:
            err_msg = str(exc).lower()
            if "response_format" in err_msg or "json_object" in err_msg:
                resp = await client.chat.completions.create(
                    model=quiz_model,
                    messages=messages,
                    temperature=0.3,
                    max_tokens=1900,
                    timeout=110.0,
                )
                return resp.choices[0].message.content or ""
            raise

    def _validate_and_normalize_questions(
        self,
        raw_items: Sequence[Dict[str, Any]],
        *,
        valid_secs: Sequence[int],
        fallback_sec: Optional[int],
        seen_prompts: set,
        start_index: int,
    ) -> List[StoredQuizQuestion]:
        cleaned: List[StoredQuizQuestion] = []
        cur_idx = start_index

        for item in raw_items:
            if not isinstance(item, dict):
                continue
            prompt_txt = sanitize_cjk_tokens(
                normalize_user_input(str(item.get("prompt") or ""), preserve_newlines=False)
            )
            if len(prompt_txt) < 10 or _contains_full_program_markers(prompt_txt):
                continue

            raw_code = item.get("code_snippet")
            code_snip: Optional[str] = None
            if isinstance(raw_code, str) and raw_code.strip():
                san_code = _sanitize_context_code_ast(raw_code.strip())
                if san_code and not _contains_full_program_markers(san_code):
                    code_snip = san_code

            code_key = " ".join((code_snip or "").lower().split())[:100]
            dedup_key = f"{prompt_txt.lower()[:80]}||{code_key}"
            if dedup_key in seen_prompts:
                continue

            raw_opts = item.get("options")
            if not isinstance(raw_opts, dict):
                continue
            opts: List[QuizOption] = []
            valid_opts = True
            seen_opt_texts = set()
            for key in _VALID_OPTION_KEYS:
                val = sanitize_cjk_tokens(
                    normalize_user_input(str(raw_opts.get(key) or ""), preserve_newlines=False)
                )
                if not val or val.lower() in seen_opt_texts:
                    valid_opts = False
                    break
                seen_opt_texts.add(val.lower())
                opts.append(QuizOption(key=key, text=val))
            if not valid_opts or len(opts) != 4:
                continue

            try:
                correct_opt = normalize_option_key(str(item.get("correct_option") or ""))
            except ValueError:
                continue

            hint_txt = sanitize_cjk_tokens(
                normalize_user_input(str(item.get("socratic_hint") or ""), preserve_newlines=False)
            )
            if not hint_txt:
                hint_txt = "Bạn hãy xem lại định nghĩa và đoạn video liên quan để kiểm tra lại lựa chọn nhé?"
            elif not hint_txt.endswith("?"):
                hint_txt = hint_txt.rstrip(".!") + "?"

            expl_txt = sanitize_cjk_tokens(
                normalize_user_input(str(item.get("explanation") or ""), preserve_newlines=False)
            )
            if not expl_txt:
                expl_txt = "Đáp án này bám sát nội dung đã trình bày trong video bài giảng."

            q_type = str(item.get("question_type") or "concept").strip().lower()
            if q_type not in ("concept", "code_trace", "debug_spot"):
                q_type = "code_trace" if code_snip else "concept"

            q_diff = str(item.get("difficulty") or "standard").strip().lower()
            if q_diff not in ("basic", "standard", "advanced"):
                q_diff = "standard"

            snapped_sec = _snap_timestamp_to_whitelist(
                item.get("timestamp_sec"), valid_secs, fallback_sec
            )
            ts_lbl = _format_sec_label(snapped_sec)

            seen_prompts.add(dedup_key)
            cleaned.append(
                StoredQuizQuestion(
                    question_id=f"Q{cur_idx:02d}",
                    index=cur_idx,
                    question_type=q_type,
                    difficulty=q_diff,
                    prompt=prompt_txt,
                    code_snippet=code_snip,
                    options=opts,
                    correct_option=correct_opt,
                    socratic_hint=hint_txt,
                    explanation=expl_txt,
                    timestamp_sec=snapped_sec,
                    timestamp_label=ts_lbl,
                )
            )
            cur_idx += 1

        return cleaned

    async def generate_quiz(self, request: QuizGenerateRequest) -> QuizGenerateResponse:
        t0 = time.perf_counter()
        course_id, lesson_seq, lesson_title, focus_clean = self.normalize_and_validate_request(request)
        chunks_bundle = await self.fetch_lesson_chunks(course_id, lesson_seq)
        if chunks_bundle["total_chunks"] == 0:
            raise ValueError(
                f"Bài {lesson_seq} ({course_id}) chưa có dữ liệu chunk trên Qdrant để tạo bài kiểm tra."
            )

        batches = self.build_batch_contexts(chunks_bundle, request.num_questions)
        valid_secs: List[int] = chunks_bundle["valid_secs"]

        # Pass 1 buffer (+1 câu/batch khi >= 6 câu) để đạt đủ 10/10 câu chỉ trong 1 lượt gọi song song
        pass1_counts = [
            (q_count + 1) if request.num_questions >= 6 else q_count
            for q_count, _, _ in batches
        ]

        raw_outputs = await asyncio.gather(
            *[
                self._call_llm_quiz_batch(
                    course_id=course_id,
                    lesson_seq=lesson_seq,
                    lesson_title=lesson_title,
                    batch_index=idx,
                    total_batches=len(batches),
                    q_count=pass1_q_count,
                    context_text=ctx_text,
                    difficulty=request.difficulty,
                    focus_topic=focus_clean,
                )
                for idx, (pass1_q_count, (_, ctx_text, _)) in enumerate(zip(pass1_counts, batches))
            ]
        )

        collected: List[StoredQuizQuestion] = []
        seen_prompts = set()

        for (_, _, fallback_sec), raw_out in zip(batches, raw_outputs):
            parsed = _extract_json_object(raw_out) or {}
            raw_questions = parsed.get("questions") if isinstance(parsed.get("questions"), list) else []
            batch_qs = self._validate_and_normalize_questions(
                raw_questions,
                valid_secs=valid_secs,
                fallback_sec=fallback_sec,
                seen_prompts=seen_prompts,
                start_index=len(collected) + 1,
            )
            collected.extend(batch_qs)

        # Bổ sung có đệm tối đa 2 lượt trên các phân đoạn xoay vòng để bảo đảm đủ 10/10 câu trên mọi bài
        for topup_attempt in range(2):
            if len(collected) >= request.num_questions:
                break
            remaining = request.num_questions - len(collected)
            topup_slice_idx = (len(batches) - 1 - topup_attempt) % len(batches)
            _, topup_ctx, topup_fallback = batches[topup_slice_idx]
            topup_raw = await self._call_llm_quiz_batch(
                course_id=course_id,
                lesson_seq=lesson_seq,
                lesson_title=lesson_title,
                batch_index=topup_slice_idx,
                total_batches=len(batches),
                q_count=min(5, remaining + 2),
                context_text=topup_ctx,
                difficulty=request.difficulty,
                focus_topic=focus_clean,
                avoid_prompts=[q.prompt for q in collected],
            )
            parsed_topup = _extract_json_object(topup_raw) or {}
            raw_topup_qs = parsed_topup.get("questions") if isinstance(parsed_topup.get("questions"), list) else []
            collected.extend(
                self._validate_and_normalize_questions(
                    raw_topup_qs,
                    valid_secs=valid_secs,
                    fallback_sec=topup_fallback,
                    seen_prompts=seen_prompts,
                    start_index=len(collected) + 1,
                )
            )

        final_questions = collected[: request.num_questions]
        if not final_questions:
            raise RuntimeError("Mô hình chưa trả về danh sách câu hỏi JSON hợp lệ. Vui lòng thử lại.")

        for idx, q in enumerate(final_questions, start=1):
            q.index = idx
            q.question_id = f"Q{idx:02d}"

        quiz_id = f"quiz_{uuid.uuid4().hex[:12]}"
        self._prune_quiz_store()
        self._quiz_store[quiz_id] = StoredQuizSession(
            quiz_id=quiz_id,
            course_id=course_id,
            lesson_seq=lesson_seq,
            lesson_title=lesson_title,
            created_at=time.time(),
            questions=final_questions,
        )

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        public_qs = [
            QuizQuestionPublic(
                question_id=q.question_id,
                index=q.index,
                question_type=q.question_type,
                difficulty=q.difficulty,
                prompt=q.prompt,
                code_snippet=q.code_snippet,
                options=q.options,
                timestamp_sec=q.timestamp_sec,
                timestamp_label=q.timestamp_label,
            )
            for q in final_questions
        ]

        return QuizGenerateResponse(
            quiz_id=quiz_id,
            course_id=course_id,
            lesson_seq=lesson_seq,
            lesson_title=lesson_title,
            total_questions=len(public_qs),
            source_chunk_count=chunks_bundle["total_chunks"],
            video_chunk_count=len(chunks_bundle["video_chunks"]),
            code_chunk_count=len(chunks_bundle["code_chunks"]),
            normalized_focus_topic=focus_clean,
            generation_ms=elapsed_ms,
            questions=public_qs,
        )

    def _get_stored_quiz(self, quiz_id: str) -> StoredQuizSession:
        self._prune_quiz_store()
        clean_qid = normalize_user_input(quiz_id, preserve_newlines=False)
        session = self._quiz_store.get(clean_qid)
        if session is None:
            raise KeyError(f"Không tìm thấy phiên kiểm tra '{clean_qid}' hoặc phiên đã hết hạn.")
        return session

    def check_item(self, request: QuizCheckItemRequest) -> QuizCheckItemResponse:
        session = self._get_stored_quiz(request.quiz_id)
        clean_q_id = normalize_user_input(request.question_id, preserve_newlines=False).upper()
        target_q = next((q for q in session.questions if q.question_id == clean_q_id), None)
        if target_q is None:
            raise KeyError(f"Không tìm thấy câu hỏi '{clean_q_id}' trong phiên '{session.quiz_id}'.")

        selected = normalize_option_key(request.selected_option)
        if request.student_reasoning:
            clean_reason = normalize_user_input(request.student_reasoning, preserve_newlines=False)
            if clean_reason:
                is_safe, refusal = self._security.validate_input(clean_reason)
                if not is_safe:
                    raise PermissionError(refusal or "Nội dung giải thích vi phạm chuẩn bảo mật đầu vào.")

        if selected == target_q.correct_option:
            return QuizCheckItemResponse(
                quiz_id=session.quiz_id,
                question_id=target_q.question_id,
                is_correct=True,
                attempt=request.attempt,
                answer_revealed=True,
                correct_option=target_q.correct_option,
                feedback=f"Chính xác! {target_q.explanation}",
                socratic_followup=None,
                timestamp_sec=target_q.timestamp_sec,
                timestamp_label=target_q.timestamp_label,
            )

        if request.attempt == 1 and not request.reveal_answer:
            return QuizCheckItemResponse(
                quiz_id=session.quiz_id,
                question_id=target_q.question_id,
                is_correct=False,
                attempt=request.attempt,
                answer_revealed=False,
                correct_option=None,
                feedback=target_q.socratic_hint,
                socratic_followup=target_q.socratic_hint,
                timestamp_sec=target_q.timestamp_sec,
                timestamp_label=target_q.timestamp_label,
            )

        return QuizCheckItemResponse(
            quiz_id=session.quiz_id,
            question_id=target_q.question_id,
            is_correct=False,
            attempt=request.attempt,
            answer_revealed=True,
            correct_option=target_q.correct_option,
            feedback=f"Đáp án đúng là {target_q.correct_option}. {target_q.explanation}",
            socratic_followup=None,
            timestamp_sec=target_q.timestamp_sec,
            timestamp_label=target_q.timestamp_label,
        )

    def submit_quiz(self, request: QuizSubmitRequest) -> QuizSubmitResponse:
        session = self._get_stored_quiz(request.quiz_id)
        answer_map: Dict[str, str] = {}
        for ans in request.answers:
            q_id = normalize_user_input(ans.question_id, preserve_newlines=False).upper()
            answer_map[q_id] = normalize_option_key(ans.selected_option)

        results: List[QuizItemResult] = []
        score = 0
        weak_ts_map: Dict[int, Dict[str, Any]] = {}

        for q in session.questions:
            sel = answer_map.get(q.question_id)
            ok = sel == q.correct_option
            if ok:
                score += 1
            elif q.timestamp_sec is not None:
                bucket = weak_ts_map.setdefault(
                    q.timestamp_sec,
                    {
                        "sec": q.timestamp_sec,
                        "label": q.timestamp_label or _format_sec_label(q.timestamp_sec),
                        "question_indices": [],
                    },
                )
                bucket["question_indices"].append(q.index)

            results.append(
                QuizItemResult(
                    question_id=q.question_id,
                    index=q.index,
                    selected_option=sel,
                    correct_option=q.correct_option,
                    is_correct=ok,
                    explanation=q.explanation,
                    timestamp_sec=q.timestamp_sec,
                    timestamp_label=q.timestamp_label,
                )
            )

        total = len(session.questions)
        accuracy_pct = round((score / total) * 100.0, 1) if total > 0 else 0.0
        if accuracy_pct >= 90.0:
            mastery_label = "Xuất sắc"
            summary_feedback = (
                f"Bạn đạt {score}/{total} ({accuracy_pct}%) — nắm rất vững kiến thức trọng tâm Bài {session.lesson_seq}."
            )
        elif accuracy_pct >= 70.0:
            mastery_label = "Nắm vững"
            summary_feedback = (
                f"Bạn đạt {score}/{total} ({accuracy_pct}%) — nền tảng tốt, chỉ cần xem lại các mốc video của câu chưa đúng."
            )
        elif accuracy_pct >= 50.0:
            mastery_label = "Cần ôn thêm"
            summary_feedback = (
                f"Bạn đạt {score}/{total} ({accuracy_pct}%) — hãy bấm vào các mốc video gợi ý bên dưới để củng cố lại phần chưa chắc."
            )
        else:
            mastery_label = "Cần xem lại bài"
            summary_feedback = (
                f"Bạn đạt {score}/{total} ({accuracy_pct}%) — bạn nên xem lại video Bài {session.lesson_seq} theo các mốc thời gian gợi ý rồi thử lại bộ đề mới."
            )

        review_timestamps = sorted(weak_ts_map.values(), key=lambda x: x["sec"])

        return QuizSubmitResponse(
            quiz_id=session.quiz_id,
            course_id=session.course_id,
            lesson_seq=session.lesson_seq,
            lesson_title=session.lesson_title,
            score=score,
            total_questions=total,
            accuracy_pct=accuracy_pct,
            mastery_label=mastery_label,
            summary_feedback=summary_feedback,
            review_timestamps=review_timestamps,
            results=results,
        )


_quiz_service_instance: Optional[QuizService] = None


def get_quiz_service() -> QuizService:
    global _quiz_service_instance
    if _quiz_service_instance is None:
        _quiz_service_instance = QuizService()
    return _quiz_service_instance
