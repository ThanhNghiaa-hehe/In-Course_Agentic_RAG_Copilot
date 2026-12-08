"""
Tạo 2 sơ đồ kiến trúc và luồng xử lý End-to-End chuẩn Học thuật / Enterprise Light Theme
lấy cảm hứng bố cục trực tiếp từ `docs/architecture/oracle23ai_detailed_flowchart.png`
nhưng dành riêng 100% cho hệ thống In-Course Agentic RAG Copilot (Qdrant Cloud + LangGraph + Socratic),
tuyệt đối không đề cập Oracle 23ai.
"""

from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches


C_BG = "#ffffff"
C_COL_BG = "#f8fafc"
C_COL_HDR = "#0f172a"
C_BORDER = "#94a3b8"
C_DARK_BORDER = "#1e293b"
C_CARD_BG = "#ffffff"
C_CARD_SOFT = "#f1f5f9"
C_ACCENT = "#1e3a8a"
C_TEXT = "#0f172a"
C_MUTED = "#475569"


def _draw_col_container(ax, x, y, w, h, title, subtitle):
    outer = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.2,rounding_size=0.8",
        linewidth=1.5, edgecolor=C_DARK_BORDER, facecolor=C_COL_BG, zorder=1,
    )
    ax.add_patch(outer)
    hdr_h = 5.2
    hdr = patches.FancyBboxPatch(
        (x, y + h - hdr_h), w, hdr_h,
        boxstyle="round,pad=0.2,rounding_size=0.8",
        linewidth=0, facecolor=C_COL_HDR, zorder=2,
    )
    ax.add_patch(hdr)
    # Square off bottom of header box
    hdr_sq = patches.Rectangle((x - 0.2, y + h - hdr_h - 0.2), w + 0.4, 1.4, linewidth=0, facecolor=C_COL_HDR, zorder=2)
    ax.add_patch(hdr_sq)
    ax.text(x + w / 2, y + h - 1.9, title, ha="center", va="center", fontsize=11.0, fontweight="bold", color="#ffffff", zorder=3)
    ax.text(x + w / 2, y + h - 3.9, subtitle, ha="center", va="center", fontsize=8.5, color="#cbd5e1", zorder=3)


def _draw_group(ax, x, y, w, h, title):
    grp = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.15,rounding_size=0.5",
        linewidth=1.1, edgecolor=C_BORDER, facecolor="#ffffff", zorder=2,
    )
    ax.add_patch(grp)
    ax.text(x + 0.9, y + h - 1.5, title, ha="left", va="center", fontsize=9.6, fontweight="bold", color=C_TEXT, zorder=3)


def _draw_numbered_card(ax, x, y, w, h, num, title, lines, fill="#ffffff", body_fs=7.6, title_fs=8.9):
    card = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.12,rounding_size=0.4",
        linewidth=1.1, edgecolor="#334155", facecolor=fill, zorder=3,
    )
    ax.add_patch(card)
    badge = patches.Rectangle((x + 0.55, y + h - 2.35), 1.65, 1.75, linewidth=0, facecolor=C_COL_HDR, zorder=4)
    ax.add_patch(badge)
    ax.text(x + 1.375, y + h - 1.48, str(num), ha="center", va="center", fontsize=8.5, fontweight="bold", color="#ffffff", zorder=5)
    ax.text(x + 2.55, y + h - 1.48, title, ha="left", va="center", fontsize=title_fs, fontweight="bold", color=C_TEXT, zorder=5)
    ax.plot([x + 0.55, x + w - 0.55], [y + h - 2.75, y + h - 2.75], color="#e2e8f0", lw=0.8, zorder=4)
    body = "\n".join(lines)
    ax.text(x + w / 2, y + (h - 2.8) / 2, body, ha="center", va="center", fontsize=body_fs, color=C_MUTED, linespacing=1.42, zorder=5)


def _draw_simple_box(ax, x, y, w, h, title, lines, fill="#f1f5f9", dashed=False):
    ls = "--" if dashed else "-"
    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.15,rounding_size=0.45",
        linewidth=1.15, linestyle=ls, edgecolor="#334155", facecolor=fill, zorder=3,
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h - 1.85, title, ha="center", va="center", fontsize=9.1, fontweight="bold", color=C_TEXT, zorder=4)
    body = "\n".join(lines)
    ax.text(x + w / 2, y + (h - 2.4) / 2, body, ha="center", va="center", fontsize=7.8, color=C_MUTED, linespacing=1.35, zorder=4)


def _arrow(ax, x1, y1, x2, y2, label="", dashed=False, rad=0.0, l_off=(0, 0)):
    ls = "--" if dashed else "-"
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.55", color="#1e293b", lw=1.3, linestyle=ls, connectionstyle=f"arc3,rad={rad}", shrinkA=2, shrinkB=2),
        zorder=6,
    )
    if label:
        mx = (x1 + x2) / 2 + l_off[0]
        my = (y1 + y2) / 2 + l_off[1]
        ax.text(
            mx, my, label, ha="center", va="center", fontsize=7.6, fontweight="bold", color=C_TEXT,
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#ffffff", edgecolor="#475569", lw=0.8),
            zorder=7,
        )


def generate_overall_architecture(out_path: Path) -> None:
    """Biểu đồ 3 cột chuẩn phong cách oracle23ai_detailed_flowchart nhưng dành riêng cho Agentic RAG (Qdrant + LangGraph)."""
    fig, ax = plt.subplots(figsize=(20, 13.3), dpi=300)
    fig.patch.set_facecolor(C_BG)
    ax.set_facecolor(C_BG)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    ax.text(50, 96.8, "KIẾN TRÚC & LUỒNG XỬ LÝ TỔNG THỂ HỆ THỐNG IN-COURSE AGENTIC RAG COPILOT",
            ha="center", va="center", fontsize=15.0, fontweight="bold", color=C_TEXT)
    ax.text(50, 94.1, "Động cơ Dữ liệu Đa phương thức Qdrant Cloud  —  Điều phối LangGraph 4 Nút  —  Giao diện Học tập Studio 3 Cột",
            ha="center", va="center", fontsize=10.5, color=C_MUTED)

    # 3 Columns
    _draw_col_container(ax, 2.0, 3.0, 34.0, 88.5, "1. ĐỘNG CƠ DỮ LIỆU, QDRANT & TRUY XUẤT", "Data Ingestion • Dual Vector Indexing • Hybrid CRAG")
    _draw_col_container(ax, 40.0, 3.0, 32.0, 88.5, "2. API GATEWAY & LANGGRAPH", "FastAPI SSE • Cascade Router • Socratic QLoRA v2")
    _draw_col_container(ax, 76.0, 3.0, 22.0, 88.5, "3. GIAO DIỆN HỌC TẬP", "3-Column Learning Studio (Web UI)")

    # --- COL 1: Group A (Offline Data Prep) ---
    _draw_group(ax, 3.2, 68.0, 31.6, 16.5, "A. Tiền xử lý & Chuẩn hóa Đa phương thức (83 Bài học)")
    _draw_numbered_card(ax, 4.0, 69.2, 9.4, 12.2, 1, "ASR & VAD", [
        "faster-whisper v3", "Silero VAD = 0.35", "Tech Canonicalizer", "60-90s (gối 15s)"
    ])
    _draw_numbered_card(ax, 14.3, 69.2, 9.4, 12.2, 2, "Tree-sitter", [
        "CppASTChunker tách", "hàm, lớp & header", "Bảo toàn cây AST", "Gán approx_sec"
    ])
    _draw_numbered_card(ax, 24.6, 69.2, 9.4, 12.2, 3, "Dual Embed", [
        "Dense E5 (1024-dim)", "Tiền tố 'passage: '", "Sparse Qdrant/bm25", "NFC + fastembed"
    ])

    # --- COL 1: Group B (Qdrant Cloud Dual Vectors) ---
    _draw_group(ax, 3.2, 47.0, 31.6, 18.2, "B. Kho Vector Kép Qdrant Cloud (UUIDv5 Idempotent)")
    _draw_simple_box(ax, 4.0, 55.2, 14.5, 6.8, "Dual Named Vectors", [
        "dense: 1024-dim Cosine (E5)",
        "sparse: DotProduct (BM25)",
        "6.387 chunks (82,2 giờ)"
    ])
    _draw_simple_box(ax, 19.3, 55.2, 14.7, 6.8, "6 Payload Indexes", [
        "course_id, lesson_id, seq",
        "content_type, start_sec,",
        "code_scope (In-HNSW)"
    ])
    _draw_simple_box(ax, 4.0, 48.0, 30.0, 6.2, "Truy vấn Lai & Lọc Trước Đồ thị (In-HNSW Pre-filter)", [
        "Ràng buộc lesson_seq <= current_seq ngay trong bước duyệt đồ thị",
        "timeout=60.0s ổn định kết nối cụm GCP Australia • 0% rò rỉ bài sau"
    ], fill="#e2e8f0")

    # --- COL 1: Group C (Online Retrieval & Pareto CRAG) ---
    _draw_group(ax, 3.2, 22.0, 31.6, 22.2, "C. Truy xuất Thời gian thực & Ranh giới Pareto")
    _draw_numbered_card(ax, 20.0, 32.5, 13.8, 8.6, 4, "Hybrid RRF", [
        "E5 ('query: ') + BM25", "Hợp nhất RRF (k0=60)", "Top-10 ứng viên"
    ])
    _draw_numbered_card(ax, 4.0, 32.5, 14.5, 8.6, 5, "Re-rank & Sigmoid", [
        "Jina INT8 (CPU 4T, B=4)", "Sigmoid clip [-250, 250]", "Code>=0.35, Video>=0.22"
    ])
    _draw_numbered_card(ax, 4.0, 23.0, 14.5, 8.5, 6, "Tổ hợp U-Shape", [
        "Xếp [Top 1, Top 3, Top 2]", "Chống Lost-in-the-Middle", "McCabe AST Sanitizer"
    ])
    _draw_numbered_card(ax, 20.0, 23.0, 13.8, 8.5, 7, "Pareto CRAG", [
        "3 nhãn: grounded /", "out_of_lesson / gap", "Biên độ 3 tầng (ICLR'25)"
    ])

    # --- COL 1: Group D (Pedagogical Guardrails) ---
    _draw_group(ax, 3.2, 4.2, 31.6, 15.2, "D. Kiểm soát Sư phạm Socratic & Hậu kiểm")
    _draw_numbered_card(ax, 4.0, 10.6, 14.5, 5.8, 8, "Socratic Guard", [
        "StreamingCodeSanitizer", "Cấm full code int main()"
    ])
    _draw_numbered_card(ax, 20.0, 10.6, 13.8, 5.8, 9, "Whitelist TS", [
        "HTMLParser FSM 3-state", "Chỉ giữ sec thuộc tập W"
    ])
    _draw_numbered_card(ax, 4.0, 5.0, 29.8, 4.8, 10, "TelemetryCriticService & Kiểm toán Nhật ký", [
        "Chấm Health (0-100), chặn Hijacking & lưu logs/playground_debug/"
    ])

    # Col 1 internal arrows
    _arrow(ax, 29.3, 69.2, 29.3, 65.2, "UUIDv5 Upsert")
    _arrow(ax, 26.8, 48.0, 26.8, 41.1, "Top-10")
    _arrow(ax, 20.0, 36.8, 18.5, 36.8)
    _arrow(ax, 11.2, 32.5, 11.2, 31.5)
    _arrow(ax, 18.5, 27.2, 20.0, 27.2)

    # --- COL 2: FastAPI Gateway & LangGraph ---
    _draw_simple_box(ax, 41.5, 77.0, 29.0, 8.0, "FastAPI Gateway & Bảo mật Tầng 0 (OWASP LLM01)", [
        "POST /api/v1/chat/stream (SSE)  |  0% import re trong app/",
        "Contrastive E5 Vector Guardrail chặn Prompt Injection trước Router"
    ])

    _draw_group(ax, 41.5, 5.0, 29.0, 70.0, "Điều phối Trạng thái (LangGraph 4-Node StateGraph)")
    _draw_simple_box(ax, 43.0, 59.5, 26.0, 11.5, "1. router_node: Bộ định tuyến Cascade", [
        "Tầng 0c/0c2: Curriculum & Section Gate",
        "Tầng 1: SLM ONNX INT8 (0,022 ms, T*=0.571)",
        "Tầng 2: mDeBERTa-v3 NLI (FT 90,3%) + OOS Guard"
    ])
    _draw_simple_box(ax, 43.0, 44.5, 13.0, 10.5, "2. retrieval_node", [
        "Hybrid Search Qdrant", "Rerank Jina INT8", "Thăm dò bài tương lai"
    ])
    _draw_simple_box(ax, 57.5, 44.5, 11.5, 10.5, "Fast-Path", [
        "chit_chat / OOS", "Phản hồi < 100 ms", "Không gọi Vector DB"
    ], dashed=True)
    _draw_simple_box(ax, 43.0, 31.0, 26.0, 9.5, "3. crag_grader_node", [
        "Đánh giá Pareto 3 tầng: grounded | out_of_lesson | coverage_gap",
        "Tạo danh sách trắng mốc video W từ các chunk đạt chuẩn"
    ])
    _draw_simple_box(ax, 43.0, 18.0, 26.0, 10.0, "4. context_assembly_node & MemorySaver", [
        "Lắp ráp U-Shape Context + cắt tỉa AST McCabe M(G) >= 3",
        "Cửa sổ trượt k=5 (<= 2.400 ký tự) + Anaphora Resolution"
    ])
    _draw_simple_box(ax, 43.0, 6.2, 26.0, 9.5, "Qwen2.5-Coder-7B QLoRA v2 & SSE Pipeline", [
        "vLLM trên Kaggle GPU (Cloudflare Tunnel) + Anti-Robotic Prompt",
        "StreamingOutputPipeline: CodeSanitizer + FSM Whitelist + Socratic Footer"
    ], fill="#e2e8f0")

    # Col 2 internal arrows
    _arrow(ax, 56.0, 77.0, 56.0, 71.0)
    _arrow(ax, 49.5, 59.5, 49.5, 55.0, "course_query")
    _arrow(ax, 63.2, 59.5, 63.2, 55.0, "chit_chat", dashed=True)
    _arrow(ax, 49.5, 44.5, 49.5, 40.5)
    _arrow(ax, 56.0, 31.0, 56.0, 28.0)
    _arrow(ax, 56.0, 18.0, 56.0, 15.7)
    _arrow(ax, 63.2, 44.5, 68.5, 11.0, dashed=True, rad=-0.22)

    # --- COL 3: Learning Studio UI ---
    _draw_simple_box(ax, 77.4, 71.5, 19.2, 13.5, "Giao diện Studio 3 Cột\n(playground.html)", [
        "• Cột trái: 83 bài học & chương",
        "• Cột giữa: Video Canvas",
        "• Cột phải: Trợ giảng Socratic"
    ])
    _draw_simple_box(ax, 77.4, 50.0, 19.2, 16.5, "Khung Chat Copilot &\nBộ đọc Luồng SSE", [
        "• Gửi query + course_id + seq",
        "• Nhận delta token thời gian thực",
        "• Biến <timestamp sec='X'>",
        "  thành nút bấm tua video"
    ])
    _draw_simple_box(ax, 77.4, 27.5, 19.2, 17.5, "Trình phát Video\n(YouTube IFrame API)", [
        "• Zero Auto-Seek (chỉ tua khi bấm)",
        "• player.seekTo(sec, true)",
        "• Đồng bộ chéo bài học",
        "• Đối chiếu mã nguồn AST"
    ])
    _draw_simple_box(ax, 77.4, 6.0, 19.2, 16.5, "Thought Drawer &\nPhản hồi Sư phạm", [
        "• Hiển thị intent, CRAG, TTFT",
        "• Gợi ý chuyển bài khi gặp",
        "  out_of_lesson",
        "• Câu hỏi gợi mở Socratic"
    ])

    # Col 3 internal arrows
    _arrow(ax, 87.0, 71.5, 87.0, 66.5)
    _arrow(ax, 87.0, 50.0, 87.0, 45.0, "Click <timestamp>")
    _arrow(ax, 87.0, 27.5, 87.0, 22.5)

    # Cross-column arrows (Col 1 <-> Col 2 <-> Col 3)
    _arrow(ax, 43.0, 49.8, 34.8, 49.8, "Qdrant Query")
    _arrow(ax, 34.8, 27.5, 43.0, 35.5, "U-Shape + CRAG", rad=-0.08)
    _arrow(ax, 43.0, 9.2, 33.8, 7.2, "Audit Log", rad=0.05)
    _arrow(ax, 77.4, 78.5, 70.5, 79.5, "POST /chat/stream")
    _arrow(ax, 69.0, 11.0, 77.4, 56.0, "SSE Stream\n(delta + <timestamp>)", rad=-0.12, l_off=(0.8, 0))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[OK] Saved -> {out_path}")


def generate_end_to_end_pipeline(out_path: Path) -> None:
    """Sơ đồ luồng 11 giai đoạn nền trắng tinh khiết cùng phong cách học thuật (không đề cập Oracle 23ai)."""
    fig, ax = plt.subplots(figsize=(20, 11.5), dpi=300)
    fig.patch.set_facecolor(C_BG)
    ax.set_facecolor(C_BG)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    ax.text(50, 96.5, "LUỒNG XỬ LÝ END-TO-END 11 GIAI ĐOẠN — IN-COURSE AGENTIC RAG COPILOT",
            ha="center", va="center", fontsize=15.0, fontweight="bold", color=C_TEXT)
    ax.text(50, 93.6, "Từ Số hóa Video & AST Ngoại tuyến (Stages 1–5)  ➔  Truy xuất Lai, Pareto CRAG & LangGraph Trực tuyến (Stages 6–10)  ➔  Đo lường (Stage 11)",
            ha="center", va="center", fontsize=10.0, color=C_MUTED)

    # Row 1: Offline Pipeline (Stages 1-5)
    _draw_group(ax, 2.0, 62.5, 96.0, 27.0, "PHÂN TẦNG 1: QUY TRÌNH TIỀN XỬ LÝ & LẬP CHỈ MỤC NGOẠI TUYẾN (STAGES 1 – 5)")
    s_offline = [
        (3.5, 1, "Thu âm & VAD", ["faster-whisper large-v3", "Silero VAD = 0.35, pad 400ms", "23 Domain Hotwords C++"]),
        (22.5, 2, "Tech Canonicalizer", ["Unicode NFC + TECH_MAP", "Sửa 'si cộng cộng' -> C++", "Dọn 452 đoạn đồng âm"]),
        (41.5, 3, "Chunking & AST", ["Video: 60-90s (gối 15s)", "Code: Tree-sitter AST", "Tổng 6.387 chunks / 83 bài"]),
        (60.5, 4, "Dual Embedding", ["Dense E5 (1024-dim)", "Tiền tố 'passage: '", "Sparse Qdrant/bm25"]),
        (79.5, 5, "Qdrant Cloud", ["UUIDv5 Idempotent Upsert", "6 Payload Indexes", "timeout=60.0s (Australia)"]),
    ]
    for sx, num, ttl, lns in s_offline:
        _draw_numbered_card(ax, sx, 64.5, 17.0, 20.5, num, ttl, lns, body_fs=9.4, title_fs=10.4)
    for idx in range(4):
        x_start = s_offline[idx][0] + 17.0
        x_end = s_offline[idx + 1][0]
        _arrow(ax, x_start, 74.8, x_end, 74.8)

    # Row 2: Online Pipeline (Stages 6-10)
    _draw_group(ax, 2.0, 24.5, 96.0, 32.5, "PHÂN TẦNG 2: TRUY XUẤT TRỰC TUYẾN & ĐIỀU PHỐI LANGGRAPH (STAGES 6 – 10)")
    s_online = [
        (3.5, 6, "Guard & Router", ["OWASP LLM01 E5 Guardrail", "SLM INT8 (0,022ms) + NLI", "OOS Continuity Guard"]),
        (22.5, 7, "Hybrid In-HNSW", ["E5 ('query:') + BM25 RRF", "Lọc lesson_seq <= current", "0% rò rỉ bài tương lai"]),
        (41.5, 8, "Rerank & Sigmoid", ["Jina INT8 (CPU 4T, B=4)", "Sigmoid clip [-250, 250]", "Tách tải RTX 2050 4GB"]),
        (60.5, 9, "Pareto & U-Shape", ["3-tier Pareto CRAG", "grounded / out_of_lesson", "Xếp [Top 1, Top 3, Top 2]"]),
        (79.5, 10, "Socratic & SSE", ["Qwen2.5-Coder-7B LoRA v2", "CodeSanitizer + FSM W", "SSE seekTo(sec) 3-Col UI"]),
    ]
    for sx, num, ttl, lns in s_online:
        _draw_numbered_card(ax, sx, 26.8, 17.0, 25.2, num, ttl, lns, body_fs=9.4, title_fs=10.4)
    for idx in range(4):
        x_start = s_online[idx][0] + 17.0
        x_end = s_online[idx + 1][0]
        _arrow(ax, x_start, 39.4, x_end, 39.4)

    # Bridge Qdrant -> Online Hybrid In-HNSW
    _arrow(ax, 88.0, 64.5, 31.0, 52.0, "In-HNSW Dual Vector Query", dashed=False, rad=0.06, l_off=(0, 1.2))

    # Row 3: Stage 11 Quality Gates
    _draw_group(ax, 2.0, 3.5, 96.0, 16.5, "PHÂN TẦNG 3: KIỂM ĐỊNH ĐỊNH LƯỢNG & GIÁM SÁT CHẤT LƯỢNG TỰ ĐỘNG (STAGE 11 & E2E)")
    gates = [
        (3.5, "Stage 11 Golden (N = 200)", ["Router Acc: 94,0% (188/200)  |  CRAG Precision: 91,5%  |  TS Safety: 91,5%"]),
        (35.8, "Multi-Turn (50 Phiên / 222 Lượt)", ["Intent: 97,3%  |  ARR: 96,81%  |  SRP: 100,0%  |  Budget <= 2.400 chars"]),
        (68.0, "Live E2E & 5-Persona Simulator", ["E2E Matrix: 62/66 turns (93,9%)  |  Simulator: 25/25 invariants  |  Critic 84–98/100"]),
    ]
    for gx, ttl, lns in gates:
        _draw_simple_box(ax, gx, 5.2, 28.5, 10.8, ttl, lns, fill="#f8fafc")

    _arrow(ax, 88.0, 26.8, 82.2, 16.0, "Audit JSON", dashed=True)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[OK] Saved -> {out_path}")


def main() -> None:
    arch_dir = Path(__file__).resolve().parent.parent / "docs" / "architecture"
    generate_overall_architecture(arch_dir / "agentic_rag_overall_architecture.png")
    generate_end_to_end_pipeline(arch_dir / "agentic_rag_end_to_end_pipeline.png")


if __name__ == "__main__":
    main()
