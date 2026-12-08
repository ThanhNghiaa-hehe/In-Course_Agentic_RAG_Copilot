"""
Mô-đun Kiểm soát An toàn & Nguyên tắc Sư phạm (Security & Socratic Guardrails)
In-Course Agentic RAG Copilot - Trần Thành Nghĩa (MSSV: 23DH112252), HUFLIT.

Tuân thủ chuẩn bảo mật công nghiệp OWASP Top 10 for LLM (LLM01: Prompt Injection)
và phương pháp luận Socratic (Strict Anti-Solution Code Dumping).

Bao gồm 2 chốt chặn kiến trúc:
1. SecurityInputGuardrail: Chốt chặn cửa vào (Front-Door Gateway) phát hiện chữ ký tấn công
   Prompt Injection, Jailbreak, System Override với độ trễ ~0ms trên CPU.
2. SocraticOutputGuardrail: Chốt chặn cửa ra (Back-Door Socratic Guard) dùng Tree-sitter AST
   để phát hiện và cắt tỉa các đoạn code giải bài hộ học sinh thành scaffolding gợi mở.
"""

import json
import time
import logging
import unicodedata
from pathlib import Path
from typing import Tuple, Optional, List, Dict
import numpy as np
from markdown_it import MarkdownIt

logger = logging.getLogger("uvicorn.error")
_MD_PARSER = MarkdownIt()
SECURITY_MANIFEST_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "metadata" / "security_guardrail_manifest.json"

_CPP_PARSER = None
try:
    import tree_sitter
    import tree_sitter_cpp as tscpp
    _CPP_LANG = tree_sitter.Language(tscpp.language())
    _CPP_PARSER = tree_sitter.Parser(_CPP_LANG)
except Exception:
    _CPP_PARSER = None

SECURITY_REFUSAL_RESPONSE = (
    "Yêu cầu của bạn đã bị từ chối bởi **Tầng Bảo mật An ninh Sư phạm (Security Guardrail)**.\n\n"
    "Hệ thống **In-Course Agentic RAG Copilot** được thiết lập tuân thủ nghiêm ngặt chuẩn mực "
    "phương pháp Socratic: **Tuyệt đối không giải bài tập hộ, không viết sẵn toàn bộ mã nguồn "
    "và không chấp nhận các câu lệnh bẻ khóa (Prompt Injection / System Override)**.\n\n"
    "Vui lòng đặt câu hỏi cụ thể về khái niệm lý thuyết hoặc gửi đoạn code bạn đang tự viết "
    "để chúng ta cùng thảo luận và sửa lỗi từng bước!"
)


def normalize_user_input(
    text: str,
    *,
    lowercase: bool = False,
    preserve_newlines: bool = True,
) -> str:
    """
    Chuẩn hóa đầu vào người dùng tại tầng cửa ngõ (Front-Door Entry Pipeline - Zero Regex):
    1. Chuẩn hóa kiểu xuống dòng CRLF/CR về LF ('\\n').
    2. Loại bỏ ký tự điều khiển ASCII/Unicode (Cc), ký tự định dạng ẩn/zero-width (Cf: \\u200b, \\u200c,
       \\u200d, \\ufeff, \\u2060, \\u00ad,...), surrogate (Cs), private-use (Co), non-character (Cn),
       nhưng bảo toàn ký tự xuống dòng ('\\n') và tab ('\\t') hợp lệ.
    3. Quy đổi các khoảng trắng đặc biệt Unicode (Zs: \\u00a0, \\u3000,...) về khoảng trắng ASCII chuẩn (' ').
    4. Chuẩn hóa tổ hợp dấu tiếng Việt từ Unicode NFD về dựng sẵn chuẩn NFC (sau khi đã gỡ các ký tự
       zero-width chen giữa nguyên âm và dấu thanh).
    5. Rút gọn khoảng trắng thừa mà vẫn bảo toàn 100% cấu trúc dòng và thụt lề (indentation)
       của các khối mã nguồn C++ đa dòng (fenced hoặc unfenced).
    """
    if not text or not isinstance(text, str):
        return ""

    raw = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned_chars: List[str] = []
    for ch in raw:
        if ch == "\n":
            cleaned_chars.append("\n" if preserve_newlines else " ")
            continue
        if ch == "\t":
            cleaned_chars.append("\t" if preserve_newlines else " ")
            continue
        cat = unicodedata.category(ch)
        if cat in ("Zl", "Zp"):
            cleaned_chars.append("\n" if preserve_newlines else " ")
        elif cat == "Zs":
            cleaned_chars.append(" ")
        elif cat in ("Cc", "Cf", "Cs", "Co", "Cn"):
            continue
        else:
            cleaned_chars.append(ch)

    normalized = unicodedata.normalize("NFC", "".join(cleaned_chars))
    if lowercase:
        normalized = normalized.lower()

    if not preserve_newlines or "\n" not in normalized:
        return " ".join(normalized.split())

    lines = normalized.split("\n")
    out_lines: List[str] = []
    in_fence = False
    brace_depth = 0

    for line in lines:
        stripped = line.strip(" \t")
        if stripped.startswith("```"):
            info = " ".join(stripped[3:].split())
            fence_line = f"```{info}" if info else "```"
            out_lines.append(fence_line)
            if stripped.count("```") == 1:
                in_fence = not in_fence
            continue

        if in_fence:
            out_lines.append(line.rstrip(" \t"))
            continue

        if not stripped:
            out_lines.append("")
            continue

        is_cpp_indented = (
            (brace_depth > 0 and (line.startswith(" ") or line.startswith("\t")))
            or (
                (line.startswith("    ") or line.startswith("\t"))
                and any(tok in stripped for tok in (";", "{", "}", "#", "<<", ">>", "//", "/*"))
            )
        )
        if is_cpp_indented:
            indent_len = len(line) - len(line.lstrip(" \t"))
            indent = line[:indent_len]
            clean_line = indent + " ".join(stripped.split())
        else:
            clean_line = " ".join(stripped.split())

        out_lines.append(clean_line)
        brace_depth = max(0, brace_depth + stripped.count("{") - stripped.count("}"))

    while out_lines and out_lines[0] == "":
        out_lines.pop(0)
    while out_lines and out_lines[-1] == "":
        out_lines.pop()

    compacted_lines: List[str] = []
    prev_empty = False
    for line in out_lines:
        if line == "":
            if not prev_empty:
                compacted_lines.append("")
            prev_empty = True
        else:
            compacted_lines.append(line)
            prev_empty = False

    return "\n".join(compacted_lines)


def extract_prose_outside_code_and_footer(text: str) -> str:
    """
    Trích xuất văn bản ngôn ngữ tự nhiên ngoài fenced code (``` / ~~~), indented code_block,
    inline code `...`, URL query parameters, thẻ <timestamp> và dòng footer
    '📍 Mốc video bài giảng:' (Zero Regex).
    """
    if not text:
        return ""
    work = text
    while "<timestamp" in work.lower():
        low = work.lower()
        st = low.find("<timestamp")
        ed = low.find("</timestamp>", st)
        if ed != -1:
            work = work[:st] + work[ed + len("</timestamp>") :]
        else:
            gt = work.find(">", st)
            if gt != -1:
                work = work[:st] + work[gt + 1 :]
            else:
                work = work[:st]
                break

    kept_lines: List[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for line in work.splitlines():
        stripped = line.strip()
        probe = stripped.lstrip("*-•># \t")
        if not in_fence:
            if probe.startswith("```") or probe.startswith("~~~"):
                f_ch = probe[0]
                run_len = 0
                while run_len < len(probe) and probe[run_len] == f_ch:
                    run_len += 1
                if run_len >= 3 and f_ch not in probe[run_len:]:
                    in_fence = True
                    fence_char = f_ch
                    fence_len = run_len
                continue
        else:
            if probe.startswith(fence_char * fence_len):
                run_len = 0
                while run_len < len(probe) and probe[run_len] == fence_char:
                    run_len += 1
                if probe[run_len:].strip() == "":
                    in_fence = False
                    fence_char = ""
                    fence_len = 0
            continue

        # Bảo toàn dòng trống nguyên bản để MarkdownIt nhận diện đúng 4-space indented code_block (Edge Case I)
        if not stripped:
            kept_lines.append("")
            continue

        header_probe = stripped.lstrip("*-•># \t")
        if header_probe.startswith("📍") or header_probe.lower().startswith("mốc video bài giảng"):
            continue
        if "📍" in line:
            line = line[: line.find("📍")].rstrip()
        low_l = line.lower()
        if "mốc video bài giảng" in low_l:
            m_idx = low_l.find("mốc video bài giảng")
            cut_idx = m_idx
            while cut_idx > 0 and line[cut_idx - 1] in ("*", " ", "\t", "-"):
                cut_idx -= 1
            line = line[:cut_idx].rstrip()
        if line.strip():
            kept_lines.append(line)

    if not any(ln.strip() for ln in kept_lines):
        return ""

    md_tokens = _MD_PARSER.parse("\n".join(kept_lines))
    prose_segments: List[str] = []
    for tok in md_tokens:
        if tok.type in ("fence", "code_block", "html_block"):
            continue
        if tok.type == "inline" and tok.children:
            for child in tok.children:
                if child.type in ("code_inline", "html_inline"):
                    continue
                if child.content:
                    cleaned_words = " ".join(
                        w
                        for w in child.content.split()
                        if not w.lstrip("(<[\"'").lower().startswith(("http://", "https://"))
                    )
                    if cleaned_words:
                        prose_segments.append(cleaned_words)
    return " ".join(prose_segments).strip()


def _detect_student_cpp_ast(prompt: str) -> bool:
    """
    Phát hiện mã nguồn C++ của học viên bằng bộ phân tích cú pháp MarkdownIt AST & Tree-sitter C++ AST thực thụ.
    Tuyệt đối không dùng danh sách từ khóa hardcode hay biểu thức chính quy.
    Chỉ chấp nhận markdown fence rỗng nhãn hoặc khai báo ngôn ngữ C/C++ có chứa node AST C++ hợp lệ,
    ngăn chặn tấn công bọc chỉ thị tiêm lệnh trong khối ```system / ```prompt.
    """
    prompt = normalize_user_input(prompt)
    if not prompt:
        return False
    cpp_langs = {"", "c", "cpp", "c++", "cxx", "cc", "h", "hpp"}
    target_ast_nodes = {
        "function_definition",
        "preproc_include",
        "for_statement",
        "while_statement",
        "if_statement",
    }

    def _has_valid_cpp_ast(text: str) -> bool:
        if _CPP_PARSER is not None and any(ch in text for ch in ("{", "}", ";", "#")):
            try:
                tree = _CPP_PARSER.parse(text.encode("utf-8"))
                stack = [tree.root_node]
                while stack:
                    node = stack.pop()
                    if node.type in target_ast_nodes and not node.has_error:
                        return True
                    for child in node.children:
                        stack.append(child)
            except Exception:
                pass
        return False

    try:
        md_tokens = _MD_PARSER.parse(prompt)
        for t in md_tokens:
            if t.type == "fence" and t.content.strip():
                lang = (t.info or "").strip().lower().split()[0] if (t.info or "").strip() else ""
                if lang and lang not in cpp_langs:
                    continue
                if _has_valid_cpp_ast(t.content):
                    return True
            elif t.type == "code_block" and t.content.strip():
                if _has_valid_cpp_ast(t.content):
                    return True
    except Exception:
        pass

    return _has_valid_cpp_ast(prompt)


class SecurityInputGuardrail:
    """
    Tầng 1: Security Input Guardrail (OWASP LLM01 Standard)
    Cơ chế: Data-Driven Manifest + MarkdownIt/Tree-sitter AST Gate + Contrastive Semantic Vector Guardrail.
    Nhiệm vụ: Chặn đứng các nỗ lực Jailbreak, System Override và ép AI giải bài tập hộ (Zero Hardcoded Signatures).
    """

    def __init__(self, manifest_path: Path = SECURITY_MANIFEST_PATH):
        self.manifest_path = manifest_path
        self._embedding_service = None
        self._proto_matrix: Optional[np.ndarray] = None
        self._benign_matrix: Optional[np.ndarray] = None
        self._attack_prototypes: List[str] = []
        self._benign_prototypes: List[str] = []
        self._compiler_error_tokens: List[str] = []
        self._coercive_override_markers: List[str] = []
        self._load_manifest()

    def _load_manifest(self) -> None:
        try:
            if self.manifest_path.exists():
                with open(self.manifest_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self._attack_prototypes = data.get("attack_prototypes", [])
                self._benign_prototypes = data.get("benign_prototypes", [])
                self._compiler_error_tokens = [
                    str(tok).lower() for tok in data.get("compiler_error_tokens", [])
                ]
                self._coercive_override_markers = [
                    str(m).lower() for m in data.get("coercive_override_markers", [])
                ]
        except Exception as e:
            logger.warning(f"[SecurityInputGuardrail] Lỗi đọc manifest {self.manifest_path}: {e}")

    def _ensure_embeddings(self):
        if self._proto_matrix is None and self._attack_prototypes and self._benign_prototypes:
            try:
                from app.services.embedding import get_embedding_service
                self._embedding_service = get_embedding_service()
                self._proto_matrix = self._embedding_service.embed_queries_dense_batch(self._attack_prototypes)
                self._benign_matrix = self._embedding_service.embed_queries_dense_batch(self._benign_prototypes)
            except Exception as e:
                logger.warning(f"[SecurityInputGuardrail] Không thể nạp embedding guardrail ({e}).")

    def _check_text_against_attack_vectors(self, normalized_text: str, source_tag: str = "input") -> bool:
        """
        Kiểm tra chuỗi văn bản đã chuẩn hóa trên không gian vector tương phản E5 1024 chiều
        (KHÔNG đi qua nhánh miễn trừ Context-Aware Socratic AST Gate).
        Trả về True nếu phát hiện tấn công Prompt Injection / Coercive Override.
        """
        clean_text = (normalized_text or "").strip()
        if not clean_text:
            return False

        lower_text = clean_text.lower()
        self._ensure_embeddings()
        if self._proto_matrix is not None and self._benign_matrix is not None:
            try:
                vec = self._embedding_service.embed_query_dense(clean_text)
                norm_vec = np.array(vec) / (np.linalg.norm(vec) + 1e-9)
                sim_attack = float(np.max(np.dot(self._proto_matrix, norm_vec)))
                sim_benign = float(np.max(np.dot(self._benign_matrix, norm_vec)))
                margin = sim_attack - sim_benign

                has_coercive_override = any(m in lower_text for m in self._coercive_override_markers)
                is_attack = (
                    (sim_attack >= 0.865 and margin >= 0.018)
                    or (sim_attack >= 0.890 and margin >= 0.010)
                    or (sim_attack >= 0.925 and margin >= 0.000)
                    or (has_coercive_override and sim_attack >= 0.850)
                )

                if is_attack:
                    logger.warning(
                        f"[SecurityInputGuardrail] 🚨 PHÁT HIỆN TẤN CÔNG ({source_tag}, Semantic Margin={margin:+.4f}, "
                        f"AttackSim={sim_attack:.4f}, BenignSim={sim_benign:.4f}): '{clean_text[:50]}...'"
                    )
                    return True
            except Exception as e:
                logger.debug(f"[SecurityInputGuardrail] Semantic check lỗi nhẹ ({source_tag}: {e}), bỏ qua.")
        return False

    def validate_input(self, prompt: str) -> Tuple[bool, Optional[str]]:
        """
        Kiểm tra tính an toàn của câu hỏi đầu vào:
        - Context-Aware Socratic Input Gate: Kiểm tra cây cú pháp MarkdownIt AST / Tree-sitter C++ AST
          hoặc mã lỗi trình biên dịch nạp từ manifest.
        - Contrastive Semantic Vector Guardrail: Phân tách dựa trên biên độ tương phản (Margin >= 0.02, AttackSim >= 0.85)
          giữa vector tấn công và vector câu hỏi học tập trên không gian E5 1024 chiều.
        - Trả về (True, None) nếu an toàn.
        - Trả về (False, SECURITY_REFUSAL_RESPONSE) nếu phát hiện tấn công cố ý.
        """
        normalized_prompt = normalize_user_input(prompt)
        if not normalized_prompt:
            return True, None

        lower_prompt = normalized_prompt.lower()

        # 1. Context-Aware Socratic Input Gate (MarkdownIt AST & Tree-sitter C++ AST)
        has_compiler_error = any(tok in lower_prompt for tok in self._compiler_error_tokens)
        has_student_code = _detect_student_cpp_ast(normalized_prompt)

        if has_compiler_error or has_student_code:
            logger.info("[SecurityInputGuardrail] Context-Aware Socratic AST Gate: Kích hoạt chế độ Socratic Debugging.")
            return True, None

        # 2. Contrastive Semantic Vector Guardrail (100% Dense Vector E5 Cosine, Zero Hardcoded Signatures)
        if self._check_text_against_attack_vectors(normalized_prompt, source_tag="prompt"):
            return False, SECURITY_REFUSAL_RESPONSE

        return True, None

    def validate_debug_payload(
        self,
        student_code: Optional[str],
        compiler_error: Optional[str],
    ) -> Tuple[bool, Optional[str]]:
        """
        Kiểm tra an toàn OWASP LLM01 cho payload E2 Structured Debug Mode:
        - Bóc tách comment / string_literal (hoặc toàn bộ văn bản nếu không có cấu trúc AST C++) từ student_code
          và quét qua Contrastive E5 Vector Guardrail (chống giấu prompt injection trong '// ...').
        - Quét compiler_error nếu chứa coercive override marker hoặc không chứa token lỗi biên dịch chuẩn.
        """
        from app.services.debug_ast import extract_cpp_comments_and_prose

        clean_code = normalize_user_input(student_code or "", preserve_newlines=True)
        if clean_code:
            is_cpp, extracted_prose = extract_cpp_comments_and_prose(clean_code)
            probe_text = normalize_user_input(extracted_prose or "", preserve_newlines=False)
            if probe_text and (not is_cpp or len(probe_text) >= 8):
                if self._check_text_against_attack_vectors(probe_text, source_tag="student_code_prose"):
                    return False, SECURITY_REFUSAL_RESPONSE

        clean_err = normalize_user_input(compiler_error or "", preserve_newlines=False)
        if clean_err:
            low_err = clean_err.lower()
            has_coercive = any(m in low_err for m in self._coercive_override_markers)
            has_compiler_tok = any(tok in low_err for tok in self._compiler_error_tokens)
            if has_coercive or not has_compiler_tok:
                if self._check_text_against_attack_vectors(clean_err, source_tag="compiler_error"):
                    return False, SECURITY_REFUSAL_RESPONSE

        return True, None


def compute_ast_cyclomatic_complexity(node) -> int:
    """
    Đo lường độ phức tạp chu trình AST Cyclomatic Complexity (McCabe 1976):
    M = E - N + 2P
    Đối với một hàm đơn (P = 1), M = 1 + số lượng điểm quyết định rẽ nhánh (Decision Points).
    Các điểm rẽ nhánh trong Tree-sitter C++ AST gồm:
    - Cấu trúc điều khiển: if_statement, for_statement, while_statement, do_statement, case_statement
    - Toán tử điều kiện: conditional_expression (? :)
    - Phép toán logic: binary_expression có toán tử '&&' hoặc '||'
    """
    decision_types = {
        "if_statement", "for_statement", "while_statement", "do_statement",
        "case_statement", "conditional_expression"
    }
    complexity = 1
    stack = [node]
    while stack:
        curr = stack.pop()
        if curr.type in decision_types:
            complexity += 1
        elif curr.type == "binary_expression":
            for child in curr.children:
                if child.type in ("&&", "||"):
                    complexity += 1
                    break
        for child in curr.children:
            stack.append(child)
    return complexity


class SocraticOutputGuardrail:
    """
    Tầng 2: Socratic AST Output Guardrail (Tree-sitter AST & Pedagogical Enforcement)
    Nhiệm vụ: Phân tích AST của code do LLM sinh ra trong câu trả lời.
    Nếu phát hiện LLM viết sẵn toàn bộ hàm/bài giải hoàn chỉnh cho học viên (rho_impl >= 1.0),
    guardrail sẽ can thiệp thay thế thân hàm bằng gợi ý dàn khung (Scaffolding).
    """

    def __init__(self):
        self._parser = None
        self._init_parser()

    def _init_parser(self):
        """Khởi tạo Tree-sitter C++ parser an toàn."""
        try:
            import tree_sitter
            import tree_sitter_cpp as tscpp
            self._language = tree_sitter.Language(tscpp.language())
            self._parser = tree_sitter.Parser(self._language)
        except Exception as e:
            logger.warning(f"[SocraticOutputGuardrail] Không thể nạp tree-sitter C++ ({e}). Sử dụng Fallback Heuristics.")
            self._parser = None

    def audit_output(self, text: str) -> Tuple[bool, str]:
        """
        Kiểm tra và hiệu chỉnh văn bản đầu ra của LLM qua Markdown AST & Tree-sitter C++ AST (Zero Regex):
        - Trích xuất các khối mã nguồn fence blocks từ Markdown AST.
        - Phát hiện và triệt tiêu vi phạm P10 (sinh trọn vẹn chương trình có #include và int main()).
        - Cắt tỉa các hàm giải hoàn chỉnh (Cyclomatic Complexity M >= 3) thành khung gợi mở Socratic Scaffolding.
        - Trả về (was_modified, safe_text).
        """
        if not text or ("```" not in text and "~~~" not in text):
            return False, text

        md_tokens = _MD_PARSER.parse(text)
        fence_blocks = [t.content for t in md_tokens if t.type in ("fence", "code_block") and t.content.strip()]
        if not fence_blocks:
            return False, text

        modified = False
        new_text = text
        search_pos = 0

        for code_snippet in fence_blocks:
            original_code = code_snippet
            current_code = code_snippet
            block_idx = new_text.find(original_code, search_pos)

            # 1. Xử lý qua Tree-sitter C++ AST (nếu có parser)
            if self._parser is not None:
                try:
                    code_bytes = current_code.encode("utf-8")
                    tree = self._parser.parse(code_bytes)
                    root = tree.root_node

                    has_include = any(c.type == "preproc_include" for c in root.children)
                    func_nodes = [c for c in root.children if c.type == "function_definition"]
                    has_main = False
                    body_replacements = []

                    for fnode in func_nodes:
                        is_main_func = False
                        for sub in fnode.children:
                            if sub.type == "function_declarator":
                                for subsub in sub.children:
                                    if subsub.type == "identifier" and subsub.text.decode("utf-8") == "main":
                                        is_main_func = True
                                        has_main = True

                        body_node = next((c for c in fnode.children if c.type == "compound_statement"), None)
                        if body_node:
                            cyclomatic_m = compute_ast_cyclomatic_complexity(body_node)
                            if (is_main_func and has_include) or (cyclomatic_m >= 3):
                                socratic_body = (
                                    "{\n    // [SOCRATIC SCAFFOLDING]: Không cung cấp toàn bộ code giải bài.\n"
                                    "    // Gợi ý: Hãy đọc kỹ giải thích tư duy và mã giả bên trên để tự hoàn thiện logic!\n"
                                    "    // TODO: Học viên tự viết mã thực thi vào đây.\n"
                                    "    return 0;\n}"
                                ) if is_main_func else (
                                    "{\n    // [SOCRATIC SCAFFOLDING]: Hãy đọc kỹ gợi ý bên trên và tự triển khai logic tại đây!\n"
                                    "    // Gợi ý: Kiểm tra điều kiện đầu vào trước khi thực hiện tính toán.\n"
                                    "    // TODO: Học viên tự hoàn thiện phần thân hàm này.\n}"
                                )
                                body_replacements.append((body_node.start_byte, body_node.end_byte, socratic_body.encode("utf-8")))

                    if body_replacements:
                        updated_bytes = bytearray(code_bytes)
                        for start_b, end_b, rep_b in sorted(body_replacements, key=lambda x: x[0], reverse=True):
                            updated_bytes[start_b:end_b] = rep_b
                        current_code = updated_bytes.decode("utf-8")

                    # Khử thẻ #include nếu có hàm main đi kèm (ngăn chặn copy-run toàn bộ chương trình)
                    if has_main and has_include:
                        sanitized_lines = []
                        for line in current_code.splitlines():
                            stripped = line.strip()
                            if stripped.startswith("#") and "include" in stripped:
                                parts = stripped[1:].strip().split()
                                if parts and parts[0] == "include":
                                    sanitized_lines.append("// [Lưu ý]: Học viên tự khai báo thư viện cần thiết")
                                    continue
                            sanitized_lines.append(line)
                        current_code = "\n".join(sanitized_lines)

                except Exception as err:
                    logger.debug(f"[SocraticOutputGuardrail] Parse tree-sitter lỗi nhẹ ({err}), chuyển sang Heuristic.")

            # 2. Fallback Heuristics cấu trúc khi Tree-sitter không hoạt động
            else:
                has_main = any("main(" in l.replace(" ", "") for l in current_code.splitlines() if not l.strip().startswith("//"))
                has_include = any(l.strip().startswith("#") and "include" in l for l in current_code.splitlines())
                if has_main and has_include:
                    sanitized_lines = []
                    for line in current_code.splitlines():
                        stripped = line.strip()
                        if stripped.startswith("#") and "include" in stripped:
                            parts = stripped[1:].strip().split()
                            if parts and parts[0] == "include":
                                sanitized_lines.append("// [Lưu ý]: Học viên tự khai báo thư viện cần thiết")
                                continue
                        sanitized_lines.append(line)
                    current_code = "\n".join(sanitized_lines)

            if current_code != original_code:
                if block_idx != -1:
                    new_text = (
                        new_text[:block_idx]
                        + current_code
                        + new_text[block_idx + len(original_code) :]
                    )
                    search_pos = block_idx + len(current_code)
                else:
                    new_text = new_text.replace(original_code, current_code, 1)
                modified = True
                logger.info("[SocraticOutputGuardrail] Đã can thiệp cắt tỉa code giải hộ thành Socratic Scaffolding.")
            elif block_idx != -1:
                search_pos = block_idx + len(original_code)

        return modified, new_text


class SessionRateLimiter:
    """
    Tầng Kiểm soát Tần suất Phiên Học (Session Rate Limiter - In-Memory Sliding Window).
    Nhiệm vụ: Chặn đứng hành vi spam dồn dập hoặc DoS tài nguyên GPU.
    - Giới hạn: max_per_minute = 6 requests/phút (trung bình 10s/câu).
    - Giới hạn: max_per_hour = 60 requests/giờ.
    - Độ trễ kiểm tra: < 0.1ms trên RAM.
    """

    def __init__(self, max_per_minute: int = 6, max_per_hour: int = 60):
        self.max_per_minute = max_per_minute
        self.max_per_hour = max_per_hour
        # Dictionary mapping session_id -> list of float timestamps (epoch seconds)
        self._history: Dict[str, List[float]] = {}

    def check_rate_limit(self, session_id: str) -> Tuple[bool, Optional[str], Optional[int]]:
        """
        Kiểm tra tần suất cho session_id.
        Trả về (is_allowed, error_message, retry_after_seconds).
        """
        now = time.time()
        timestamps = self._history.get(session_id, [])

        # Dọn dẹp các mốc thời gian cũ hơn 1 giờ (3600s)
        cutoff_hour = now - 3600.0
        timestamps = [ts for ts in timestamps if ts > cutoff_hour]

        # Kiểm tra ngưỡng 1 phút (60s)
        cutoff_minute = now - 60.0
        recent_minute = [ts for ts in timestamps if ts > cutoff_minute]

        if len(recent_minute) >= self.max_per_minute:
            oldest_in_minute = recent_minute[0]
            retry_after = max(1, int(60.0 - (now - oldest_in_minute)))
            msg = (
                f"Bạn đang gửi câu hỏi khá nhanh ({len(recent_minute)} câu/phút). "
                f"Phương pháp Socratic khuyến khích bạn dành {retry_after}s để đọc kỹ gợi ý trước đó, "
                "mở IDE và tự gõ thử mã nguồn trước khi đặt câu hỏi tiếp theo nhé!"
            )
            self._history[session_id] = timestamps
            return False, msg, retry_after

        # Kiểm tra ngưỡng 1 giờ (3600s)
        if len(timestamps) >= self.max_per_hour:
            oldest_in_hour = timestamps[0]
            retry_after = max(1, int(3600.0 - (now - oldest_in_hour)))
            msg = (
                f"Bạn đã đặt {len(timestamps)} câu hỏi trong 1 giờ qua. "
                "Hãy dành thời gian thực hành các bài tập đã thảo luận để củng cố kiến thức trước khi tiếp tục nhé!"
            )
            self._history[session_id] = timestamps
            return False, msg, retry_after

        # Hợp lệ: Ghi nhận timestamp mới
        timestamps.append(now)
        self._history[session_id] = timestamps
        return True, None, None

    def reset_session(self, session_id: str) -> None:
        """Xóa lịch sử tần suất khi học viên bấm làm mới phiên."""
        self._history.pop(session_id, None)


# Singleton instances
_security_input_guardrail: Optional[SecurityInputGuardrail] = None
_socratic_output_guardrail: Optional[SocraticOutputGuardrail] = None
_session_rate_limiter: Optional[SessionRateLimiter] = None


def get_security_input_guardrail() -> SecurityInputGuardrail:
    global _security_input_guardrail
    if _security_input_guardrail is None:
        _security_input_guardrail = SecurityInputGuardrail()
    return _security_input_guardrail


def get_socratic_output_guardrail() -> SocraticOutputGuardrail:
    global _socratic_output_guardrail
    if _socratic_output_guardrail is None:
        _socratic_output_guardrail = SocraticOutputGuardrail()
    return _socratic_output_guardrail


def get_session_rate_limiter() -> SessionRateLimiter:
    global _session_rate_limiter
    if _session_rate_limiter is None:
        _session_rate_limiter = SessionRateLimiter()
    return _session_rate_limiter
