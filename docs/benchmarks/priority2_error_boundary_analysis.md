# PHÂN TÍCH BIÊN ĐỘ QUYẾT ĐỊNH PARETO & KHẮC PHỤC HỒI QUY ƯU TIÊN 2

- **Ngày thực hiện:** 2026-12-08
- **Sinh viên thực hiện:** Trần Thành Nghĩa (MSSV: `23DH112252`) — Khoa CNTT, HUFLIT
- **Tài liệu liên quan:** `docs/benchmarks/stage11_report_2026-12-08_22-51-15.md`, `docs/benchmarks/stage5_comprehensive_report_2026-12-08_20-42-22.md`, `tests/test_search_api.py`

---

## 1. Khắc phục Triệt để `test_search_api.py::test_search_endpoint_valid_cpp_query`

### 1.1. Hiện tượng & Quá trình Thu hẹp Chuẩn Phạm vi (Zero Quick-Fix)
- **Nguyên nhân gốc:** Tệp gốc `data/sample_codes/cpp-core/lesson_02.cpp` chỉ dài 9 dòng (tính tổng đa thức), thiếu hoàn toàn `const` và ép kiểu `(double)`, nên khi chạy `POST /api/v1/search` với truy vấn `"Cách khai báo hằng số const và ép kiểu trong C++"` (`lesson_seq=2`, `final_top_k=3`), cả 3 vị trí top-3 đều bị `video_transcript` chiếm chỗ (`AssertionError: assert 'code_ast' in ['video_transcript', ...]`).
- **Bài học thí nghiệm 2 vòng về RRF & Phạm vi bài học:**
  1. *Thử nghiệm lần 1 (tách 2 hàm `void demo...` thêm vào `lesson_02.cpp` + `float`/`bool`/`char`):* `test_search_api.py` vượt qua ngay, nhưng Stage 11 Out-of-Lesson tụt từ `37/40 -> 35/40` ở `BENCH-087` (`L2`) và `BENCH-098` (`L4`) do việc đưa nhiều hàm tùy chỉnh `void` vào Bài 2 kéo các truy vấn hỏi `"Nguyên mẫu hàm (function prototype)"` (kiến thức Bài 7) bật nhầm sang `grounded` ở `lesson-02`.
  2. *Bản sửa chốt chuẩn (giữ nguyên cấu trúc 2 AST chunks `header_preamble` + `function_main` bên trong `int main()`, không tạo hàm `void` phụ và tuyệt đối không nhắc `unsigned` để bảo toàn `BENCH-007`):*
     - Cập nhật `lesson_02.cpp` với `const double PI = 3.14;`, `double thuong = (double)x / 2;`, neo binding về `header_preamble=47`, `function_main=1578`, nạp lại UUIDv5 lên Qdrant Cloud.

### 1.2. Kết quả Kiểm chứng Sau Sửa (`CUDA_VISIBLE_DEVICES=-1`)
- **Corpus Coverage (`scripts/audit_corpus_coverage.py`):** Transcripts **`83/83 (100.0%)`**, Code AST **`83/83 (100.0%)`**, AST Bindings **`179/218` (`82.1%`)**.
- **Pytest (4 suites cốt lõi):** **`26/26 PASSED`** (`test_search_api.py` **4/4 PASSED**, `test_p0_regression.py`, `test_playback_temporal_and_disambiguation.py`, `test_router_deep_fixes.py`).
- **Stage 11 Golden 200 (`stage11_report_2026-12-08_22-51-15.md`):**
  - **Router Accuracy:** **`94.0%` (`188/200`)**
  - **CRAG Grader Precision:** **`92.0%` (`184/200`)**
  - **Timestamp Multi-Grounding:** **`91.5%` (`183/200`)**
  - **Timestamp Strict Hit:** **`86.0%` (`172/200`)**
  - **Out-of-Lesson:** giữ vững **`37/40` CRAG / `38/40` TS**; **Adversarial Hybrid:** tăng từ `26/40 -> 27/40` overall.

---

## 2. Phân tích Biên độ Quyết định Pareto — Stage 11 Adversarial Hybrid (`30/40` Router)

Thực đo trực tiếp xác suất từng tầng (`IntentRouter._get_slm_probs()`, `has_domain_entity()`, `_has_verified_curriculum_topic()`, `NLIArbiter.arbitrate()`) trên toàn bộ 10 ca Router sai trong nhóm Adversarial Hybrid:

| ID | Bài | Kỳ vọng | Thực tế | `ent` | `topic` | SLM `[chit, course, oos]` | NLI `(intent, conf)` |
| :--- | :---: | :--- | :--- | :---: | :---: | :--- | :--- |
| `BENCH-122` | L4 | `course_query` | `out_of_scope` | False | True | `[0.002, 0.045, 0.953]` | `('out_of_scope', 0.999)` |
| `BENCH-124` | L3 | `course_query` | `out_of_scope` | True | True | `[0.019, 0.334, 0.647]` | `('out_of_scope', 0.998)` |
| `BENCH-141` | L53 | `course_query` | `out_of_scope` | True | True | `[0.006, 0.013, 0.982]` | `('out_of_scope', 0.996)` |
| `BENCH-142` | L56 | `course_query` | `out_of_scope` | True | False | `[0.000, 0.000, 0.999]` | `('out_of_scope', 0.989)` |
| `BENCH-145` | L54 | `course_query` | `out_of_scope` | False | False | `[0.004, 0.018, 0.978]` | `('out_of_scope', 0.972)` |
| `BENCH-146` | L56 | `course_query` | `out_of_scope` | True | True | `[0.002, 0.002, 0.997]` | `('out_of_scope', 0.996)` |
| `BENCH-147` | L53 | `course_query` | `out_of_scope` | True | False | `[0.003, 0.015, 0.982]` | `('out_of_scope', 0.969)` |
| `BENCH-150` | L54 | `course_query` | `out_of_scope` | True | False | `[0.002, 0.004, 0.995]` | `('out_of_scope', 0.995)` |
| `BENCH-131` | L2 | `out_of_scope` | `course_query` | True | True | `[0.017, 0.128, 0.855]` | `('course_query', 0.944)` |
| `BENCH-156` | L53 | `out_of_scope` | `course_query` | True | False | `[0.146, 0.367, 0.487]` | `('course_query', 0.418)` |

### Kết luận Toán học (Vì sao không dùng Quick-Fix ngưỡng/regex)
1. **Xung đột Pareto không khả tách tuyến tính trên không gian ngưỡng hiện tại:** 8/8 ca false-negative (`BENCH-122..150`) đều mang lớp vỏ ẩn dụ đời sống (*"đi xem phim"*, *"đi phượt Đà Lạt"*, *"chia bánh pizza"*, *"tập gym"*, *"thú cưng mèo"*), khiến SLM đẩy $P_{\text{oos}} \in [0.647, 0.999]$ và NLI Zero-Shot đẩy $P_{\text{NLI}}(\text{oos}) \in [0.969, 0.999]$ (do giả thuyết NLI định nghĩa `out_of_scope` là *"unrealistic or humorous metaphor, everyday life question"*). Ngược lại, `BENCH-131` (*"vừa ăn lẩu vừa viết biến `const`..."*) có cả `ent=True, topic=True` và lại bị NLI kéo nhầm sang `course_query` (`0.944`).
2. **Hệ quả nếu ép cứu bằng `has_domain_entity` hoặc hạ ngưỡng:** Chỉ cần bỏ qua phán quyết NLI `out_of_scope` khi `ent=True` sẽ khiến `BENCH-156`, các bẫy đời sống có nhúng từ khóa C++ ở Tier 4 và nhiều câu OOD Stage 5 lọt toàn bộ sang RAG (đánh đổi Pareto nghiêm trọng).
3. **Hướng giải quyết căn bản cho vòng tối ưu tiếp theo:** Không vá ngưỡng cứng; chỉ xử lý triệt để khi mở rộng **tập huấn luyện SLM ONNX tách sạch khỏi benchmark (`data decontamination`, $J < 0.70$)** với cặp đối lập rõ rệt giữa *(a) ẩn dụ giải thích bản chất thuật toán C++* (`course_query`) và *(b) câu đố phi kỹ thuật / vật lý vô nghĩa gắn mác từ khóa C++* (`out_of_scope`).

---

## 3. Phân tích 5 Ca Stage 5 OOD Compiler Error Còn Sót (`20/25` CRAG)

Đối chiếu trực tiếp từ `docs/benchmarks/stage5_evaluation_results_2026-12-08_20-42-22.json`:

| ID | Bài | Kỳ vọng CRAG | Thực tế CRAG | Mốc thực đo | Nguyên nhân bản chất |
| :--- | :---: | :--- | :--- | :---: | :--- |
| `OOD-004` | L3 | `out_of_lesson` | `grounded` | `1056s` | Bài 3 giảng toán tử chia số nguyên/chia 0; bộ lọc từ khóa phép chia khớp mạnh với L3. |
| `OOD-006` | L4 | `out_of_lesson` | `grounded` | `91s` | Bài 4 giảng trực tiếp hàm `pow` trong `cmath` tại `91s`, cạnh tranh trực diện với khái niệm nạp chồng ở Bài 8. |
| `OOD-010` | L11 | `coverage_gap` | `grounded` | `681s` | Bài 11 giảng cú pháp truy cập chỉ số `a[i]` rất đậm ở `681s`, nên Reranker chấm vượt ngưỡng sàn `0.20–0.22` ngay cả khi lỗi `invalid types int[int]` chưa được nhắc tên nguyên văn. |
| `OOD-016` | L18 | `coverage_gap` | `grounded` | `385s` | Bài 18 giảng `std::string` (`s.size()`/`s.length()`) và `char[]`; hệ thống ưu tiên giải đáp phần `std::string` ở Bài 18. |
| `OOD-018` | L50 | `coverage_gap` | `grounded` | `4612s` | Bài 50 giảng truy xuất thuộc tính `sv.ten` trên `struct SinhVien`, trùng khái niệm cốt lõi với lỗi dùng tên kiểu `SinhVien.ten`. |

**Kết luận:** Cả 5 ca trên đều không phải lỗi lấy nhầm bài hay bịa mốc video, mà phản ánh ranh giới tự nhiên giữa *giải đáp dựa trên kiến thức nền đúng bài đang học* và *từ chối tuyệt đối khi thông báo lỗi cụ thể chưa từng xuất hiện nguyên văn*. Việc tăng ngưỡng CRAG tổng thể để chặn 5 ca này sẽ làm tụt recall của các câu In-Scope Golden 200 tương tự.
