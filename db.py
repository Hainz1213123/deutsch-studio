"""SQLite persistence layer for DeutschStudio."""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from dictionary_data import find_curated_word

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DEFAULT_DB_PATH = DATA_DIR / "deutsch_app.db"

STARTER_WORDS = [
    "Krankenhaus",
    "Schmetterling",
    "Handschuh",
    "Gemütlichkeit",
    "Fernweh",
    "anfangen",
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def get_db_path() -> Path:
    custom = os.environ.get("DEUTSCH_APP_DB")
    if custom:
        p = Path(custom)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DEFAULT_DB_PATH


def get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    path = db_path or get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    # DELETE journal mode avoids -wal/-shm sidecar files on iCloud Drive
    conn.execute("PRAGMA journal_mode=DELETE;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db(db_path: Optional[Path] = None) -> None:
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS words (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                word TEXT NOT NULL,
                article TEXT DEFAULT '',
                plural TEXT DEFAULT '',
                part_of_speech TEXT DEFAULT '',
                ipa TEXT DEFAULT '',
                level TEXT DEFAULT 'A1',
                meaning_vi TEXT NOT NULL,
                meaning_en TEXT DEFAULT '',
                breakdown TEXT DEFAULT '',
                examples_json TEXT DEFAULT '[]',
                mnemonic TEXT DEFAULT '',
                image_url TEXT DEFAULT '',
                images_json TEXT DEFAULT '[]',
                video_url TEXT DEFAULT '',
                native_audio_url TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                mastery INTEGER DEFAULT 0,
                times_reviewed INTEGER DEFAULT 0,
                times_correct INTEGER DEFAULT 0,
                next_review_at TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS quiz_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mode TEXT NOT NULL,
                total_questions INTEGER NOT NULL,
                correct_answers INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS stories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title_de TEXT NOT NULL,
                title_vi TEXT NOT NULL,
                topic TEXT DEFAULT 'alltag',
                level TEXT DEFAULT 'A1',
                word_ids_json TEXT DEFAULT '[]',
                target_words_json TEXT DEFAULT '[]',
                paragraphs_json TEXT DEFAULT '[]',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )

        for col_sql in (
            "ALTER TABLE stories ADD COLUMN source_name TEXT DEFAULT ''",
            "ALTER TABLE stories ADD COLUMN source_url TEXT DEFAULT ''",
        ):
            try:
                conn.execute(col_sql)
            except sqlite3.OperationalError:
                pass

        # Seed starter words only once when DB has not been seeded yet
        seeded = conn.execute(
            "SELECT value FROM settings WHERE key = 'seeded'"
        ).fetchone()
        count_row = conn.execute("SELECT COUNT(*) AS cnt FROM words").fetchone()
        if not seeded and (count_row["cnt"] == 0):
            for word_name in STARTER_WORDS:
                entry = find_curated_word(word_name)
                if entry:
                    _insert_word_row(conn, entry)
            conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES ('seeded', '1')"
            )
        conn.commit()


def _safe_json_loads(raw: Optional[str], default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return default


def _row_to_word(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "word": row["word"],
        "article": row["article"] or "",
        "plural": row["plural"] or "",
        "part_of_speech": row["part_of_speech"] or "",
        "ipa": row["ipa"] or "",
        "level": row["level"] or "A1",
        "meaning_vi": row["meaning_vi"],
        "meaning_en": row["meaning_en"] or "",
        "breakdown": row["breakdown"] or "",
        "examples": _safe_json_loads(row["examples_json"], []),
        "mnemonic": row["mnemonic"] or "",
        "image_url": row["image_url"] or "",
        "images": _safe_json_loads(row["images_json"], []),
        "video_url": row["video_url"] or "",
        "native_audio_url": row["native_audio_url"] or "",
        "notes": row["notes"] or "",
        "mastery": int(row["mastery"] or 0),
        "times_reviewed": int(row["times_reviewed"] or 0),
        "times_correct": int(row["times_correct"] or 0),
        "next_review_at": row["next_review_at"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _insert_word_row(conn: sqlite3.Connection, data: Dict[str, Any]) -> int:
    now = _now_iso()
    examples = data.get("examples", [])
    images = data.get("images", [])
    image_url = data.get("image_url") or (images[0] if images else "")
    cur = conn.execute(
        """
        INSERT INTO words (
            word, article, plural, part_of_speech, ipa, level,
            meaning_vi, meaning_en, breakdown, examples_json, mnemonic,
            image_url, images_json, video_url, native_audio_url, notes,
            mastery, times_reviewed, times_correct, next_review_at,
            created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            str(data.get("word", "")).strip(),
            str(data.get("article", "")).strip(),
            str(data.get("plural", "")).strip(),
            str(data.get("part_of_speech", "")).strip(),
            str(data.get("ipa", "")).strip(),
            str(data.get("level", "A1")).strip() or "A1",
            str(data.get("meaning_vi", "")).strip(),
            str(data.get("meaning_en", "")).strip(),
            str(data.get("breakdown", "")).strip(),
            json.dumps(examples, ensure_ascii=False),
            str(data.get("mnemonic", "")).strip(),
            str(image_url).strip(),
            json.dumps(images, ensure_ascii=False),
            str(data.get("video_url", "")).strip(),
            str(data.get("native_audio_url", "")).strip(),
            str(data.get("notes", "")).strip(),
            int(data.get("mastery", 0) or 0),
            int(data.get("times_reviewed", 0) or 0),
            int(data.get("times_correct", 0) or 0),
            data.get("next_review_at") or now,
            now,
            now,
        ),
    )
    return int(cur.lastrowid)


def list_words(
    search: str = "",
    article: str = "",
    need_review: bool = False,
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        clauses: List[str] = []
        params: List[Any] = []
        if search.strip():
            like = f"%{search.strip()}%"
            clauses.append(
                "(LOWER(word) LIKE LOWER(?) OR LOWER(meaning_vi) LIKE LOWER(?) OR LOWER(mnemonic) LIKE LOWER(?))"
            )
            params.extend([like, like, like])
        if article == "other":
            clauses.append("(article IS NULL OR article = '' OR article NOT IN ('der', 'die', 'das'))")
        elif article in ("der", "die", "das"):
            clauses.append("LOWER(article) = ?")
            params.append(article)
        if need_review:
            clauses.append("mastery < 3")

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = conn.execute(
            f"SELECT * FROM words {where} ORDER BY datetime(created_at) DESC, id DESC",
            params,
        ).fetchall()
        return [_row_to_word(r) for r in rows]


def get_word(word_id: int, db_path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM words WHERE id = ?", (word_id,)).fetchone()
        return _row_to_word(row) if row else None


def find_saved_word(word_text: str, article: str = "", db_path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM words WHERE LOWER(word) = LOWER(?) AND LOWER(COALESCE(article,'')) = LOWER(?)",
            (word_text.strip(), article.strip()),
        ).fetchone()
        if not row:
            row = conn.execute(
                "SELECT * FROM words WHERE LOWER(word) = LOWER(?)",
                (word_text.strip(),),
            ).fetchone()
        return _row_to_word(row) if row else None


def save_word(data: Dict[str, Any], db_path: Optional[Path] = None) -> Dict[str, Any]:
    word_text = str(data.get("word", "")).strip()
    if not word_text:
        raise ValueError("Thiếu từ tiếng Đức")
    meaning_vi = str(data.get("meaning_vi", "")).strip()
    if not meaning_vi:
        raise ValueError("Thiếu nghĩa tiếng Việt")

    article = str(data.get("article", "")).strip()
    with get_connection(db_path) as conn:
        existing = None
        if data.get("id"):
            existing = conn.execute(
                "SELECT * FROM words WHERE id = ?", (int(data["id"]),)
            ).fetchone()
        if not existing:
            existing = conn.execute(
                "SELECT * FROM words WHERE LOWER(word) = LOWER(?) AND LOWER(COALESCE(article,'')) = LOWER(?)",
                (word_text, article),
            ).fetchone()
        if not existing and not article:
            existing = conn.execute(
                "SELECT * FROM words WHERE LOWER(word) = LOWER(?)", (word_text,)
            ).fetchone()

        if existing:
            word_id = int(existing["id"])
            updated = _update_word_conn(conn, word_id, data)
            conn.commit()
            return updated

        new_id = _insert_word_row(conn, data)
        conn.commit()
        row = conn.execute("SELECT * FROM words WHERE id = ?", (new_id,)).fetchone()
        return _row_to_word(row)


def _update_word_conn(
    conn: sqlite3.Connection, word_id: int, data: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    existing = conn.execute("SELECT * FROM words WHERE id = ?", (word_id,)).fetchone()
    if not existing:
        return None
    cur_data = _row_to_word(existing)
    now = _now_iso()

    fields = {
        "word": data.get("word", cur_data["word"]),
        "article": data.get("article", cur_data["article"]),
        "plural": data.get("plural", cur_data["plural"]),
        "part_of_speech": data.get("part_of_speech", cur_data["part_of_speech"]),
        "ipa": data.get("ipa", cur_data["ipa"]),
        "level": data.get("level", cur_data["level"]),
        "meaning_vi": data.get("meaning_vi", cur_data["meaning_vi"]),
        "meaning_en": data.get("meaning_en", cur_data["meaning_en"]),
        "breakdown": data.get("breakdown", cur_data["breakdown"]),
        "examples_json": json.dumps(
            data.get("examples", cur_data["examples"]), ensure_ascii=False
        ),
        "mnemonic": data.get("mnemonic", cur_data["mnemonic"]),
        "image_url": data.get("image_url", cur_data["image_url"]),
        "images_json": json.dumps(
            data.get("images", cur_data["images"]), ensure_ascii=False
        ),
        "video_url": data.get("video_url", cur_data["video_url"]),
        "native_audio_url": data.get("native_audio_url", cur_data["native_audio_url"]),
        "notes": data.get("notes", cur_data["notes"]),
        "updated_at": now,
    }

    conn.execute(
        """
        UPDATE words SET
            word = ?, article = ?, plural = ?, part_of_speech = ?, ipa = ?, level = ?,
            meaning_vi = ?, meaning_en = ?, breakdown = ?, examples_json = ?, mnemonic = ?,
            image_url = ?, images_json = ?, video_url = ?, native_audio_url = ?, notes = ?,
            updated_at = ?
        WHERE id = ?
        """,
        (
            str(fields["word"]).strip(),
            str(fields["article"]).strip(),
            str(fields["plural"]).strip(),
            str(fields["part_of_speech"]).strip(),
            str(fields["ipa"]).strip(),
            str(fields["level"]).strip() or "A1",
            str(fields["meaning_vi"]).strip(),
            str(fields["meaning_en"]).strip(),
            str(fields["breakdown"]).strip(),
            fields["examples_json"],
            str(fields["mnemonic"]).strip(),
            str(fields["image_url"]).strip(),
            fields["images_json"],
            str(fields["video_url"]).strip(),
            str(fields["native_audio_url"]).strip(),
            str(fields["notes"]).strip(),
            now,
            word_id,
        ),
    )
    row = conn.execute("SELECT * FROM words WHERE id = ?", (word_id,)).fetchone()
    return _row_to_word(row)


def update_word(
    word_id: int, data: Dict[str, Any], db_path: Optional[Path] = None
) -> Optional[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        result = _update_word_conn(conn, word_id, data)
        conn.commit()
        return result


def delete_word(word_id: int, db_path: Optional[Path] = None) -> bool:
    with get_connection(db_path) as conn:
        cur = conn.execute("DELETE FROM words WHERE id = ?", (word_id,))
        conn.commit()
        return cur.rowcount > 0


def record_quiz_session(
    mode: str,
    results: List[Dict[str, Any]],
    level: str = "B1-B2",
    db_path: Optional[Path] = None,
) -> Dict[str, Any]:
    total = len(results)
    correct = sum(1 for r in results if r.get("correct"))
    accuracy = round((correct / total) * 100) if total else 0
    now_dt = datetime.now(timezone.utc).replace(microsecond=0)
    now = now_dt.isoformat()
    norm_level = level if level in ("B1-B2", "B2-C1") else "B1-B2"
    leveled_up = False
    next_level = norm_level

    with get_connection(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO quiz_sessions (mode, total_questions, correct_answers, created_at) VALUES (?, ?, ?, ?)",
            (mode, total, correct, now),
        )
        session_id = int(cur.lastrowid)

        for item in results:
            word_id = item.get("word_id")
            if not word_id:
                continue
            row = conn.execute(
                "SELECT mastery, times_reviewed, times_correct FROM words WHERE id = ?",
                (int(word_id),),
            ).fetchone()
            if not row:
                continue
            mastery = int(row["mastery"] or 0)
            reviewed = int(row["times_reviewed"] or 0) + 1
            times_ok = int(row["times_correct"] or 0)
            if item.get("correct"):
                mastery = min(5, mastery + 1)
                times_ok += 1
                days = [1, 2, 4, 7, 14, 30][mastery]
            else:
                mastery = max(0, mastery - 1)
                days = 0
            next_review = (now_dt + timedelta(days=days)).isoformat()
            conn.execute(
                """
                UPDATE words
                SET mastery = ?, times_reviewed = ?, times_correct = ?, next_review_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (mastery, reviewed, times_ok, next_review, now, int(word_id)),
            )

        if norm_level == "B1-B2" and accuracy >= 70 and total >= 3:
            leveled_up = True
            next_level = "B2-C1"
            conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES ('quiz_level', 'B2-C1')"
            )
            conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES ('b2c1_unlocked', '1')"
            )

        conn.commit()
    return {
        "session_id": session_id,
        "mode": mode,
        "level": norm_level,
        "total_questions": total,
        "correct_answers": correct,
        "accuracy": accuracy,
        "leveled_up": leveled_up,
        "next_level": next_level,
    }


def save_story(story: Dict[str, Any], db_path: Optional[Path] = None) -> Dict[str, Any]:
    now = _now_iso()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO stories (
                title_de, title_vi, topic, level, word_ids_json,
                target_words_json, paragraphs_json, created_at, source_name, source_url
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                story["title_de"],
                story["title_vi"],
                story.get("topic", "alltag"),
                story.get("level", "A1"),
                json.dumps(story.get("word_ids", []), ensure_ascii=False),
                json.dumps(story.get("target_words", []), ensure_ascii=False),
                json.dumps(story.get("paragraphs", []), ensure_ascii=False),
                now,
                str(story.get("source_name", "")),
                str(story.get("source_url", "")),
            ),
        )
        story_id = int(cur.lastrowid)
        conn.commit()
        row = conn.execute("SELECT * FROM stories WHERE id = ?", (story_id,)).fetchone()
        return _row_to_story(row)


def _row_to_story(row: sqlite3.Row) -> Dict[str, Any]:
    keys = row.keys()
    return {
        "id": row["id"],
        "title_de": row["title_de"],
        "title_vi": row["title_vi"],
        "topic": row["topic"],
        "level": row["level"],
        "source_name": row["source_name"] if "source_name" in keys else "",
        "source_url": row["source_url"] if "source_url" in keys else "",
        "word_ids": _safe_json_loads(row["word_ids_json"], []),
        "target_words": _safe_json_loads(row["target_words_json"], []),
        "paragraphs": _safe_json_loads(row["paragraphs_json"], []),
        "created_at": row["created_at"],
    }


def list_stories(db_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM stories ORDER BY datetime(created_at) DESC, id DESC"
        ).fetchall()
        return [_row_to_story(r) for r in rows]


def delete_story(story_id: int, db_path: Optional[Path] = None) -> bool:
    with get_connection(db_path) as conn:
        cur = conn.execute("DELETE FROM stories WHERE id = ?", (story_id,))
        conn.commit()
        return cur.rowcount > 0


def get_stats(db_path: Optional[Path] = None) -> Dict[str, Any]:
    with get_connection(db_path) as conn:
        total_words = conn.execute("SELECT COUNT(*) FROM words").fetchone()[0]
        mastered_words = conn.execute(
            "SELECT COUNT(*) FROM words WHERE mastery >= 4"
        ).fetchone()[0]
        need_review = conn.execute(
            "SELECT COUNT(*) FROM words WHERE mastery < 3"
        ).fetchone()[0]
        quiz_rows = conn.execute(
            "SELECT total_questions, correct_answers FROM quiz_sessions"
        ).fetchall()
        total_q = sum(int(r["total_questions"] or 0) for r in quiz_rows)
        total_ok = sum(int(r["correct_answers"] or 0) for r in quiz_rows)
        avg_accuracy = round((total_ok / total_q) * 100) if total_q else 0
        total_stories = conn.execute("SELECT COUNT(*) FROM stories").fetchone()[0]

        return {
            "total_words": int(total_words),
            "mastered_words": int(mastered_words),
            "need_review": int(need_review),
            "quiz_sessions": len(quiz_rows),
            "avg_accuracy": avg_accuracy,
            "total_stories": int(total_stories),
        }


def get_settings(include_secret: bool = False, db_path: Optional[Path] = None) -> Dict[str, Any]:
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
        raw = {r["key"]: r["value"] for r in rows}

    api_key = raw.get("gemini_api_key", "")
    masked = ""
    if api_key:
        masked = api_key[:4] + "••••" + api_key[-4:] if len(api_key) > 8 else "••••"

    result: Dict[str, Any] = {
        "has_gemini_key": bool(api_key),
        "gemini_api_key_masked": masked,
        "tts_speed": float(raw.get("tts_speed", "0.95") or 0.95),
        "tts_voice": raw.get("tts_voice", ""),
        "quiz_level": raw.get("quiz_level", "B1-B2") if raw.get("quiz_level") in ("B1-B2", "B2-C1") else "B1-B2",
        "b2c1_unlocked": raw.get("b2c1_unlocked", "0") == "1",
    }
    if include_secret:
        result["gemini_api_key"] = api_key
    return result


def set_settings(payload: Dict[str, Any], db_path: Optional[Path] = None) -> Dict[str, Any]:
    with get_connection(db_path) as conn:
        if "gemini_api_key" in payload:
            key_val = str(payload["gemini_api_key"] or "").strip()
            # Keep existing key if frontend sent the masked placeholder unchanged
            if "••••" not in key_val:
                conn.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES ('gemini_api_key', ?)",
                    (key_val,),
                )
        if "tts_speed" in payload:
            try:
                spd = max(0.5, min(1.5, float(payload["tts_speed"])))
            except (TypeError, ValueError):
                spd = 0.95
            conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES ('tts_speed', ?)",
                (str(spd),),
            )
        if "tts_voice" in payload:
            conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES ('tts_voice', ?)",
                (str(payload["tts_voice"] or ""),),
            )
        if "quiz_level" in payload and payload["quiz_level"] in ("B1-B2", "B2-C1"):
            conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES ('quiz_level', ?)",
                (str(payload["quiz_level"]),),
            )
        conn.commit()
    return get_settings(include_secret=False, db_path=db_path)


def export_words(db_path: Optional[Path] = None) -> Dict[str, Any]:
    return {
        "app": "DeutschStudio",
        "exported_at": _now_iso(),
        "words": list_words(db_path=db_path),
        "stories": list_stories(db_path=db_path),
    }


def import_words(
    words_list: List[Dict[str, Any]], db_path: Optional[Path] = None
) -> Dict[str, int]:
    added = 0
    updated = 0
    for item in words_list:
        if not isinstance(item, dict) or not item.get("word") or not item.get("meaning_vi"):
            continue
        existing = find_saved_word(
            str(item.get("word", "")), str(item.get("article", "")), db_path=db_path
        )
        save_word(item, db_path=db_path)
        if existing:
            updated += 1
        else:
            added += 1
    return {"added": added, "updated": updated}


def seed_bonus_pack(limit: int = 12, db_path: Optional[Path] = None) -> Dict[str, int]:
    from dictionary_data import CURATED_DICTIONARY

    added = 0
    for entry in CURATED_DICTIONARY:
        if added >= limit:
            break
        existing = find_saved_word(entry["word"], entry.get("article", ""), db_path=db_path)
        if not existing:
            save_word(entry, db_path=db_path)
            added += 1
    return {"added": added}
