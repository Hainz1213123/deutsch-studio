"""Multi-threaded local HTTP server for DeutschStudio."""

from __future__ import annotations

import json
import mimetypes
import os
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional

import db
import services

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"


class DeutschHandler(BaseHTTPRequestHandler):
    server_version = "DeutschStudio/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        # Clean concise server logs
        print(f"[DeutschStudio] {self.address_string()} - {format % args}")

    def _send_json(self, status: int, data: Any) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, file_path: Path) -> None:
        if not file_path.exists() or not file_path.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy tệp."})
            return
        mime, _ = mimetypes.guess_type(str(file_path))
        if not mime:
            mime = "application/octet-stream"
        if mime.startswith("text/") or mime == "application/javascript":
            mime += "; charset=utf-8"
        data = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def _read_json_body(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        if length > 2_000_000:
            raise ValueError("Dữ liệu gửi lên quá lớn.")
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        if not raw.strip():
            return {}
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"JSON không hợp lệ: {exc}") from exc
        if not isinstance(parsed, dict):
            raise ValueError("Payload phải là JSON object.")
        return parsed

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        try:
            if path == "/" or path == "/index.html":
                self._send_file(STATIC_DIR / "index.html")
                return

            if path in ("/styles.css", "/app.js", "/client_backend.js", "/dictionary.json", "/.nojekyll"):
                self._send_file(STATIC_DIR / path.lstrip("/"))
                return

            if path.startswith("/static/"):
                rel = path[len("/static/"):]
                target = (STATIC_DIR / rel).resolve()
                if not str(target).startswith(str(STATIC_DIR.resolve())):
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "Truy cập bị từ chối."})
                    return
                self._send_file(target)
                return

            if path == "/api/health":
                self._send_json(
                    HTTPStatus.OK,
                    {"ok": True, "app": "DeutschStudio", "ssl_ca": services.SSL_CA_SOURCE},
                )
                return

            if path == "/api/words":
                search = qs.get("q", [""])[0]
                article = qs.get("article", [""])[0]
                need_review = qs.get("need_review", ["0"])[0] in ("1", "true", "yes")
                words = db.list_words(search=search, article=article, need_review=need_review)
                self._send_json(HTTPStatus.OK, {"words": words})
                return

            if path.startswith("/api/words/"):
                word_id = int(path.split("/")[-1])
                word = db.get_word(word_id)
                if not word:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy từ vựng."})
                    return
                self._send_json(HTTPStatus.OK, {"word": word})
                return

            if path == "/api/stories":
                self._send_json(HTTPStatus.OK, {"stories": db.list_stories()})
                return

            if path == "/api/stats":
                self._send_json(HTTPStatus.OK, db.get_stats())
                return

            if path == "/api/settings":
                self._send_json(HTTPStatus.OK, db.get_settings(include_secret=False))
                return

            if path == "/api/export":
                self._send_json(HTTPStatus.OK, db.export_words())
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint không tồn tại."})
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Lỗi máy chủ: {exc}"})

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()

            if path == "/api/lookup":
                query = str(body.get("query", "")).strip()
                settings = db.get_settings(include_secret=True)
                result = services.lookup_word(query, settings)
                if result.get("not_found"):
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "not_found": True,
                            "original_query": result.get("original_query", query),
                            "message": result.get("message", "Không tìm thấy từ trong từ điển tiếng Đức."),
                            "suggestions": result.get("suggestions", []),
                        },
                    )
                    return
                saved = db.find_saved_word(result["word"], result.get("article", ""))
                result["saved_id"] = saved["id"] if saved else None
                self._send_json(HTTPStatus.OK, {"not_found": False, "result": result})
                return

            if path == "/api/words":
                saved = db.save_word(body)
                self._send_json(HTTPStatus.CREATED, {"word": saved})
                return

            if path == "/api/quiz/generate":
                mode = str(body.get("mode", "mixed")).strip() or "mixed"
                count = int(body.get("count", 8) or 8)
                settings = db.get_settings(include_secret=True)
                level = str(body.get("level") or settings.get("quiz_level") or "B1-B2").strip()
                words = db.list_words()
                quiz = services.generate_quiz(words, mode=mode, count=count, level=level, settings=settings)
                self._send_json(HTTPStatus.OK, quiz)
                return

            if path == "/api/quiz/submit":
                mode = str(body.get("mode", "dialogue")).strip() or "dialogue"
                level = str(body.get("level") or db.get_settings().get("quiz_level") or "B1-B2").strip()
                results = body.get("results", [])
                if not isinstance(results, list):
                    raise ValueError("Danh sách kết quả quiz không hợp lệ.")
                summary = db.record_quiz_session(mode, results, level=level)
                self._send_json(HTTPStatus.OK, {"summary": summary, "stats": db.get_stats()})
                return

            if path == "/api/stories/generate":
                source = str(body.get("source", "all")).strip() or "all"
                topic = str(body.get("topic", "all")).strip() or "all"
                length = str(body.get("length") or body.get("level") or "short").strip()
                target_word_id = body.get("target_word_id", "auto")
                words = db.list_words()
                existing_stories = db.list_stories()
                seen_urls = {
                    str(s.get("source_url", "")).strip()
                    for s in existing_stories
                    if s.get("source_url")
                }
                seen_titles = {
                    str(s.get("title_de", "")).strip().lower()
                    for s in existing_stories
                    if s.get("title_de")
                }
                recent_word_ids = [
                    wid
                    for s in existing_stories[:3]
                    for wid in (s.get("word_ids") or [])
                ]
                settings = db.get_settings(include_secret=True)
                draft = services.generate_story(
                    words,
                    topic=topic,
                    level=length,
                    settings=settings,
                    source=source,
                    seen_urls=seen_urls,
                    seen_titles=seen_titles,
                    recent_sources=[str(s.get("source_name", "")) for s in existing_stories[:3]],
                    target_word_id=target_word_id,
                    recent_word_ids=recent_word_ids,
                )
                saved_story = db.save_story(draft)
                saved_story["source"] = draft.get("source", "press")
                self._send_json(HTTPStatus.CREATED, {"story": saved_story})
                return

            if path == "/api/settings":
                updated = db.set_settings(body)
                self._send_json(HTTPStatus.OK, updated)
                return

            if path == "/api/import":
                words_list = body.get("words", [])
                if not isinstance(words_list, list):
                    raise ValueError("Trường 'words' phải là danh sách.")
                res = db.import_words(words_list)
                self._send_json(HTTPStatus.OK, res)
                return

            if path == "/api/seed":
                res = db.seed_bonus_pack(limit=12)
                self._send_json(HTTPStatus.OK, res)
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint không tồn tại."})
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Lỗi máy chủ: {exc}"})

    def do_PUT(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            body = self._read_json_body()
            if path.startswith("/api/words/"):
                word_id = int(path.split("/")[-1])
                updated = db.update_word(word_id, body)
                if not updated:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy từ vựng."})
                    return
                self._send_json(HTTPStatus.OK, {"word": updated})
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint không tồn tại."})
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Lỗi máy chủ: {exc}"})

    def do_DELETE(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            if path.startswith("/api/words/"):
                word_id = int(path.split("/")[-1])
                ok = db.delete_word(word_id)
                if not ok:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy từ vựng."})
                    return
                self._send_json(HTTPStatus.OK, {"deleted": True})
                return
            if path.startswith("/api/stories/"):
                story_id = int(path.split("/")[-1])
                ok = db.delete_story(story_id)
                if not ok:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Không tìm thấy đoạn văn."})
                    return
                self._send_json(HTTPStatus.OK, {"deleted": True})
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint không tồn tại."})
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Lỗi máy chủ: {exc}"})


def create_server(host: str = "127.0.0.1", port: Optional[int] = None) -> ThreadingHTTPServer:
    db.init_db()
    chosen_port = port if port is not None else int(os.environ.get("PORT", "8765"))
    return ThreadingHTTPServer((host, chosen_port), DeutschHandler)


def main() -> None:
    port = int(os.environ.get("PORT", "8765"))
    server = create_server("127.0.0.1", port)
    print(f"DeutschStudio đang chạy tại: http://127.0.0.1:{port}")
    print(f"SSL CA bundle: {services.SSL_CA_SOURCE}")
    print("Nhấn Ctrl+C để dừng máy chủ.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐang dừng DeutschStudio...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
