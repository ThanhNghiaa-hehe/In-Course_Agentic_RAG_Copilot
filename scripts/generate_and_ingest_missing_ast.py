"""
Generate, AST-Validate & Index Missing C++ Code AST Lessons (Stage 2)
====================================================================
Tự động tổng hợp mã nguồn C++17 chuẩn mực bám sát transcript từng bài giảng cho toàn bộ
70 bài còn thiếu (chỉ giữ nguyên 13 bài đã có, tuyệt đối không ghi đè), kiểm chuẩn
cú pháp bằng `tree_sitter_cpp`, bám timestamp thực từ `*_chunks.json`, cập nhật
`data/metadata/lesson_code_video_binding.json`, và index idempotent UUIDv5 lên Qdrant.

Chuỗi fallback model Gemini đã kiểm chứng live trên pool 5 API keys:
  gemini-2.5-flash -> gemini-3-flash-preview -> gemini-3.5-flash-lite -> gemini-3.1-flash-lite-preview
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "-1")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv

load_dotenv(PROJECT_ROOT / ".env", override=False)

from scripts.canonicalize_transcripts_ast import (  # noqa: E402
    GEMINI_OPENAI_BASE_URL,
    _get_llm_client_kwargs,
    _is_retryable_llm_error,
)
from scripts.ingest_code import (  # noqa: E402
    CppASTChunker,
    ingest_single_file,
)

BINDING_FILE = PROJECT_ROOT / "data" / "metadata" / "lesson_code_video_binding.json"

MANIFEST_PATH = PROJECT_ROOT / "data" / "curriculum" / "lessons_manifest.json"
SAMPLE_CODES_DIR = PROJECT_ROOT / "data" / "sample_codes"
STATE_PATH = PROJECT_ROOT / "data" / "metadata" / "overnight_ast_state.json"

STAGE2_MODEL_CHAIN: Tuple[str, ...] = (
    "gemini-2.5-flash",
    "gemini-3-flash-preview",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite-preview",
)

FOREIGN_SCRIPT_RE = re.compile(
    r"[\u4e00-\u9fff\u3400-\u4dbf\u0400-\u04ff\uac00-\ud7af\u0600-\u06ff\u0e00-\u0e7f\u3040-\u30ff]"
)


class QuotaExhaustedError(RuntimeError):
    """Tất cả API key và model dự phòng đều cạn quota hoặc lỗi liên tục."""


def load_manifest_lessons() -> List[Dict[str, Any]]:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    out: List[Dict[str, Any]] = []
    for cid, cdata in manifest.get("courses", {}).items():
        for lesson in cdata.get("lessons", []):
            seq = int(lesson.get("seq", -1))
            if seq > 0:
                out.append({
                    "course_id": cid,
                    "lesson_id": f"lesson-{seq:02d}",
                    "lesson_seq": seq,
                    "title": str(lesson.get("title", "")),
                    "keywords": [str(k) for k in lesson.get("keywords", [])],
                    "video_chapters": lesson.get("video_chapters", []),
                })
    out.sort(key=lambda x: x["lesson_seq"])
    return out


def find_transcript_chunks(lesson_id: str) -> List[Dict[str, Any]]:
    matches = sorted(glob.glob(str(PROJECT_ROOT / "data" / "transcripts" / "**" / f"{lesson_id}_chunks.json"), recursive=True))
    if not matches:
        return []
    return json.loads(Path(matches[0]).read_text(encoding="utf-8"))


def sample_evenly_spaced_chunks(chunks: Sequence[Dict[str, Any]], max_items: int = 10) -> List[Dict[str, Any]]:
    if not chunks:
        return []
    if len(chunks) <= max_items:
        return list(chunks)
    step = (len(chunks) - 1) / float(max_items - 1)
    idxs = sorted({min(len(chunks) - 1, round(i * step)) for i in range(max_items)})
    return [chunks[i] for i in idxs]


def snap_to_real_start_sec(candidate_sec: Any, chunks: Sequence[Dict[str, Any]], fallback_sec: int = 30) -> int:
    valid_secs = sorted({int(c["start_sec"]) for c in chunks if "start_sec" in c})
    if not valid_secs:
        return fallback_sec
    try:
        target = int(float(candidate_sec))
    except Exception:
        return valid_secs[0]
    return min(valid_secs, key=lambda s: abs(s - target))


def infer_scope_timestamp(
    code_scope: str,
    scope_raw_text: str,
    model_timestamps: Dict[str, Any],
    chunks: Sequence[Dict[str, Any]],
) -> int:
    """Ánh xạ `code_scope` về timestamp thực tế (`start_sec`) trong transcript của chính bài đó."""
    if code_scope == "header_preamble":
        return snap_to_real_start_sec(chunks[0]["start_sec"] if chunks else 0, chunks, fallback_sec=0)

    # 1. Khớp trực tiếp hoặc gần đúng với map của Gemini trả về
    if isinstance(model_timestamps, dict):
        if code_scope in model_timestamps:
            return snap_to_real_start_sec(model_timestamps[code_scope], chunks)
        short_name = code_scope
        for prefix in ("function_", "class_", "struct_", "namespace_", "method_"):
            if short_name.startswith(prefix):
                short_name = short_name[len(prefix):]
                break
        for k, v in model_timestamps.items():
            kl = str(k).lower().strip()
            if kl == short_name.lower() or short_name.lower() in kl or kl in code_scope.lower():
                return snap_to_real_start_sec(v, chunks)

    # 2. Fallback: khớp theo từ khóa chung giữa code_scope/snippet và chunk transcript
    scope_tokens = {
        tok.lower()
        for tok in re.findall(r"[a-zA-Z0-9_\u00C0-\u1EF9]{3,}", f"{code_scope} {scope_raw_text[:200]}")
        if tok.lower() not in {"int", "void", "main", "std", "cout", "cin", "return", "function", "class", "struct"}
    }
    if chunks and scope_tokens:
        best_chunk = max(
            chunks,
            key=lambda c: sum(1 for tok in scope_tokens if tok in str(c.get("raw_text", "")).lower()),
        )
        return int(best_chunk.get("start_sec", 0))

    if chunks:
        return int(chunks[min(1, len(chunks) - 1)].get("start_sec", 30))
    return 30


def validate_cpp_source(
    cpp_code: str,
    chunker: CppASTChunker,
    tmp_path: Path,
    course_id: str,
    lesson_id: str,
    lesson_seq: int,
) -> Tuple[bool, str, List[Dict[str, Any]]]:
    code_nfc = unicodedata.normalize("NFC", cpp_code).strip()
    if not code_nfc or len(code_nfc.splitlines()) < 6:
        return False, "code_too_short", []
    if FOREIGN_SCRIPT_RE.search(code_nfc):
        return False, "foreign_script_detected", []

    # Kiểm tra Tree-sitter không có ERROR / MISSING node
    tree = chunker.parser.parse(bytes(code_nfc, "utf8"))
    if tree.root_node.has_error:
        return False, "tree_sitter_syntax_error", []

    tmp_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path.write_text(code_nfc + "\n", encoding="utf-8")
    chunks = chunker.chunk_file(tmp_path, course_id, lesson_id, lesson_seq)
    non_header = [c for c in chunks if c.get("code_scope") != "header_preamble"]
    if len(non_header) < 2:
        return False, f"insufficient_ast_scopes({len(non_header)} < 2)", chunks
    return True, "ok", chunks


def _extract_json_payload(raw: str) -> Optional[Dict[str, Any]]:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        obj = json.loads(text)
        if isinstance(obj, dict) and isinstance(obj.get("cpp_code"), str):
            return obj
    except Exception:
        pass
    m_code = re.search(r'"cpp_code"\s*:\s*"(.*?)"\s*,\s*"scope_timestamps"\s*:\s*(\{.*\})', text, re.DOTALL)
    if m_code:
        try:
            cpp = json.loads(f'"{m_code.group(1)}"')
            ts = json.loads(m_code.group(2))
            return {"cpp_code": cpp, "scope_timestamps": ts}
        except Exception:
            pass
    return None


class AstGeminiSynthesizer:
    def __init__(self, api_keys: Sequence[str], models: Sequence[str]) -> None:
        from openai import OpenAI

        self.api_keys = list(api_keys)
        self.models = list(models)
        self._clients = {
            k: OpenAI(base_url=GEMINI_OPENAI_BASE_URL, api_key=k, timeout=60.0, max_retries=0)
            for k in self.api_keys
        }
        self._rr = 0
        self.calls = 0

    def synthesize(
        self,
        *,
        lesson: Dict[str, Any],
        sampled_chunks: Sequence[Dict[str, Any]],
        error_feedback: str = "",
    ) -> Tuple[str, Dict[str, Any], str]:
        seq = lesson["lesson_seq"]
        course_id = lesson["course_id"]
        title = lesson["title"]
        keywords = ", ".join(lesson.get("keywords", [])[:12])
        transcript_excerpt = "\n".join(
            f"[{int(c['start_sec'])}s] {str(c.get('raw_text', ''))[:320]}"
            for c in sampled_chunks
        )

        system_msg = (
            "Bạn là kỹ sư biên soạn mã nguồn mẫu C++17 (Code AST) cho hệ thống học lập trình Socratic In-Course RAG.\n"
            "YÊU CẦU NGHIÊM NGẶT:\n"
            "1. Viết 1 file `.cpp` ngắn gọn, sạch, biên dịch hợp lệ chuẩn C++17 (không có lỗi cú pháp Tree-sitter).\n"
            "2. BẮT BUỘC có ÍT NHẤT 2 khai báo top-level riêng biệt (ví dụ: ít nhất 1 hàm phụ trợ / struct / class VÀ `int main()`, "
            "hoặc từ 2 hàm/struct/class trở lên) để AST chunker tách được >= 2 scope độc lập.\n"
            "3. RÀNG BUỘC PHẠM VI BÀI HỌC (Scope Guard): CHỈ dùng đúng kiến thức C++ thuộc Bài học này trở về trước! "
            "Không dùng OOP/class/pointer ở những bài C++ cơ bản sớm nếu bài chưa dạy; với cpp-oop (Bài 53-83) dùng đúng "
            "chủ đề bài giảng (Class/OOP, Vector/Iterator, Con trỏ, Danh sách liên kết, Cây đệ quy...).\n"
            "4. Viết comment tiếng Việt ngắn gọn đúng thuật ngữ của bài giảng này (không nhồi từ khóa bài khác, KHÔNG chèn chữ Trung/Nhật/Hàn).\n"
            "5. Trả về DUY NHẤT JSON hợp lệ:\n"
            "{\n"
            "  \"cpp_code\": \"#include <iostream>\\n...\",\n"
            "  \"scope_timestamps\": {\"header_preamble\": <sec>, \"function_<ten>\": <sec>, \"function_main\": <sec>}\n"
            "}\n"
            "trong đó mỗi `<sec>` PHẢI là một mốc giây thực tế xuất hiện trong trích đoạn transcript được cung cấp."
        )
        user_msg = (
            f"Course: {course_id} | Seq: {seq} | Title: {title}\n"
            f"Keywords: {keywords}\n"
            f"Trích đoạn transcript theo mốc giây:\n{transcript_excerpt}\n"
        )
        if error_feedback:
            user_msg += f"\n[SỬA LỖI LẦN TRƯỚC]: {error_feedback}\nHãy sửa triệt để lỗi trên."

        start_idx = self._rr % len(self.api_keys)
        self._rr += 1
        last_err: Optional[Exception] = None
        got_http_200 = False
        content_failures = 0

        for m_idx, model_name in enumerate(self.models):
            for offset in range(len(self.api_keys)):
                key = self.api_keys[(start_idx + offset) % len(self.api_keys)]
                client = self._clients[key]
                self.calls += 1
                try:
                    resp = client.chat.completions.create(
                        model=model_name,
                        messages=[
                            {"role": "system", "content": system_msg},
                            {"role": "user", "content": user_msg},
                        ],
                        temperature=0.2,
                        max_tokens=4096,
                        response_format={"type": "json_object"},
                    )
                    got_http_200 = True
                    raw = (resp.choices[0].message.content or "").strip()
                    payload = _extract_json_payload(raw)
                    if not payload:
                        raise ValueError(f"Unparseable JSON from {model_name}: {raw[:150]}")
                    return (
                        str(payload["cpp_code"]),
                        dict(payload.get("scope_timestamps") or {}),
                        model_name,
                    )
                except Exception as exc:
                    last_err = exc
                    if isinstance(exc, ValueError):
                        content_failures += 1
                        if content_failures >= 3 and got_http_200:
                            raise exc
                        time.sleep(0.4)
                        continue
                    if _is_retryable_llm_error(exc) or "404" in str(exc) or "not found" in str(exc).lower():
                        time.sleep(1.0)
                        continue
                    time.sleep(0.5)
                    continue
            if m_idx < len(self.models) - 1:
                print(f"  [Fallback] Chuyển model Stage 2 từ {model_name} -> {self.models[m_idx + 1]}...", flush=True)

        if got_http_200:
            raise ValueError(f"Content/JSON failed after retries: {last_err}")
        raise QuotaExhaustedError(f"All Stage 2 models/keys exhausted. Last error: {last_err}")


def save_bindings(bindings_data: Dict[str, Any]) -> None:
    BINDING_FILE.write_text(
        json.dumps(bindings_data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Synthesize, AST-Validate & Index 70 Missing C++ Lessons")
    parser.add_argument("--dry-run", action="store_true", help="Liệt kê các bài thiếu Code AST")
    parser.add_argument("--limit", type=int, default=0, help="Giới hạn số bài xử lý (0 = toàn bộ)")
    parser.add_argument("--skip-ingest", action="store_true", help="Chỉ sinh .cpp và binding, chưa đẩy Qdrant")
    args = parser.parse_args()

    lessons = load_manifest_lessons()
    missing: List[Dict[str, Any]] = []
    for l in lessons:
        cpp_path = SAMPLE_CODES_DIR / l["course_id"] / f"lesson_{l['lesson_seq']:02d}.cpp"
        if not cpp_path.exists():
            missing.append({**l, "target_cpp": cpp_path})

    print(f"[Audit] Total manifest lessons={len(lessons)}, existing={len(lessons) - len(missing)}, missing={len(missing)}", flush=True)
    if args.dry_run:
        for l in missing[:15]:
            print(f"  - {l['course_id']} / lesson_{l['lesson_seq']:02d}.cpp :: {l['title']}")
        return 0

    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    state: Dict[str, Any] = {"completed": {}, "failed": {}}
    if STATE_PATH.exists():
        try:
            state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
            state.setdefault("completed", {})
            state.setdefault("failed", {})
        except Exception:
            pass

    bindings_data = json.loads(BINDING_FILE.read_text(encoding="utf-8"))
    bindings_map: Dict[str, Any] = bindings_data.setdefault("bindings", {})

    llm_kwargs = _get_llm_client_kwargs(use_gemini=True)
    synthesizer = AstGeminiSynthesizer(api_keys=llm_kwargs["api_keys"], models=STAGE2_MODEL_CHAIN)
    chunker = CppASTChunker()

    processed = 0
    quota_hit = False

    for lesson in missing:
        if args.limit > 0 and processed >= args.limit:
            break
        seq = lesson["lesson_seq"]
        lid = lesson["lesson_id"]
        cid = lesson["course_id"]
        target_cpp: Path = lesson["target_cpp"]

        # Tuyệt đối không ghi đè file đã tồn tại
        if target_cpp.exists():
            continue

        chunks = find_transcript_chunks(lid)
        sampled = sample_evenly_spaced_chunks(chunks, max_items=10)
        error_fb = ""
        success_model = ""
        validated_chunks: List[Dict[str, Any]] = []
        model_ts: Dict[str, Any] = {}

        for attempt in range(1, 4):
            try:
                cpp_code, model_ts, used_model = synthesizer.synthesize(
                    lesson=lesson,
                    sampled_chunks=sampled,
                    error_feedback=error_fb,
                )
            except QuotaExhaustedError as qerr:
                print(f"[STOP] {qerr}", flush=True)
                quota_hit = True
                break
            except Exception as verr:
                error_fb = f"Attempt {attempt} JSON/response error: {verr}. Return strict valid JSON."
                print(f"  [RETRY {attempt}/3] {lid}: {verr}", flush=True)
                continue

            ok, vreason, ast_chunks = validate_cpp_source(
                cpp_code=cpp_code,
                chunker=chunker,
                tmp_path=target_cpp,
                course_id=cid,
                lesson_id=lid,
                lesson_seq=seq,
            )
            if ok:
                success_model = used_model
                validated_chunks = ast_chunks
                break
            error_fb = f"Attempt {attempt} failed: {vreason}. Fix syntax/AST and include >=2 top-level functions/classes."
            target_cpp.unlink(missing_ok=True)
            print(f"  [RETRY {attempt}/3] {lid}: {vreason}", flush=True)

        if quota_hit:
            break

        if not validated_chunks:
            state["failed"][lid] = error_fb
            STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"  [FAIL] {lid} after 3 AST validation attempts", flush=True)
            continue

        # Bổ sung video timestamps bám chặt vào transcript thực tế của bài học
        added_bindings: Dict[str, int] = {}
        for ch in validated_chunks:
            scope = str(ch["code_scope"])
            bkey = f"{lid}:{scope}"
            if bkey not in bindings_map:
                sec = infer_scope_timestamp(scope, str(ch.get("raw_text", "")), model_ts, chunks)
                bindings_map[bkey] = int(sec)
                added_bindings[bkey] = int(sec)
        save_bindings(bindings_data)

        if not args.skip_ingest:
            ingest_single_file(target_cpp, cid, lid, seq, clean_old=True)

        processed += 1
        state["completed"][lid] = {
            "course_id": cid,
            "lesson_seq": seq,
            "model": success_model,
            "ast_chunks": len(validated_chunks),
            "bindings_added": added_bindings,
        }
        state["failed"].pop(lid, None)
        STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(
            f"  [OK {processed}] {cid}/{target_cpp.name} ({success_model}) "
            f"-> {len(validated_chunks)} AST chunks, +{len(added_bindings)} bindings",
            flush=True,
        )

    print(
        f"[Done Stage 2] processed_now={processed}, completed_total={len(state['completed'])}, "
        f"failed={len(state['failed'])}, llm_calls={synthesizer.calls}",
        flush=True,
    )
    return 2 if quota_hit else (1 if state["failed"] else 0)


if __name__ == "__main__":
    raise SystemExit(main())
