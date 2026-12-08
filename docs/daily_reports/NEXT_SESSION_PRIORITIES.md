# KẾ HOẠCH ƯU TIÊN PHIÊN LÀM VIỆC TIẾP THEO (NEXT SESSION HANDOFF)

- **Ngày lập:** 2026-12-08 22:20 (`+07:00`)
- **Sinh viên thực hiện:** Trần Thành Nghĩa (MSSV: `23DH112252`) — Khoa CNTT, HUFLIT
- **Repository:** `https://github.com/ThanhNghiaa-hehe/In-Course_Agentic_RAG_Copilot` (`main`)

---

## 1. Trạng thái Baseline đã chốt & đẩy lên `origin/main`

- **Corpus & Dữ liệu (100% đồng bộ Qdrant Cloud):**
  - Video Transcripts: **83/83 (100.0%)** (`444 -> 10` Whisper gibberish hits, **`55 -> 0`** lỗi phiên âm tiếng Việt, `0` ký tự ngoại lai).
  - Mã nguồn C++ AST: **83/83 (100.0%)** (`13 -> 83` bài, đã kiểm chuẩn Tree-sitter), liên kết timestamp AST-to-Video đạt **179/218 (82.1%)** ([corpus_coverage_audit_report.md](file:///D:/In_Course_Agentic_RAG_Copilot/docs/benchmarks/corpus_coverage_audit_report.md)).
  - P13 OOD Dataset Audit (`v2 -> v3`): Đã hiệu đính 4 ca sai lệch nhãn/timestamp có chứng cứ tại [ood_stress_test_dataset.json](file:///D:/In_Course_Agentic_RAG_Copilot/tests/data/ood_stress_test_dataset.json) (lưu bản cũ `v2_legacy`).
- **Hiệu năng Định lượng (Hậu Phẫu Thuật, `CUDA_VISIBLE_DEVICES=-1`):**
  - **Stage 11 Golden 200:** Router **`94.0%`** (`188/200`), CRAG **`92.0%`** (`184/200`), Timestamp Multi-Grounding **`91.5%`** (`183/200`), Strict Hit **`86.0%`** (`172/200`) — đạt toàn bộ Hard Gates.
  - **Multi-Turn (50s / 222t):** Intent **`97.3%`**, Retrieval Status **`93.24%`**, ARR **`96.81%`**, SRP **`100.0%`**, Multi-Grounding TS **`96.4%`** (Tier 3 TS **`97.62%`**), Context Budget **`100.0%`** (`max 614/2,400` chars).
  - **Stage 5 (300-Case):** Router **`94.00%`** (`282/300`), CRAG **`88.33%`** (In-Domain `92.0%` | OOD `81.0%`), Timestamp Safety **`88.67%`** (In-Domain `91.5%` | OOD `83.0%`).
- **Kiểm thử & Bất biến Mã nguồn:**
  - `app/` giữ vững **`0% import re`**.
  - `pytest` (4 suites cốt lõi vừa chạy lại sau khi sửa `lesson_02.cpp`: `test_search_api.py`, `test_p0_regression.py`, `test_playback_temporal_and_disambiguation.py`, `test_router_deep_fixes.py`): **`26/26 PASSED`** (trong đó `test_search_api.py` đạt **`4/4 PASSED`**).
  - Phân tích biên độ quyết định Adversarial Hybrid (`30/40` Router, `27/40` overall) và Stage 5 OOD Compiler Error (`20/25` CRAG) đã được lưu tại [priority2_error_boundary_analysis.md](file:///D:/In_Course_Agentic_RAG_Copilot/docs/benchmarks/priority2_error_boundary_analysis.md).

---

## 2. Blocker hiện tại

- **Kaggle GPU Queue bị nghẽn kéo dài:** Đã treo chờ > 4 tiếng nhưng hàng đợi Kaggle GPU vẫn còn rất dài (`~1,000+` người), chưa khởi động được server sinh chữ `Qwen2.5-Coder-7B-Instruct (+ Socratic LoRA)`.
- Toàn bộ các bài kiểm thử phụ thuộc Live LLM (`E1/E2/E5 Live HTTP`, `G-Eval`, `RAGAS Faithfulness & Answer Relevance`) tạm hoãn sang phiên làm việc kế tiếp, **giữ giá trị `null` trung thực** trong các báo cáo hiện tại.

---

## 3. Danh sách Ưu tiên Phiên Làm Việc Tiếp Theo

### Ưu tiên 1 — Nghiệm thu Live LLM: E1/E2/E5 HTTP & RAGAS/G-Eval *(Khi có URL GPU)*
1. Nạp URL ngrok/Cloudflare từ Kaggle qua `.\.venv\Scripts\python.exe scripts\sync_kaggle_llm_env.py` và bật backend `uvicorn app.main:app --host 127.0.0.1 --port 8000`.
2. Chạy `.\.venv\Scripts\python.exe scripts\benchmark_e1_e2_e5_live.py --base-url http://127.0.0.1:8000` để nghiệm thu thực địa **13/13 PASS** cho:
   - Cầu nối **E5 → E1** (`E5_to_E1_chat_bridge`: kết thúc bằng 1 câu hỏi Socratic `?`).
   - Chuỗi **E1 Nấc 2–3** (`E1-2`: sinh bảng vết biến Markdown / hint leo thang mới, không lặp lịch sử `"..."`).
3. Chạy `.\.venv\Scripts\python.exe scripts\run_full_evaluation.py --enable-llm` (kèm `scripts/evaluate_ragas_offline.py` nếu cần) để đo chính thức **G-Eval Socratic Score**, **RAGAS Faithfulness** và **Answer Relevance**.
4. *Phương án dự phòng nếu Kaggle tiếp tục nghẽn:* Dùng Colab T4 / Lightning AI hoặc tạm trỏ `LLM_BASE_URL` sang một OpenAI-compatible endpoint sẵn có để kiểm thử luồng SSE & UI Playground trước, sau đó chốt lại số liệu chính thức bằng model đồ án `Qwen2.5-Coder-7B-Instruct (+ Socratic LoRA)`.

### Ưu tiên 2 *(ĐÃ HOÀN TẤT NGÀY 2026-12-08)* — Khắc phục `test_search_api.py` & Kiểm toán Pareto Adversarial/OOD
- Đã hoàn tất: chuẩn hóa [lesson_02.cpp](file:///D:/In_Course_Agentic_RAG_Copilot/data/sample_codes/cpp-core/lesson_02.cpp) đúng phạm vi Bài 2 (`const` + ép kiểu `(double)`), đưa `test_search_api.py` lên **4/4 PASSED**, giữ vững Stage 11 Golden 200 (`94.0% / 92.0% / 91.5% / Strict 86.0%`), và lưu báo cáo Pareto tại [priority2_error_boundary_analysis.md](file:///D:/In_Course_Agentic_RAG_Copilot/docs/benchmarks/priority2_error_boundary_analysis.md).
- *Gợi ý mở rộng nếu muốn vượt trần `30/40` Adversarial Hybrid ở pha sau:* Chuẩn bị tập huấn luyện SLM ONNX cân bằng cặp *(ẩn dụ kỹ thuật vs câu đố phi kỹ thuật)* có kiểm tra chống rò rỉ dữ liệu ($J < 0.70$).

### Ưu tiên 3 — EduBot SOTA Backlog (E4 / E3) & Tích hợp Full-Stack
1. Khi có lệnh triển khai từ người dùng (theo `daily-workflow` backlog): xây dựng **E4** (Student Feedback & Teacher Confusion Heatmap) hoặc **E3** độc lập ngoài nhánh bí E1.
2. Kiểm thử tích hợp End-to-End với `fe-codelearning` (React 19) và `nghia` BE (Spring Boot / MongoDB) theo skill `fullstack-rag-integration`.

### Ưu tiên 4 — Hoàn thiện Hồ sơ Đồ án & Chuẩn bị Bảo vệ HUFLIT
1. Đồng bộ toàn bộ số liệu thực nghiệm hậu phẫu mới nhất (`83/83` Transcripts + Code AST, Multi-Turn `96.4%` TS / `97.62%` Tier 3, Stage 11 `92.0%` CRAG / `86.0%` Strict Hit) vào báo cáo `docs/Bao_Cao_TTCN_TranThanhNghia.docx` (tránh ghi số liệu LLM khi chưa chạy `--enable-llm`).
2. Chuẩn bị kịch bản demo trực tiếp 3 luồng cốt lõi trước hội đồng: Playground 3-Column Sync (`player.seekTo`), E1 Socratic Escalation 3 nấc + E2 Debug AST, và E5 Micro-Quiz 10 câu.
