# Unified E2E Spec: `009-e2-structured-debug-mode` (Structured Debug Mode + Tree-sitter AST Pre-Check)

- **Ngày lập / Phiên bản:** `2026-12-03` (v1.0)
- **Tác giả Spec:** `Antigravity / Trần Thành Nghĩa (MSSV: 23DH112252 — HUFLIT)`
- **Trạng thái:** `IMPLEMENTED & VERIFIED (LOCAL + LIVE)`
  - *Local Pytest:* `tests/test_e2_structured_debug_mode.py` + `test_e1` + `test_e5` + `test_chat_stream` + `test_router_deep_fixes`: **34/34 PASSED** (`0% import re` trong `app/`); re-run `E5 + E1 + E2`: **22/22 PASSED**; re-run sau fix dedup E5: `test_e5_micro_quiz.py` **5/5 PASSED**.
  - *Live Kaggle vLLM (`https://few-adaptor-remainder-bridal.trycloudflare.com/v1`, `socratic-lora` + base model E5):* E1 (+E3) **3/3 PASSED**, E2 (+E2→E1) **4/4 PASSED** (`parse_time_ms` `1.42–3.27ms`, 100% grounded, 0% full-code dump, OWASP comment injection blocked in `396ms`), E5 **8/8 bài đạt 10/10 câu** (3 bài benchmark L11 `40.75s`, L37 `47.85s`, L53 `45.56s` + 5 bài ngẫu nhiên unseen L9 `41.84s`, L3 `44.62s`, L13 `56.29s`, L63 `54.35s`, L62 `48.07s`; `0% CJK`, `0% full code`; Socratic 2-lượt PASS; Submit PASS).
  - *Live E2E Non-Regression (`M1–M12 + S1`):* **9/13 suites PASS**, Critic Health **85–98/100** trên tất cả 13 suites (`61/66` turns đạt chi tiết; 5 turns fail thuộc `M2-T03`, `M5-T03`, `M9-T03`, `M9-T05`, `M10-T05` — không phải hồi quy định tuyến hay E2).
- **Phạm vi tác động (Layers):** `[x] Manifest/Data` `[x] Guardrail/AST` `[x] Schema/API` `[x] ChatGraph/Retrieval` `[x] ContextAssembly/Chat` `[x] Playground UI` `[x] Live Benchmark`
- **Cơ sở học thuật:** *CodeHelp* (Liffiton et al., Koli Calling 2023), *Iris* (Bassner et al., ITiCSE 2024), Tree-sitter Compiler-Level AST Analysis.

---

## 1. Constitution Check (`AGENTS.md` & Rigor Invariants)
- [x] **Zero Quick-Fix & Zero Regex (`0% import re` trong `app/`):** Toàn bộ tiền kiểm mã nguồn dùng `tree_sitter` + `tree_sitter_cpp` AST và tách chuỗi thuần (`split`, `unicodedata`, NFC `normalize_user_input`).
- [x] **Static Prefix Cache (`messages[0]`):** Giữ nguyên `SOCRATIC_GROUNDED_PROMPT` tĩnh 100% ở `messages[0]`; mọi thông tin code đánh số dòng, lỗi trình biên dịch, kết quả tiền kiểm AST và chỉ thị debug Socratic tiêm qua `dynamic_user_extensions`.
- [x] **OWASP LLM01 Security Against Code-Smuggled Injections:** Bổ sung `validate_debug_payload()` trong `SecurityInputGuardrail` quét comment (`comment`), chuỗi văn bản và văn bản non-C++ giấu trong `student_code` / `compiler_error` (không miễn trừ theo bypass `has_student_code`).
- [x] **Data/Code Separation:** Bảng ánh xạ `ast_node_concepts`, `stl_identifier_concepts`, `compiler_error_tokens` và `demo_sample` lưu tập trung tại `data/metadata/cpp_debug_ast_concepts.json`.
- [x] **Retrieval Dilution Prevention:** Không đưa nguyên đoạn code thô chứa nhiều tên biến nhiễu đi truy vấn Qdrant; xây dựng `debug_retrieval_query` súc tích từ câu hỏi + khái niệm C++ trích xuất từ AST + lõi lỗi biên dịch đã tước đường dẫn file.
- [x] **100% Backward Compatibility & Honest Telemetry:** Khi `student_code` và `compiler_error` rỗng/None, hành vi `ChatRequest`, `router_node`, `retrieval_node`, `context_assembly_node` giữ nguyên 100% như cũ; giữ `retrieval_status="coverage_gap"` trung thực nếu Qdrant bài hiện tại không có chunk đạt ngưỡng.

---

## 2. Ma trận Xung đột Liên tầng (Cross-Layer Conflict Matrix)

| Kịch bản giao thoa | Nguy cơ xung đột | Cơ chế hóa giải E2E |
|---|---|---|
| **E2 vs Single-Turn RAG / Golden 200** | Thêm trường mới phá vỡ schema cũ hoặc router nhánh thường | `student_code: Optional[str] = None`, `compiler_error: Optional[str] = None`; nhánh Debug chỉ chạy khi có Payload hợp lệ & `is_cpp_debug_signal=True` |
| **E2 vs Retrieval (Dense E5 + BM25)** | Mã nguồn C++ dài có biến `tmp`, `dem`, đường dẫn `/home/.../main.cpp` làm tụt Cross-Encoder xuống `coverage_gap` | `analyze_cpp_debug_input()` tách `debug_retrieval_query` sạch (`<= 220` chars) từ khái niệm AST + lỗi biên dịch đã tước path; fallback 1 lần theo tiêu đề bài + AST concepts nếu `coverage_gap` |
| **E2 (Lượt 1) -> E1 (Lượt 2)** | Lượt 2 học viên đáp ngắn (`"em chịu"`, `"thiếu dấu ;"`) hoặc UI gửi lại code lỗi cũ | `Playground UI` tự xóa & thu gọn ngăn kéo Debug ngay sau khi gửi; `commit_assistant_turn()` lưu tóm tắt gọn (`<= 280` chars) nên lịch sử `<= 2400` chars và Lượt 2 kích hoạt E1 Reply/Escalation mượt mà |
| **E2 vs OWASP LLM01 Security** | Kẻ tấn công giấu prompt injection trong `// ignore previous instructions` hoặc nhét văn bản tấn công vào `compiler_error` | Tầng 0 chạy `validate_debug_payload()` dùng `extract_cpp_comments_and_prose()` + Contrastive E5 Cosine Vector Guardrail trước khi vào Debug Gate |
| **E2 vs Socratic Code Guardrail** | LLM trả lời bằng cách viết lại trọn vẹn file `#include` + `int main()` đã sửa sẵn | Chỉ thị E2 cấm tuyệt đối full program dump, chỉ cho phép khoanh vùng dòng lỗi + tối đa 1–2 dòng gợi ý, và toàn bộ luồng ra vẫn qua `StreamingOutputPipeline` + `SocraticOutputGuardrail` |

---

## 3. Hợp đồng Hành vi & Kiến trúc 5 Tầng
1. **Lớp Dữ liệu (`data/metadata/cpp_debug_ast_concepts.json`):** Khái niệm AST, STL, token lỗi biên dịch, mẫu lỗi demo 1-click.
2. **Lớp AST Engine (`app/services/debug_ast.py`):** Phát hiện `missing_token`, `syntax_error`, `assignment_in_condition`, `empty_loop_body`, `missing_base_case_recursion`, trích xuất `detected_concepts`, `numbered_code` (đánh số dòng 1-based), `debug_retrieval_query`, đo `parse_time_ms`.
3. **Lớp Security & Schema (`app/agent/guardrails.py`, `app/schemas/chat.py`, `app/api/v1/chat.py`):** Chuẩn hóa NFC, bảo toàn xuống dòng code, kiểm tra an toàn payload debug, giữ backward-compatible.
4. **Lớp Orchestration (`app/services/chat_graph.py`, `app/services/chat.py`):** Cờ `is_debug_mode` + `ast_diagnostics`, truy xuất sạch, fallback grounded cùng bài, coverage-gap fallback không bịa timestamp, metadata SSE, lịch sử ngắn gọn cho E1 lượt tiếp.
5. **Lớp Giao diện & Live Benchmark (`app/templates/playground.html`, `scripts/benchmark_e1_e2_e5_live.py`):** Ngăn kéo Debug C++ (Lucide SVG, 0% emoji), hiển thị AST diagnostics trong Thought Drawer, và kịch bản benchmark HTTP đo E1 + E2 + E3 + E5 trên server thật.
