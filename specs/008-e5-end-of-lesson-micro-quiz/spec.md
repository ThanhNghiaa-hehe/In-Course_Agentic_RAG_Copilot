# Unified E2E Spec: `008-e5-end-of-lesson-micro-quiz` (End-of-Lesson 10-Question Active Recall Micro-Quiz)

- **Ngày lập / Phiên bản:** `2026-12-03` (v1)
- **Tác giả Spec:** `Antigravity / Trần Thành Nghĩa (MSSV: 23DH112252 — HUFLIT)`
- **Trạng thái:** `IMPLEMENTED & LIVE-VERIFIED (Pytest 5/5 PASSED + 8/8 bài học live gồm 3 bài benchmark & 5 bài ngẫu nhiên đạt 10/10 câu trong 40.75–56.29s, 0% CJK, 0% full-code)`
- **Phạm vi tác động (Layers):** `[x] Schemas` `[x] QuizService (Qdrant Scroll + Input Normalization + LLM Batch)` `[x] API v1 (/api/v1/quiz/*)` `[x] Playground UI (Modal 10 câu)` `[ ] Router / ChatGraph / Retrieval (0% chạm hot-path)`
- **Cơ sở học thuật:** *Khanmigo* (Active Recall), *LearnLM* (Google DeepMind — Socratic Mastery Checking).

---

## 1. Constitution Check (`AGENTS.md` & Rigor Invariants)
- [x] **Zero Regex (`0% import re` trong `app/`):** Trích xuất JSON bằng dò dấu ngoặc `{ ... }` cân bằng, xử lý chuỗi Unicode NFC thuần túy và Tree-sitter AST sanitize code.
- [x] **Zero Conflict với Chat/Router/Benchmark:** Tách hoàn toàn khỏi `/api/v1/chat/stream`, `IntentRouter`, `RetrievalService`, `ChatGraph` (`0` thay đổi trên các tầng đó → `0%` rủi ro hồi quy Stage 11 / Multi-Turn / E1).
- [x] **Chuẩn hóa Input & Security Gate:** Mọi input (`course_id`, `focus_topic`, `selected_option`, `student_reasoning`) đều qua `normalize_user_input()` (Unicode NFC), kiểm chứng `lesson_seq` qua `CurriculumService`, và quét `SecurityInputGuardrail` cho trường văn bản tự do.
- [x] **Anti-Cheat & Zero Hallucinated Timestamps:** `/api/v1/quiz/generate` tuyệt đối không trả `correct_option` về client; đáp án lưu phía server trong TTL store giới hạn; mọi `timestamp_sec` đều được kiểm chứng/neo vào whitelist $\mathcal{W}_{\text{lesson}}$ trích từ chunk Qdrant thật.
- [x] **UI/UX Pro Max (`playground.html`):** 100% Lucide SVG icons, 0% emoji, đồng bộ Light EdTech palette, `JetBrains Mono` cho code/điểm/timestamp, animation chỉ dùng `transform`/`opacity`.

---

## 2. Kiến trúc Luồng Dữ liệu End-to-End (Decoupled Stateless Architecture)

1. **Input Normalization & Resolution:**
   - Nhận `QuizGenerateRequest(lesson_seq, course_id, num_questions=10, difficulty, focus_topic)`.
   - Chuẩn hóa NFC + trim cho `course_id` & `focus_topic`; chặn prompt injection qua `SecurityInputGuardrail`.
   - Đối chiếu `lesson_seq` với `CurriculumService` để lấy `course_id` và `lesson_title` chuẩn xác (tránh lệch khóa `cpp-core` / `cpp-oop`).
2. **Direct Qdrant Chunk Pulling (`AsyncQdrantClient.scroll`):**
   - Kéo thẳng toàn bộ points của bài học (`course_id == ... AND lesson_seq == ...`, `limit=200`) từ `settings.QDRANT_COLLECTION_NAME`.
   - Tách riêng `video_transcript` (sắp xếp tăng dần theo `start_sec`) và `code_ast` (sắp xếp theo `approx_video_sec`, làm sạch `#include`/`int main()` qua `_sanitize_context_code_ast`).
   - Trích xuất whitelist mốc thời gian thật $\mathcal{W}_{\text{lesson}}$.
3. **Stratified 2×5 Batch Generation (10 câu phủ đều toàn bài):**
   - Chia `10` câu thành 2 batch `5 + 5` (Batch 1 bám nửa đầu video, Batch 2 bám nửa sau video + snippet `code_ast`), chạy song song qua `asyncio.gather` tới `settings.LLM_MODEL_NAME` để tối ưu độ trễ cho Live Demo.
   - Bóc tách JSON bằng balanced-brace parser (`0% regex`), khử CJK (`sanitize_cjk_tokens`), loại câu trùng lặp, khóa `timestamp_sec` về whitelist $\mathcal{W}_{\text{lesson}}$, và bổ sung tối đa 1 batch bù nếu thiếu số lượng.
4. **Socratic Check & Mastery Submit:**
   - `POST /api/v1/quiz/check-item`: Chuẩn hóa `selected_option` (`"A"`..`"D"`). Nếu chọn sai ở lượt 1 và chưa bật `reveal_answer`, trả về gợi ý Socratic (`?`) kèm timestamp để học viên tự thử lại; nếu đúng hoặc lượt $\ge 2$, giải thích đầy đủ.
   - `POST /api/v1/quiz/submit`: Chấm tổng thể `X/10`, phân loại mức nắm vững và tổng hợp danh sách `review_timestamps` từ các câu sai để học viên bấm tua lại đúng đoạn video cần ôn.

---

## 3. Ma trận Chống Xung đột Chéo (Cross-Layer Conflict Matrix)

| Thành phần | Nguy cơ xung đột tiềm ẩn | Cơ chế phòng ngừa | Kiểm chứng |
|---|---|---|---|
| **Router / ChatGraph / E1** | Làm ô nhiễm `MemorySaver` hoặc `anchor_query` của phiên chat | E5 dùng endpoint & service riêng (`/api/v1/quiz/*`), không đụng `session_id` chat | `tests/test_e1_socratic_reply_escalation.py` |
| **Qdrant Cloud** | Tốn latency embedding hoặc bị rớt ngưỡng CRAG trên câu hỏi chung | Dùng `client.scroll()` lọc cứng `course_id + lesson_seq`, không tốn bước embed/rerank | `fetch_lesson_chunks` trên Bài 11 |
| **LLM vLLM 8K Budget** | Nhồi 30–40 chunks một lúc gây tràn context hoặc timeout | Stratified packing giới hạn ~3,200 chars/batch × 2 batch song song (`5+5` câu) | `tests/test_e5_micro_quiz.py` |
| **Timestamp Accuracy** | LLM tự bịa mốc giây ngoài video | Validate & snap mọi `timestamp_sec` về tập $\mathcal{W}_{\text{lesson}}$ thật từ Qdrant | `tests/test_e5_micro_quiz.py` |
| **Client Anti-Cheat** | Lộ đáp án đúng ngay trong response sinh đề | Tách `QuizQuestionPublic` (chỉ có `A..D`, không có `correct_option`) và lưu ground truth server-side | `tests/test_e5_micro_quiz.py` |

---

## 4. Kế hoạch Kiểm chứng (Verification Plan)
1. `tests/test_e5_micro_quiz.py`: Kiểm tra chuẩn hóa input, chặn injection, kéo chunk Qdrant thật Bài 11, trích xuất JSON 0% regex, sinh đủ 10 câu (mock LLM 2×5), chấm Socratic 2 lượt, submit tổng hợp 10 câu và kiểm tra `0% import re` trong `app/`.
2. Chạy lại `tests/test_e1_socratic_reply_escalation.py` và `tests/test_chat_stream.py` xác nhận 0% xung đột.
