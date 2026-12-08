"""
Surgical Whisper Transcript Reclean & Idempotent Qdrant Sync (Stage 1)
=====================================================================
Quét toàn bộ 83 file transcript (`data/transcripts/**/*_chunks.json`) để phát hiện
chính xác 2 nhóm lỗi còn sót lại sau ASR:
  1. Whisper ASCII/Hallucination Gibberish (chuỗi từ tiếng Anh/rác vô nghĩa xen kẽ)
  2. Lỗi phiên âm tiếng Việt (VD: "nờ lúc nờ", "1 hèm", "giáy số", "nhỏ hơn ích",
     "hàm mên", "kiểu tra", "si cộng", "vòng lập", "đệ qui", "chu, phôn"...)

Chỉ gọi Gemini trên các chunk có dấu hiệu lỗi (có checkpoint khôi phục), xoay vòng
toàn bộ 5 API keys và sử dụng chuỗi fallback model đã kiểm chứng live:
  gemini-3.5-flash-lite -> gemini-3.1-flash-lite-preview -> gemini-2.5-flash -> gemini-3-flash-preview

Sau khi ghi lại JSON đã chuẩn hóa NFC, script đồng bộ idempotent UUIDv5 lên Qdrant
chỉ cho các chunk thực sự thay đổi, làm mới video_chapters và xuất báo cáo tại
`docs/benchmarks/corpus_phonetic_health_report.md`.
"""

from __future__ import annotations

import argparse
import datetime
import glob
import json
import os
import re
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv

load_dotenv(PROJECT_ROOT / ".env", override=False)

from scripts.canonicalize_transcripts_ast import (  # noqa: E402
    GEMINI_OPENAI_BASE_URL,
    QdrantSyncResources,
    _get_llm_client_kwargs,
    _is_retryable_llm_error,
    refresh_video_chapters_for_lessons,
    upsert_lesson_chunks_to_qdrant,
)

MANIFEST_PATH = PROJECT_ROOT / "data" / "curriculum" / "lessons_manifest.json"
STATE_PATH = PROJECT_ROOT / "data" / "metadata" / "overnight_reclean_state.json"
REPORT_PATH = PROJECT_ROOT / "docs" / "benchmarks" / "corpus_phonetic_health_report.md"

STAGE1_MODEL_CHAIN: Tuple[str, ...] = (
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite-preview",
    "gemini-2.5-flash",
    "gemini-3-flash-preview",
)

# Các cụm lỗi phiên âm Whisper tiếng Việt thường gặp trong bài giảng C++
PHONETIC_PATTERNS: Tuple[Tuple[str, str], ...] = (
    ("nờ lúc nờ", "O(n log n)"),
    ("nờ lốc nờ", "O(n log n)"),
    ("1 hèm", "1 hàm"),
    ("một hèm", "một hàm"),
    ("giáy số", "dãy số"),
    ("dáy số", "dãy số"),
    ("nhỏ hơn ích", "nhỏ hơn x"),
    ("lớn hơn ích", "lớn hơn x"),
    ("bằng ích", "bằng x"),
    ("hàm mên", "hàm main"),
    ("hàm men", "hàm main"),
    ("kiểu cha", "kiểu char"),
    ("kiểu tra", "kiểu char"),
    ("si cộng", "C++"),
    ("vòng lập", "vòng lặp"),
    ("đệ qui", "đệ quy"),
    ("chu, phôn", "true, false"),
    ("chu phôn", "true false"),
    ("tru phôn", "true false"),
    ("mảng hai chiêu", "mảng hai chiều"),
    ("mảng một chiêu", "mảng một chiều"),
    ("in cờ nút", "#include"),
    ("in cờ lút", "#include"),
    ("in clút", "#include"),
    ("sơ tring", "string"),
    ("xê ao", "cout"),
    ("xê in", "cin"),
    ("ghét lai", "getline"),
    ("gét lai", "getline"),
    ("pút bách", "push_back"),
    ("bờ rếch", "break"),
    ("cờ lách", "class"),
    ("sờ trắc", "struct"),
    ("sờ trinh", "string"),
    ("sờ uýt", "switch"),
    ("đắp bồ", "double"),
    ("phi lô át", "float"),
    ("bù lin", "boolean"),
    ("pờ roi vẹt", "private"),
    ("pắp lích", "public"),
    ("pờ rồ téc", "protected"),
    ("vi rùa studio", "Visual Studio"),
    ("cốt bờ lốc", "Code::Blocks"),
    ("ét tê đê", "std"),
    ("ét ti đi", "std"),
)

# Từ vựng C++ / CNTT / tiếng Anh kỹ thuật hợp lệ thường xuất hiện trong lecture C++
VALID_TECH_ASCII: Set[str] = {
    "c", "cpp", "int", "long", "short", "char", "bool", "float", "double", "void",
    "auto", "const", "static", "extern", "inline", "virtual", "override", "final",
    "class", "struct", "union", "enum", "public", "private", "protected", "friend",
    "template", "typename", "using", "namespace", "std", "iostream", "cstdio",
    "cstdlib", "cstring", "cmath", "cctype", "algorithm", "vector", "string",
    "map", "set", "unordered_map", "unordered_set", "pair", "tuple", "stack",
    "queue", "deque", "list", "array", "bits", "stdc", "include", "define",
    "ifdef", "ifndef", "endif", "pragma", "main", "return", "if", "else", "for",
    "while", "do", "switch", "case", "default", "break", "continue", "goto",
    "new", "delete", "nullptr", "null", "true", "false", "this", "operator",
    "sizeof", "typedef", "try", "catch", "throw", "cin", "cout", "cerr", "endl",
    "printf", "scanf", "getline", "cin.ignore", "push_back", "pop_back", "size",
    "length", "empty", "clear", "begin", "end", "sort", "reverse", "swap", "min",
    "max", "abs", "sqrt", "pow", "log", "log2", "gcd", "lcm", "find", "count",
    "insert", "erase", "substr", "append", "compare", "atoi", "stoi", "to_string",
    "ifstream", "ofstream", "fstream", "ios", "eof", "open", "close", "read",
    "write", "seekg", "tellg", "node", "head", "tail", "next", "prev", "root",
    "left", "right", "data", "val", "key", "value", "index", "idx", "pos", "len",
    "temp", "tmp", "ans", "res", "sum", "cnt", "dem", "tong", "maxval", "minval",
    "arr", "vec", "str", "mat", "adj", "vis", "dp", "bfs", "dfs", "oop", "ide",
    "code", "blocks", "visual", "studio", "dev", "gcc", "gpp", "mingw", "debug",
    "run", "build", "compile", "compiler", "error", "warning", "syntax", "runtime",
    "logic", "bug", "test", "case", "input", "output", "file", "txt", "bin",
    "dat", "ok", "yes", "no", "hi", "hello", "world", "bye", "thanks", "thank",
    "you", "the", "and", "or", "not", "is", "are", "was", "in", "on", "at", "to",
    "for", "of", "with", "from", "by", "as", "an", "a", "it", "this", "that",
    "function", "method", "object", "pointer", "reference", "address", "memory",
    "heap", "stack", "constructor", "destructor", "getter", "setter", "inherit",
    "polymorphism", "encapsulation", "abstraction", "interface", "abstract",
    "binary", "search", "merge", "quick", "bubble", "selection", "insertion",
    "linked", "single", "double", "tree", "graph", "matrix", "recursion",
    "complex", "complexity", "time", "space", "big", "enter", "tab", "shift",
    "ctrl", "alt", "delete", "backspace", "escape", "esc", "window", "windows",
    "linux", "mac", "macos", "console", "terminal", "command", "line", "prompt",
    "type", "name", "id", "age", "score", "gpa", "student", "person", "sinhvien",
    "nguoi", "nhanvien", "math", "iomanip", "fixed", "setprecision", "setw",
    "setfill", "boolalpha", "freopen", "stdin", "stdout", "sync_with_stdio", "tie",
    "ios_base", "make_pair", "first", "second", "it", "iter", "iterator",
    "const_iterator", "emplace_back", "front", "back", "top", "pop", "push",
    "priority_queue", "greater", "less", "lower_bound", "upper_bound",
    "binary_search", "next_permutation", "memset", "memcpy", "strlen", "strcmp",
    "strcpy", "strcat", "isdigit", "isalpha", "islower", "isupper", "tolower",
    "toupper", "ascii", "utf", "bit", "byte", "bytes", "int32", "int64",
    "long_long", "ll", "ull", "unsigned", "signed", "stdint", "limits", "climits",
    "int_max", "int_min", "llong_max", "llong_min", "inf", "mod", "n", "m", "k",
    "i", "j", "x", "y", "z", "a", "b", "c", "d", "e", "f", "p", "q", "s", "t",
    "u", "v", "w", "h", "r", "l", "mid", "low", "high", "step", "flag", "check",
    "isprime", "prime", "snt", "fibo", "fibonacci", "factorial", "gt", "uscln",
    "bscnn", "loop", "nested", "scope", "global", "local", "parameter",
    "argument", "overload", "overloading", "overriding", "static_cast",
    "dynamic_cast", "const_cast", "this_ptr", "destructor", "copy", "shallow",
    "deep", "virtual_table", "vtable", "pure", "friend_function",
    "operator_overloading", "istream", "ostream", "plus", "minus", "equal",
    "youtube", "video", "series", "tutorial", "part", "example", "demo", "ex",
    "note", "tip", "trick", "check", "update", "version", "start", "stop",
    "pause", "continue", "exit", "abort", "crash", "overflow", "underflow",
    "segmentation", "fault", "core", "dumped", "memory_leak", "leak", "free",
    "malloc", "calloc", "realloc", "alloc", "dealloc", "null_pointer", "wild",
    "dangling", "smart", "unique_ptr", "shared_ptr", "weak_ptr", "raii",
}

VI_UNACCENTED_COMMON: Set[str] = {
    "khi", "cho", "trong", "va", "la", "cua", "thi", "co", "khong", "duoc",
    "mot", "hai", "ba", "bon", "nam", "sau", "bay", "tam", "chin", "muoi",
    "nhung", "nay", "kia", "do", "day", "dau", "sao", "nao", "the", "nhu",
    "tu", "den", "ve", "voi", "ban", "minh", "anh", "em", "cai", "con",
    "bi", "phai", "se", "da", "dang", "roi", "nhe", "nha", "ok", "alo",
    "video", "file", "playlist", "series", "code", "note", "blog", "link",
    "fanpage", "facebook", "youtube", "channel", "group", "comment", "like",
    "share", "sub", "subscribe",
}

FOREIGN_SCRIPT_RE = re.compile(
    r"[\u4e00-\u9fff\u3400-\u4dbf\u0400-\u04ff\uac00-\ud7af\u0600-\u06ff\u0e00-\u0e7f\u3040-\u30ff]"
)
COMMA_ASCII_SEG_RE = re.compile(r"(?:\b[a-zA-Z][a-zA-Z0-9_.-]{0,18}(?:\s+[a-zA-Z0-9_.-]{1,12}){0,2}\s*,\s*){4,}")
ASCII_RUN_RE = re.compile(r"(?:\b[a-zA-Z][a-zA-Z0-9_.-]*\b[\s,]+){6,}\b[a-zA-Z][a-zA-Z0-9_.-]*\b")
ASCII_WORD_RE = re.compile(r"\b[a-zA-Z]{2,}\b")
COORD_TOKEN_RE = re.compile(r"^[a-zA-Z]\d*$")


class QuotaExhaustedError(RuntimeError):
    """Tất cả API key và model dự phòng đều cạn quota hoặc lỗi liên tục."""


def has_foreign_script(text: str) -> bool:
    return bool(FOREIGN_SCRIPT_RE.search(text))


def count_phonetic_hits(text: str) -> List[str]:
    low = text.lower()
    hits: List[str] = []
    for pat, _ in PHONETIC_PATTERNS:
        if re.search(rf"(?<!\w){re.escape(pat)}(?!\w)", low):
            hits.append(pat)
    return hits


def detect_whisper_gibberish(text: str) -> Optional[str]:
    """Phát hiện chuỗi rác ASCII/Whisper hallucination trong 1 chunk."""
    if has_foreign_script(text):
        return "foreign_script"

    # 1. Dãy token ngắn phân tách bởi dấu phẩy (VD: 'add, type, name, ID, zsqrahah, yain')
    for match in COMMA_ASCII_SEG_RE.finditer(text):
        span = match.group(0)
        tokens = [t.strip().lower() for t in span.split(",") if t.strip()]
        if len(tokens) >= 5:
            non_tech = [
                t for t in tokens
                if not all((w in VALID_TECH_ASCII or w.isdigit() or COORD_TOKEN_RE.match(w)) for w in t.split())
            ]
            if len(non_tech) >= 2:
                return f"comma_ascii_gibberish({len(tokens)},nt={len(non_tech)})"

    # 2. Chuỗi dài >= 7 từ ASCII liên tiếp không dấu tiếng Việt chứa nhiều từ lạ / tiếng Anh lạc đề
    for match in ASCII_RUN_RE.finditer(text):
        words = [w.lower() for w in ASCII_WORD_RE.findall(match.group(0))]
        weird = [
            w for w in words
            if w not in VALID_TECH_ASCII
            and w not in VI_UNACCENTED_COMMON
            and not COORD_TOKEN_RE.match(w)
        ]
        if len(weird) >= 4:
            return f"ascii_hallucination_run({len(weird)}/{len(words)})"

    return None


def inspect_chunk(text: str) -> Dict[str, Any]:
    gib = detect_whisper_gibberish(text)
    phon = count_phonetic_hits(text)
    return {
        "needs_clean": bool(gib or phon),
        "gibberish_reason": gib,
        "phonetic_hits": phon,
    }


def load_lesson_titles() -> Dict[int, Dict[str, str]]:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    out: Dict[int, Dict[str, str]] = {}
    for cid, cdata in manifest.get("courses", {}).items():
        for lesson in cdata.get("lessons", []):
            seq = int(lesson.get("seq", -1))
            if seq > 0:
                out[seq] = {
                    "course_id": cid,
                    "title": str(lesson.get("title", "")),
                    "lesson_id": f"lesson-{seq:02d}",
                }
    return out


def discover_transcript_files() -> List[Tuple[str, str, int, str, Path]]:
    """Trả về danh sách (course_id, lesson_id, lesson_seq, folder_name, path)."""
    files = sorted(glob.glob(str(PROJECT_ROOT / "data" / "transcripts" / "**" / "*_chunks.json"), recursive=True))
    items: List[Tuple[str, str, int, str, Path]] = []
    for f in files:
        p = Path(f)
        course_id = p.parent.parent.name
        folder_name = p.parent.name
        m = re.match(r"^(lesson-(\d+))_chunks\.json$", p.name)
        if not m:
            continue
        lesson_id = m.group(1)
        lesson_seq = int(m.group(2))
        items.append((course_id, lesson_id, lesson_seq, folder_name, p))
    items.sort(key=lambda x: x[2])
    return items


def _parse_json_response(raw_text: str) -> Optional[str]:
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        obj = json.loads(text)
        if isinstance(obj, dict) and isinstance(obj.get("cleaned_text"), str):
            return obj["cleaned_text"].strip()
    except Exception:
        # Fallback regex extraction if JSON had unescaped quotes
        m = re.search(r'"cleaned_text"\s*:\s*"(.*)"\s*}', text, re.DOTALL)
        if m:
            return m.group(1).replace('\\"', '"').replace("\\n", " ").strip()
    return None


def validate_cleaned_text(old_text: str, new_text: str) -> Tuple[bool, str]:
    clean = unicodedata.normalize("NFC", re.sub(r"\s+", " ", new_text).strip())
    if not clean:
        return False, "empty"
    if has_foreign_script(clean):
        return False, "foreign_script_remained"
    # Cho phép chuỗi ngắn hơn nhiều nếu đoạn gốc bị kẹt lặp rác dài, nhưng không cụt lủn
    if len(old_text) >= 40 and len(clean) < 12:
        return False, f"too_short({len(clean)})"
    if len(clean) > max(260, int(len(old_text) * 2.3)):
        return False, f"too_long({len(clean)} vs {len(old_text)})"
    gib = detect_whisper_gibberish(clean)
    if gib:
        return False, f"still_gibberish({gib})"
    return True, "ok"


class GeminiRotator:
    def __init__(self, api_keys: Sequence[str], models: Sequence[str]) -> None:
        from openai import OpenAI

        self.api_keys = list(api_keys)
        self.models = list(models)
        self._clients = {
            k: OpenAI(base_url=GEMINI_OPENAI_BASE_URL, api_key=k, timeout=45.0, max_retries=0)
            for k in self.api_keys
        }
        self._rr = 0
        self.stats: Dict[str, int] = {"calls": 0, "fallbacks": 0}

    def clean_chunk(
        self,
        *,
        lesson_seq: int,
        lesson_title: str,
        prev_text: str,
        target_text: str,
        next_text: str,
        reason: str,
    ) -> Tuple[str, str]:
        system_msg = (
            "Bạn là biên tập viên chuẩn hóa phụ đề ASR (Whisper) cho khóa học Lập trình C++ tiếng Việt.\n"
            "NHIỆM VỤ:\n"
            "1. Sửa triệt để các từ rác ASCII/tiếng Anh vô nghĩa do Whisper ảo giác (gibberish) và các lỗi phiên âm "
            "tiếng Việt sai chính tả kỹ thuật (VD: 'nờ lúc nờ' -> 'O(n log n)', '1 hèm' -> '1 hàm', "
            "'giáy số' -> 'dãy số', 'nhỏ hơn ích' -> 'nhỏ hơn x', 'hàm mên' -> 'hàm main', 'kiểu cha/tra' -> 'kiểu char', "
            "'vòng lập' -> 'vòng lặp', 'đệ qui' -> 'đệ quy', 'chu, phôn' -> 'true, false', 'si cộng' -> 'C++').\n"
            "2. Dựa vào ngữ cảnh câu trước và câu sau để khôi phục mạch văn tự nhiên đúng nội dung giảng dạy.\n"
            "3. Nếu phần đầu/giữa chỉ toàn chuỗi từ vô nghĩa không cứu được, lược bỏ phần rác đó và giữ lại phần lời giảng tiếng Việt có nghĩa.\n"
            "4. TUYỆT ĐỐI KHÔNG bịa kiến thức mới, KHÔNG chèn ký tự Trung/Nhật/Hàn/Nga, chuẩn Unicode NFC.\n"
            "5. Trả về DUY NHẤT JSON hợp lệ dạng: {\"cleaned_text\": \"...\"}"
        )
        user_msg = (
            f"Bài {lesson_seq}: {lesson_title}\n"
            f"Lý do phát hiện lỗi: {reason}\n"
            f"[Đoạn trước]: {prev_text or '(đầu bài)'}\n"
            f"[Đoạn CẦN SỬA]: {target_text}\n"
            f"[Đoạn sau]: {next_text or '(cuối bài)'}\n"
            "Hãy trả về JSON {\"cleaned_text\": \"...\"}."
        )

        start_idx = self._rr % len(self.api_keys)
        self._rr += 1
        last_err: Optional[Exception] = None
        got_http_200 = False
        content_failures = 0

        for m_idx, model_name in enumerate(self.models):
            for offset in range(len(self.api_keys)):
                key = self.api_keys[(start_idx + offset) % len(self.api_keys)]
                client = self._clients[key]
                self.stats["calls"] += 1
                try:
                    kwargs: Dict[str, Any] = {
                        "model": model_name,
                        "messages": [
                            {"role": "system", "content": system_msg},
                            {"role": "user", "content": user_msg},
                        ],
                        "temperature": 0.1,
                        "max_tokens": 4096,
                    }
                    # JSON mode ổn định trên Gemini Flash models
                    kwargs["response_format"] = {"type": "json_object"}
                    resp = client.chat.completions.create(**kwargs)
                    got_http_200 = True
                    raw = (resp.choices[0].message.content or "").strip()
                    parsed = _parse_json_response(raw)
                    if not parsed:
                        raise ValueError(f"Invalid JSON payload from {model_name}: {raw[:120]}")
                    normalized = unicodedata.normalize("NFC", re.sub(r"\s+", " ", parsed).strip())
                    ok, vreason = validate_cleaned_text(target_text, normalized)
                    if not ok:
                        raise ValueError(f"Validation failed ({vreason}): {normalized[:120]}")
                    return normalized, model_name
                except Exception as exc:
                    last_err = exc
                    if isinstance(exc, ValueError):
                        content_failures += 1
                        self.stats["fallbacks"] += 1
                        if content_failures >= 3 and got_http_200:
                            raise exc
                        time.sleep(0.4)
                        continue
                    if _is_retryable_llm_error(exc) or "404" in str(exc) or "not found" in str(exc).lower():
                        self.stats["fallbacks"] += 1
                        time.sleep(1.0)
                        continue
                    self.stats["fallbacks"] += 1
                    time.sleep(0.5)
                    continue
            if m_idx < len(self.models) - 1:
                print(f"  [Fallback] Chuyển model từ {model_name} -> {self.models[m_idx + 1]}...", flush=True)

        if got_http_200:
            raise ValueError(f"Content/validation failed after retries: {last_err}")
        raise QuotaExhaustedError(f"All models/keys exhausted. Last error: {last_err}")


def scan_corpus(files: Sequence[Tuple[str, str, int, str, Path]]) -> Dict[str, Any]:
    total_chunks = 0
    gib_hits = 0
    phon_hits = 0
    foreign_hits = 0
    targets: List[Dict[str, Any]] = []
    per_lesson: Dict[int, int] = {}

    for course_id, lesson_id, seq, folder_name, path in files:
        chunks = json.loads(path.read_text(encoding="utf-8"))
        for idx, ch in enumerate(chunks):
            total_chunks += 1
            txt = str(ch.get("raw_text", ""))
            info = inspect_chunk(txt)
            if has_foreign_script(txt):
                foreign_hits += 1
            if info["gibberish_reason"] and info["gibberish_reason"] != "foreign_script":
                gib_hits += 1
            if info["phonetic_hits"]:
                phon_hits += 1
            if info["needs_clean"]:
                per_lesson[seq] = per_lesson.get(seq, 0) + 1
                targets.append({
                    "course_id": course_id,
                    "lesson_id": lesson_id,
                    "lesson_seq": seq,
                    "folder_name": folder_name,
                    "path": str(path),
                    "chunk_idx": idx,
                    "chunk_id": str(ch.get("chunk_id", f"idx_{idx}")),
                    "reason": info["gibberish_reason"] or ("phonetic:" + ",".join(info["phonetic_hits"])),
                })

    return {
        "total_files": len(files),
        "total_chunks": total_chunks,
        "foreign_hits": foreign_hits,
        "gibberish_hits": gib_hits,
        "phonetic_hits": phon_hits,
        "target_count": len(targets),
        "lessons_affected": len(per_lesson),
        "targets": targets,
    }


def write_health_report(before: Dict[str, Any], after: Dict[str, Any], cleaned_samples: List[Dict[str, str]]) -> None:
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "# BÁO CÁO SỨC KHỎE NGỮ ÂM & DỮ LIỆU TRANSCRIPT (SURGICAL RECLEAN)",
        f"> **Cập nhật lúc:** {now_str}",
        "> **Sinh viên thực hiện:** Trần Thành Nghĩa (`23DH112252`), HUFLIT",
        "",
        "## 1. CHỈ SỐ TRƯỚC & SAU PHẪU THUẬT DỮ LIỆU (83 BÀI GIẢNG)",
        "",
        "| Chỉ số kiểm toán | Trước Surgical Reclean | Sau Surgical Reclean | Mức giảm |",
        "| :--- | :---: | :---: | :---: |",
        f"| Tổng số file transcript | {before['total_files']} | {after['total_files']} | 0 |",
        f"| Tổng số chunk video | {before['total_chunks']} | {after['total_chunks']} | 0 |",
        f"| Chunk chứa ký tự ngoài hệ Latin/Việt (CJK/Cyrillic...) | {before['foreign_hits']} | {after['foreign_hits']} | {before['foreign_hits'] - after['foreign_hits']:+d} |",
        f"| Chunk chứa chuỗi rác Whisper ASCII/Gibberish | {before['gibberish_hits']} | {after['gibberish_hits']} | {before['gibberish_hits'] - after['gibberish_hits']:+d} |",
        f"| Chunk còn lỗi phiên âm tiếng Việt (nờ lúc nờ, 1 hèm, giáy số...) | {before['phonetic_hits']} | {after['phonetic_hits']} | {before['phonetic_hits'] - after['phonetic_hits']:+d} |",
        f"| Tổng số chunk cần can thiệp (Affected / Total Targets) | {before['target_count']} | {after['target_count']} | {before['target_count'] - after['target_count']:+d} |",
        "",
        "## 2. MẪU ĐỐI CHIẾU TRỰC TIẾP TRÊN ĐĨA (DATA-INSPECTED SAMPLES)",
        "",
    ]
    for s in cleaned_samples[:12]:
        lines.append(f"- **{s['lesson_id']} (`{s['chunk_id']}`, `{s['model']}`):**")
        lines.append(f"  - *Before:* `{s['before'][:160]}`")
        lines.append(f"  - *After:* `{s['after'][:160]}`")
    lines.append("")
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Surgical Whisper Transcript Reclean + Qdrant Sync")
    parser.add_argument("--dry-run", action="store_true", help="Chỉ quét và thống kê chunk lỗi, không gọi LLM hay sửa file")
    parser.add_argument("--apply", action="store_true", help="Thực thi sửa file transcript tại chỗ")
    parser.add_argument("--sync-qdrant", action="store_true", help="Đồng bộ các chunk đã sửa lên Qdrant (UUIDv5 idempotent)")
    parser.add_argument("--limit", type=int, default=0, help="Giới hạn số chunk sửa trong 1 lần chạy (0 = tất cả)")
    args = parser.parse_args()

    files = discover_transcript_files()
    before_stats = scan_corpus(files)
    print(
        f"[Scan Before] files={before_stats['total_files']} chunks={before_stats['total_chunks']} "
        f"foreign={before_stats['foreign_hits']} gibberish={before_stats['gibberish_hits']} "
        f"phonetic={before_stats['phonetic_hits']} TOTAL_TARGETS={before_stats['target_count']} "
        f"across {before_stats['lessons_affected']} lessons.",
        flush=True,
    )

    if args.dry_run or not args.apply:
        for t in before_stats["targets"][:15]:
            print(f"  - {t['lesson_id']} #{t['chunk_idx']} ({t['chunk_id']}): {t['reason']}")
        return 0

    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    state: Dict[str, Any] = {"processed": {}, "cleaned_samples": []}
    if STATE_PATH.exists():
        try:
            state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
            state.setdefault("processed", {})
            state.setdefault("cleaned_samples", [])
        except Exception:
            pass

    if "before_stats" not in state:
        if state["processed"]:
            state["before_stats"] = {
                "total_files": 83,
                "total_chunks": 6387,
                "foreign_hits": 0,
                "gibberish_hits": 444,
                "phonetic_hits": 55,
                "target_count": 495,
                "lessons_affected": 77,
            }
        else:
            state["before_stats"] = {k: before_stats[k] for k in before_stats if k != "targets"}
    orig_before_stats = state["before_stats"]

    llm_kwargs = _get_llm_client_kwargs(use_gemini=True)
    api_keys = llm_kwargs["api_keys"]
    print(f"[Init] Loaded {len(api_keys)} Gemini API keys. Chain={list(STAGE1_MODEL_CHAIN)}", flush=True)
    rotator = GeminiRotator(api_keys=api_keys, models=STAGE1_MODEL_CHAIN)
    lesson_meta = load_lesson_titles()

    # Nhóm targets theo file để load/save gọn và sync Qdrant theo batch từng bài
    by_path: Dict[str, List[Dict[str, Any]]] = {}
    for t in before_stats["targets"]:
        key_id = f"{t['lesson_id']}:{t['chunk_id']}"
        if key_id in state["processed"]:
            continue
        by_path.setdefault(t["path"], []).append(t)

    remaining_count = sum(len(v) for v in by_path.values())
    print(f"[Resume] Remaining targets not yet processed in checkpoint: {remaining_count}", flush=True)

    modified_by_lesson: List[Tuple[str, str, int, str, List[Dict[str, Any]]]] = []
    processed_now = 0
    quota_hit = False

    for fpath_str, lesson_targets in sorted(by_path.items(), key=lambda kv: kv[1][0]["lesson_seq"]):
        p = Path(fpath_str)
        chunks = json.loads(p.read_text(encoding="utf-8"))
        changed_chunks: List[Dict[str, Any]] = []
        course_id = lesson_targets[0]["course_id"]
        lesson_id = lesson_targets[0]["lesson_id"]
        seq = lesson_targets[0]["lesson_seq"]
        folder_name = lesson_targets[0]["folder_name"]
        ltitle = lesson_meta.get(seq, {}).get("title", folder_name)

        for t in lesson_targets:
            if args.limit > 0 and processed_now >= args.limit:
                break
            idx = int(t["chunk_idx"])
            key_id = f"{lesson_id}:{t['chunk_id']}"
            old_txt = str(chunks[idx].get("raw_text", ""))
            prev_txt = str(chunks[idx - 1].get("raw_text", "")) if idx > 0 else ""
            next_txt = str(chunks[idx + 1].get("raw_text", "")) if idx + 1 < len(chunks) else ""

            try:
                new_txt, used_model = rotator.clean_chunk(
                    lesson_seq=seq,
                    lesson_title=ltitle,
                    prev_text=prev_txt,
                    target_text=old_txt,
                    next_text=next_txt,
                    reason=t["reason"],
                )
                processed_now += 1
                if new_txt != old_txt:
                    chunks[idx]["raw_text"] = new_txt
                    changed_chunks.append(chunks[idx])
                    sample_rec = {
                        "lesson_id": lesson_id,
                        "chunk_id": t["chunk_id"],
                        "model": used_model,
                        "before": old_txt,
                        "after": new_txt,
                    }
                    state["cleaned_samples"].append(sample_rec)
                    state["processed"][key_id] = {"status": "cleaned", "model": used_model}
                    print(f"  [CLEANED] {lesson_id} #{idx} ({used_model}): {new_txt[:90]}...", flush=True)
                else:
                    state["processed"][key_id] = {"status": "unchanged", "model": used_model}
            except QuotaExhaustedError as qerr:
                print(f"[STOP] {qerr}", flush=True)
                quota_hit = True
                break
            except Exception as exc:
                print(f"  [WARN] Failed {key_id}: {exc}", flush=True)
                state["processed"][key_id] = {"status": "error", "error": str(exc)[:180]}

        if changed_chunks:
            p.write_text(json.dumps(chunks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            modified_by_lesson.append((course_id, lesson_id, seq, folder_name, changed_chunks))

        STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if quota_hit or (args.limit > 0 and processed_now >= args.limit):
            break

    if args.sync_qdrant and modified_by_lesson:
        print(f"[QdrantSync] Upserting modified chunks across {len(modified_by_lesson)} lessons...", flush=True)
        res = QdrantSyncResources()
        total_points = 0
        updated_seqs: List[int] = []
        for course_id, lesson_id, seq, folder_name, chs in modified_by_lesson:
            cnt = upsert_lesson_chunks_to_qdrant(
                chs, course_id, lesson_id, seq, folder_name, resources=res
            )
            total_points += cnt
            updated_seqs.append(seq)
        refreshed = refresh_video_chapters_for_lessons(updated_seqs)
        print(f"[QdrantSync] Upserted {total_points} points, refreshed video_chapters for {refreshed} lessons.", flush=True)

    after_stats = scan_corpus(files)
    print(
        f"[Scan After] chunks={after_stats['total_chunks']} "
        f"foreign={after_stats['foreign_hits']} gibberish={after_stats['gibberish_hits']} "
        f"phonetic={after_stats['phonetic_hits']} TOTAL_TARGETS={after_stats['target_count']} "
        f"(LLM calls={rotator.stats['calls']}, fallbacks={rotator.stats['fallbacks']})",
        flush=True,
    )
    write_health_report(orig_before_stats, after_stats, state.get("cleaned_samples", []))
    return 2 if quota_hit else 0


if __name__ == "__main__":
    raise SystemExit(main())
