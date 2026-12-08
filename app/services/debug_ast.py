"""
Tree-sitter C++ AST Pre-Check Engine cho E2 Structured Debug Mode (Zero Regex).
Tác giả: Trần Thành Nghĩa (MSSV: 23DH112252), HUFLIT.

Phân tích tĩnh mã nguồn C++ và thông báo lỗi trình biên dịch trước khi truy xuất RAG & gọi LLM:
- Không phụ thuộc biểu thức chính quy (0% import re).
- Định vị chính xác lỗi cú pháp (missing token / ERROR), gán nhầm trong điều kiện (if (x = 5)),
  vòng lặp thân rỗng (for(...);) và đệ quy thiếu điều kiện dừng (base case).
- Trích xuất khái niệm C++ phục vụ Debug Retrieval Query cô đọng, chống loãng vector E5/BM25.
"""

import json
import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from app.agent.guardrails import normalize_user_input

logger = logging.getLogger("uvicorn.error")

CONCEPTS_MANIFEST_PATH = (
    Path(__file__).resolve().parent.parent.parent
    / "data"
    / "metadata"
    / "cpp_debug_ast_concepts.json"
)

_CPP_PARSER = None
try:
    import tree_sitter
    import tree_sitter_cpp as tscpp

    _CPP_LANG = tree_sitter.Language(tscpp.language())
    _CPP_PARSER = tree_sitter.Parser(_CPP_LANG)
except Exception as exc:
    logger.warning(f"[debug_ast] Không thể khởi tạo tree-sitter C++ ({exc}).")
    _CPP_PARSER = None

_CONCEPTS_CACHE: Optional[Dict[str, Any]] = None

_MEANINGFUL_CPP_NODES: Set[str] = {
    "function_definition",
    "preproc_include",
    "declaration",
    "for_statement",
    "while_statement",
    "do_statement",
    "for_range_loop",
    "if_statement",
    "switch_statement",
    "class_specifier",
    "struct_specifier",
    "expression_statement",
    "return_statement",
    "call_expression",
    "using_declaration",
    "assignment_expression",
}

_CPP_DELIMITERS: Tuple[str, ...] = ("{", "}", ";", "(", ")", "#", "<<", ">>")


def load_debug_ast_concepts(force_reload: bool = False) -> Dict[str, Any]:
    """Nạp bảng ánh xạ khái niệm AST C++ và token lỗi biên dịch từ JSON manifest."""
    global _CONCEPTS_CACHE
    if _CONCEPTS_CACHE is not None and not force_reload:
        return _CONCEPTS_CACHE

    default_data: Dict[str, Any] = {
        "ast_node_concepts": {},
        "stl_identifier_concepts": {},
        "compiler_error_tokens": [],
        "demo_sample": {},
    }
    try:
        if CONCEPTS_MANIFEST_PATH.exists():
            with open(CONCEPTS_MANIFEST_PATH, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                default_data.update(loaded)
    except Exception as exc:
        logger.warning(f"[debug_ast] Lỗi đọc manifest {CONCEPTS_MANIFEST_PATH}: {exc}")

    _CONCEPTS_CACHE = default_data
    return _CONCEPTS_CACHE


def _decode_node_text(node: Any) -> str:
    try:
        raw = getattr(node, "text", b"") or b""
        if isinstance(raw, bytes):
            return raw.decode("utf-8", errors="replace")
        return str(raw)
    except Exception:
        return ""


def _has_cpp_delimiters(text: str) -> bool:
    return any(tok in text for tok in _CPP_DELIMITERS)


def extract_cpp_comments_and_prose(student_code: str) -> Tuple[bool, str]:
    """
    Kiểm tra cấu trúc C++ và trích xuất toàn bộ comment / chuỗi văn bản để kiểm tra an toàn (OWASP LLM01).
    - Nếu student_code có cấu trúc AST C++ hợp lệ (hoặc lỗi cú pháp kèm dấu phân cách C++):
      trả về (True, nội dung comment + string_literal ghép lại).
    - Nếu không có cấu trúc C++ thực sự (ví dụ người dùng dán văn bản prompt injection thuần):
      trả về (False, toàn bộ chuỗi student_code).
    """
    clean_code = normalize_user_input(student_code or "", preserve_newlines=True)
    if not clean_code:
        return False, ""

    if _CPP_PARSER is None:
        has_struct = _has_cpp_delimiters(clean_code)
        return has_struct, ("" if has_struct else clean_code)

    try:
        tree = _CPP_PARSER.parse(clean_code.encode("utf-8"))
    except Exception:
        has_struct = _has_cpp_delimiters(clean_code)
        return has_struct, ("" if has_struct else clean_code)

    has_meaningful = False
    has_error = False
    extracted_parts: List[str] = []

    stack = [tree.root_node]
    while stack:
        node = stack.pop()
        ntype = node.type
        if ntype in _MEANINGFUL_CPP_NODES:
            has_meaningful = True
        elif ntype == "ERROR" or node.is_missing:
            has_error = True

        if ntype in ("comment", "string_literal"):
            txt = _decode_node_text(node).strip()
            if ntype == "comment":
                if txt.startswith("//"):
                    txt = txt[2:].strip()
                elif txt.startswith("/*"):
                    txt = txt[2:]
                    if txt.endswith("*/"):
                        txt = txt[:-2]
                    txt = txt.strip()
            elif ntype == "string_literal" and len(txt) >= 2 and txt.startswith('"') and txt.endswith('"'):
                txt = txt[1:-1].strip()
            if txt:
                extracted_parts.append(txt)

        for child in reversed(node.children):
            stack.append(child)

    is_cpp = has_meaningful or (has_error and _has_cpp_delimiters(clean_code))
    if not is_cpp:
        return False, clean_code
    return True, "\n".join(extracted_parts).strip()


def sanitize_compiler_error_for_query(compiler_error: Optional[str]) -> str:
    """
    Tước bỏ đường dẫn tệp cục bộ (ví dụ main.cpp:5:14:, D:\\...\\test.cpp:12:3:)
    bằng tách chuỗi thuần (Zero Regex), giữ lại phần thông báo lỗi cốt lõi <= 90 ký tự.
    """
    clean_err = normalize_user_input(compiler_error or "", preserve_newlines=True)
    if not clean_err:
        return ""

    first_non_empty = ""
    for ln in clean_err.splitlines():
        s = ln.strip()
        if s:
            first_non_empty = s
            break
    if not first_non_empty:
        return ""

    core = first_non_empty
    parts = first_non_empty.split(":")
    # Bỏ qua tiền tố file:line:col (vd ['main.cpp', '5', '14', ' error', ' ...'] hoặc 'D:\\code.cpp:5:14:...')
    cut_idx = 0
    for i, part in enumerate(parts[:4]):
        p_low = part.strip().lower()
        if p_low.endswith((".cpp", ".cc", ".cxx", ".c", ".h", ".hpp")) or p_low.isdigit():
            cut_idx = i + 1
        elif len(p_low) == 1 and p_low.isalpha() and i == 0:
            # Ổ đĩa Windows 'D'
            cut_idx = i + 1
        else:
            break

    if 0 < cut_idx < len(parts):
        rebuilt = ":".join(parts[cut_idx:]).strip()
        if rebuilt:
            core = rebuilt

    if len(core) > 90:
        core = core[:90].rstrip()
    return core


def format_numbered_code(
    student_code: str,
    max_lines: int = 80,
    max_chars: int = 2400,
) -> str:
    """Đánh số dòng 1-based khớp tuyệt đối với tọa độ Tree-sitter AST (Zero Regex)."""
    clean_code = normalize_user_input(student_code or "", preserve_newlines=True)
    if not clean_code:
        return ""

    lines = clean_code.splitlines()
    total_lines = len(lines)
    kept = lines[:max_lines]
    width = max(2, len(str(min(total_lines, max_lines))))

    numbered_lines: List[str] = []
    acc_len = 0
    truncated_lines = max(0, total_lines - len(kept))

    for idx, line in enumerate(kept, start=1):
        entry = f"{idx:>{width}} | {line}"
        if acc_len + len(entry) + 1 > max_chars and numbered_lines:
            truncated_lines = total_lines - (idx - 1)
            break
        numbered_lines.append(entry)
        acc_len += len(entry) + 1

    if truncated_lines > 0:
        numbered_lines.append(f"... (đã rút gọn {truncated_lines} dòng cuối để đảm bảo giới hạn ngữ cảnh)")

    return "\n".join(numbered_lines)


def _extract_function_name(func_def_node: Any) -> Optional[str]:
    """Trích tên hàm từ node function_definition, bỏ qua parameter_list."""
    decl = func_def_node.child_by_field_name("declarator")
    if decl is None:
        return None
    stack = [decl]
    while stack:
        curr = stack.pop(0)
        if curr.type == "parameter_list":
            continue
        if curr.type in ("identifier", "field_identifier", "operator_name"):
            name = _decode_node_text(curr).strip()
            if name:
                return name
        for child in curr.children:
            if child.type != "parameter_list":
                stack.append(child)
    return None


def _extract_called_name(call_node: Any) -> Optional[str]:
    fn = call_node.child_by_field_name("function")
    if fn is None:
        return None
    if fn.type in ("identifier", "field_identifier"):
        return _decode_node_text(fn).strip() or None
    for child in fn.children:
        if child.type in ("identifier", "field_identifier"):
            return _decode_node_text(child).strip() or None
    return None


def _snippet_at_line(lines: List[str], line_1based: int) -> str:
    if 1 <= line_1based <= len(lines):
        snippet = lines[line_1based - 1].strip()
        if len(snippet) > 70:
            return snippet[:70].rstrip() + "..."
        return snippet
    return ""


def _build_debug_retrieval_query(
    clean_prompt: str,
    detected_concepts: List[str],
    sanitized_compiler_error: str,
) -> str:
    """Xây dựng câu truy vấn gọn <= 220 ký tự chống loãng vector Dense E5 & BM25."""
    parts: List[str] = []
    if clean_prompt:
        p = clean_prompt if len(clean_prompt) <= 100 else clean_prompt[:100].rstrip()
        parts.append(p)
    if detected_concepts:
        parts.append(", ".join(detected_concepts[:3]))
    if sanitized_compiler_error:
        parts.append(sanitized_compiler_error)

    combined = " — ".join(part for part in parts if part)
    if len(combined) > 220:
        combined = combined[:220].rstrip()
    return combined or "kiểm tra lỗi cú pháp logic C++"


def analyze_cpp_debug_input(
    prompt: Optional[str],
    student_code: Optional[str],
    compiler_error: Optional[str],
) -> Dict[str, Any]:
    """
    Chạy tiền kiểm Tree-sitter C++ AST trên mã nguồn của học viên và kết hợp thông báo lỗi biên dịch.
    Trả về từ điển có cấu trúc phục vụ Router, Retrieval, Context Assembly và SSE Metadata.
    """
    t0 = time.perf_counter()
    clean_prompt = normalize_user_input(prompt or "")
    clean_code = normalize_user_input(student_code or "", preserve_newlines=True)
    clean_err = normalize_user_input(compiler_error or "", preserve_newlines=True)

    concepts_cfg = load_debug_ast_concepts()
    node_concept_map: Dict[str, str] = concepts_cfg.get("ast_node_concepts", {}) or {}
    stl_concept_map: Dict[str, str] = concepts_cfg.get("stl_identifier_concepts", {}) or {}
    err_tokens: List[str] = [str(t).lower() for t in (concepts_cfg.get("compiler_error_tokens") or [])]

    lines = clean_code.splitlines() if clean_code else []
    issues: List[Dict[str, Any]] = []
    seen_issues: Set[Tuple[int, str]] = set()
    detected_concepts: List[str] = []
    seen_concepts: Set[str] = set()

    def _add_concept(label: Optional[str]) -> None:
        if not label or label in seen_concepts or len(detected_concepts) >= 4:
            return
        seen_concepts.add(label)
        detected_concepts.append(label)

    def _add_issue(line: int, col: int, kind: str, message: str) -> None:
        if len(issues) >= 5:
            return
        key = (line, kind)
        if key in seen_issues:
            return
        seen_issues.add(key)
        issues.append({
            "line": max(1, int(line)),
            "col": max(1, int(col)),
            "kind": kind,
            "message": message,
        })

    has_meaningful_ast = False
    has_syntax_error = False

    if clean_code and _CPP_PARSER is not None:
        try:
            tree = _CPP_PARSER.parse(clean_code.encode("utf-8"))
            stack = [tree.root_node]
            while stack:
                node = stack.pop()
                ntype = node.type
                line_num = int(node.start_point[0]) + 1
                col_num = int(node.start_point[1]) + 1

                if ntype in _MEANINGFUL_CPP_NODES:
                    has_meaningful_ast = True

                if ntype in node_concept_map:
                    _add_concept(node_concept_map[ntype])

                if ntype in ("type_identifier", "identifier"):
                    ident_name = _decode_node_text(node).strip()
                    if ident_name in stl_concept_map:
                        _add_concept(stl_concept_map[ident_name])

                # 1. Lỗi thiếu token (vd thiếu ';' hoặc ')')
                if node.is_missing:
                    has_syntax_error = True
                    missing_tok = ntype if len(ntype) <= 12 else "token"
                    snippet = _snippet_at_line(lines, line_num)
                    msg = f"Thiếu token '{missing_tok}' gần đoạn: `{snippet}`" if snippet else f"Thiếu token '{missing_tok}'"
                    _add_issue(line_num, col_num, "missing_token", msg)
                elif ntype == "ERROR":
                    has_syntax_error = True
                    snippet = _snippet_at_line(lines, line_num)
                    msg = f"Lỗi cú pháp gần: `{snippet}`" if snippet else "Lỗi cú pháp C++"
                    _add_issue(line_num, col_num, "syntax_error", msg)

                # 2. Gán nhầm '=' thay vì '==' trong if / while
                if ntype in ("if_statement", "while_statement"):
                    cond = node.child_by_field_name("condition")
                    if cond is not None:
                        cond_children = cond.children if cond.type == "condition_clause" else [cond]
                        for ch in cond_children:
                            if ch.type == "assignment_expression":
                                assign_line = int(ch.start_point[0]) + 1
                                assign_col = int(ch.start_point[1]) + 1
                                assign_txt = _decode_node_text(ch).strip()
                                _add_issue(
                                    assign_line,
                                    assign_col,
                                    "assignment_in_condition",
                                    f"Đang dùng phép gán `=` trong điều kiện (`{assign_txt}`) thay vì so sánh `==`.",
                                )
                                break

                # 3. Vòng lặp thân rỗng do dấu ';' đặt ngay sau for/while
                if ntype in ("for_statement", "while_statement", "for_range_loop"):
                    body = node.child_by_field_name("body")
                    if body is not None and body.type == "expression_statement":
                        if _decode_node_text(body).strip() == ";":
                            b_line = int(body.start_point[0]) + 1
                            b_col = int(body.start_point[1]) + 1
                            _add_issue(
                                b_line,
                                b_col,
                                "empty_loop_body",
                                "Có dấu `;` ngay sau đầu vòng lặp khiến thân vòng lặp bị rỗng.",
                            )

                # 4. Hàm đệ quy & kiểm tra thiếu nhánh điều kiện dừng
                if ntype == "function_definition":
                    fn_name = _extract_function_name(node)
                    fn_body = node.child_by_field_name("body")
                    if fn_name and fn_name != "main" and fn_body is not None:
                        calls_self = False
                        has_branch = False
                        b_stack = [fn_body]
                        while b_stack:
                            b_node = b_stack.pop()
                            if b_node.type in ("if_statement", "switch_statement", "conditional_expression"):
                                has_branch = True
                            elif b_node.type == "call_expression":
                                if _extract_called_name(b_node) == fn_name:
                                    calls_self = True
                            for b_ch in b_node.children:
                                b_stack.append(b_ch)
                        if calls_self:
                            _add_concept(node_concept_map.get("recursion_detected"))
                            if not has_branch:
                                _add_issue(
                                    line_num,
                                    col_num,
                                    "missing_base_case_recursion",
                                    f"Hàm đệ quy `{fn_name}` gọi lại chính nó nhưng chưa thấy điều kiện dừng (`if`/`switch`/`?:`).",
                                )

                for child in reversed(node.children):
                    stack.append(child)
        except Exception as exc:
            logger.warning(f"[debug_ast] Lỗi phân tích Tree-sitter ({exc}).")
    elif clean_code and _has_cpp_delimiters(clean_code):
        has_meaningful_ast = True

    err_low = clean_err.lower()
    has_compiler_signal = bool(clean_err) and any(tok in err_low for tok in err_tokens)
    is_cpp_signal = bool(
        has_meaningful_ast
        or (has_syntax_error and _has_cpp_delimiters(clean_code))
        or has_compiler_signal
    )

    sanitized_err = sanitize_compiler_error_for_query(clean_err)
    numbered_code = format_numbered_code(clean_code) if clean_code else ""
    debug_retrieval_query = _build_debug_retrieval_query(
        clean_prompt=clean_prompt,
        detected_concepts=detected_concepts,
        sanitized_compiler_error=sanitized_err,
    )

    parse_time_ms = round((time.perf_counter() - t0) * 1000, 2)

    return {
        "is_cpp_debug_signal": is_cpp_signal,
        "has_syntax_error": has_syntax_error,
        "issue_count": len(issues),
        "issues": issues,
        "detected_concepts": detected_concepts,
        "numbered_code": numbered_code,
        "sanitized_compiler_error": sanitized_err,
        "debug_retrieval_query": debug_retrieval_query,
        "parse_time_ms": parse_time_ms,
        "code_line_count": len(lines),
    }
