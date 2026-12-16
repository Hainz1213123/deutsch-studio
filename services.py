"""Core lookup, media, quiz, and story synthesis services for DeutschStudio."""

from __future__ import annotations

import concurrent.futures
import difflib
import html as html_lib
import json
import os
import random
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional, Set, Tuple

from dictionary_data import (
    CURATED_DICTIONARY,
    _strip_diacritics_simple,
    find_curated_word,
    strip_article,
    suggest_curated_words,
)

USER_AGENT = "DeutschStudio/1.0 (Local German Learning App)"
HTTP_TIMEOUT = 3.5


def _build_ssl_context() -> Tuple[ssl.SSLContext, str]:
    """Build an SSL context that works on macOS Python.org builds without certifi."""
    default_paths = ssl.get_default_verify_paths()
    if default_paths.cafile and os.path.exists(default_paths.cafile):
        return ssl.create_default_context(), default_paths.cafile
    for candidate in (
        os.environ.get("SSL_CERT_FILE", ""),
        "/etc/ssl/cert.pem",
        "/private/etc/ssl/cert.pem",
        "/etc/ssl/certs/ca-certificates.crt",
        "/etc/pki/tls/certs/ca-bundle.crt",
    ):
        if candidate and os.path.exists(candidate):
            return ssl.create_default_context(cafile=candidate), candidate
    return ssl.create_default_context(), "default"


SSL_CONTEXT, SSL_CA_SOURCE = _build_ssl_context()

# Suffix rules for German noun gender detection
GENDER_SUFFIX_RULES: List[Tuple[Tuple[str, ...], str, str]] = [
    (
        ("ung", "heit", "keit", "schaft", "tion", "sion", "tät", "ik", "ei", "thek", "anz", "enz", "ur"),
        "die",
        "Hầu hết danh từ kết thúc bằng hậu tố này mang giống cái 'die'.",
    ),
    (
        ("chen", "lein", "ment", "um", "tum", "zeug"),
        "das",
        "Danh từ kết thúc bằng hậu tố này thường mang giống trung 'das'.",
    ),
    (
        ("ling", "ismus", "or", "ig", "ich", "er"),
        "der",
        "Danh từ kết thúc bằng hậu tố này thường mang giống đực 'der' (trừ vài ngoại lệ như das Wetter, das Fenster).",
    ),
]

SEPARABLE_PREFIXES: Dict[str, str] = {
    "zusammen": "cùng nhau, hợp lại",
    "zurück": "quay lại, trở về",
    "weiter": "tiếp tục",
    "vorbei": "đi ngang qua",
    "heraus": "ra ngoài (hướng về phía người nói)",
    "herein": "vào trong (hướng về phía người nói)",
    "hinaus": "ra ngoài (xa người nói)",
    "nach": "theo sau, lặp lại, kiểm tra",
    "auf": "mở ra, hướng lên, hoàn toàn",
    "aus": "ra ngoài, hoàn tất",
    "ein": "vào trong, bắt đầu",
    "an": "vào, hướng tới, bật lên",
    "ab": "rời đi, giảm xuống, tắt",
    "mit": "cùng với",
    "vor": "trước, chuẩn bị trước",
    "bei": "bên cạnh, tham gia",
    "los": "bắt đầu, rời ra",
    "um": "xung quanh, thay đổi",
}

INSEPARABLE_PREFIXES: Dict[str, str] = {
    "ver": "biến đổi, hoàn toàn hoặc sai lệch (KHÔNG tách, quá khứ không có ge-)",
    "be": "tác động lên đối tượng (KHÔNG tách, quá khứ không có ge-)",
    "ent": "tách ra, loại bỏ, bắt đầu (KHÔNG tách, quá khứ không có ge-)",
    "emp": "tiếp nhận, cảm nhận (KHÔNG tách, quá khứ không có ge-)",
    "er": "đạt được kết quả, hoàn thành (KHÔNG tách, quá khứ không có ge-)",
    "zer": "làm vỡ, tan rã (KHÔNG tách, quá khứ không có ge-)",
    "miss": "sai, thất bại (KHÔNG tách, quá khứ không có ge-)",
}

COMPOUND_ROOTS: Dict[str, Tuple[str, str]] = {
    "krankenhaus": ("bệnh viện", "das"),
    "haus": ("ngôi nhà", "das"),
    "zeit": ("thời gian", "die"),
    "welt": ("thế giới", "die"),
    "weg": ("con đường", "der"),
    "arbeit": ("công việc", "die"),
    "buch": ("quyển sách", "das"),
    "hand": ("bàn tay", "die"),
    "kopf": ("cái đầu", "der"),
    "tag": ("ban ngày, ngày", "der"),
    "wasser": ("nước", "das"),
    "schule": ("trường học", "die"),
    "zimmer": ("căn phòng", "das"),
    "platz": ("quảng trường, chỗ", "der"),
    "bahn": ("tàu, đường sắt", "die"),
    "wort": ("từ ngữ", "das"),
    "kraft": ("sức mạnh, năng lượng", "die"),
    "licht": ("ánh sáng", "das"),
    "land": ("đất nước, vùng đất", "das"),
    "stadt": ("thành phố", "die"),
    "freund": ("người bạn", "der"),
    "liebe": ("tình yêu", "die"),
    "angst": ("nỗi sợ", "die"),
    "glück": ("hạnh phúc, may mắn", "das"),
    "geld": ("tiền bạc", "das"),
    "spiel": ("trò chơi", "das"),
    "musik": ("âm nhạc", "die"),
    "essen": ("đồ ăn, việc ăn", "das"),
    "fahrt": ("chuyến đi", "die"),
    "reise": ("chuyến du lịch", "die"),
    "kunst": ("nghệ thuật", "die"),
    "leben": ("cuộc sống", "das"),
    "mensch": ("con người", "der"),
    "tier": ("động vật", "das"),
    "baum": ("cái cây", "der"),
    "blume": ("bông hoa", "die"),
    "sonne": ("mặt trời", "die"),
    "nacht": ("ban đêm", "die"),
    "himmel": ("bầu trời", "der"),
    "schuh": ("chiếc giày", "der"),
    "zeug": ("đồ vật, dụng cụ", "das"),
    "tisch": ("cái bàn", "der"),
    "stuhl": ("cái ghế", "der"),
    "arzt": ("bác sĩ", "der"),
    "kind": ("đứa trẻ", "das"),
    "mutter": ("người mẹ", "die"),
    "vater": ("người cha", "der"),
    "sprache": ("ngôn ngữ", "die"),
    "krank": ("ốm, bệnh", ""),
    "fern": ("xa xôi", ""),
    "weh": ("nỗi đau, nỗi nhớ", "das"),
    "schlaf": ("giấc ngủ", "der"),
    "traum": ("giấc mơ", "der"),
    "feuer": ("ngọn lửa", "das"),
    "wind": ("ngọn gió", "der"),
    "schein": ("ánh sáng, giấy tờ", "der"),
    "wörter": ("các từ ngữ", ""),
    "jahr": ("năm", "das"),
    "uhr": ("đồng hồ, giờ", "die"),
    "brot": ("bánh mì", "das"),
    "kaffee": ("cà phê", "der"),
    "garten": ("khu vườn", "der"),
    "fenster": ("cửa sổ", "das"),
    "tür": ("cánh cửa", "die"),
    "straße": ("con đường phố", "die"),
    "meer": ("biển", "das"),
    "berg": ("ngọn núi", "der"),
    "wald": ("khu rừng", "der"),
    "löwe": ("con sư tử", "der"),
    "hund": ("con chó", "der"),
    "katze": ("con mèo", "die"),
    "vogel": ("con chim", "der"),
    "apfel": ("quả táo", "der"),
    "auto": ("xe ô tô", "das"),
    "mond": ("mặt trăng", "der"),
    "stern": ("ngôi sao", "der"),
    "fisch": ("con cá", "der"),
    "pferd": ("con ngựa", "das"),
    "bär": ("con gấu", "der"),
}


def _http_get_json(url: str, timeout: float = HTTP_TIMEOUT) -> Optional[Any]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=SSL_CONTEXT) as resp:
            if resp.status != 200:
                return None
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError, ValueError):
        return None


def _http_post_json(
    url: str, payload: Dict[str, Any], timeout: float = 12.0
) -> Optional[Any]:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "User-Agent": USER_AGENT,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=SSL_CONTEXT) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError, ValueError):
        return None


def _extract_json_block(text: str) -> Optional[Dict[str, Any]]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except ValueError:
        match = re.search(r"\{[\s\S]*\}", cleaned)
        if match:
            try:
                return json.loads(match.group(0))
            except ValueError:
                return None
        return None


def _gemini_generate(prompt: str, api_key: str) -> Optional[Dict[str, Any]]:
    if not api_key:
        return None
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.5-flash:generateContent?key={urllib.parse.quote(api_key)}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.6,
            "responseMimeType": "application/json",
        },
    }
    resp = _http_post_json(url, payload, timeout=12.0)
    if not resp:
        return None
    try:
        text = resp["candidates"][0]["content"]["parts"][0]["text"]
        return _extract_json_block(text)
    except (KeyError, IndexError, TypeError):
        return None


def _analyze_morphology(word: str, user_article: str = "") -> Dict[str, Any]:
    """Deterministic German word breakdown, gender guess, and mnemonic generator."""
    w_clean = word.strip()
    w_lower = w_clean.lower()
    is_capitalized = bool(w_clean) and w_clean[0].isupper()

    detected_article = user_article if user_article in ("der", "die", "das") else ""
    gender_reason = ""
    part_of_speech = "Từ vựng"
    breakdown_parts: List[str] = []
    tips: List[str] = []

    # Check noun suffix gender rules
    for suffixes, art, reason in GENDER_SUFFIX_RULES:
        for suf in suffixes:
            if w_lower.endswith(suf) and len(w_lower) > len(suf) + 2:
                if not detected_article:
                    detected_article = art
                gender_reason = f"Đuôi '-{suf}': {reason}"
                part_of_speech = "Danh từ"
                break
        if gender_reason:
            break

    # Check compound roots inside longer words
    matched_roots: List[Tuple[int, str, str, str]] = []
    for root, (meaning, root_art) in COMPOUND_ROOTS.items():
        idx = w_lower.find(root)
        if idx != -1 and len(root) >= 3 and w_lower != root:
            matched_roots.append((idx, root, meaning, root_art))

    # Keep non-overlapping roots sorted by position
    matched_roots.sort(key=lambda x: (x[0], -len(x[1])))
    chosen_roots: List[Tuple[int, str, str, str]] = []
    last_end = -1
    for idx, root, meaning, root_art in matched_roots:
        if idx >= last_end:
            chosen_roots.append((idx, root, meaning, root_art))
            last_end = idx + len(root)

    if chosen_roots:
        for _, root, meaning, _ in chosen_roots:
            breakdown_parts.append(f"{root} ({meaning})")
        # Last root often determines compound noun gender
        last_pos, last_root, last_meaning, last_art = chosen_roots[-1]
        if w_lower.endswith(last_root) and last_art:
            part_of_speech = "Danh từ"
            if not detected_article:
                detected_article = last_art
            tips.append(
                f"Từ ghép có thành phần cuối '{last_root}' ({last_meaning}) → giống đi theo từ cuối: '{last_art} {w_clean}'."
            )

    # Check verb patterns
    is_verb_shape = not is_capitalized and (w_lower.endswith("en") or w_lower.endswith("ern") or w_lower.endswith("eln"))
    if is_verb_shape:
        part_of_speech = "Động từ"
        detected_article = ""
        for pref, desc in sorted(SEPARABLE_PREFIXES.items(), key=lambda x: -len(x[0])):
            if w_lower.startswith(pref) and len(w_lower) > len(pref) + 3:
                stem = w_clean[len(pref):]
                part_of_speech = "Động từ (tách)"
                breakdown_parts.append(f"{pref}- ({desc}) + {stem}")
                tips.append(
                    f"Tiền tố tách '{pref}-': ở thì hiện tại sẽ tách ra cuối câu (ví dụ: 'Ich ... {pref}')."
                )
                break
        else:
            for pref, desc in sorted(INSEPARABLE_PREFIXES.items(), key=lambda x: -len(x[0])):
                if w_lower.startswith(pref) and len(w_lower) > len(pref) + 3:
                    stem = w_clean[len(pref):]
                    part_of_speech = "Động từ (không tách)"
                    breakdown_parts.append(f"{pref}- ({desc}) + {stem}")
                    tips.append(
                        f"Tiền tố không tách '{pref}-': luôn dính liền vào động từ và quá khứ phân từ KHÔNG thêm 'ge-'."
                    )
                    break

    if is_capitalized and part_of_speech == "Từ vựng":
        part_of_speech = "Danh từ"

    if gender_reason:
        tips.append(gender_reason)

    # Phonetic memory hook for special German letter combos
    phonetic_notes: List[str] = []
    if "sch" in w_lower:
        phonetic_notes.append("'sch' đọc như 'sh'")
    if "ei" in w_lower:
        phonetic_notes.append("'ei' đọc là 'ai'")
    if "ie" in w_lower:
        phonetic_notes.append("'ie' đọc là 'i' kéo dài")
    if "eu" in w_lower or "äu" in w_lower:
        phonetic_notes.append("'eu/äu' đọc là 'oi'")
    if any(ch in w_lower for ch in ("ä", "ö", "ü")):
        phonetic_notes.append("chú ý phát âm tròn môi/mở miệng ở nguyên âm umlaut (ä/ö/ü)")
    if phonetic_notes:
        tips.append("Mẹo phát âm: " + "; ".join(phonetic_notes) + ".")

    breakdown_str = " + ".join(breakdown_parts) if breakdown_parts else (
        "Danh từ viết hoa chữ cái đầu theo quy tắc tiếng Đức."
        if part_of_speech == "Danh từ"
        else "Ghi nhớ từ này cùng cụm câu ngắn để phản xạ nhanh."
    )
    if not tips:
        tips.append(
            f"Hãy gắn từ '{w_clean}' với một hình ảnh cụ thể trong đầu và đọc to 3 lần cùng câu ví dụ."
        )

    return {
        "article": detected_article,
        "part_of_speech": part_of_speech,
        "breakdown": breakdown_str,
        "mnemonic": " ".join(tips),
    }


def _fetch_mymemory(text: str, target_lang: str, source_lang: str = "de") -> str:
    url = (
        "https://api.mymemory.translated.net/get?q="
        + urllib.parse.quote(text)
        + f"&langpair={source_lang}|{target_lang}"
    )
    data = _http_get_json(url)
    if not data:
        return ""
    try:
        translated = data["responseData"]["translatedText"]
        if translated and translated.strip().lower() != text.strip().lower():
            return translated.strip()
    except (KeyError, TypeError):
        pass
    return ""


def _check_languagetool_de(word: str) -> Dict[str, Any]:
    """Validate German spelling via LanguageTool public API; graceful offline fallback."""
    url = "https://api.languagetool.org/v2/check"
    encoded = urllib.parse.urlencode({"text": word, "language": "de-DE"}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=encoded,
        headers={
            "User-Agent": USER_AGENT,
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT, context=SSL_CONTEXT) as resp:
            if resp.status != 200:
                return {"available": False, "is_error": False, "replacements": [], "capitalization_fix": ""}
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError, ValueError):
        return {"available": False, "is_error": False, "replacements": [], "capitalization_fix": ""}

    matches = data.get("matches", [])
    for m in matches:
        rule = m.get("rule", {})
        rule_id = str(rule.get("id", "")).upper()
        issue_type = str(rule.get("issueType", "")).lower()
        if (
            "MORFOLOGIK" in rule_id
            or "SPELLER" in rule_id
            or "TYPO" in rule_id
            or issue_type == "misspelling"
        ):
            repls = [
                r.get("value", "").strip()
                for r in m.get("replacements", [])
                if r.get("value", "").strip()
            ][:5]
            # If the only issue is capitalization (e.g., löwe -> Löwe), treat as valid German word
            cap_match = next((r for r in repls if r.lower() == word.strip().lower()), "")
            if cap_match:
                return {
                    "available": True,
                    "is_error": False,
                    "replacements": repls,
                    "capitalization_fix": cap_match,
                }
            return {"available": True, "is_error": True, "replacements": repls, "capitalization_fix": ""}
    return {"available": True, "is_error": False, "replacements": [], "capitalization_fix": ""}


def _clean_wikitext_sentence(raw: str) -> str:
    text = re.sub(r"<ref[^>]*>.*?</ref>", "", raw, flags=re.DOTALL)
    text = re.sub(r"<ref[^/]*/>", "", text)
    text = re.sub(r"\[\[[^\]|]+\|([^\]]+)\]\]", r"\1", text)
    text = re.sub(r"\[\[([^\]]+)\]\]", r"\1", text)
    text = re.sub(r"\{\{[^}]*\}\}", "", text)
    text = text.replace("'''", "").replace("''", "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _parse_de_wiktionary_wikitext(title: str, wikitext: str) -> Dict[str, Any]:
    """Parse German section of de.wiktionary wikitext for POS, gender, plural, IPA, translations, examples."""
    result: Dict[str, Any] = {
        "exists_de": False,
        "canonical_title": title,
        "ipa": "",
        "article": "",
        "plural": "",
        "part_of_speech": "",
        "meaning_vi": "",
        "meaning_en": "",
        "examples": [],
    }
    if not wikitext or "{{Sprache|Deutsch}}" not in wikitext:
        return result

    start_idx = wikitext.find("{{Sprache|Deutsch}}")
    section = wikitext[start_idx:]
    next_lang = re.search(r"\n==\s*[^=\n]+\(\{\{Sprache\|(?!Deutsch)[^}]+\}\}\)\s*==", section)
    if next_lang:
        section = section[:next_lang.start()]

    result["exists_de"] = True

    pos_map = {
        "Substantiv": "Danh từ",
        "Verb": "Động từ",
        "Adjektiv": "Tính từ",
        "Adverb": "Trạng từ",
        "Konjunktion": "Liên từ",
        "Präposition": "Giới từ",
        "Pronomen": "Đại từ",
        "Numerale": "Số từ",
        "Interjektion": "Thán từ",
    }
    wortart_match = re.search(r"===\s*\{\{Wortart\|([^|}]+)\|Deutsch\}\}([^\n=]*)", section)
    if wortart_match:
        raw_pos = wortart_match.group(1).strip()
        tail = wortart_match.group(2)
        result["part_of_speech"] = pos_map.get(raw_pos, raw_pos)
        if "{{m}}" in tail:
            result["article"] = "der"
        elif "{{f}}" in tail:
            result["article"] = "die"
        elif "{{n}}" in tail:
            result["article"] = "das"

    if not result["article"]:
        genus_match = re.search(r"\|Genus(?:\s*1)?\s*=\s*([mfn])\b", section)
        if genus_match:
            result["article"] = {"m": "der", "f": "die", "n": "das"}.get(genus_match.group(1), "")

    plural_match = re.search(r"\|Nominativ Plural(?:\s*1)?\s*=\s*([^\n|]+)", section)
    if plural_match:
        pl_raw = plural_match.group(1).strip()
        if pl_raw and pl_raw not in ("—", "-", "kein Plural"):
            result["plural"] = pl_raw if pl_raw.lower().startswith("die ") else f"die {pl_raw}"

    ipa_match = re.search(r"\{\{Lautschrift\|([^}|]+)", section)
    if ipa_match:
        result["ipa"] = "/" + ipa_match.group(1).strip() + "/"

    vi_matches = re.findall(r"\{\{Ü\|vi\|([^}|]+)", section)
    if vi_matches:
        dedup_vi = list(dict.fromkeys(m.strip() for m in vi_matches if m.strip()))
        result["meaning_vi"] = ", ".join(dedup_vi[:3])

    en_matches = re.findall(r"\{\{Ü\|en\|([^}|]+)", section)
    if en_matches:
        dedup_en = list(dict.fromkeys(m.strip() for m in en_matches if m.strip()))
        result["meaning_en"] = ", ".join(dedup_en[:3])

    ex_match = re.search(r"\{\{Beispiele\}\}\s*\n([\s\S]*?)(?:\n\{\{|\Z)", section)
    if ex_match:
        for line in ex_match.group(1).splitlines():
            if not line.strip().startswith(":"):
                continue
            if "Beispiele fehlen" in line:
                continue
            cleaned = re.sub(r"^:\[\d+[a-z]?\]\s*", "", line.strip())
            cleaned = _clean_wikitext_sentence(cleaned)
            if 8 <= len(cleaned) <= 180:
                result["examples"].append(cleaned)
                if len(result["examples"]) >= 2:
                    break

    return result


def _fetch_wiktionary_entry(word: str) -> Dict[str, Any]:
    """Check de.wiktionary.org for an actual German entry and extract structured metadata."""
    info: Dict[str, Any] = {
        "available": False,
        "exists_de": False,
        "canonical_title": "",
        "ipa": "",
        "article": "",
        "plural": "",
        "part_of_speech": "",
        "meaning_vi": "",
        "meaning_en": "",
        "examples": [],
    }
    candidates = [word]
    if word and word[0].islower():
        candidates.append(word[0].upper() + word[1:])
    elif word and word[0].isupper():
        candidates.append(word.lower())

    titles_param = "|".join(dict.fromkeys(candidates))
    url = (
        "https://de.wiktionary.org/w/api.php?"
        "action=query&prop=revisions&rvprop=content&rvslots=main&redirects=1"
        f"&titles={urllib.parse.quote(titles_param)}&format=json"
    )
    data = _http_get_json(url)
    if not data:
        return info
    info["available"] = True

    try:
        pages = data.get("query", {}).get("pages", {})
        for pid, page in pages.items():
            if str(pid) == "-1":
                continue
            revs = page.get("revisions", [])
            if not revs:
                continue
            slots = revs[0].get("slots", {})
            wikitext = slots.get("main", {}).get("*", "") or revs[0].get("*", "")
            title = page.get("title", "") or word
            parsed = _parse_de_wiktionary_wikitext(title, wikitext)
            if parsed.get("exists_de"):
                return {"available": True, **parsed}
    except Exception:
        pass
    return info


def _fetch_wiktionary_suggestions(word: str) -> List[str]:
    """Query de.wiktionary search suggestions for misspelled words."""
    url = (
        "https://de.wiktionary.org/w/api.php?"
        f"action=query&list=search&srsearch={urllib.parse.quote(word)}&srinfo=suggestion&srlimit=5&format=json"
    )
    data = _http_get_json(url)
    if not data:
        return []
    suggestions: List[str] = []
    try:
        query_obj = data.get("query", {})
        sug = query_obj.get("searchinfo", {}).get("suggestion", "")
        if sug and " " not in sug.strip():
            suggestions.append(sug.strip())
        for item in query_obj.get("search", []):
            title = str(item.get("title", "")).strip()
            if title and " " not in title and ":" not in title and title not in suggestions:
                suggestions.append(title)
    except Exception:
        pass
    return suggestions[:5]


def _check_dwds_exists(word: str) -> Optional[str]:
    """Verify whether word exists in DWDS (Digitales Wörterbuch der deutschen Sprache)."""
    candidates = [word]
    if word and word[0].islower():
        candidates.append(word[0].upper() + word[1:])
    for cand in dict.fromkeys(candidates):
        url = f"https://www.dwds.de/api/wb/snippet/?q={urllib.parse.quote(cand)}"
        data = _http_get_json(url)
        if not data or not isinstance(data, list):
            continue
        w_lower = cand.strip().lower()
        for item in data:
            if not isinstance(item, dict):
                continue
            lemma = str(item.get("lemma", "")).strip()
            if lemma and lemma.lower() == w_lower:
                return lemma
    return None


def _is_valid_offline_compound(word: str) -> bool:
    """Offline-only sanity check: true only if word is an exact root or decomposes cleanly into known German roots/affixes."""
    w = word.strip().lower()
    if not w or not re.fullmatch(r"[a-zäöüß-]+", w):
        return False
    if w in COMPOUND_ROOTS:
        return True

    # Try decomposing with known prefixes, linking letters, roots, and suffixes
    roots = sorted(COMPOUND_ROOTS.keys(), key=len, reverse=True)
    prefixes = sorted(
        list(SEPARABLE_PREFIXES.keys()) + list(INSEPARABLE_PREFIXES.keys()),
        key=len,
        reverse=True,
    )
    suffixes = ("ungen", "ung", "heiten", "heit", "keiten", "keit", "schaften", "schaft", "chen", "lein", "ling")
    linkers = ("", "s", "es", "n", "en")

    memo: Dict[int, bool] = {}

    def can_parse(pos: int, parts_used: int) -> bool:
        if pos == len(w):
            return parts_used >= 2 or (parts_used == 1 and w in COMPOUND_ROOTS)
        if pos in memo:
            return memo[pos]

        if pos == 0:
            for pref in prefixes:
                if w.startswith(pref) and can_parse(len(pref), parts_used + 1):
                    memo[pos] = True
                    return True

        for root in roots:
            if w.startswith(root, pos):
                end_pos = pos + len(root)
                for lnk in linkers:
                    if lnk and not w.startswith(lnk, end_pos):
                        continue
                    nxt = end_pos + len(lnk)
                    if can_parse(nxt, parts_used + 1):
                        memo[pos] = True
                        return True

        if parts_used >= 1:
            for suf in suffixes:
                if w.startswith(suf, pos) and pos + len(suf) == len(w):
                    memo[pos] = True
                    return True

        memo[pos] = False
        return False

    return can_parse(0, 0)


def _find_best_correction(
    bare: str, lt_res: Dict[str, Any], wiki_sugs: List[str]
) -> Tuple[Optional[str], List[str]]:
    """Collect and rank spelling corrections across LanguageTool, curated fuzzy match, Wiktionary, and heuristics."""
    candidates: List[str] = []

    for r in lt_res.get("replacements", []):
        if r and " " not in r and r.lower() != bare.lower():
            candidates.append(r)

    for w_sug, _ in suggest_curated_words(bare, max_results=5):
        if w_sug.lower() != bare.lower():
            candidates.append(w_sug)

    for ws in wiki_sugs:
        if ws and " " not in ws and ws.lower() != bare.lower():
            candidates.append(ws)

    # Heuristic German typo transforms (e.g. falschlichweise -> fälschlicherweise)
    heuristic_forms: List[str] = []
    if re.search(r"lichweise$", bare, flags=re.IGNORECASE):
        fixed = re.sub(r"lichweise$", "licherweise", bare, flags=re.IGNORECASE)
        heuristic_forms.append(fixed)
        # Also test first-stem umlaut shift a->ä, o->ö, u->ü
        for plain, uml in (("a", "ä"), ("o", "ö"), ("u", "ü")):
            idx = fixed.lower().find(plain)
            if idx != -1:
                heuristic_forms.append(fixed[:idx] + uml + fixed[idx + 1:])
    for hf in heuristic_forms:
        cur = find_curated_word(hf)
        if cur:
            candidates.append(cur["word"])
        else:
            wiki_hf = _fetch_wiktionary_entry(hf)
            if wiki_hf.get("exists_de"):
                candidates.append(wiki_hf.get("canonical_title") or hf)
            else:
                dwds_hf = _check_dwds_exists(hf)
                if dwds_hf:
                    candidates.append(dwds_hf)

    # Deduplicate case-insensitively and rank by similarity
    seen_lower = set()
    unique_cands: List[str] = []
    for c in candidates:
        cl = c.strip()
        if cl and cl.lower() not in seen_lower and cl.lower() != bare.lower():
            seen_lower.add(cl.lower())
            unique_cands.append(cl)

    q_simple = _strip_diacritics_simple(bare)
    q_typo = re.sub(r"lichweise$", "licherweise", q_simple)
    ranked: List[Tuple[str, float]] = []
    for c in unique_cands:
        c_simple = _strip_diacritics_simple(c)
        base_sim = max(
            difflib.SequenceMatcher(None, bare.lower(), c.lower()).ratio(),
            difflib.SequenceMatcher(None, q_simple, c_simple).ratio(),
            difflib.SequenceMatcher(None, q_typo, c_simple).ratio() * 0.99,
        )
        if base_sim >= 0.62:
            curated_bonus = 0.08 if find_curated_word(c) else 0.0
            ranked.append((c, base_sim + curated_bonus))

    ranked.sort(key=lambda x: x[1], reverse=True)
    if not ranked:
        return None, []
    best = ranked[0][0]
    others = [w for w, _ in ranked[1:5]]
    return best, others


def _build_fallback_examples(word: str, article: str, meaning_vi: str, pos: str) -> List[Dict[str, str]]:
    display_noun = f"{article} {word}".strip() if article else word
    if "Động từ" in pos:
        return [
            {
                "de": f"Ich möchte heute dieses Wort '{word}' im Gespräch benutzen.",
                "vi": f"Hôm nay tôi muốn dùng từ '{word}' ({meaning_vi}) trong hội thoại.",
            },
            {
                "de": f"Wir können das jeden Tag zusammen {word}.",
                "vi": f"Chúng ta có thể cùng nhau '{meaning_vi}' ({word}) mỗi ngày.",
            },
        ]
    if "Tính từ" in pos:
        return [
            {
                "de": f"Das finde ich heute wirklich sehr {word.lower()}.",
                "vi": f"Hôm nay tôi thấy điều đó thật sự rất {meaning_vi}.",
            },
            {
                "de": f"Ein {word.lower()}er Moment macht den Tag viel schöner.",
                "vi": f"Một khoảnh khắc {meaning_vi} khiến cả ngày trở nên tươi đẹp hơn.",
            },
        ]
    cap_noun = word[0].upper() + word[1:] if word else word
    art_phrase = f"{article} {cap_noun}".strip() if article else cap_noun
    return [
        {
            "de": f"Auf Deutsch sagt man '{art_phrase}', wenn man über {meaning_vi} spricht.",
            "vi": f"Trong tiếng Đức người ta nói '{art_phrase}' khi nhắc đến {meaning_vi}.",
        },
        {
            "de": f"Ich merke mir '{art_phrase}' mit einem klaren Bild im Kopf.",
            "vi": f"Tôi ghi nhớ từ '{art_phrase}' ({meaning_vi}) bằng một hình ảnh rõ ràng trong đầu.",
        },
    ]


def fetch_media(word: str, image_query: str = "") -> Dict[str, Any]:
    """Fetch related Wikimedia/Wikipedia images, native .ogg audio, and video resources."""
    _, bare = strip_article(word)
    search_term = (image_query or bare).strip()

    images: List[str] = []
    videos: List[Dict[str, str]] = []
    native_audio_url = ""

    # 1. Wikipedia REST summary thumbnails (English query first, then German word)
    for lang, term in [("en", search_term), ("de", bare)]:
        if len(images) >= 4 or not term:
            continue
        wiki_url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(term.replace(' ', '_'))}"
        data = _http_get_json(wiki_url)
        if data and isinstance(data, dict):
            thumb = data.get("thumbnail", {}).get("source")
            if thumb and thumb not in images and not thumb.lower().endswith(".svg"):
                images.append(thumb)

    # 2. Wikimedia Commons photo search
    if len(images) < 4 and search_term:
        commons_url = (
            "https://commons.wikimedia.org/w/api.php?"
            "action=query&generator=search&gsrnamespace=6&gsrlimit=8"
            f"&gsrsearch={urllib.parse.quote(search_term)}"
            "&prop=imageinfo&iiprop=url|mime&iiurlwidth=640&format=json"
        )
        cdata = _http_get_json(commons_url)
        if cdata and isinstance(cdata, dict):
            pages = cdata.get("query", {}).get("pages", {})
            for _, page in pages.items():
                infos = page.get("imageinfo", [])
                if not infos:
                    continue
                info = infos[0]
                mime = info.get("mime", "")
                url = info.get("thumburl") or info.get("url") or ""
                title_lower = page.get("title", "").lower()
                if (
                    mime in ("image/jpeg", "image/png", "image/webp")
                    and url
                    and "flag" not in title_lower
                    and "map" not in title_lower
                    and "icon" not in title_lower
                    and url not in images
                ):
                    images.append(url)
                    if len(images) >= 4:
                        break

    # 3. Native German pronunciation audio on Wikimedia Commons (File:De-<Word>.ogg)
    if bare:
        candidates = [bare, bare.capitalize(), bare.lower()]
        for cand in candidates:
            file_title = f"File:De-{cand}.ogg"
            audio_api = (
                "https://commons.wikimedia.org/w/api.php?"
                f"action=query&titles={urllib.parse.quote(file_title)}"
                "&prop=imageinfo&iiprop=url&format=json"
            )
            adata = _http_get_json(audio_api)
            if adata and isinstance(adata, dict):
                pages = adata.get("query", {}).get("pages", {})
                for pid, page in pages.items():
                    if pid != "-1" and page.get("imageinfo"):
                        native_audio_url = page["imageinfo"][0].get("url", "")
                        break
            if native_audio_url:
                break

    # 4. Wikimedia Commons short video clips (.webm) if any
    if bare:
        vid_api = (
            "https://commons.wikimedia.org/w/api.php?"
            "action=query&generator=search&gsrnamespace=6&gsrlimit=4"
            f"&gsrsearch={urllib.parse.quote(search_term + ' webm')}"
            "&prop=imageinfo&iiprop=url|mime&format=json"
        )
        vdata = _http_get_json(vid_api)
        if vdata and isinstance(vdata, dict):
            pages = vdata.get("query", {}).get("pages", {})
            for _, page in pages.items():
                infos = page.get("imageinfo", [])
                if infos and "video" in infos[0].get("mime", ""):
                    videos.append(
                        {
                            "title": page.get("title", "").replace("File:", ""),
                            "url": infos[0].get("url", ""),
                            "mime": infos[0].get("mime", "video/webm"),
                        }
                    )
                    if len(videos) >= 2:
                        break

    encoded_bare = urllib.parse.quote(bare)
    return {
        "images": images[:4],
        "native_audio_url": native_audio_url,
        "commons_videos": videos,
        "youglish_url": f"https://youglish.com/pronounce/{encoded_bare}/german",
        "youtube_search_url": f"https://www.youtube.com/results?search_query=Deutsch+{encoded_bare}+Beispiel+Aussprache",
        "dw_url": f"https://learngerman.dw.com/de/search?search={encoded_bare}",
    }


def _build_verified_analyzer_result(
    bare: str,
    user_art: str,
    wiki: Dict[str, Any],
    meaning_vi: str,
    meaning_en: str,
) -> Dict[str, Any]:
    """Construct complete result for a verified real German word."""
    morph = _analyze_morphology(bare, wiki.get("article") or user_art)
    pos = wiki.get("part_of_speech") or morph["part_of_speech"]
    article = wiki.get("article") or ("" if pos != "Danh từ" else morph["article"])

    lower_bare = bare.lower()
    if lower_bare in COMPOUND_ROOTS:
        root_vi, root_art = COMPOUND_ROOTS[lower_bare]
        if not meaning_vi:
            meaning_vi = root_vi
        if root_art and not article:
            article = root_art
        if root_art and pos == "Từ vựng":
            pos = "Danh từ"
    elif not meaning_vi and meaning_en:
        meaning_vi = meaning_en

    if article in ("der", "die", "das") and pos == "Từ vựng":
        pos = "Danh từ"

    canonical_word = wiki.get("canonical_title") or (
        bare[0].upper() + bare[1:] if pos == "Danh từ" and bare else bare
    )

    examples: List[Dict[str, str]] = []
    for ex_de in wiki.get("examples", [])[:2]:
        ex_vi = _fetch_mymemory(ex_de, "vi")
        examples.append({"de": ex_de, "vi": ex_vi or f"Ví dụ sử dụng '{canonical_word}'."})
    if not examples:
        examples = _build_fallback_examples(canonical_word, article, meaning_vi, pos)

    img_q = meaning_en if meaning_en else canonical_word
    media = fetch_media(canonical_word, img_q)

    return {
        "word": canonical_word,
        "article": article,
        "plural": wiki.get("plural", ""),
        "part_of_speech": pos,
        "ipa": wiki.get("ipa", ""),
        "level": "A2",
        "meaning_vi": meaning_vi,
        "meaning_en": meaning_en,
        "breakdown": morph["breakdown"],
        "examples": examples,
        "mnemonic": morph["mnemonic"],
        "image_query": img_q,
        "source": "smart_analyzer",
        "was_corrected": False,
        "original_query": bare,
        "suggestions": [],
        **media,
    }


def _resolve_valid_word_non_gemini(bare: str, user_art: str) -> Optional[Dict[str, Any]]:
    """Resolve a word via Curated Dictionary or strict live/offline verification. Returns None if unverified."""
    curated = find_curated_word(f"{user_art} {bare}".strip() if user_art else bare)
    if curated:
        media = fetch_media(curated["word"], curated.get("image_query", ""))
        return {
            **curated,
            "source": "curated",
            "was_corrected": False,
            "original_query": bare,
            "suggestions": [],
            **media,
        }

    wiki = _fetch_wiktionary_entry(bare)
    dwds_lemma = None if wiki.get("exists_de") else _check_dwds_exists(bare)
    lt_res = _check_languagetool_de(bare)

    is_verified_online = bool(
        wiki.get("exists_de")
        or dwds_lemma
        or (lt_res.get("available") and not lt_res.get("is_error"))
    )
    all_offline = (not wiki.get("available")) and (not lt_res.get("available")) and (dwds_lemma is None)
    top_curated_sugs = suggest_curated_words(bare, max_results=1) if all_offline else []
    likely_typo_offline = bool(top_curated_sugs and top_curated_sugs[0][1] >= 0.85 and bare.lower() not in COMPOUND_ROOTS)

    if is_verified_online or (all_offline and not likely_typo_offline and _is_valid_offline_compound(bare)):
        if dwds_lemma and not wiki.get("canonical_title"):
            wiki["canonical_title"] = dwds_lemma
        elif lt_res.get("capitalization_fix") and not wiki.get("canonical_title"):
            wiki["canonical_title"] = lt_res["capitalization_fix"]

        lookup_term = wiki.get("canonical_title") or bare
        meaning_en = wiki.get("meaning_en") or _fetch_mymemory(lookup_term, "en")
        meaning_vi = wiki.get("meaning_vi") or _fetch_mymemory(lookup_term, "vi")
        if not meaning_vi and wiki.get("article"):
            meaning_vi = _fetch_mymemory(f"{wiki['article']} {lookup_term}", "vi")
        if not meaning_vi and meaning_en:
            meaning_vi = _fetch_mymemory(meaning_en, "vi", source_lang="en")

        # If online & LT didn't catch it, still require either Wiktionary/DWDS or a real translation
        if is_verified_online and not (wiki.get("exists_de") or dwds_lemma or meaning_vi or meaning_en):
            return None
        if not meaning_vi and bare.lower() not in COMPOUND_ROOTS and not meaning_en:
            morph_hint = _analyze_morphology(bare, user_art)
            meaning_vi = morph_hint["breakdown"]
        return _build_verified_analyzer_result(bare, user_art, wiki, meaning_vi, meaning_en)

    return None


def lookup_word(query: str, settings: Dict[str, Any]) -> Dict[str, Any]:
    """Lookup a German word with strict validation, typo auto-correction, and gibberish rejection."""
    user_art, bare = strip_article(query)
    if not bare or not re.search(r"[A-Za-zÄÖÜäöüß]", bare):
        raise ValueError("Vui lòng nhập từ tiếng Đức hợp lệ cần tra.")

    api_key = settings.get("gemini_api_key", "") if settings else ""

    # Tier 1: Gemini AI when user configured an API key (with explicit spelling validation)
    if api_key:
        prompt = f"""Bạn là giáo viên tiếng Đức nghiêm túc và thân thiện dạy cho người Việt Nam.
Hãy kiểm tra từ người dùng nhập: "{query}".
QUY TẮC BẮT BUỘC:
1. Kiểm tra xem từ này có phải từ tiếng Đức có thật và đúng chính tả không.
2. Nếu từ viết SAI chính tả (ví dụ "falschlichweise" -> "fälschlicherweise", "Krankehaus" -> "Krankenhaus"), hãy tự động sửa thành từ ĐÚNG và đặt "was_corrected": true, "original_query": "{bare}", "is_valid": true.
3. Nếu chuỗi nhập vào là vô nghĩa hoặc KHÔNG tồn tại trong tiếng Đức (không sửa được hợp lý), trả về "is_valid": false và danh sách "suggestions" nếu có từ gần giống. KHÔNG BAO GIỜ bịa nghĩa cho từ không tồn tại.

Trả về ĐÚNG 1 JSON object hợp lệ (không thêm markdown):
{{
  "is_valid": true,
  "was_corrected": false,
  "original_query": "{bare}",
  "suggestions": [],
  "word": "từ chuẩn viết đúng chính tả (danh từ viết hoa chữ cái đầu, bỏ mạo từ)",
  "article": "der | die | das | (chuỗi rỗng nếu không phải danh từ)",
  "plural": "dạng số nhiều hoặc chia thì",
  "part_of_speech": "Danh từ | Động từ | Động từ (tách) | Tính từ | Trạng từ | Liên từ",
  "ipa": "/phiên âm IPA/",
  "level": "A1 | A2 | B1 | B2",
  "meaning_vi": "nghĩa tiếng Việt ngắn gọn, chuẩn xác",
  "meaning_en": "English meaning",
  "breakdown": "phân tích cấu tạo từ / gốc từ bằng tiếng Việt",
  "examples": [
    {{"de": "Câu ví dụ 1 tự nhiên, dễ nhớ", "vi": "Nghĩa tiếng Việt 1"}},
    {{"de": "Câu ví dụ 2 sinh động", "vi": "Nghĩa tiếng Việt 2"}}
  ],
  "mnemonic": "Mẹo ghi nhớ thú vị bằng tiếng Việt",
  "image_query": "2-3 từ khóa tiếng Anh mô tả hình ảnh minh họa rõ nhất"
}}"""
        ai_res = _gemini_generate(prompt, api_key)
        if ai_res is not None:
            if ai_res.get("is_valid") is False:
                return {
                    "not_found": True,
                    "original_query": bare,
                    "message": f"Từ '{bare}' không có trong từ điển tiếng Đức hoặc viết sai chính tả.",
                    "suggestions": (ai_res.get("suggestions") or [])[:5],
                }
            if ai_res.get("word") and ai_res.get("meaning_vi"):
                media = fetch_media(ai_res["word"], ai_res.get("image_query", ""))
                return {
                    "word": ai_res.get("word", bare),
                    "article": ai_res.get("article", user_art),
                    "plural": ai_res.get("plural", ""),
                    "part_of_speech": ai_res.get("part_of_speech", "Từ vựng"),
                    "ipa": ai_res.get("ipa", ""),
                    "level": ai_res.get("level", "A1"),
                    "meaning_vi": ai_res.get("meaning_vi", ""),
                    "meaning_en": ai_res.get("meaning_en", ""),
                    "breakdown": ai_res.get("breakdown", ""),
                    "examples": ai_res.get("examples", [])[:3],
                    "mnemonic": ai_res.get("mnemonic", ""),
                    "image_query": ai_res.get("image_query", bare),
                    "source": "gemini",
                    "was_corrected": bool(ai_res.get("was_corrected", False))
                    and ai_res.get("word", "").lower() != bare.lower(),
                    "original_query": bare,
                    "suggestions": (ai_res.get("suggestions") or [])[:4],
                    **media,
                }

    # Tier 2 & 3: Curated Dictionary or Verified Real Word
    resolved = _resolve_valid_word_non_gemini(bare, user_art)
    if resolved:
        return resolved

    # Not a valid German word -> attempt auto-correction
    lt_res = _check_languagetool_de(bare)
    wiki_sugs = _fetch_wiktionary_suggestions(bare)
    best_correction, alt_suggestions = _find_best_correction(bare, lt_res, wiki_sugs)

    if best_correction:
        corrected_res = _resolve_valid_word_non_gemini(best_correction, user_art)
        if corrected_res:
            corrected_res["was_corrected"] = True
            corrected_res["original_query"] = bare
            corrected_res["suggestions"] = alt_suggestions[:4]
            return corrected_res

    # Strictly reject unknown / gibberish input
    all_sugs = list(dict.fromkeys(([best_correction] if best_correction else []) + alt_suggestions + wiki_sugs))
    return {
        "not_found": True,
        "original_query": bare,
        "message": f"Từ '{bare}' không có trong từ điển tiếng Đức hoặc viết sai chính tả.",
        "suggestions": [s for s in all_sugs if s][:5],
    }


QUIZ_DIALOGUE_BANK: Dict[str, Dict[str, Dict[str, str]]] = {
    "krankenhaus": {
        "B1-B2": {
            "a": "Sag mal, wo muss ich gleich aussteigen, um zur Notaufnahme zu kommen?",
            "b": "Direkt an der nächsten Haltestelle, das Krankenhaus liegt gleich rechts hinter der Ampel.",
            "vi": "Này, lát nữa mình xuống trạm nào để vào phòng cấp cứu? / Ngay trạm tiếp theo đấy, bệnh viện nằm ngay bên phải sau đèn giao thông.",
            "art_s": "Gegenüber von _____ Krankenhaus befindet sich übrigens auch die Apotheke.",
            "art_ans": "dem",
            "art_note": "'gegenüber von' đi với Dativ; 'das Krankenhaus' chia Dativ thành 'dem Krankenhaus'.",
        },
        "B2-C1": {
            "a": "Hat sich dein Kollege nach der Operation eigentlich schon wieder gemeldet?",
            "b": "Ja, zum Glück! Er darf das Krankenhaus voraussichtlich schon übermorgen wieder verlassen.",
            "vi": "Đồng nghiệp của bạn sau ca mổ đã liên lạc lại chưa? / Rồi, may quá! Dự kiến ngày kia anh ấy đã được xuất viện rồi.",
            "art_s": "Ohne _____ Krankenhaus in unserer Nähe hätten wir heute ein echtes Problem gehabt.",
            "art_ans": "das",
            "art_note": "'ohne' luôn đi với Akkusativ; 'das Krankenhaus' giữ nguyên 'das'.",
        },
    },
    "schmetterling": {
        "B1-B2": {
            "a": "Schau mal dort drüben auf dem Balkon, was flattert denn da zwischen den Kräutern?",
            "b": "Ach, wie schön! Das ist ein riesiger Schmetterling, der wohl Nektar sucht.",
            "vi": "Nhìn kia ngoài ban công xem, cái gì đang bay rập rờn giữa đám rau thơm thế? / Ôi đẹp quá! Đó là một con bướm to đang tìm mật hoa đấy.",
            "art_s": "Hast du _____ Schmetterling auf meinem Rucksack überhaupt bemerkt?",
            "art_ans": "den",
            "art_note": "'bemerken' lấy tân ngữ Akkusativ; 'der Schmetterling' chuyển thành 'den Schmetterling'.",
        },
        "B2-C1": {
            "a": "Warum bleibst du mitten auf dem Weg stehen und zückst dein Handy?",
            "b": "Warte kurz, sonst verscheuche ich diesen seltenen Schmetterling auf dem Lavendel noch.",
            "vi": "Sao tự dưng bạn dừng giữa đường rút điện thoại ra thế? / Đợi xíu kẻo mình làm chú bướm quý trên khóm oải hương kia bay mất.",
            "art_s": "Seit wann interessierst du dich eigentlich für _____ Schmetterling da im Garten?",
            "art_ans": "den",
            "art_note": "Cụm 'sich interessieren für' luôn đi với Akkusativ, nên dùng 'den Schmetterling'.",
        },
    },
    "handschuh": {
        "B1-B2": {
            "a": "Mir frieren auf dem Fahrrad langsam die Finger ein, hast du noch Ersatz dabei?",
            "b": "Klar, in meiner Manteltasche müsste noch mindestens ein warmer Handschuh stecken.",
            "vi": "Đạp xe nãy giờ tay mình cóng cả rồi, bạn còn mang cái nào dự phòng không? / Có chứ, trong túi áo khoác mình chắc vẫn còn ít nhất một chiếc găng tay ấm.",
            "art_s": "Kannst du mir bitte _____ Handschuh dort auf der Bank kurz rüberreichen?",
            "art_ans": "den",
            "art_note": "'rüberreichen' đi với Akkusativ; 'der Handschuh' chia thành 'den Handschuh'.",
        },
        "B2-C1": {
            "a": "Wieso suchst du denn jetzt noch unter dem Autositz herum? Wir sind eh schon spät dran.",
            "b": "Ohne den zweiten Handschuh kann ich bei minus fünf Grad unmöglich losfahren.",
            "vi": "Sao giờ bạn còn lục dưới gầm ghế ô tô thế, tụi mình trễ rồi đấy? / Thiếu chiếc găng tay còn lại thì trời âm năm độ mình không thể chạy xe được.",
            "art_s": "Mit _____ Handschuh aus Wolle lassen sich die kalten Griffe deutlich besser aushalten.",
            "art_ans": "dem",
            "art_note": "'mit' luôn đi với Dativ; 'der Handschuh' chia thành 'dem Handschuh'.",
        },
    },
    "gemütlichkeit": {
        "B1-B2": {
            "a": "Warum gehst du im Herbst eigentlich so ungern in große Einkaufszentren?",
            "b": "Mir fehlt dort einfach die entspannte Gemütlichkeit, die man in kleinen Läden sofort spürt.",
            "vi": "Sao mùa thu bạn ngại vào các trung tâm thương mại lớn thế? / Ở đó thiếu hẳn sự ấm cúng thư thái mà mình cảm nhận ngay ở các tiệm nhỏ.",
            "art_s": "Viele Gäste schätzen an diesem Viertel vor allem _____ Gemütlichkeit der alten Cafés.",
            "art_ans": "die",
            "art_note": "Mọi danh từ đuôi '-keit' là giống cái 'die', Akkusativ giữ nguyên 'die Gemütlichkeit'.",
        },
        "B2-C1": {
            "a": "Was macht für dich persönlich eigentlich einen richtig gelungenen Sonntagabend aus?",
            "b": "Gar nicht viel, Hauptsache eine ruhige Gemütlichkeit ohne Termine und ständige Nachrichten.",
            "vi": "Với riêng bạn, điều gì làm nên một tối Chủ nhật trọn vẹn? / Chẳng cần gì nhiều, cốt yếu là sự thư thái ấm áp không lịch hẹn và không tin nhắn liên hồi.",
            "art_s": "Nach dem stressigen Umzug sehnen wir uns alle nach _____ Gemütlichkeit unseres alten Wohnzimmers.",
            "art_ans": "der",
            "art_note": "'nach' đi với Dativ; 'die Gemütlichkeit' chuyển thành 'der Gemütlichkeit'.",
        },
    },
    "fernweh": {
        "B1-B2": {
            "a": "Du schaust dir schon seit zwanzig Minuten Flugverbindungen an, willst du wieder weg?",
            "b": "Ertappt! Sobald die Tage grauer werden, packt mich sofort das Fernweh.",
            "vi": "Bạn ngồi ngắm vé máy bay nãy giờ hai mươi phút rồi đấy, lại muốn đi đâu à? / Bị phát hiện rồi! Hễ trời xám xịt là cơn thèm đi xa lại trỗi dậy ngay.",
            "art_s": "Gegen _____ Fernweh hilft bei mir meistens nur ein spontaner Wochenendtrip.",
            "art_ans": "das",
            "art_note": "'gegen' luôn đi với Akkusativ; 'das Fernweh' giữ nguyên 'das'.",
        },
        "B2-C1": {
            "a": "Kaum bist du aus Lissabon zurück, planst du schon das nächste Ziel. Wirst du gar nicht müde?",
            "b": "Im Gegenteil, mit jeder Reise wächst mein Fernweh eher noch ein Stück weiter.",
            "vi": "Vừa từ Lisbon về bạn đã lên lịch điểm đến tiếp theo rồi, không thấy mệt à? / Ngược lại ấy chứ, sau mỗi chuyến đi nỗi khao khát phương xa của mình lại lớn thêm một chút.",
            "art_s": "Trotz _____ Fernweh bleibe ich dieses Jahr erst einmal beruflich hier in Hamburg.",
            "art_ans": "dem",
            "art_note": "Trong hội thoại hiện đại, 'trotz' thường đi với Dativ nên dùng 'dem Fernweh'.",
        },
    },
    "anfangen": {
        "B1-B2": {
            "a": "Meinst du, wir schaffen die Präsentation heute noch rechtzeitig vor Feierabend?",
            "b": "Wenn wir jetzt sofort damit anfangen, sind wir bis fünf Uhr locker durch.",
            "vi": "Bạn nghĩ hôm nay tụi mình có làm kịp bài thuyết trình trước giờ tan làm không? / Nếu bắt tay vào làm ngay bây giờ thì năm giờ là xong thoải mái.",
        },
        "B2-C1": {
            "a": "Hast du eigentlich eine Ahnung, womit wir bei diesem komplexen Bericht zuerst beginnen sollten?",
            "b": "Am besten skizzieren wir zuerst nur die grobe Struktur, bevor wir mit den genauen Zahlen anfangen.",
            "vi": "Bạn có ý tưởng nên bắt đầu báo cáo phức tạp này từ đâu trước không? / Tốt nhất mình phác thảo khung sườn trước khi bắt tay vào phần số liệu chi tiết.",
        },
    },
    "fälschlicherweise": {
        "B1-B2": {
            "a": "Warum stand auf meiner Rechnung denn plötzlich eine ganz andere Adresse?",
            "b": "Tut mir leid, das System hat Ihre Daten fälschlicherweise mit denen eines anderen Kunden verwechselt.",
            "vi": "Sao trên hóa đơn của tôi tự dưng lại ghi một địa chỉ khác hẳn thế? / Xin lỗi anh, hệ thống đã nhầm lẫn ghép sai dữ liệu của anh với một khách hàng khác.",
        },
        "B2-C1": {
            "a": "Ich dachte, der Termin wurde schon letzte Woche komplett abgesagt?",
            "b": "Das wurde im Rundschreiben fälschlicherweise so formuliert, tatsächlich findet das Treffen ganz regulär statt.",
            "vi": "Tôi tưởng buổi hẹn tuần trước bị hủy hoàn toàn rồi chứ? / Trong thông báo chung đã diễn đạt sai lầm như vậy đấy, thực tế cuộc họp vẫn diễn ra bình thường.",
        },
    },
    "frühstück": {
        "B1-B2": {
            "a": "Sollen wir vor dem Meeting noch schnell einen Kaffee beim Bäcker mitnehmen?",
            "b": "Gern, ich hatte heute früh nämlich noch gar kein richtiges Frühstück.",
            "vi": "Trước cuộc họp tụi mình ghé tiệm bánh mua vội ly cà phê nhé? / Được quá, sáng nay mình cũng chưa kịp ăn sáng đàng hoàng gì cả.",
            "art_s": "Nach _____ Frühstück fühle ich mich meistens deutlich konzentrierter.",
            "art_ans": "dem",
            "art_note": "'nach' luôn đi với Dativ; 'das Frühstück' chia thành 'dem Frühstück'.",
        },
        "B2-C1": {
            "a": "Kommst du heute ausnahmsweise mal mit in die Kantine runter?",
            "b": "Lieber später, nach meinem späten Frühstück bin ich ehrlich gesagt noch pappsatt.",
            "vi": "Hôm nay bạn xuống căng-tin ăn cùng tụi mình một bữa nhé? / Để lát nữa đi, sau bữa sáng muộn lúc nãy thú thật mình vẫn no căng.",
            "art_s": "Ohne _____ Frühstück gehe ich vor einer langen Zugfahrt ungern aus dem Haus.",
            "art_ans": "das",
            "art_note": "'ohne' đi với Akkusativ; 'das Frühstück' giữ nguyên 'das'.",
        },
    },
    "bahnhof": {
        "B1-B2": {
            "a": "Kommst du von hier aus eigentlich gut allein zum Gleis, oder soll ich dich begleiten?",
            "b": "Kein Problem, ich kenne den Bahnhof inzwischen fast im Schlaf.",
            "vi": "Từ đây bạn tự ra sân ga được chứ hay để mình đi cùng? / Không sao đâu, giờ mình rành nhà ga này như lòng bàn tay rồi.",
            "art_s": "Gegenüber von _____ Bahnhof wartet bereits das Taxi auf uns.",
            "art_ans": "dem",
            "art_note": "'gegenüber von' đi với Dativ; 'der Bahnhof' chia thành 'dem Bahnhof'.",
        },
        "B2-C1": {
            "a": "Wegen der Baustelle fahren die Busse heute eine ziemliche Umleitung, oder?",
            "b": "Ja, allerdings halten sie jetzt direkt vor dem Haupteingang, sodass du den Bahnhof sogar schneller erreichst.",
            "vi": "Vì công trình nên hôm nay xe buýt chạy vòng khá xa phải không? / Đúng rồi, nhưng giờ xe dừng ngay trước cổng chính nên bạn tới nhà ga còn nhanh hơn nữa.",
            "art_s": "Durch _____ Bahnhof zu hetzen, macht mit schwerem Gepäck wirklich keinen Spaß.",
            "art_ans": "den",
            "art_note": "'durch' luôn đi với Akkusativ; 'der Bahnhof' chia thành 'den Bahnhof'.",
        },
    },
    "regenschirm": {
        "B1-B2": {
            "a": "Es tröpfelt schon wieder, hast du wenigstens eine Kapuze an deiner Jacke?",
            "b": "Noch besser, ich habe mir heute früh extra einen stabilen Regenschirm eingesteckt.",
            "vi": "Trời lại lất phất mưa rồi, ít ra áo khoác bạn có mũ chứ? / Còn hơn thế nữa, sáng nay mình đã cẩn thận nhét sẵn một chiếc ô chắc chắn rồi.",
            "art_s": "Vergiss bloß nicht _____ Regenschirm im Restaurant mitzunehmen!",
            "art_ans": "den",
            "art_note": "'mitnehmen' lấy tân ngữ Akkusativ; 'der Regenschirm' chia thành 'den Regenschirm'.",
        },
        "B2-C1": {
            "a": "Warum stellst du deinen Schirm draußen vor der Tür ab statt hier im Flur?",
            "b": "Weil ein tropfender Regenschirm sonst innerhalb von Sekunden das ganze Parkett nass macht.",
            "vi": "Sao bạn dựng ô ngoài cửa chứ không mang vào hành lang? / Vì chiếc ô đang nhỏ nước sẽ làm ướt sũng cả sàn gỗ chỉ trong vài giây.",
            "art_s": "Mit _____ Regenschirm in der Hand lässt sich die Einkaufstüte kaum noch tragen.",
            "art_ans": "dem",
            "art_note": "'mit' đi với Dativ; 'der Regenschirm' chia thành 'dem Regenschirm'.",
        },
    },
    "absacken": {
        "B1-B2": {
            "a": "Warum greifst du denn plötzlich so fest nach der Armlehne im Flugzeug?",
            "b": "Durch das Luftloch könnte die Maschine gleich wieder um ein paar Meter absacken.",
            "vi": "Sao tự dưng bạn bấu chặt tay vịn máy bay thế? / Đi qua vùng nhiễu động máy bay có thể đột ngột tụt xuống vài mét đấy.",
        },
        "B2-C1": {
            "a": "Die Mannschaft hat in der ersten Halbzeit stark gespielt, warum liegt sie jetzt zurück?",
            "b": "Nach dem Gegentor ist das ganze Team mental völlig eingebrochen und wirkte kurz vor dem Absacken.",
            "vi": "Hiệp một đội đá hay thế mà sao giờ lại bị dẫn bàn vậy? / Sau bàn thua cả đội xuống tinh thần thấy rõ và có dấu hiệu sa sút hẳn.",
        },
    },
    "aufwachen": {
        "B1-B2": {
            "a": "Du siehst heute Morgen ziemlich müde aus, hast du schlecht geschlafen?",
            "b": "Total! Wegen des Lärms auf der Straße musste ich nachts dreimal aufwachen.",
            "vi": "Sáng nay trông bạn phờ phạc thế, đêm qua ngủ không ngon à? / Kinh khủng luôn! Vì ngoài đường ồn quá nên đêm qua mình tỉnh giấc tới ba lần.",
        },
        "B2-C1": {
            "a": "Hast du dir für deinen freien Samstag eigentlich wieder den Wecker gestellt?",
            "b": "Auf keinen Fall, am Wochenende will ich endlich einmal von selbst ohne Wecker aufwachen.",
            "vi": "Thứ Bảy được nghỉ mà bạn vẫn đặt báo thức nữa hả? / Đừng hòng, cuối tuần mình muốn tự tỉnh giấc một bữa không cần chuông báo thức.",
        },
    },
    "ausprobieren": {
        "B1-B2": {
            "a": "Wollen wir heute Abend wieder beim Italiener an der Ecke essen gehen?",
            "b": "Können wir machen, oder wir könnten endlich mal das neue thailändische Restaurant nebenan ausprobieren.",
            "vi": "Tối nay tụi mình lại ra quán Ý ở góc phố ăn nhé? / Cũng được, hoặc tụi mình thử luôn quán Thái mới mở ngay bên cạnh đi.",
        },
        "B2-C1": {
            "a": "Bist du sicher, dass die neue Software im Arbeitsalltag wirklich Zeit spart?",
            "b": "Bevor wir für alle Lizenzen kaufen, sollten wir sie erst eine Woche lang im kleinen Team ausprobieren.",
            "vi": "Bạn chắc phần mềm mới đó dùng hằng ngày tiết kiệm thời gian thật chứ? / Trước khi mua bản quyền cho cả công ty thì mình nên dùng thử một tuần trong nhóm nhỏ đã.",
        },
    },
    "verstehen": {
        "B1-B2": {
            "a": "Entschuldigen Sie bitte, können Sie den letzten Satz noch einmal wiederholen?",
            "b": "Gern, hier im Zug ist es ziemlich laut, da kann man einander wirklich kaum verstehen.",
            "vi": "Xin lỗi, anh/chị có thể nhắc lại câu cuối vừa rồi được không? / Được chứ, trên tàu ồn quá nên đúng là rất khó nghe rõ nhau nói gì.",
        },
        "B2-C1": {
            "a": "Warum reagiert Lukas seit gestern plötzlich so abweisend auf meinen Vorschlag?",
            "b": "Vielleicht wollte er gar nicht unhöflich sein, sondern konnte deinen Standpunkt im Stress einfach nicht richtig verstehen.",
            "vi": "Sao từ hôm qua Lukas bỗng phản ứng lạnh nhạt với đề xuất của mình thế? / Có khi cậu ấy không cố ý bất lịch sự đâu, chỉ là đang căng thẳng nên chưa hiểu hết góc nhìn của bạn.",
        },
    },
    "erklären": {
        "B1-B2": {
            "a": "Die neuen Regeln für das Parkticket am Automat sind mir irgendwie zu kompliziert.",
            "b": "Kein Problem, komm kurz rüber, ich kann dir das in zwei Minuten ganz einfach erklären.",
            "vi": "Quy định mới ở máy bán vé gửi xe thấy rắc rối sao ấy. / Không sao, qua đây mình giải thích ngắn gọn hai phút là bạn hiểu ngay.",
        },
        "B2-C1": {
            "a": "Wie hat die Abteilungsleiterin die überraschende Umstrukturierung denn begründet?",
            "b": "Ehrlich gesagt konnte sie selbst den Mitarbeitern die genauen Gründe kaum schlüssig erklären.",
            "vi": "Trưởng phòng giải trình thế nào về đợt tái cơ cấu bất ngờ này? / Thú thật ngay cả với nhân viên, cô ấy cũng khó giải thích thuyết phục lý do cụ thể.",
        },
    },
    "mitnehmen": {
        "B1-B2": {
            "a": "Fährst du nach dem Sprachkurs direkt mit dem Auto Richtung Hauptbahnhof?",
            "b": "Ja, steig gern ein, ich kann dich problemlos bis vor die Tür mitnehmen.",
            "vi": "Học xong bạn lái xe thẳng về hướng ga trung tâm luôn à? / Ừ, lên xe đi, mình chở bạn tới tận cửa luôn cho tiện.",
        },
        "B2-C1": {
            "a": "Brauchen wir für die Besichtigung im Museum eigentlich noch ausgedruckte Tickets?",
            "b": "Digital reicht völlig, aber deinen Personalausweis solltest du zur Sicherheit trotzdem mitnehmen.",
            "vi": "Đi tham quan bảo tàng tụi mình có cần mang vé in giấy không? / Vé điện tử là đủ rồi, nhưng cho chắc thì bạn vẫn nên mang theo căn cước.",
        },
    },
    "vergessen": {
        "B1-B2": {
            "a": "Mist, ich glaube, meine Schlüssel liegen noch drinnen auf der Kommode!",
            "b": "Sag bloß nicht, du hast sie schon wieder vor dem Zuziehen der Tür vergessen.",
            "vi": "Chết rồi, hình như chìa khóa vẫn để trên tủ bên trong nhà! / Đừng nói với mình là bạn lại quên trước khi đóng sập cửa nhé.",
        },
        "B2-C1": {
            "a": "Denkst du bitte daran, dem Vermieter heute noch wegen der Heizung zu schreiben?",
            "b": "Ich mache mir direkt eine Notiz ins Handy, sonst werde ich es bis heute Abend bestimmt wieder vergessen.",
            "vi": "Nhớ hôm nay nhắn chủ nhà vụ lò sưởi giúp mình nhé? / Mình ghi chú ngay vào điện thoại đây, không tới tối lại quên khuấy mất.",
        },
    },
    "eichhörnchen": {
        "B1-B2": {
            "a": "Was raschelt denn da so schnell über uns in den Ästen der Eiche?",
            "b": "Schau mal hoch, dort flitzt gerade ein kleines rotes Eichhörnchen mit einer Nuss vorbei.",
            "vi": "Cái gì sột soạt nhanh thế trên cành sồi ngay trên đầu tụi mình vậy? / Ngước lên xem kìa, một chú sóc đỏ nhỏ vừa ôm hạt chạy vụt qua đấy.",
            "art_s": "Im Herbst sieht man _____ Eichhörnchen fast jeden Morgen im Stadtpark.",
            "art_ans": "das",
            "art_note": "Mọi danh từ đuôi '-chen' luôn mang giống trung 'das', Akkusativ giữ nguyên 'das Eichhörnchen'.",
        },
        "B2-C1": {
            "a": "Wieso legt dein Hund die Ohren plötzlich so aufmerksam nach vorn?",
            "b": "Weil drüben am Zaun wieder ein flinkes Eichhörnchen den Stamm hochklettert.",
            "vi": "Sao tự dưng con chó nhà bạn dựng tai chăm chú nhìn về phía trước thế? / Vì bên hàng rào lại có một con sóc nhanh thoăn thoắt trèo lên thân cây đấy.",
            "art_s": "Mit _____ Eichhörnchen auf dem Foto hast du den perfekten Schnappschuss erwischt.",
            "art_ans": "dem",
            "art_note": "'mit' đi với Dativ; 'das Eichhörnchen' chuyển thành 'dem Eichhörnchen'.",
        },
    },
    "wörterbuch": {
        "B1-B2": {
            "a": "Weißt du zufällig auf Anhieb, was dieser juristische Begriff im Vertrag bedeutet?",
            "b": "Nicht ganz genau, warte kurz, ich schaue schnell in meinem Wörterbuch nach.",
            "vi": "Bạn có biết ngay thuật ngữ pháp lý này trong hợp đồng nghĩa là gì không? / Không chắc lắm, đợi xíu mình tra nhanh trong từ điển nhé.",
            "art_s": "Ohne _____ Wörterbuch hätte ich den Fachtext gestern kaum verstanden.",
            "art_ans": "das",
            "art_note": "'ohne' đi với Akkusativ; 'das Wörterbuch' giữ nguyên 'das'.",
        },
        "B2-C1": {
            "a": "Darf man bei der Prüfung eigentlich irgendwelche Hilfsmittel auf dem Tisch liegen lassen?",
            "b": "Leider nein, selbst ein zweisprachiges Wörterbuch muss während der Klausur in der Tasche bleiben.",
            "vi": "Trong phòng thi có được để tài liệu hỗ trợ gì trên bàn không nhỉ? / Tiếc là không, ngay cả từ điển song ngữ cũng phải cất gọn trong cặp khi thi.",
            "art_s": "In _____ Wörterbuch stehen oft auch typische Beispiele aus der Umgangssprache.",
            "art_ans": "dem",
            "art_note": "'in' chỉ vị trí tĩnh (Wo?) đi với Dativ; 'das Wörterbuch' chia thành 'dem Wörterbuch'.",
        },
    },
    "feierabend": {
        "B1-B2": {
            "a": "Siehst du überhaupt noch auf die Uhr? Es ist gleich halb sieben!",
            "b": "Stimmt, ich schicke nur noch diese eine Mail ab und mache dann endlich Feierabend.",
            "vi": "Bạn có nhìn đồng hồ không đấy, sắp sáu giờ rưỡi rồi! / Ừ nhỉ, mình gửi nốt email này rồi nghỉ tay tan làm thôi.",
            "art_s": "Nach _____ Feierabend treffe ich mich manchmal noch zum Sport.",
            "art_ans": "dem",
            "art_note": "'nach' luôn đi với Dativ; 'der Feierabend' chia thành 'dem Feierabend'.",
        },
        "B2-C1": {
            "a": "Können wir die Budgetplanung noch vor dem Wochenende komplett durchrechnen?",
            "b": "Heute wird das wohl nichts mehr, lass uns nach meinem wohlverdienten Feierabend morgen früh weitermachen.",
            "vi": "Tụi mình có tính xong bảng ngân sách trước cuối tuần không? / Hôm nay chắc không kịp nữa đâu, để hết giờ làm nghỉ ngơi rồi sáng mai mình làm tiếp nhé.",
            "art_s": "Ich freue mich schon den ganzen Tag auf _____ Feierabend.",
            "art_ans": "den",
            "art_note": "Cụm 'sich freuen auf' (chờ đón tương lai) đi với Akkusativ nên dùng 'den Feierabend'.",
        },
    },
    "wohnung": {
        "B1-B2": {
            "a": "Und, wie läuft deine Suche nach einem neuen Zuhause in der Stadt?",
            "b": "Langsam wird es besser, morgen Nachmittag besichtige ich eine richtig ruhige Wohnung am Park.",
            "vi": "Việc tìm chỗ ở mới trong thành phố của bạn tiến triển sao rồi? / Đang khá hơn rồi, chiều mai mình đi xem một căn hộ rất yên tĩnh sát công viên.",
            "art_s": "In _____ Wohnung nebenan zieht nächste Woche eine junge Familie ein.",
            "art_ans": "die",
            "art_note": "'einziehen in' (chuyển động vào) đi với Akkusativ; 'die Wohnung' giữ nguyên 'die'.",
        },
        "B2-C1": {
            "a": "Warum willst du aus dem Altbau eigentlich wegziehen, die Lage ist doch super?",
            "b": "Die Lage stimmt, aber für zwei Personen wird unsere jetzige Wohnung im Homeoffice einfach zu eng.",
            "vi": "Sao bạn lại muốn chuyển khỏi khu nhà cổ đó, vị trí đẹp thế cơ mà? / Vị trí ổn thật, nhưng làm việc ở nhà cho hai người thì căn hộ hiện tại chật quá rồi.",
            "art_s": "Gegenüber von _____ Wohnung gibt es zum Glück gleich eine kleine Bäckerei.",
            "art_ans": "der",
            "art_note": "'gegenüber von' đi với Dativ; 'die Wohnung' chuyển thành 'der Wohnung'.",
        },
    },
    "schlüssel": {
        "B1-B2": {
            "a": "Warum stehst du denn schon seit fünf Minuten vor der Haustür im Regen?",
            "b": "Ich krame meine ganze Tasche um, weil ich meinen verdammten Schlüssel nicht finde!",
            "vi": "Sao bạn đứng trước cửa nhà dầm mưa năm phút nay thế? / Mình đang lục tung cả túi lên vì tìm không thấy cái chìa khóa đâu cả!",
            "art_s": "Hast du _____ Schlüssel für den Keller wieder an den Haken gehängt?",
            "art_ans": "den",
            "art_note": "'hängen' có tân ngữ Akkusativ; 'der Schlüssel' chia thành 'den Schlüssel'.",
        },
        "B2-C1": {
            "a": "Wer sperrt morgens eigentlich das Büro auf, wenn Frau Weber im Urlaub ist?",
            "b": "Sie hat gestern noch schnell den zweiten Schlüssel an unseren Teamleiter übergeben.",
            "vi": "Sáng ai mở cửa văn phòng khi chị Weber đi nghỉ phép vậy? / Hôm qua chị ấy đã kịp giao chiếc chìa khóa dự phòng cho trưởng nhóm rồi.",
            "art_s": "Ohne _____ Schlüssel kommen wir leider nicht durch den Hintereingang.",
            "art_ans": "den",
            "art_note": "'ohne' luôn đi với Akkusativ; 'der Schlüssel' chia thành 'den Schlüssel'.",
        },
    },
    "kaffee": {
        "B1-B2": {
            "a": "Du gähnst ja schon wieder mitten in der Besprechung, alles okay bei dir?",
            "b": "Ja, mir fehlt heute Morgen nur einfach eine richtig starke Tasse Kaffee zum Wachwerden.",
            "vi": "Bạn lại ngáp giữa cuộc họp rồi kìa, ổn không đấy? / Ổn, sáng nay mình chỉ thiếu đúng một ly cà phê thật đậm cho tỉnh ngủ thôi.",
            "art_s": "Magst du _____ Kaffee lieber schwarz oder mit etwas Hafermilch?",
            "art_ans": "den",
            "art_note": "'mögen' lấy tân ngữ Akkusativ; 'der Kaffee' chuyển thành 'den Kaffee'.",
        },
        "B2-C1": {
            "a": "Soll ich gleich in der Kaffeeküche auch noch etwas für dich mitbestellen?",
            "b": "Oh ja, bitte einen doppelten Espresso, nach so wenig Schlaf brauche ich dringend starken Kaffee.",
            "vi": "Lát qua quầy pha chế mình gọi giúp bạn luôn gì nhé? / Ôi có chứ, cho mình một ly espresso đôi, ngủ ít quá giờ cần gấp cà phê đậm.",
            "art_s": "Bei _____ Kaffee in Ruhe besprechen wir die Details deutlich entspannter.",
            "art_ans": "dem",
            "art_note": "'bei' luôn đi với Dativ; 'der Kaffee' chia thành 'dem Kaffee'.",
        },
    },
    "entscheidung": {
        "B1-B2": {
            "a": "Hast du das Jobangebot aus München inzwischen schon angenommen oder abgelehnt?",
            "b": "Noch nicht, für eine so große Entscheidung brauche ich noch zwei Tage Bedenkzeit.",
            "vi": "Bạn đã nhận hay từ chối lời mời làm việc ở Munich chưa? / Chưa đâu, với một quyết định lớn như vậy mình cần thêm hai ngày suy nghĩ đã.",
            "art_s": "Nach _____ Entscheidung fühlte ich mich sofort viel ruhiger.",
            "art_ans": "der",
            "art_note": "'nach' đi với Dativ; danh từ đuôi '-ung' mang giống 'die', chia thành 'der Entscheidung'.",
        },
        "B2-C1": {
            "a": "Meinst du wirklich, dein Bruder zieht den Umzug ins Ausland jetzt komplett durch?",
            "b": "Ja, er wirkt erstaunlich gelassen und steht voll hinter seiner Entscheidung.",
            "vi": "Bạn nghĩ em trai bạn sẽ quyết tâm chuyển ra nước ngoài sống hẳn thật à? / Ừ, cậu ấy điềm tĩnh đến bất ngờ và hoàn toàn kiên định với quyết định của mình.",
            "art_s": "Ohne _____ Entscheidung des Vorstands dürfen wir den Vertrag noch nicht unterschreiben.",
            "art_ans": "die",
            "art_note": "'ohne' đi với Akkusativ; 'die Entscheidung' giữ nguyên 'die'.",
        },
    },
    "geduld": {
        "B1-B2": {
            "a": "Du übst jetzt schon seit drei Wochen jeden Tag Aussprache, verlierst du nicht manchmal die Lust?",
            "b": "Manchmal schon, aber bei Fremdsprachen braucht man am Anfang einfach viel Geduld.",
            "vi": "Bạn luyện phát âm mỗi ngày ba tuần nay rồi, có lúc nào thấy nản không? / Đôi khi cũng có, nhưng học ngoại ngữ lúc đầu đúng là cần rất nhiều kiên nhẫn.",
            "art_s": "Ohne _____ Geduld kommt man im dichten Feierabendverkehr kaum ruhig an.",
            "art_ans": "die",
            "art_note": "'ohne' đi với Akkusativ; 'die Geduld' giữ nguyên 'die'.",
        },
        "B2-C1": {
            "a": "Wie schaffst du es eigentlich, den ganzen Nachmittag so komplizierte Kundenanfragen zu beantworten?",
            "b": "Irgendwann lernt man, dass Hektik nichts bringt und am Ende nur echte Geduld weiterhilft.",
            "vi": "Làm sao cả buổi chiều bạn trả lời hàng loạt thắc mắc hóc búa của khách được hay vậy? / Rồi cũng quen thôi, vội vàng chẳng giải quyết được gì mà cuối cùng chỉ có sự kiên nhẫn thật sự mới hiệu quả.",
            "art_s": "Mit _____ Geduld einer erfahrenen Lehrerin erklärte sie denselben Schritt noch einmal.",
            "art_ans": "der",
            "art_note": "'mit' đi với Dativ; 'die Geduld' chia thành 'der Geduld'.",
        },
    },
    "überraschung": {
        "B1-B2": {
            "a": "Warum versteckst du denn den Blumenstrauß so schnell hinter deinem Rücken?",
            "b": "Psst, meine Schwester kommt gleich rein und das soll eine kleine Überraschung werden!",
            "vi": "Sao bạn giấu vội bó hoa ra sau lưng thế? / Suỵt, em gái mình sắp vào rồi và đây là một bất ngờ nhỏ đấy!",
            "art_s": "Über _____ Überraschung am Geburtstag hat sie sich riesig gefreut.",
            "art_ans": "die",
            "art_note": "'sich freuen über' đi với Akkusativ; 'die Überraschung' giữ nguyên 'die'.",
        },
        "B2-C1": {
            "a": "Hat Paul überhaupt geahnt, dass alle alten Studienfreunde heute Abend vorbeikommen?",
            "b": "Keine Spur, die gelungene Überraschung hat ihm für einen Moment komplett die Sprache verschlagen.",
            "vi": "Paul có nghi ngờ chút nào chuyện bạn đại học cũ tới đông đủ tối nay không? / Không hề, màn bất ngờ thành công tới mức khiến cậu ấy đứng hình luôn vài giây.",
            "art_s": "Nach _____ Überraschung im Garten saßen alle noch stundenlang zusammen.",
            "art_ans": "der",
            "art_note": "'nach' đi với Dativ; 'die Überraschung' chia thành 'der Überraschung'.",
        },
    },
    "vorbereiten": {
        "B1-B2": {
            "a": "Warum gehst du heute gar nicht mit in die Pause runter?",
            "b": "Ich muss noch schnell ein paar Fragen für das Kundengespräch um elf vorbereiten.",
            "vi": "Sao hôm nay bạn không xuống nghỉ giải lao cùng mọi người? / Mình còn phải chuẩn bị nhanh vài câu hỏi cho buổi trao đổi khách hàng lúc 11 giờ.",
        },
        "B2-C1": {
            "a": "Wirklich beeindruckend, wie souverän du eben auf die kritischen Rückfragen reagiert hast!",
            "b": "Danke, ich habe mich gestern Abend aber auch fast drei Stunden gründlich auf diesen Termin vorbereiten müssen.",
            "vi": "Ấn tượng thật đấy, lúc nãy bạn xử lý mấy câu hỏi hóc búa tự tin quá! / Cảm ơn nhé, tối qua mình cũng phải chuẩn bị kỹ gần ba tiếng cho buổi hẹn này đấy.",
        },
    },
    "entscheiden": {
        "B1-B2": {
            "a": "Fährst du im August jetzt wirklich nach Norwegen oder doch lieber nach Italien?",
            "b": "Ehrlich gesagt kann ich mich zwischen beiden Zielen noch immer nicht richtig entscheiden.",
            "vi": "Tháng Tám này rốt cuộc bạn đi Na Uy hay vẫn thích đi Ý hơn? / Thú thật tới giờ mình vẫn chưa chốt dứt khoát được giữa hai điểm đến đó.",
        },
        "B2-C1": {
            "a": "Warum zögert die Geschäftsführung beim neuen Standort eigentlich schon seit Wochen?",
            "b": "Weil mehrere Verträge gleichzeitig auslaufen und man sich erst nach der Budgetprüfung final entscheiden will.",
            "vi": "Sao ban giám đốc chần chừ vụ địa điểm mới mấy tuần nay vậy? / Vì nhiều hợp đồng hết hạn cùng lúc nên họ muốn kiểm toán ngân sách xong mới quyết định dứt điểm.",
        },
    },
    "empfehlen": {
        "B1-B2": {
            "a": "Ich bin neu hier in der Gegend und suche einen guten Zahnarzt, hast du einen Tipp?",
            "b": "Klar, die Praxis direkt am Marktplatz kann ich dir aus eigener Erfahrung wirklich empfehlen.",
            "vi": "Mình mới chuyển tới khu này đang tìm nha sĩ tốt, bạn biết chỗ nào không? / Có chứ, phòng khám ngay quảng trường chợ mình từng đi rồi, cực kỳ đáng tin cậy.",
        },
        "B2-C1": {
            "a": "Welches Lehrbuch nutzt ihr im C1-Kurs eigentlich für idiomatische Redewendungen?",
            "b": "Unser Dozent meinte, er könne für den Alltag vor allem aktuelle Hörbücher und Podcasts empfehlen.",
            "vi": "Ở lớp C1 mọi người dùng giáo trình nào cho thành ngữ giao tiếp thế? / Thầy tụi mình bảo để nói tự nhiên hằng ngày thì thầy đặc biệt khuyên nghe sách nói và podcast thời sự.",
        },
    },
    "einkaufen": {
        "B1-B2": {
            "a": "Wir bekommen heute Abend spontan Besuch, haben wir überhaupt noch genug Getränke im Haus?",
            "b": "Gute Frage, dann fahre ich nach der Arbeit lieber noch schnell im Supermarkt einkaufen.",
            "vi": "Tối nay đột xuất có khách tới chơi, ở nhà còn đủ đồ uống không nhỉ? / Hỏi chuẩn đấy, vậy tan làm mình chạy qua siêu thị mua sắm nhanh một lượt.",
        },
        "B2-C1": {
            "a": "Warum gehst du samstags eigentlich schon um sieben Uhr morgens auf den Wochenmarkt?",
            "b": "Weil man vor dem großen Andrang ganz entspannt und ohne Warteschlangen einkaufen kann.",
            "vi": "Sao thứ Bảy nào mới bảy giờ sáng bạn đã ra chợ phiên rồi thế? / Vì đi trước giờ đông đúc thì mua sắm thoải mái mà chẳng phải xếp hàng chờ lâu.",
        },
    },
    "aufstehen": {
        "B1-B2": {
            "a": "Wie schaffst du es bloß, im Winter bei Dunkelheit schon um sechs Uhr fit zu sein?",
            "b": "Ganz ehrlich: Leicht fällt es mir nie, aber wegen der Frühschicht muss ich pünktlich aufstehen.",
            "vi": "Làm sao mùa đông trời tối om sáu giờ sáng bạn đã tỉnh táo được hay vậy? / Thú thật chưa bao giờ thấy dễ cả, nhưng vì ca sáng nên vẫn phải dậy đúng giờ thôi.",
        },
        "B2-C1": {
            "a": "Sollen wir morgen schon mit dem ersten Regionalzug um halb sieben losfahren?",
            "b": "Uff, dann muss ich ja spätestens um fünf aufstehen, aber für den Ausflug in die Berge lohnt es sich.",
            "vi": "Mai tụi mình bắt chuyến tàu vùng đầu tiên lúc 6 rưỡi sáng luôn nhé? / Ôi thế muộn nhất năm giờ mình phải dậy rồi, nhưng đi leo núi thì đáng lắm.",
        },
    },
}

QUIZ_UNIVERSAL_ARTICLE_FRAMES: List[Tuple[str, str]] = [
    ("Wir sprechen heute im Kurs über _____ {word}.", "akk"),
    ("Hast du schon einmal von _____ {word} gehört?", "dat"),
    ("In dem kurzen Artikel geht es um _____ {word}.", "akk"),
    ("Nach dem Gespräch habe ich noch lange an _____ {word} gedacht.", "akk"),
    ("Ich habe mir gestern eine kurze Notiz zu _____ {word} gemacht.", "dat"),
]

_QUIZ_BAD_SUBSTRINGS = (
    "sexuell",
    "porn",
    "nazi",
    "hitler",
    "töten",
    "ermord",
    "selbstmord",
    "drogen",
    "vergewaltig",
)

_QUIZ_CORPUS_CACHE: Dict[str, List[Dict[str, Any]]] = {}
_QUIZ_HISTORY: Dict[str, List[str]] = {
    "recent_words": [],
    "recent_sentences": [],
}


def _norm_quiz_sentence(sentence: str) -> str:
    return re.sub(r"\s+", " ", str(sentence or "").strip().lower())


def _pick_diverse_quiz_words(
    words: List[Dict[str, Any]], count: int, total_vocab_size: Optional[int] = None
) -> List[Dict[str, Any]]:
    """Select diverse words avoiding recent repetitions while balancing review and mastery."""
    if not words:
        return []
    recent_list = _QUIZ_HISTORY["recent_words"]
    recent_set = set(recent_list)
    fresh = [w for w in words if str(w.get("word", "")).strip().lower() not in recent_set]
    recent = [w for w in words if str(w.get("word", "")).strip().lower() in recent_set]
    pos_map = {wk: idx for idx, wk in enumerate(recent_list)}
    recent.sort(key=lambda w: pos_map.get(str(w.get("word", "")).strip().lower(), 0))

    low_mid = [w for w in fresh if int(w.get("mastery", 0)) <= 2]
    high = [w for w in fresh if int(w.get("mastery", 0)) >= 3]
    random.shuffle(low_mid)
    random.shuffle(high)

    low_quota = max(1, round(count * 0.75))
    chosen: List[Dict[str, Any]] = []
    chosen.extend(low_mid[:low_quota])
    chosen_keys = {str(w.get("word", "")).strip().lower() for w in chosen}

    remaining = count - len(chosen)
    if remaining > 0 and high:
        take_high = min(remaining, max(1, count - low_quota))
        chosen.extend(high[:take_high])
        chosen_keys.update(str(w.get("word", "")).strip().lower() for w in chosen)

    for w in low_mid + high + recent:
        if len(chosen) >= count:
            break
        wk = str(w.get("word", "")).strip().lower()
        if wk and wk not in chosen_keys:
            chosen.append(w)
            chosen_keys.add(wk)

    random.shuffle(chosen)
    return chosen


def _record_quiz_history(chosen_words: List[Dict[str, Any]], shown_sentences: List[str], vocab_size: int) -> None:
    max_words = min(24, max(8, vocab_size - 2)) if vocab_size > 10 else max(1, vocab_size - 1)
    rw = list(_QUIZ_HISTORY["recent_words"])
    for w in chosen_words:
        wk = str(w.get("word", "")).strip().lower()
        if not wk:
            continue
        if wk in rw:
            rw.remove(wk)
        rw.append(wk)
    _QUIZ_HISTORY["recent_words"] = rw[-max_words:]

    rs = list(_QUIZ_HISTORY["recent_sentences"])
    for s in shown_sentences:
        ns = _norm_quiz_sentence(s)
        if not ns:
            continue
        if ns in rs:
            rs.remove(ns)
        rs.append(ns)
    _QUIZ_HISTORY["recent_sentences"] = rs[-48:]


def _text_overlaps_saved_examples(candidate: str, saved_examples: Set[str]) -> bool:
    norm_cand = re.sub(r"\s+", " ", candidate.strip().lower())
    if not norm_cand:
        return True
    cand_tokens = set(re.findall(r"[a-zäöüß]+", norm_cand))
    for ex in saved_examples:
        if ex in norm_cand or norm_cand in ex:
            return True
        ex_tokens = set(re.findall(r"[a-zäöüß]+", ex))
        if len(cand_tokens) >= 4 and len(ex_tokens) >= 4:
            overlap = len(cand_tokens & ex_tokens) / max(len(cand_tokens), len(ex_tokens))
            if overlap >= 0.72:
                return True
    return False


def _is_clean_quiz_sentence(sentence: str, saved_examples: Set[str]) -> bool:
    s = sentence.strip()
    if len(s) < 22 or len(s) > 155:
        return False
    if any(q in s for q in ('„', '“', '»', '«')):
        return False
    low = s.lower()
    if any(bad in low for bad in _QUIZ_BAD_SUBSTRINGS):
        return False
    if re.search(r"\b(daß|muß|mußte|wußte)\b", low):
        return False
    if re.search(r"\b1[789]\d{2}\b", low):
        return False
    if _text_overlaps_saved_examples(s, saved_examples):
        return False
    return True


def _fetch_tatoeba_sentences(word: str) -> List[Dict[str, str]]:
    """Fetch authentic everyday German sentences from Tatoeba v1 API."""
    q = word.strip()
    if not q or " " in q:
        return []
    url = (
        "https://api.tatoeba.org/unstable/sentences?"
        f"lang=deu&q={urllib.parse.quote(q)}&word_count=5-22&sort=relevance&limit=15"
    )
    data = _http_get_json(url, timeout=4.0)
    if not isinstance(data, dict):
        return []
    out: List[Dict[str, str]] = []
    for item in data.get("data", []):
        if not isinstance(item, dict):
            continue
        txt = re.sub(r"\s+", " ", str(item.get("text", "")).strip())
        if txt:
            out.append({"sentence_de": txt, "span": ""})
    return out


def _fetch_wiktionary_quiz_sentences(word: str) -> List[Dict[str, str]]:
    """Fetch German usage examples from de.wiktionary {{Beispiele}}, keeping italic inflected spans."""
    q = word.strip()
    if not q or " " in q:
        return []
    cands = [q]
    if q[0].islower():
        cands.append(q[0].upper() + q[1:])
    elif q[0].isupper():
        cands.append(q.lower())
    url = (
        "https://de.wiktionary.org/w/api.php?"
        "action=query&prop=revisions&rvprop=content&rvslots=main&redirects=1"
        f"&titles={urllib.parse.quote('|'.join(dict.fromkeys(cands)))}&format=json"
    )
    data = _http_get_json(url, timeout=4.0)
    if not isinstance(data, dict):
        return []
    out: List[Dict[str, str]] = []
    try:
        pages = data.get("query", {}).get("pages", {})
        for pid, page in pages.items():
            if str(pid) == "-1":
                continue
            revs = page.get("revisions", [])
            if not revs:
                continue
            wikitext = revs[0].get("slots", {}).get("main", {}).get("*", "") or revs[0].get("*", "")
            start_idx = wikitext.find("{{Sprache|Deutsch}}")
            if start_idx == -1:
                continue
            sec = wikitext[start_idx:]
            ex_m = re.search(r"\{\{Beispiele\}\}\s*\n([\s\S]*?)(?:\n\{\{|$)", sec)
            if not ex_m:
                continue
            for line in ex_m.group(1).splitlines():
                tr = line.strip()
                if not tr.startswith(":") or "Beispiele fehlen" in tr:
                    continue
                raw = re.sub(r"^:\[\d+[a-z]?\]\s*", "", tr)
                raw = re.sub(r"<ref[^>]*>.*?</ref>", "", raw, flags=re.S)
                raw = re.sub(r"<ref[^/]*/?>", "", raw)
                raw = re.sub(r"\[\[[^\]|]+\|([^\]]+)\]\]", r"\1", raw)
                raw = re.sub(r"\[\[([^\]]+)\]\]", r"\1", raw)
                raw = re.sub(r"\{\{[^}]*\}\}", "", raw)
                italics = [
                    m.strip(" .,:;!?\"'")
                    for m in re.findall(r"''([^']+)''", raw)
                    if m.strip(" .,:;!?\"'")
                ]
                cleaned = re.sub(r"\s+", " ", raw.replace("'''", "").replace("''", "")).strip()
                if not cleaned:
                    continue
                contiguous_span = italics[0] if len(italics) == 1 and " " not in italics[0] else ""
                out.append({"sentence_de": cleaned, "span": contiguous_span})
    except Exception:
        pass
    return out


def _select_top_corpus_sentences(
    w: Dict[str, Any], candidates: List[Dict[str, str]], max_count: int = 5
) -> List[Dict[str, Any]]:
    """Select up to max_count distinct clean natural sentences containing one contiguous blankable target form."""
    word = str(w.get("word", "")).strip()
    if not word or " " in word:
        return []
    saved_examples = {
        re.sub(r"\s+", " ", str(ex.get("de", "")).strip().lower())
        for ex in (w.get("examples") or [])
        if str(ex.get("de", "")).strip()
    }
    is_noun = w.get("article") in ("der", "die", "das")
    w_lower = word.lower()
    stem = w_lower[:-2] if len(w_lower) > 5 and w_lower.endswith(("en", "er")) else w_lower
    exact_re = re.compile(r"(?<![A-Za-zÄÖÜäöüß])" + re.escape(word) + r"(?![A-Za-zÄÖÜäöüß])", re.IGNORECASE)

    scored: List[Tuple[int, Dict[str, Any]]] = []
    seen_norms: Set[str] = set()

    for cand in candidates:
        sent = cand.get("sentence_de", "").strip()
        norm_s = _norm_quiz_sentence(sent)
        if not norm_s or norm_s in seen_norms or not _is_clean_quiz_sentence(sent, saved_examples):
            continue

        matched_form = ""
        is_inflected = False
        score = 0

        m_exact = exact_re.search(sent)
        if m_exact:
            matched_form = m_exact.group(0)
            score = 110 if (is_noun and matched_form and matched_form[0].isupper()) else 100
        else:
            span = (cand.get("span") or "").strip()
            if span and " " not in span:
                span_re = re.compile(r"(?<![A-Za-zÄÖÜäöüß])" + re.escape(span) + r"(?![A-Za-zÄÖÜäöüß])")
                if span_re.search(sent):
                    matched_form = span
                    is_inflected = True
                    score = 65
            if not matched_form and len(stem) >= 4:
                inflect_re = re.compile(
                    r"(?<![A-Za-zÄÖÜäöüß])" + re.escape(stem) + r"[a-zäöüß]{0,4}(?![A-Za-zÄÖÜäöüß])",
                    re.IGNORECASE,
                )
                m_inf = inflect_re.search(sent)
                if m_inf:
                    matched_form = m_inf.group(0)
                    is_inflected = matched_form.lower() != w_lower
                    score = 50 if is_inflected else 95

        if not matched_form:
            continue

        if 35 <= len(sent) <= 110:
            score += 15
        if "?" in sent or "!" in sent:
            score += 5

        blank_pat = re.compile(r"(?<![A-Za-zÄÖÜäöüß])" + re.escape(matched_form) + r"(?![A-Za-zÄÖÜäöüß])")
        blanked = blank_pat.sub("_____", sent, count=1)
        if "_____" not in blanked:
            continue

        seen_norms.add(norm_s)
        art_s, art_ans, art_note = _extract_article_sentence_from_corpus(sent, w)
        scored.append(
            (
                score,
                {
                    "source": "corpus",
                    "speaker_a": "",
                    "speaker_b_full": sent,
                    "speaker_b_blank": blanked,
                    "translation_vi": "",
                    "matched_form": matched_form,
                    "is_inflected_blank": is_inflected,
                    "art_sentence": art_s,
                    "art_ans": art_ans,
                    "art_note": art_note,
                },
            )
        )

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [pair[1] for pair in scored[:max_count]]


def _select_best_corpus_sentence(
    w: Dict[str, Any], candidates: List[Dict[str, str]]
) -> Optional[Dict[str, Any]]:
    top = _select_top_corpus_sentences(w, candidates, max_count=1)
    if not top:
        return None
    it = top[0]
    return {
        "sentence_de": it["speaker_b_full"],
        "blank_sentence": it["speaker_b_blank"],
        "matched_form": it["matched_form"],
        "is_inflected_blank": it["is_inflected_blank"],
    }


def _extract_article_sentence_from_corpus(sentence_de: str, w: Dict[str, Any]) -> Tuple[str, str, str]:
    """Extract an uncontracted article drill directly from a real German sentence when present."""
    art = w.get("article", "")
    word = str(w.get("word", "")).strip()
    if art not in ("der", "die", "das") or not word:
        return "", "", ""
    pat = re.compile(
        r"\b(der|die|das|den|dem|des|ein|eine|einen|einem|einer|eines)\s+(" + re.escape(word) + r")\b",
        re.IGNORECASE,
    )
    m = pat.search(sentence_de)
    if not m:
        return "", "", ""
    norm_art = m.group(1).lower()
    if norm_art not in ("der", "die", "das", "den", "dem"):
        return "", "", ""
    blanked = sentence_de[: m.start(1)] + "_____" + sentence_de[m.end(1) :]
    note = f"Câu thực tế: danh từ '{art} {word}' đi với mạo từ '{norm_art}' trong ngữ cảnh này."
    return blanked, norm_art, note


def _fetch_gemini_quiz_batch(
    words: List[Dict[str, Any]], level: str, api_key: str
) -> Dict[str, Dict[str, Any]]:
    """Use Gemini once for unbanked words to generate idiomatic everyday German dialogues."""
    if not api_key or not words:
        return {}
    lines = []
    for w in words[:8]:
        ex_list = [str(e.get("de", "")).strip() for e in (w.get("examples") or []) if e.get("de")]
        lines.append(
            f"- {w['word']} ({w.get('part_of_speech', '')}, {w.get('meaning_vi', '')}); KHÔNG lặp lại ví dụ: {ex_list}"
        )
    prompt = (
        f"Bạn là người bản xứ Đức. Hãy tạo hội thoại ngắn 2 lượt (A hỏi/nhận xét, B trả lời) tự nhiên, đúng nghĩa thực tế hằng ngày "
        f"ở trình độ {level} cho từng từ tiếng Đức sau.\n"
        "Yêu cầu BẮT BUỘC:\n"
        "1. speaker_b PHẢI chứa đúng từ gốc (hoặc dạng chia của từ) một cách tự nhiên, tuyệt đối không gượng ép hay vô nghĩa.\n"
        "2. Trả về đúng blank_form là chuỗi chữ chính xác xuất hiện trong speaker_b để đục lỗ.\n"
        "3. KHÔNG lặp lại bất kỳ câu ví dụ đã liệt kê.\n"
        "4. Nếu là danh từ có der/die/das, kèm thêm art_sentence chứa '_____ <từ>' ở một câu thực tế khác dùng đúng der/die/das/den/dem, art_ans và art_note (tiếng Việt).\n"
        "Chỉ trả về JSON hợp lệ theo schema:\n"
        '{"items": [{"word": "...", "speaker_a": "...", "speaker_b": "...", "blank_form": "...", "translation_vi": "...", "art_sentence": "...", "art_ans": "...", "art_note": "..."}]}\n\n'
        "Danh sách từ:\n" + "\n".join(lines)
    )
    resp = _gemini_generate(prompt, api_key)
    if not isinstance(resp, dict):
        return {}
    result: Dict[str, Dict[str, Any]] = {}
    word_map = {str(w["word"]).strip().lower(): w for w in words}
    for it in resp.get("items", []):
        if not isinstance(it, dict):
            continue
        w_key = str(it.get("word", "")).strip().lower()
        w_obj = word_map.get(w_key)
        if not w_obj:
            continue
        sp_a = str(it.get("speaker_a", "")).strip()
        sp_b = str(it.get("speaker_b", "")).strip()
        blank_form = str(it.get("blank_form", "")).strip() or w_obj["word"]
        saved_ex = {
            re.sub(r"\s+", " ", str(e.get("de", "")).strip().lower())
            for e in (w_obj.get("examples") or [])
        }
        if not sp_a or not sp_b or blank_form.lower() not in sp_b.lower():
            continue
        if _text_overlaps_saved_examples(sp_b, saved_ex):
            continue
        pat = re.compile(r"(?<![A-Za-zÄÖÜäöüß])" + re.escape(blank_form) + r"(?![A-Za-zÄÖÜäöüß])")
        sp_b_blank = pat.sub("_____", sp_b, count=1)
        if "_____" not in sp_b_blank:
            continue
        result[w_key] = {
            "source": "gemini",
            "speaker_a": sp_a,
            "speaker_b_full": sp_b,
            "speaker_b_blank": sp_b_blank,
            "translation_vi": str(it.get("translation_vi", "")).strip(),
            "matched_form": blank_form,
            "is_inflected_blank": blank_form.lower() != w_key,
            "art_sentence": str(it.get("art_sentence", "")).strip(),
            "art_ans": str(it.get("art_ans", "")).strip(),
            "art_note": str(it.get("art_note", "")).strip(),
        }
    return result


def _build_bank_variants(w: Dict[str, Any], preferred_level: str) -> List[Dict[str, Any]]:
    """Build variants from QUIZ_DIALOGUE_BANK across levels (preferred level first)."""
    w_str = str(w.get("word", "")).strip()
    w_key = w_str.lower()
    entries_by_lvl = QUIZ_DIALOGUE_BANK.get(w_key, {})
    if not entries_by_lvl:
        return []
    ordered_levels = [preferred_level] + [l for l in ("B1-B2", "B2-C1") if l != preferred_level]
    out: List[Dict[str, Any]] = []
    for l_key in ordered_levels:
        entry = entries_by_lvl.get(l_key)
        if not entry:
            continue
        sp_b_full = entry["b"]
        pattern = re.compile(r"\b" + re.escape(w_str) + r"\b", re.IGNORECASE)
        if pattern.search(sp_b_full):
            sp_b_blank = pattern.sub("_____", sp_b_full, count=1)
        else:
            sp_b_blank = re.compile(re.escape(w_str), re.IGNORECASE).sub("_____", sp_b_full, count=1)
        out.append(
            {
                "source": "bank",
                "speaker_a": entry["a"],
                "speaker_b_full": sp_b_full,
                "speaker_b_blank": sp_b_blank,
                "translation_vi": entry["vi"],
                "matched_form": w_str,
                "is_inflected_blank": False,
                "art_sentence": entry.get("art_s", ""),
                "art_ans": entry.get("art_ans", ""),
                "art_note": entry.get("art_note", ""),
            }
        )
    return out


def _resolve_corpus_variants(w: Dict[str, Any]) -> List[Dict[str, Any]]:
    word = str(w.get("word", "")).strip()
    if not word or " " in word:
        return []
    tato_cands = _fetch_tatoeba_sentences(word)
    combined = list(tato_cands)
    if len(_select_top_corpus_sentences(w, combined, max_count=5)) < 3:
        wikt_cands = _fetch_wiktionary_quiz_sentences(word)
        combined.extend(wikt_cands)
    return _select_top_corpus_sentences(w, combined, max_count=5)


def _pick_fresh_variant(variants: List[Dict[str, Any]], allow_translate: bool = True) -> Dict[str, Any]:
    if not variants:
        return {
            "source": "none",
            "speaker_a": "",
            "speaker_b_full": "",
            "speaker_b_blank": "",
            "translation_vi": "",
            "matched_form": "",
            "is_inflected_blank": False,
            "art_sentence": "",
            "art_ans": "",
            "art_note": "",
        }
    recent_set = set(_QUIZ_HISTORY["recent_sentences"])
    unseen = [v for v in variants if _norm_quiz_sentence(v.get("speaker_b_full", "")) not in recent_set]
    if unseen:
        chosen = random.choice(unseen)
    else:
        pos_map = {s: i for i, s in enumerate(_QUIZ_HISTORY["recent_sentences"])}
        ordered = sorted(
            variants,
            key=lambda v: pos_map.get(_norm_quiz_sentence(v.get("speaker_b_full", "")), -1),
        )
        chosen = ordered[0]

    if allow_translate and chosen.get("source") == "corpus" and not chosen.get("translation_vi"):
        vi = _fetch_mymemory(chosen["speaker_b_full"], "vi", "de")
        if vi:
            chosen["translation_vi"] = vi
    return dict(chosen)


def _resolve_quiz_items_batch(
    words: List[Dict[str, Any]],
    level: str,
    settings: Optional[Dict[str, Any]] = None,
) -> Dict[str, Dict[str, Any]]:
    """Resolve diverse non-repeating sentence variants per word (Bank + Cached Corpus + Live Gemini/Tatoeba/Wiktionary)."""
    lvl = "B2-C1" if level == "B2-C1" else "B1-B2"
    recent_sents = set(_QUIZ_HISTORY["recent_sentences"])
    variants_by_key: Dict[str, List[Dict[str, Any]]] = {}
    words_needing_fetch: List[Dict[str, Any]] = []

    for w in words:
        w_str = str(w.get("word", "")).strip()
        w_key = w_str.lower()
        if not w_key or w_key in variants_by_key:
            continue
        pool: List[Dict[str, Any]] = []
        pool.extend(_build_bank_variants(w, lvl))
        cached_list = _QUIZ_CORPUS_CACHE.get(w_key, [])
        existing_norms = {_norm_quiz_sentence(v.get("speaker_b_full", "")) for v in pool}
        for cv in cached_list:
            ns = _norm_quiz_sentence(cv.get("speaker_b_full", ""))
            if ns and ns not in existing_norms:
                pool.append(cv)
                existing_norms.add(ns)

        variants_by_key[w_key] = pool
        has_unseen = any(_norm_quiz_sentence(v.get("speaker_b_full", "")) not in recent_sents for v in pool)
        if (not pool or not has_unseen) and " " not in w_str and not cached_list:
            words_needing_fetch.append(w)

    if words_needing_fetch and settings and settings.get("gemini_api_key"):
        gem_items = _fetch_gemini_quiz_batch(words_needing_fetch, lvl, str(settings["gemini_api_key"]))
        still_missing: List[Dict[str, Any]] = []
        for w in words_needing_fetch:
            wk = str(w["word"]).strip().lower()
            if wk in gem_items:
                item = gem_items[wk]
                _QUIZ_CORPUS_CACHE.setdefault(wk, []).append(item)
                variants_by_key[wk].append(item)
            else:
                still_missing.append(w)
        words_needing_fetch = still_missing

    single_uncached = [w for w in words_needing_fetch if " " not in str(w.get("word", "")).strip()]
    if single_uncached:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            future_map = {
                pool.submit(_resolve_corpus_variants, w): str(w["word"]).strip().lower()
                for w in single_uncached
            }
            for fut, wk in future_map.items():
                try:
                    c_items = fut.result(timeout=6.0)
                except Exception:
                    c_items = []
                if c_items:
                    existing_norms = {_norm_quiz_sentence(v.get("speaker_b_full", "")) for v in variants_by_key.get(wk, [])}
                    fresh_items = [ci for ci in c_items if _norm_quiz_sentence(ci["speaker_b_full"]) not in existing_norms]
                    if fresh_items:
                        _QUIZ_CORPUS_CACHE.setdefault(wk, []).extend(fresh_items)
                        variants_by_key.setdefault(wk, []).extend(fresh_items)

    resolved: Dict[str, Dict[str, Any]] = {}
    for w in words:
        wk = str(w.get("word", "")).strip().lower()
        if wk and wk not in resolved:
            resolved[wk] = _pick_fresh_variant(variants_by_key.get(wk, []))
    return resolved


def _build_question_for_type(
    idx: int,
    q_type: str,
    w: Dict[str, Any],
    lvl: str,
    dlg: Dict[str, Any],
    pos_words_pool: Dict[str, List[str]],
    pos_meanings_pool: Dict[str, List[str]],
    shown_sentences: List[str],
) -> Dict[str, Any]:
    """Build a single clean quiz question of q_type for word w."""
    role, _ = _classify_story_word(w)
    target = str(w["word"]).strip()

    if q_type == "article" and w.get("article") in ("der", "die", "das") and " " not in target:
        art_s = dlg.get("art_sentence", "")
        art_ans = dlg.get("art_ans", "")
        art_note = dlg.get("art_note", "")
        if not art_s or not art_ans:
            recent_sents = set(_QUIZ_HISTORY["recent_sentences"])
            unused_frames = [
                fr for fr in QUIZ_UNIVERSAL_ARTICLE_FRAMES
                if _norm_quiz_sentence(fr[0].format(word=target)) not in recent_sents
            ]
            tpl_frame, kase = random.choice(unused_frames or QUIZ_UNIVERSAL_ARTICLE_FRAMES)
            art_s = tpl_frame.format(word=target)
            art_ans = _decline_noun(w["article"], target, kase, definite=True).split(" ", 1)[0]
            case_label = {"nom": "Nominativ", "akk": "Akkusativ", "dat": "Dativ"}.get(kase, kase)
            art_note = f"Danh từ '{w['article']} {target}' ở cách {case_label} dùng mạo từ '{art_ans}'."
        all_cases = ["der", "die", "das", "den", "dem"]
        distractors = [opt for opt in all_cases if opt != art_ans]
        random.shuffle(distractors)
        options = [art_ans] + distractors[:3]
        random.shuffle(options)
        full_s = art_s.replace("_____", art_ans, 1)
        shown_sentences.append(full_s)
        return {
            "id": idx,
            "type": "article",
            "level": lvl,
            "word_id": w.get("id"),
            "prompt": "Chọn mạo từ đúng ngữ pháp và đúng cách trong câu thực tế sau:",
            "sentence_blank": art_s,
            "sentence_full": full_s,
            "word": target,
            "meaning_vi": w["meaning_vi"],
            "translation_vi": dlg.get("translation_vi", ""),
            "grammar_note": art_note,
            "options": options,
            "answer": art_ans,
            "mnemonic": w.get("mnemonic", ""),
        }

    if q_type == "listening":
        has_article = w.get("article") in ("der", "die", "das")
        require_article = bool(lvl == "B2-C1" and has_article)
        expected_answer = f"{w['article']} {target}" if require_article else target
        sp_a = dlg.get("speaker_a", "")
        sp_b = dlg.get("speaker_b_full", "")
        if sp_a and sp_b:
            audio_dialogue = f"{sp_a} {sp_b}"
            transcript = f"A: {sp_a}\nB: {sp_b}"
            shown_sentences.append(sp_b)
        elif sp_b:
            audio_dialogue = sp_b
            transcript = sp_b
            shown_sentences.append(sp_b)
        else:
            audio_dialogue = target
            transcript = target
        return {
            "id": idx,
            "type": "listening",
            "level": lvl,
            "word_id": w.get("id"),
            "prompt": (
                "Nghe đoạn hội thoại tiếng Đức (không hiện chữ) và gõ lại mạo từ gốc (der/die/das) + từ mục tiêu:"
                if require_article
                else "Nghe câu/hội thoại tiếng Đức (không hiện chữ) và gõ lại chính xác từ mục tiêu:"
            ),
            "audio_dialogue": audio_dialogue,
            "audio_target": target,
            "dialogue_transcript": transcript,
            "translation_vi": dlg.get("translation_vi", ""),
            "word": target,
            "article": w.get("article", ""),
            "meaning_vi": w["meaning_vi"],
            "native_audio_url": w.get("native_audio_url", ""),
            "require_article": require_article,
            "speed": 1.05 if lvl == "B2-C1" else 0.95,
            "answer": expected_answer,
            "mnemonic": w.get("mnemonic", ""),
        }

    if q_type == "flashcard":
        if dlg.get("speaker_b_full"):
            shown_sentences.append(dlg["speaker_b_full"])
        return {
            "id": idx,
            "type": "flashcard",
            "level": lvl,
            "word_id": w.get("id"),
            "word": target,
            "article": w.get("article", ""),
            "plural": w.get("plural", ""),
            "ipa": w.get("ipa", ""),
            "meaning_vi": w["meaning_vi"],
            "mnemonic": w.get("mnemonic", ""),
            "context_de": dlg.get("speaker_b_full", ""),
            "context_vi": dlg.get("translation_vi", ""),
            "native_audio_url": w.get("native_audio_url", ""),
        }

    if q_type == "dialogue" and dlg.get("source", "none") != "none" and dlg.get("speaker_b_blank"):
        require_typing = bool(lvl == "B2-C1" and idx % 2 == 1)
        is_inflected = bool(dlg.get("is_inflected_blank"))
        matched_form = dlg.get("matched_form", "") or target
        accepted_answers = [target]
        if matched_form and matched_form.lower() != target.lower():
            accepted_answers.append(matched_form)

        options: List[str] = []
        if not require_typing:
            same_pos_w = [x for x in pos_words_pool[role] if x.lower() != target.lower()]
            if len(same_pos_w) < 3:
                for r_fallback in pos_words_pool.values():
                    for x in r_fallback:
                        if x.lower() != target.lower() and x not in same_pos_w:
                            same_pos_w.append(x)
            random.shuffle(same_pos_w)
            options = [target] + same_pos_w[:3]
            random.shuffle(options)

        has_speaker_a = bool(dlg.get("speaker_a"))
        if require_typing:
            prompt_str = (
                "Tự gõ từ tiếng Đức phù hợp nhất để hoàn thành đoạn hội thoại:"
                if has_speaker_a
                else "Tự gõ từ tiếng Đức phù hợp nhất để hoàn thành câu thực tế sau:"
            )
        elif is_inflected:
            prompt_str = "Chọn từ gốc (Grundform) phù hợp nhất với ngữ cảnh câu thực tế sau:"
        elif has_speaker_a:
            prompt_str = "Chọn từ tiếng Đức tự nhiên nhất để hoàn thành đoạn hội thoại:"
        else:
            prompt_str = "Chọn từ tiếng Đức tự nhiên nhất để hoàn thành câu thực tế sau:"

        shown_sentences.append(dlg["speaker_b_full"])
        return {
            "id": idx,
            "type": "dialogue",
            "level": lvl,
            "word_id": w.get("id"),
            "word": target,
            "article": w.get("article", ""),
            "prompt": prompt_str,
            "speaker_a": dlg.get("speaker_a", ""),
            "speaker_b_blank": dlg["speaker_b_blank"],
            "speaker_b_full": dlg["speaker_b_full"],
            "translation_vi": dlg.get("translation_vi", ""),
            "meaning_vi": w["meaning_vi"],
            "matched_form": matched_form,
            "is_inflected_blank": is_inflected,
            "accepted_answers": accepted_answers,
            "require_typing": require_typing,
            "options": options,
            "answer": target,
            "mnemonic": w.get("mnemonic", ""),
        }

    correct_meaning = w["meaning_vi"]
    same_pos_m = [m for m in pos_meanings_pool[role] if m.lower() != correct_meaning.lower()]
    if len(same_pos_m) < 3:
        for r_fallback in pos_meanings_pool.values():
            for m in r_fallback:
                if m.lower() != correct_meaning.lower() and m not in same_pos_m:
                    same_pos_m.append(m)
    random.shuffle(same_pos_m)
    options_m = [correct_meaning] + same_pos_m[:3]
    random.shuffle(options_m)
    has_ctx = q_type == "meaning" and dlg.get("source", "none") != "none" and bool(dlg.get("speaker_b_full"))
    if has_ctx:
        shown_sentences.append(dlg["speaker_b_full"])
    return {
        "id": idx,
        "type": "meaning",
        "level": lvl,
        "word_id": w.get("id"),
        "prompt": (
            "Dựa vào câu hội thoại thực tế dưới đây, từ được nhấn mạnh có nghĩa là gì?"
            if has_ctx
            else "Chọn nghĩa tiếng Việt chính xác của từ sau:"
        ),
        "word": target,
        "article": w.get("article", ""),
        "speaker_a": dlg.get("speaker_a", "") if has_ctx else "",
        "speaker_b_full": dlg.get("speaker_b_full", "") if has_ctx else target,
        "translation_vi": dlg.get("translation_vi", "") if has_ctx else "",
        "options": options_m,
        "answer": correct_meaning,
        "mnemonic": w.get("mnemonic", ""),
    }


def generate_quiz(
    saved_words: List[Dict[str, Any]],
    mode: str = "mixed",
    count: int = 8,
    level: str = "B1-B2",
    settings: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Generate diverse, non-repeating everyday German quizzes with zero question-side hints."""
    if not saved_words:
        return {
            "mode": mode,
            "level": level,
            "questions": [],
            "message": "Sổ từ của bạn đang trống. Hãy tra và lưu ít nhất 1 từ trước khi làm Quiz nhé!",
        }

    lvl = "B2-C1" if level == "B2-C1" else "B1-B2"
    count = max(1, min(20, int(count)))

    pos_words_pool: Dict[str, List[str]] = {"noun": [], "verb": [], "adj": [], "adv": []}
    pos_meanings_pool: Dict[str, List[str]] = {"noun": [], "verb": [], "adj": [], "adv": []}
    for src in list(saved_words) + list(CURATED_DICTIONARY):
        role, _ = _classify_story_word(src)
        w_txt = str(src.get("word", "")).strip()
        m_txt = str(src.get("meaning_vi", "")).strip()
        if w_txt and " " not in w_txt and w_txt not in pos_words_pool[role]:
            pos_words_pool[role].append(w_txt)
        if m_txt and m_txt not in pos_meanings_pool[role]:
            pos_meanings_pool[role].append(m_txt)

    shown_sentences: List[str] = []

    if mode == "article":
        nouns = [w for w in saved_words if w.get("article") in ("der", "die", "das") and " " not in str(w.get("word", "")).strip()]
        practice_note = ""
        if not nouns:
            nouns = [
                {**c, "id": None}
                for c in CURATED_DICTIONARY
                if c.get("article") in ("der", "die", "das")
            ][:count]
            practice_note = "Bạn chưa lưu danh từ nào có der/die/das, nên hệ thống dùng tạm danh từ mẫu để bạn luyện tập."
        chosen = _pick_diverse_quiz_words(nouns, count)
        resolved_map = _resolve_quiz_items_batch(chosen, lvl, settings)
        questions = [
            _build_question_for_type(
                idx,
                "article",
                w,
                lvl,
                resolved_map.get(str(w["word"]).strip().lower(), {}),
                pos_words_pool,
                pos_meanings_pool,
                shown_sentences,
            )
            for idx, w in enumerate(chosen, start=1)
        ]
        _record_quiz_history(chosen, shown_sentences, len(saved_words))
        return {"mode": mode, "level": lvl, "questions": questions, "message": practice_note}

    if mode in ("listening", "flashcard", "meaning", "dialogue"):
        chosen = _pick_diverse_quiz_words(saved_words, count)
        resolved_map = _resolve_quiz_items_batch(chosen, lvl, settings)
        questions = [
            _build_question_for_type(
                idx,
                mode,
                w,
                lvl,
                resolved_map.get(str(w["word"]).strip().lower(), {}),
                pos_words_pool,
                pos_meanings_pool,
                shown_sentences,
            )
            for idx, w in enumerate(chosen, start=1)
        ]
        _record_quiz_history(chosen, shown_sentences, len(saved_words))
        return {"mode": mode, "level": lvl, "questions": questions, "message": ""}

    # Default "mixed": diverse blend of dialogue, listening, article, and meaning in one session
    chosen = _pick_diverse_quiz_words(saved_words, count)
    resolved_map = _resolve_quiz_items_batch(chosen, lvl, settings)

    noun_indices = [
        i for i, w in enumerate(chosen)
        if w.get("article") in ("der", "die", "das") and " " not in str(w.get("word", "")).strip()
    ]
    assigned_types: List[str] = [""] * len(chosen)
    art_quota = min(len(noun_indices), max(1, round(len(chosen) * 0.2))) if len(chosen) >= 4 else 0
    for ni in noun_indices[:art_quota]:
        assigned_types[ni] = "article"

    remaining_cycle = ["dialogue", "listening", "meaning", "dialogue", "listening", "dialogue"]
    rc_idx = 0
    for i in range(len(chosen)):
        if not assigned_types[i]:
            assigned_types[i] = remaining_cycle[rc_idx % len(remaining_cycle)]
            rc_idx += 1

    questions = []
    for i, w in enumerate(chosen):
        wk = str(w["word"]).strip().lower()
        q = _build_question_for_type(
            i + 1,
            assigned_types[i],
            w,
            lvl,
            resolved_map.get(wk, {}),
            pos_words_pool,
            pos_meanings_pool,
            shown_sentences,
        )
        questions.append(q)

    random.shuffle(questions)
    for idx, q in enumerate(questions, start=1):
        q["id"] = idx
    _record_quiz_history(chosen, shown_sentences, len(saved_words))
    return {"mode": "mixed", "level": lvl, "questions": questions, "message": ""}






STORY_CATEGORY_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "place": (
        "haus", "bahnhof", "flughafen", "bäckerei", "bibliothek", "apotheke",
        "wohnung", "buchhandlung", "flohmarkt", "schule", "stadt", "garten",
        "meer", "wald", "berg", "zimmer", "platz", "café", "markt", "straße",
        "kirche", "museum", "hotel", "restaurant", "heimat", "land", "welt",
    ),
    "food": (
        "frühstück", "brötchen", "kaffee", "erdbeere", "schokolade", "lebensmittel",
        "brot", "wasser", "apfel", "kuchen", "tee", "milch", "suppe", "essen",
        "gemüse", "obst", "käse", "bier", "wein", "saft",
    ),
    "nature_animal": (
        "schmetterling", "schildkröte", "eichhörnchen", "schnecke", "löwe", "hund",
        "katze", "vogel", "fisch", "pferd", "bär", "tier", "sonnenuntergang",
        "sonnenschein", "wetter", "baum", "blume", "sonne", "mond", "stern",
        "regen", "wind", "himmel", "feuer", "biene",
    ),
    "object": (
        "handschuh", "regenschirm", "schlüssel", "fahrrad", "wörterbuch", "kühlschrank",
        "staubsauger", "glühbirne", "spielzeug", "zeitung", "flugzeug", "u-bahn",
        "auto", "buch", "tisch", "stuhl", "schuh", "schirm", "zeug", "uhr",
        "fenster", "tür", "handy", "foto", "geschenk",
    ),
    "person": (
        "mädchen", "nachbar", "freund", "arzt", "ärztin", "kind", "mutter",
        "vater", "mensch", "lehrer", "bruder", "schwester", "junge", "frau", "mann",
    ),
    "time_event": (
        "wochenende", "geburtstag", "feierabend", "verabredung", "tag", "jahr",
        "morgen", "abend", "nacht", "urlaub", "abenteuer", "reise", "fahrt",
    ),
    "feeling_abstract": (
        "gemütlichkeit", "fernweh", "traum", "hoffnung", "geduld", "freundschaft",
        "überraschung", "erinnerung", "gesundheit", "entscheidung", "verantwortung",
        "erfahrung", "herausforderung", "gelegenheit", "wissenschaft", "gedächtnis",
        "wunsch", "angst", "glück", "liebe", "aufgabe", "möglichkeit", "entschuldigung",
        "musik", "kunst", "sprache", "arbeit", "zeit", "leben", "kraft", "licht", "geld",
    ),
}


def _clean_vi_meaning(meaning_vi: str) -> str:
    """Extract a concise lowercase Vietnamese gloss suitable for embedding inside prose."""
    text = re.sub(r"\([^)]*\)", "", str(meaning_vi or "")).strip()
    for sep in (";", "/", ","):
        if sep in text:
            text = text.split(sep, 1)[0].strip()
    text = re.sub(r"\s+", " ", text).strip(" .,:;")
    if not text:
        return "từ này"
    return text[0].lower() + text[1:]


def _decline_noun(article: str, word: str, kase: str = "nom", definite: bool = True) -> str:
    """Return grammatically declined German article + noun for nom/akk/dat."""
    art = (article or "").strip().lower()
    if "số nhiều" in art or "plural" in art:
        return f"den {word}" if kase == "dat" else f"die {word}"
    if art not in ("der", "die", "das"):
        return word

    def_table = {
        "der": {"nom": "der", "akk": "den", "dat": "dem", "gen": "des"},
        "die": {"nom": "die", "akk": "die", "dat": "der", "gen": "der"},
        "das": {"nom": "das", "akk": "das", "dat": "dem", "gen": "des"},
    }
    indef_table = {
        "der": {"nom": "ein", "akk": "einen", "dat": "einem", "gen": "eines"},
        "die": {"nom": "eine", "akk": "eine", "dat": "einer", "gen": "einer"},
        "das": {"nom": "ein", "akk": "ein", "dat": "einem", "gen": "eines"},
    }
    chosen = (def_table if definite else indef_table)[art].get(kase, art)
    return f"{chosen} {word}"


def _classify_story_word(w: Dict[str, Any]) -> Tuple[str, str]:
    """Return (role, semantic_category) where role in {'verb','adj','adv','noun'}."""
    pos = str(w.get("part_of_speech", "")).lower()
    word_lower = str(w.get("word", "")).lower()
    tags_text = " ".join(str(t).lower() for t in (w.get("tags") or []))

    if "động từ" in pos:
        return "verb", "action"
    if "liên từ" in pos or ("trạng từ" in pos and "tính từ" not in pos):
        return "adv", "adverb"
    if "tính từ" in pos:
        return "adj", "adjective"

    for cat, keywords in STORY_CATEGORY_KEYWORDS.items():
        if any(kw in word_lower for kw in keywords):
            return "noun", cat

    if "ẩm thực" in tags_text:
        return "noun", "food"
    if "nơi chốn" in tags_text or "du lịch" in tags_text:
        return "noun", "place"
    if "động vật" in tags_text or "thiên nhiên" in tags_text or "thời tiết" in tags_text:
        return "noun", "nature_animal"
    if "đồ vật" in tags_text or "giao thông" in tags_text or "quần áo" in tags_text:
        return "noun", "object"
    if "con người" in tags_text:
        return "noun", "person"
    if "cảm xúc" in tags_text or "tư duy" in tags_text or "văn hóa" in tags_text:
        return "noun", "feeling_abstract"
    if "thời gian" in tags_text or "lễ hội" in tags_text:
        return "noun", "time_event"

    return "noun", "generic_noun"


STORY_ARC_ORDER = {
    "time_event": 0,
    "object": 1,
    "food": 2,
    "action": 3,
    "place": 4,
    "nature_animal": 5,
    "person": 6,
    "adjective": 7,
    "feeling_abstract": 8,
    "adverb": 9,
    "generic_noun": 6,
}


COHERENT_STORY_PLOTS: Dict[str, Dict[str, Any]] = {
    "alltag": {
        "title_de": "Ein besonderer Tag in der Stadt",
        "title_vi": "Một ngày đặc biệt trong thành phố",
        "intro": {
            "A1": ("Heute Morgen bin ich früh aufgestanden und wollte einen schönen Tag in der Stadt erleben.", "Sáng nay tôi dậy sớm và muốn tận hưởng một ngày thật đẹp trong thành phố."),
            "A2": ("Heute hatte ich mir vorgenommen, den ganzen Tag ohne Eile in der Stadt zu verbringen.", "Hôm nay tôi tự nhủ sẽ dành cả ngày thong thả dạo chơi trong thành phố."),
            "B1": ("Eigentlich sah heute alles nach einem ganz normalen Tag aus, doch schon am Morgen nahm mein Spaziergang durch die Stadt eine schöne Wendung.", "Ban đầu hôm nay trông có vẻ chỉ là một ngày bình thường, thế nhưng ngay từ buổi sáng chuyến dạo phố của tôi đã rẽ sang một hướng thật thú vị."),
        },
        "outro": {
            "A1": ("Am Abend ging ich müde, aber sehr glücklich wieder nach Hause.", "Đến tối, tôi trở về nhà tuy hơi mệt nhưng lòng rất vui."),
            "A2": ("Als es dunkel wurde, kehrte ich zufrieden nach Hause zurück und freute mich über diesen gelungenen Tag.", "Khi trời tối dần, tôi hài lòng trở về nhà và thấy thật vui vì một ngày trọn vẹn."),
            "B1": ("Als ich am späten Abend nach Hause kam, merkte ich erst, wie viele kleine Eindrücke diesen Tag so besonders gemacht hatten.", "Khi về đến nhà vào tối muộn, tôi mới nhận ra biết bao khoảnh khắc nhỏ bé đã khiến ngày hôm nay trở nên đặc biệt đến vậy."),
        },
        "beats": {
            "time_event": [
                ("Gerade weil {nom} so ruhig begann, wollte ich die freie Zeit richtig genießen.", "Chính vì {vi} bắt đầu thật yên ả, tôi muốn tận hưởng trọn vẹn khoảng thời gian rảnh rỗi này."),
                ("Schon seit Tagen hatte ich mich auf {akk} gefreut.", "Suốt nhiều ngày qua tôi đã háo hức mong chờ {vi}."),
            ],
            "object": [
                ("Bevor ich die Tür schloss, steckte ich schnell {akk} ein, damit ich für alles bereit war.", "Trước khi khép cửa, tôi nhanh tay mang theo {vi} để sẵn sàng cho mọi tình huống."),
                ("Unterwegs fiel mir ein, dass ich {akk} zum Glück nicht zu Hause vergessen hatte.", "Trên đường đi, tôi chợt nhớ ra may sao mình đã không bỏ quên {vi} ở nhà."),
            ],
            "food": [
                ("An einer kleinen Ecke hielt ich kurz an und holte mir {akk_indef} für unterwegs.", "Ở một góc phố nhỏ, tôi dừng lại một chút và mua {vi} để thưởng thức trên đường."),
                ("Wenig später bekam ich Appetit und bestellte mir {akk_indef} in einem ruhigen Lokal.", "Một lát sau thấy hơi đói, tôi ghé vào một quán yên tĩnh và gọi {vi}."),
            ],
            "place": [
                ("Mein Weg führte mich direkt an {dat} vorbei, wo um diese Uhrzeit schon viel los war.", "Con đường dẫn tôi đi ngang qua {vi}, nơi giờ này đã rất nhộn nhịp."),
                ("Gegen Mittag erreichte ich {akk} und schaute mich dort neugierig um.", "Đến gần trưa, tôi tới {vi} và tò mò ngắm nhìn xung quanh."),
            ],
            "nature_animal": [
                ("Nicht weit vom Gehweg entfernt entdeckte ich plötzlich {akk_indef} und blieb kurz stehen, um diesen Moment zu genießen.", "Cách lối đi không xa, tôi bất chợt bắt gặp {vi} nên dừng lại đôi chút để ngắm nhìn khoảnh khắc ấy."),
                ("Direkt unter den Bäumen zeigte sich {nom_indef}, was der ganzen Straße eine lebendige Stimmung gab.", "Ngay dưới tán cây bỗng xuất hiện {vi}, khiến cả con phố trở nên thật sinh động."),
            ],
            "person": [
                ("Kurz darauf traf ich zufällig {akk_indef}, und wir unterhielten uns ein paar Minuten sehr herzlich.", "Ngay sau đó tôi tình cờ gặp {vi}, và hai người đã trò chuyện vài phút thật thân tình."),
                ("Auf einer Bank saß {nom_indef} und lächelte mir freundlich zu.", "Trên một chiếc ghế dài có {vi} đang ngồi và mỉm cười thân thiện với tôi."),
            ],
            "feeling_abstract": [
                ("Als ich mich danach ans Fenster setzte und hinausschaute, spürte ich sofort {akk_indef}.", "Khi ngồi bên khung cửa sổ nhìn ra ngoài, tôi lập tức cảm nhận được {vi}."),
                ("Dieser ruhige Augenblick weckte in mir {akk_indef}, was mir noch lange im Herzen blieb.", "Khoảnh khắc yên bình ấy đã khơi dậy trong tôi {vi}, thứ cảm xúc còn đọng lại mãi trong lòng."),
            ],
            "generic_noun": [
                ("Dabei spielte auch {nom} eine wichtige Rolle und passte perfekt zu meiner Stimmung.", "Trong lúc đó, {vi} cũng đóng một vai trò quan trọng và hợp với tâm trạng của tôi đến lạ."),
                ("Später erinnerte mich ein kleines Detail wieder an {akk}, und ich musste schmunzeln.", "Lát sau, một chi tiết nhỏ lại gợi cho tôi nhớ đến {vi} khiến tôi mỉm cười."),
            ],
            "action": [
                ("Nach einer kurzen Pause wollte ich endlich {word}, damit der Tag richtig sinnvoll bleibt.", "Sau khi nghỉ ngơi một lát, tôi muốn {vi} ngay để một ngày trôi qua thật ý nghĩa."),
                ("Am Nachmittag konnte ich dann in aller Ruhe {word}, was mir sofort neue Energie gab.", "Đến buổi chiều, tôi mới có thể thong thả {vi}, điều đó lập tức tiếp thêm cho tôi năng lượng mới."),
            ],
            "adjective": [
                ("Die ganze Atmosphäre auf dem Platz war zu dieser Zeit erstaunlich {word_lower}.", "Cả bầu không khí trên quảng trường vào lúc ấy thật {vi} đến bất ngờ."),
                ("Alles fühlte sich für einen Moment wunderbar {word_lower} und entspannt an.", "Mọi thứ trong khoảnh khắc đó bỗng trở nên thật {vi} và thư thái."),
            ],
            "adverb": [
                ("Zuerst dachte ich über alles nach – und {word_lower} blieb mir dieser Nachmittag besonders klar im Gedächtnis.", "Ban đầu tôi suy nghĩ về mọi chuyện, và {vi} buổi chiều ấy đọng lại rất rõ trong trí nhớ của tôi."),
                ("{word_cap} ließ ich mir die gute Laune davon kein bisschen verderben.", "{vi_cap}, tôi chẳng để điều đó làm mất đi tâm trạng vui vẻ của mình chút nào."),
            ],
        },
    },
    "reise": {
        "title_de": "Wochenendausflug mit dem Zug",
        "title_vi": "Chuyến đi cuối tuần bằng tàu hỏa",
        "intro": {
            "A1": ("Am Samstagmorgen stieg ich mit meinem kleinen Rucksack in den Zug nach Heidelberg.", "Sáng thứ Bảy, tôi mang chiếc ba lô nhỏ lên chuyến tàu đi Heidelberg."),
            "A2": ("Mit einem heißen Getränk in der Hand stieg ich früh am Morgen in den Zug, um endlich eine neue Stadt zu entdecken.", "Tay cầm ly đồ uống nóng, tôi lên tàu từ sáng sớm để khám phá một thành phố mới."),
            "B1": ("Noch bevor die Sonne richtig aufging, saß ich bereits am Fensterplatz meines Zuges und blickte voller Vorfreude auf die vorbeiziehende Landschaft.", "Ngay trước khi mặt trời lên hẳn, tôi đã ngồi bên cửa sổ toa tàu, háo hức ngắm nhìn phong cảnh lướt qua."),
        },
        "outro": {
            "A1": ("Auf der Rückfahrt war ich sicher: Diese kleine Reise vergesse ich nicht.", "Trên chuyến tàu về, tôi chắc chắn rằng mình sẽ không quên chuyến đi nhỏ này."),
            "A2": ("Auf der Heimfahrt schaute ich mir noch einmal die Fotos an und wusste, dass ich bald wiederkommen möchte.", "Trên đường về nhà, tôi xem lại những bức ảnh và biết rằng mình sẽ sớm quay lại nơi này."),
            "B1": ("Als der Zug abends wieder in meinen Heimatbahnhof einfuhr, fühlte sich diese kurze Auszeit fast wie ein ganzer Urlaub an.", "Khi đoàn tàu tối muộn trở về ga quê nhà, chuyến đi ngắn ngủi ấy mang lại cảm giác trọn vẹn chẳng khác nào một kỳ nghỉ dài."),
        },
        "beats": {
            "time_event": [
                ("Gerade weil {nom} so perfekt für einen Ausflug war, hatte ich die Fahrkarte schon Tage vorher gebucht.", "Chính vì {vi} quá lý tưởng cho một chuyến dã ngoại nên tôi đã đặt vé tàu từ mấy hôm trước."),
                ("Ich wollte {akk} nutzen, um dem Alltag kurz zu entfliehen.", "Tôi muốn tận dụng {vi} để tạm rời xa nhịp sống thường ngày một chút."),
            ],
            "object": [
                ("In meinem Rucksack lag {nom} ganz oben, weil man auf Reisen nie weiß, was man braucht.", "Trong ba lô, tôi đặt {vi} ở ngay ngăn trên cùng vì đi xa chẳng biết khi nào sẽ cần tới."),
                ("Kaum angekommen, holte ich {akk} heraus und orientierte mich am Stadtplan.", "Vừa đặt chân tới nơi, tôi liền lấy {vi} ra và xem đường đi."),
            ],
            "food": [
                ("Am Zielbahnhof roch es verlockend, also gönnte ich mir sofort {akk_indef} auf die Hand.", "Tại nhà ga đích đến, mùi thơm quyến rũ khiến tôi tự thưởng ngay {vi}."),
                ("Bei einer kleinen Rast auf der Altstadtterrasse probierte ich {akk_indef} aus der Region.", "Lúc nghỉ chân ở khu phố cổ, tôi thử thưởng thức {vi} đặc sản địa phương."),
            ],
            "place": [
                ("Mein erster Spaziergang führte mich direkt an {dat} vorbei, wo die Straßen schon richtig lebendig waren.", "Chặng đi bộ đầu tiên đưa tôi đi ngang qua {vi}, nơi đường phố đã rất nhộn nhịp."),
                ("Später erkundete ich auch die Umgebung rund um {akk}, abseits der großen Touristenstraßen.", "Sau đó tôi còn khám phá cả khu vực quanh {vi}, tách biệt khỏi những con phố đông khách du lịch."),
            ],
            "nature_animal": [
                ("Auf dem Aussichtspunkt bemerkte ich {akk_indef} und hielt diesen Anblick sofort mit der Kamera fest.", "Trên đài ngắm cảnh, tôi bắt gặp {vi} và lập tức giơ máy ảnh ghi lại khoảnh khắc đó."),
                ("Entlang des Flusses begegnete mir {nom_indef} – ein ruhiges Bild mitten auf der Reise.", "Dọc bờ sông tôi bắt gặp {vi}, tạo nên một khung cảnh thật bình yên giữa chuyến đi."),
            ],
            "person": [
                ("Am Marktplatz half mir {nom_indef} freundlich weiter und gab mir einen echten Geheimtipp.", "Ở quảng trường chợ, {vi} đã nhiệt tình chỉ đường và mách cho tôi một địa điểm rất hay."),
                ("Im Zugabteil kam ich mit {dat_indef} ins Gespräch über die schönsten Ecken der Stadt.", "Trong khoang tàu, tôi bắt chuyện với {vi} về những góc đẹp nhất của thành phố."),
            ],
            "feeling_abstract": [
                ("Beim Blick über die alten Dächer überkam mich plötzlich ein tiefes Gefühl von {word}.", "Khi phóng tầm mắt qua những mái nhà cổ, trong lòng tôi bỗng dâng lên cảm giác về {vi}."),
                ("Genau wegen solcher Momente voller {word} liebe ich es, neue Orte zu besuchen.", "Chính vì những khoảnh khắc tràn đầy {vi} như thế mà tôi luôn yêu thích việc đặt chân tới những vùng đất mới."),
            ],
            "generic_noun": [
                ("Während der gesamten Fahrt begleitete mich der Gedanke an {akk}.", "Trong suốt chặng đường, suy nghĩ về {vi} cứ đi cùng tôi."),
                ("Am Ende hatte sogar {nom} seinen festen Platz in meinem Reisetagebuch.", "Cuối cùng thì ngay cả {vi} cũng có một vị trí riêng trong cuốn nhật ký hành trình của tôi."),
            ],
            "action": [
                ("Vor der Weiterfahrt wollte ich unbedingt noch {word}, um nichts zu verpassen.", "Trước khi đi tiếp, tôi nhất định muốn {vi} để không bỏ lỡ điều gì."),
                ("Am Nachmittag hatte ich genug Zeit, um gemütlich zu {word}.", "Đến buổi chiều, tôi có đủ thời gian để thong thả {vi}."),
            ],
            "adjective": [
                ("Die Stimmung in den kleinen Gassen war den ganzen Nachmittag über wunderbar {word_lower}.", "Không khí trong những con hẻm nhỏ suốt buổi chiều thật {vi}."),
                ("Besonders der Blick vom Berg wirkte unglaublich {word_lower}.", "Đặc biệt là khung cảnh nhìn từ trên núi xuống trông thật {vi}."),
            ],
            "adverb": [
                ("Der Zug hatte zwar fünf Minuten Verspätung, aber {word_lower} erreichte ich mein Ziel ohne Stress.", "Dù tàu trễ năm phút, nhưng {vi} tôi vẫn đến nơi thật nhẹ nhàng không chút vội vã."),
                ("{word_cap} lief meine Planung besser, als ich es erwartet hatte.", "{vi_cap}, kế hoạch của tôi diễn ra suôn sẻ hơn cả mong đợi."),
            ],
        },
    },
    "dialog": {
        "title_de": "Kaffeepause mit Lukas",
        "title_vi": "Giờ nghỉ cà phê cùng Lukas",
        "intro": {
            "A1": ("Lukas: Hallo Minh! Schön, dass du Zeit für einen Kaffee hast. Wie war dein Tag bisher?", "Lukas: Chào Minh! Vui quá hôm nay bạn rảnh đi uống cà phê. Hôm nay của bạn thế nào?"),
            "A2": ("Lukas: Hallo Minh! Setz dich doch. Ich war heute schon den ganzen Morgen unterwegs – und wie lief dein Tag?", "Lukas: Chào Minh! Ngồi xuống đi. Sáng giờ mình chạy ngoài đường suốt, còn hôm nay của bạn sao rồi?"),
            "B1": ("Lukas: Endlich treffen wir uns wieder, Minh! Erzähl mal ehrlich: Was hast du heute erlebt, seit wir uns das letzte Mal gesehen haben?", "Lukas: Cuối cùng tụi mình cũng gặp lại nhau rồi Minh ơi! Kể thật nghe xem hôm nay bạn đã trải qua chuyện gì nào?"),
        },
        "outro": {
            "A1": ("Lukas: Das klingt nach einem richtig guten Tag! Bis morgen beim Deutschkurs!", "Lukas: Nghe đúng là một ngày tuyệt vời! Hẹn gặp lại ngày mai ở lớp tiếng Đức nhé!"),
            "A2": ("Lukas: Haha, genau so soll es sein! Lass uns noch einen zweiten Kaffee bestellen.", "Lukas: Haha, đúng chuẩn phải thế! Tụi mình gọi thêm ly cà phê nữa nhé."),
            "B1": ("Lukas: Wenn man so aufmerksam durch den Alltag geht wie du, wird selbst ein gewöhnlicher Tag zu einer kleinen Geschichte.", "Lukas: Nếu lúc nào cũng để ý từng điều nhỏ nhặt quanh mình như bạn thì ngay cả một ngày bình thường cũng thành một câu chuyện hay."),
        },
        "beats": {
            "time_event": [
                ("Minh: Danke, super! Ich freue mich schon riesig auf {akk}, da habe ich endlich frei.", "Minh: Cảm ơn bạn, ổn lắm! Mình đang háo hức chờ {vi} vì lúc đó mới được nghỉ."),
                ("Lukas: Mir geht es genauso, besonders wenn {nom} vor der Tür steht.", "Lukas: Mình cũng y vậy, nhất là mỗi khi {vi} sắp đến gần."),
            ],
            "object": [
                ("Minh: Stell dir vor, heute früh habe ich fast {akk} zu Hause vergessen, doch zum Glück fiel es mir noch rechtzeitig vor der Tür ein.", "Minh: Tưởng tượng xem, sáng nay mình suýt nữa để quên {vi} ở nhà, may mà vừa ra tới cửa đã nhớ ra kịp."),
                ("Lukas: Echt? Ohne {akk} gehe ich morgens gar nicht erst aus der Wohnung!", "Lukas: Thật á? Không có {vi} là buổi sáng mình chẳng bước chân ra khỏi nhà đâu!"),
            ],
            "food": [
                ("Minh: Auf dem Herweg habe ich mir übrigens noch {akk_indef} geholt – willst du auch probieren?", "Minh: À trên đường tới đây mình còn mua thêm {vi}, bạn có muốn thử cùng không?"),
                ("Lukas: Oh ja, gern! Zu einer guten Unterhaltung passt {nom_indef} immer perfekt.", "Lukas: Ồ có chứ! Vừa trò chuyện vừa thưởng thức {vi} thì còn gì bằng."),
            ],
            "place": [
                ("Minh: Vorhin bin ich extra einen kleinen Umweg an {dat} vorbei gegangen, weil ich noch etwas frische Luft schnappen wollte.", "Minh: Lúc nãy mình cố tình đi vòng ngang qua {vi} một chút để hít thở không khí trong lành."),
                ("Lukas: Ach wirklich? An {dat} komme ich auch fast jeden Tag vorbei.", "Lukas: À thế hả? Mình cũng gần như ngày nào cũng đi ngang qua {vi} đấy."),
            ],
            "nature_animal": [
                ("Minh: Und direkt vor dem Café habe ich vorhin {akk_indef} gesehen, das sah richtig süß aus.", "Minh: Mà ngay trước quán cà phê lúc nãy mình vừa nhìn thấy {vi}, trông dễ thương cực kỳ."),
                ("Lukas: Kein Wunder bei diesem Licht – {nom_indef} fällt einem in der Stadt sofort auf.", "Lukas: Thảo nào dưới ánh nắng thế này, bắt gặp {vi} giữa phố là chú ý ngay."),
            ],
            "person": [
                ("Minh: Außerdem habe ich unterwegs {akk_indef} getroffen und wir haben kurz geplaudert.", "Minh: Ngoài ra trên đường mình còn gặp {vi} và tụi mình đứng nói chuyện đôi câu."),
                ("Lukas: Wie schön! Solche spontanen Treffen mit {dat_indef} mag ich total.", "Lukas: Hay quá! Mình rất thích những lần tình cờ gặp {vi} như thế."),
            ],
            "feeling_abstract": [
                ("Minh: Weißt du, in diesem Café spürt man sofort {akk_indef}, deshalb komme ich so gern hierher.", "Minh: Bạn biết không, ngồi trong quán này là cảm nhận được ngay {vi}, bảo sao mình thích tới đây thế."),
                ("Lukas: Da hast du recht – ein bisschen {word} tut nach einer langen Woche richtig gut.", "Lukas: Bạn nói chuẩn đấy, một chút {vi} sau cả tuần dài thực sự rất dễ chịu."),
            ],
            "generic_noun": [
                ("Minh: Ach ja, ich wollte dich noch etwas über {akk} fragen.", "Minh: À đúng rồi, mình còn định hỏi bạn một chút về {vi}."),
                ("Lukas: Klar, mit {dat} kenne ich mich inzwischen ganz gut aus!", "Lukas: Được chứ, giờ mình cũng khá rành về {vi} rồi đấy!"),
            ],
            "action": [
                ("Minh: Nachher muss ich allerdings noch schnell {word}, bevor die Geschäfte schließen.", "Minh: Nhưng lát nữa mình vẫn phải tranh thủ {vi} trước khi các cửa hàng đóng cửa."),
                ("Lukas: Wenn du willst, können wir das nach dem Kaffee zusammen {word}.", "Lukas: Nếu bạn muốn, uống xong cà phê tụi mình có thể cùng nhau {vi}."),
            ],
            "adjective": [
                ("Minh: Auf jeden Fall finde ich die Stimmung hier heute richtig {word_lower}.", "Minh: Dù sao thì mình thấy không khí ở đây hôm nay thật sự rất {vi}."),
                ("Lukas: Stimmt, heute wirkt alles irgendwie besonders {word_lower}.", "Lukas: Đúng rồi, hôm nay tự dưng mọi thứ trông thật {vi}."),
            ],
            "adverb": [
                ("Minh: Ich hatte heute wenig geschlafen, aber {word_lower} bin ich jetzt hellwach.", "Minh: Hôm nay mình ngủ hơi ít, nhưng {vi} bây giờ mình tỉnh táo hẳn rồi."),
                ("Lukas: {word_cap} bist du ja pünktlich hier angekommen – das zählt!", "Lukas: {vi_cap} thì bạn vẫn đến đây đúng giờ, thế là quá ổn rồi!"),
            ],
        },
    },
    "lustig": {
        "title_de": "Ein ziemlich chaotischer Morgen",
        "title_vi": "Một buổi sáng hơi rối tung nhưng vui nhộn",
        "intro": {
            "A1": ("Heute Morgen lief bei mir erst mal alles ein bisschen schief, aber am Ende musste ich laut lachen.", "Sáng nay mọi chuyện ban đầu hơi rối tung một chút, nhưng cuối cùng tôi lại bật cười thành tiếng."),
            "A2": ("Eigentlich sollte heute ein ganz ruhiger Tag werden, doch schon nach zehn Minuten verwandelte sich mein Morgen in eine kleine Komödie.", "Đáng ra hôm nay là một ngày yên ả, thế mà chỉ sau mười phút buổi sáng của tôi đã biến thành một vở hài kịch nho nhỏ."),
            "B1": ("Manchmal plant man seinen Tag bis ins kleinste Detail, und dann beschließt das Leben, ein völlig anderes Drehbuch zu schreiben.", "Đôi khi người ta lên kế hoạch tỉ mỉ từng chút một, rồi cuộc đời lại quyết định viết ra một kịch bản hoàn toàn khác."),
        },
        "outro": {
            "A1": ("Am Ende war alles wieder gut, und ich hatte eine lustige Geschichte zu erzählen.", "Cuối cùng mọi chuyện đều ổn thỏa và tôi lại có một câu chuyện vui để kể."),
            "A2": ("So chaotisch der Start auch war – am Ende lächelte ich und merkte, wie lebendig dieser Tag gewesen war.", "Dù khởi đầu có lộn xộn đến đâu thì cuối cùng tôi vẫn mỉm cười vì thấy ngày hôm nay thật sống động."),
            "B1": ("Rückblickend war genau dieses kleine Durcheinander der Grund, warum ich mich noch jahrelang grinsend an diesen Tag erinnern werde.", "Nghĩ lại thì chính sự rối rắm nho nhỏ ấy lại là lý do khiến nhiều năm sau tôi vẫn sẽ bật cười khi nhớ về ngày hôm nay."),
        },
        "beats": {
            "time_event": [
                ("Schon beim Aufwachen merkte ich, dass {nom} eindeutig zu früh begonnen hatte.", "Ngay lúc tỉnh giấc tôi đã nhận ra {vi} rõ ràng bắt đầu quá sớm rồi."),
                ("Ausgerechnet für {akk} hatte ich mir den Wecker natürlich falsch gestellt.", "Đúng ngay dịp {vi} thì tôi lại đặt nhầm chuông báo thức."),
            ],
            "object": [
                ("In meiner Hektik griff ich blind nach {dat} und merkte erst später, dass ich im Halbschlaf völlig falsch gegriffen hatte.", "Trong lúc cuống cuồng tôi vơ vội lấy {vi}, lát sau mới nhận ra mình ngái ngủ nên cầm nhầm mất rồi."),
                ("Halb angezogen suchte ich verzweifelt {akk}, bis mir auffiel, dass meine Suche völlig unnötig war.", "Mặc đồ dở dang, tôi cuống lên tìm {vi} khắp nơi cho tới khi nhận ra nãy giờ tìm nhầm chỗ."),
            ],
            "food": [
                ("Als Trost schnappte ich mir schnell {akk_indef}, fiel dabei aber fast über meine eigenen Schuhe.", "Để tự an ủi, tôi vội chộp lấy {vi} nhưng suýt nữa thì vấp ngã vào chính đôi giày của mình."),
                ("Immerhin schmeckte {nom} so gut, dass mein Ärger sofort halb verflogen war.", "Ít ra thì {vi} ngon đến mức cơn bực của tôi bay biến mất một nửa ngay lập tức."),
            ],
            "place": [
                ("Kurz darauf stand ich völlig außer Atem vor {dat} und stellte fest, dass ich fünf Minuten zu früh war.", "Ngay sau đó tôi đứng thở hổn hển trước {vi} rồi phát hiện ra mình còn đến sớm tận năm phút."),
                ("Statt direkt abzubiegen, landete ich aus Versehen genau bei {dat}.", "Thay vì rẽ thẳng, tôi lại vô tình đi lạc đúng tới {vi}."),
            ],
            "nature_animal": [
                ("Als ob das nicht reichte, beobachtete mich plötzlich {nom_indef} ganz neugierig vom Wegesrand.", "Như thể chừng đó chưa đủ, bỗng có {vi} từ bên vệ đường nhìn tôi đầy tò mò."),
                ("Wenig später sorgte auch noch {nom_indef} für ein kleines Grinsen bei allen Passanten.", "Một lát sau, thêm cả {vi} lại khiến mấy người đi đường bật cười theo."),
            ],
            "person": [
                ("Zum Glück sah {nom_indef} die ganze Szene und lachte so herzlich mit, dass mir nichts mehr peinlich war.", "May thay {vi} chứng kiến cả cảnh đó và cười sảng khoái cùng tôi khiến tôi hết sạch ngại ngùng."),
                ("Selbst {nom} konnte sich ein Schmunzeln nicht verkneifen und winkte mir fröhlich zu.", "Đến cả {vi} cũng không nhịn được cười và vẫy tay chào tôi thật vui vẻ."),
            ],
            "feeling_abstract": [
                ("Mitten in diesem kleinen Chaos spürte ich plötzlich eine unerwartete Welle von {word}.", "Giữa khung cảnh hơi lộn xộn ấy, tôi bỗng cảm nhận được một làn sóng {vi} thật bất ngờ."),
                ("Am Ende verwandelte sich die ganze Aufregung doch noch in {akk}.", "Cuối cùng thì mọi sự cuống cuồng cũng hóa thành {vi} trọn vẹn."),
            ],
            "generic_noun": [
                ("Und als ob es geplant gewesen wäre, spielte auch {nom} noch eine witzige Nebenrolle.", "Và như thể được sắp đặt từ trước, ngay cả {vi} cũng đóng một vai phụ hài hước."),
                ("Ohne {akk} wäre dieser Morgen nur halb so lustig gewesen.", "Không có {vi} thì buổi sáng nay chắc chỉ vui bằng một nửa."),
            ],
            "action": [
                ("Eigentlich wollte ich ganz seriös {word}, aber mein Plan hatte offensichtlich Humor.", "Thật ra tôi định nghiêm túc {vi}, nhưng rõ ràng kế hoạch của tôi lại có khiếu hài hước."),
                ("Mir blieb nichts anderes übrig, als tief durchzuatmen und einfach weiter zu {word}.", "Tôi chẳng còn cách nào khác ngoài hít thở sâu và cứ thế tiếp tục {vi}."),
            ],
            "adjective": [
                ("Die ganze Situation war im Nachhinein so herrlich {word_lower}, dass ich nicht böse sein konnte.", "Cả tình huống ấy nghĩ lại thật {vi} đến mức tôi chẳng thể giận nổi."),
                ("Selbst die Leute neben mir fanden den Moment ziemlich {word_lower}.", "Đến cả những người đứng cạnh tôi cũng thấy khoảnh khắc đó khá {vi}."),
            ],
            "adverb": [
                ("Alles lief anders als gedacht, doch {word_lower} endete der Morgen besser als geplant.", "Mọi thứ diễn ra khác hẳn dự tính, nhưng {vi} buổi sáng lại kết thúc suôn sẻ hơn cả mong đợi."),
                ("{word_cap} nahm ich das kleine Missgeschick mit einem Lächeln hin.", "{vi_cap}, tôi đón nhận sự cố nho nhỏ đó bằng một nụ cười."),
            ],
        },
    },
}


def _render_story_beat(
    w: Dict[str, Any],
    topic: str,
    used_variations: Dict[str, int],
) -> Dict[str, str]:
    """Render one grammatically correct, plot-integrated German+Vietnamese beat for word w."""
    role, cat = _classify_story_word(w)
    plot = COHERENT_STORY_PLOTS.get(topic, COHERENT_STORY_PLOTS["alltag"])
    beats_for_cat = plot["beats"].get(cat) or plot["beats"]["generic_noun"]
    var_idx = used_variations.get(cat, 0)
    used_variations[cat] = var_idx + 1
    tpl_de, tpl_vi = beats_for_cat[var_idx % len(beats_for_cat)]

    word = str(w.get("word", "")).strip()
    article = str(w.get("article", "")).strip()
    vi_gloss = _clean_vi_meaning(w.get("meaning_vi", ""))

    # For multi-word phrases or non-nouns, preserve clean display
    nom = _decline_noun(article, word, "nom", definite=True)
    akk = _decline_noun(article, word, "akk", definite=True)
    dat = _decline_noun(article, word, "dat", definite=True)
    nom_indef = _decline_noun(article, word, "nom", definite=False)
    akk_indef = _decline_noun(article, word, "akk", definite=False)
    dat_indef = _decline_noun(article, word, "dat", definite=False)

    word_lower = word.lower()
    word_cap = word[0].upper() + word[1:] if word else word
    vi_cap = vi_gloss[0].upper() + vi_gloss[1:] if vi_gloss else vi_gloss

    de_sentence = tpl_de.format(
        word=word,
        word_lower=word_lower,
        word_cap=word_cap,
        nom=nom,
        akk=akk,
        dat=dat,
        nom_indef=nom_indef,
        akk_indef=akk_indef,
        dat_indef=dat_indef,
    )
    vi_sentence = tpl_vi.format(vi=vi_gloss, vi_cap=vi_cap)
    return {"de": de_sentence, "vi": vi_sentence}


def _strip_html_text(raw: str) -> str:
    """Clean HTML markup into plain readable German prose."""
    txt = html_lib.unescape(str(raw or ""))
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def _chunk_press_paragraphs(raw_blocks: List[str], max_paras: int = 4) -> List[str]:
    """Normalize and split long press blocks into <=450-char readable paragraphs."""
    chunks: List[str] = []
    for block in raw_blocks:
        clean = _strip_html_text(block)
        if len(clean) < 28:
            continue
        if re.match(r"^(Von\s+[A-ZÄÖÜ]|Stand:|dpa/|AFP/|Reuters/)", clean) and len(clean) < 85:
            continue
        if len(clean) <= 450:
            chunks.append(clean)
        else:
            sentences = re.split(r"(?<=[.!?])\s+(?=[A-ZÄÖÜ\"„])", clean)
            cur = ""
            for sent in sentences:
                if cur and len(cur) + 1 + len(sent) > 450:
                    chunks.append(cur.strip())
                    cur = sent
                else:
                    cur = f"{cur} {sent}".strip() if cur else sent
            if cur and len(cur) >= 20:
                chunks.append(cur.strip())
        if len(chunks) >= max_paras:
            break
    return chunks[:max_paras]


def _http_get_text(url: str, timeout: float = 5.0) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/xml, application/rss+xml, text/xml, */*"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=SSL_CONTEXT) as resp:
            if resp.status != 200:
                return ""
            return resp.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
        return ""


def _fetch_tagesschau_candidates(topic: str) -> List[Dict[str, Any]]:
    ressort = {
        "inland": "inland",
        "wissen": "wissen",
        "wirtschaft": "wirtschaft",
        "ausland": "ausland",
    }.get(topic, "")
    url = (
        f"https://www.tagesschau.de/api2u/news?ressort={ressort}"
        if ressort
        else "https://www.tagesschau.de/api2u/homepage"
    )
    data = _http_get_json(url, timeout=5.0)
    if not isinstance(data, dict):
        return []
    out: List[Dict[str, Any]] = []
    for it in data.get("news", [])[:14]:
        if not isinstance(it, dict):
            continue
        title = _strip_html_text(it.get("title", ""))
        details_url = str(it.get("details", "")).strip()
        share_url = str(it.get("shareURL") or it.get("detailsweb") or "").strip()
        teaser = _strip_html_text(it.get("firstSentence", ""))
        if not title or not details_url or it.get("type") not in ("story", None, ""):
            continue
        out.append(
            {
                "source_key": "tagesschau",
                "source_name": "Tagesschau (ARD)",
                "title_de": title,
                "source_url": share_url or details_url,
                "details_url": details_url,
                "preview": teaser,
                "raw_blocks": [teaser] if teaser else [],
            }
        )
    return out


def _hydrate_tagesschau_article(cand: Dict[str, Any], max_paras: int) -> Optional[List[str]]:
    det_url = cand.get("details_url", "")
    if not det_url:
        return None
    det = _http_get_json(det_url, timeout=5.0)
    if not isinstance(det, dict):
        return None
    text_blocks = [
        str(c.get("value", ""))
        for c in det.get("content", [])
        if isinstance(c, dict) and c.get("type") == "text"
    ]
    paras = _chunk_press_paragraphs(text_blocks, max_paras=max_paras)
    return paras if paras else None


def _fetch_dw_rss_candidates(topic: str, max_paras: int) -> List[Dict[str, Any]]:
    feed_code = {
        "inland": "top",
        "wissen": "sci",
        "kultur": "cul",
        "wirtschaft": "eco",
        "ausland": "all",
    }.get(topic, "all")
    xml_raw = _http_get_text(f"https://rss.dw.com/xml/rss-de-{feed_code}", timeout=5.0)
    if not xml_raw:
        return []
    out: List[Dict[str, Any]] = []
    try:
        root = ET.fromstring(xml_raw)
        for item in root.findall(".//item")[:14]:
            title = _strip_html_text(item.findtext("title") or "")
            link = str(item.findtext("link") or "").strip()
            desc = item.findtext("description") or ""
            encoded = ""
            for child in item:
                if child.tag.endswith("encoded") and child.text:
                    encoded = child.text
                    break
            paras = _chunk_press_paragraphs([encoded, desc] if encoded else [desc], max_paras=max_paras)
            if title and paras:
                out.append(
                    {
                        "source_key": "dw",
                        "source_name": "DW · Deutsche Welle",
                        "title_de": title,
                        "source_url": link,
                        "details_url": "",
                        "preview": " ".join(paras),
                        "raw_blocks": paras,
                    }
                )
    except ET.ParseError:
        pass
    return out


def _fetch_zdf_candidates(max_paras: int) -> List[Dict[str, Any]]:
    url = "https://api.rss2json.com/v1/api.json?rss_url=https://www.zdf.de/rss/zdf/nachrichten"
    data = _http_get_json(url, timeout=5.0)
    if not isinstance(data, dict) or data.get("status") != "ok":
        return []
    out: List[Dict[str, Any]] = []
    for it in data.get("items", [])[:12]:
        title = _strip_html_text(it.get("title", ""))
        link = str(it.get("link", "")).strip()
        content = str(it.get("content", "") or it.get("description", ""))
        paras = _chunk_press_paragraphs([content], max_paras=max_paras)
        if title and paras:
            out.append(
                {
                    "source_key": "zdf",
                    "source_name": "ZDFheute",
                    "title_de": title,
                    "source_url": link,
                    "details_url": "",
                    "preview": " ".join(paras),
                    "raw_blocks": paras,
                }
            )
    return out


def _build_german_word_regex(word: str) -> Optional[re.Pattern]:
    """Build case-insensitive regex matching a German word and its common inflections/compounds."""
    clean = str(word or "").strip()
    if not clean or " " in clean or len(clean) < 3:
        return None
    low = clean.lower()
    variants = [re.escape(low)]
    if len(low) >= 5:
        for base, umlaut in (
            ("haus", "häus"),
            ("baum", "bäum"),
            ("mann", "männ"),
            ("land", "länd"),
            ("buch", "büch"),
        ):
            if base in low:
                variants.append(re.escape(low.replace(base, umlaut)))
        if len(low) >= 6 and low.endswith("en"):
            stem = low[:-2]
            if len(stem) >= 4:
                variants.append(re.escape(stem) + r"[a-zäöüß]{0,4}")
        alt = "|".join(dict.fromkeys(variants))
        pattern = rf"(?<![A-Za-zÄÖÜäöüß])(?:{alt})[a-zäöüß]*(?![A-Za-zÄÖÜäöüß])"
    else:
        pattern = rf"(?<![A-Za-zÄÖÜäöüß]){re.escape(low)}[a-zäöüß]{{0,3}}(?![A-Za-zÄÖÜäöüß])"
    return re.compile(pattern, re.IGNORECASE)


def _match_saved_words_in_text(text: str, saved_words: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Find saved vocabulary words appearing naturally in an authentic German article."""
    matched: List[Dict[str, Any]] = []
    seen_ids: Set[str] = set()
    for w in saved_words:
        w_str = str(w.get("word", "")).strip()
        rx = _build_german_word_regex(w_str)
        if not rx:
            continue
        if rx.search(text):
            key = w_str.lower()
            if key in seen_ids:
                continue
            seen_ids.add(key)
            matched.append(
                {
                    "id": w["id"],
                    "word": w_str,
                    "article": w.get("article", ""),
                    "meaning_vi": w["meaning_vi"],
                    "mnemonic": w.get("mnemonic", ""),
                    "ipa": w.get("ipa", ""),
                }
            )
    return matched


def _select_paragraphs_around_matches(
    paras: List[str],
    saved_words: List[Dict[str, Any]],
    max_paras: int,
    focus_word: Optional[str] = None,
) -> List[str]:
    """Guarantee returned paragraph slice contains the focus/matched saved word when available."""
    if not paras or len(paras) <= max_paras:
        return paras

    focus_rx = _build_german_word_regex(focus_word) if focus_word else None
    all_rx = [rx for rx in (_build_german_word_regex(w.get("word", "")) for w in saved_words) if rx]

    hit_indices: List[int] = []
    if focus_rx:
        hit_indices = [idx for idx, p in enumerate(paras) if focus_rx.search(p)]
    if not hit_indices and all_rx:
        hit_indices = [idx for idx, p in enumerate(paras) if any(rx.search(p) for rx in all_rx)]

    if not hit_indices:
        return paras[:max_paras]

    first_hit = hit_indices[0]
    if first_hit < max_paras:
        return paras[:max_paras]

    # Keep article lead paragraph (index 0) plus a contiguous window centered on first_hit
    if max_paras <= 2:
        return [paras[0], paras[first_hit]][:max_paras]

    tail_slots = max_paras - 1
    start = max(1, first_hit - tail_slots // 2)
    end = min(len(paras), start + tail_slots)
    start = max(1, end - tail_slots)
    return [paras[0]] + paras[start:end]


def _fetch_tagesschau_search_candidates(keyword: str) -> List[Dict[str, Any]]:
    q = urllib.parse.quote(str(keyword or "").strip())
    if not q:
        return []
    url = f"https://www.tagesschau.de/api2u/search/?searchText={q}&pageSize=12"
    data = _http_get_json(url, timeout=5.0)
    if not isinstance(data, dict):
        return []
    out: List[Dict[str, Any]] = []
    for it in data.get("searchResults", []):
        if not isinstance(it, dict):
            continue
        if it.get("type") != "story" or not it.get("details"):
            continue
        title = _strip_html_text(it.get("title", ""))
        details_url = str(it.get("details", "")).strip()
        share_url = str(it.get("shareURL") or it.get("detailsweb") or "").strip()
        teaser = _strip_html_text(it.get("firstSentence", ""))
        if not title or not details_url:
            continue
        out.append(
            {
                "source_key": "tagesschau",
                "source_name": "Tagesschau (ARD)",
                "title_de": title,
                "source_url": share_url or details_url,
                "details_url": details_url,
                "preview": teaser,
                "raw_blocks": [teaser] if teaser else [],
            }
        )
    return out


def _fetch_wikinews_candidates(keyword: str, max_paras: int = 20) -> List[Dict[str, Any]]:
    clean_kw = str(keyword or "").strip()
    if not clean_kw:
        return []
    search_url = (
        "https://de.wikinews.org/w/api.php?action=query&list=search"
        f"&srsearch={urllib.parse.quote(clean_kw)}&srlimit=5&format=json"
    )
    s_data = _http_get_json(search_url, timeout=5.0)
    hits = s_data.get("query", {}).get("search", []) if isinstance(s_data, dict) else []
    if not hits:
        return []

    out: List[Dict[str, Any]] = []
    for hit in hits[:3]:
        title = str(hit.get("title", "")).strip()
        if not title:
            continue
        ext_url = (
            "https://de.wikinews.org/w/api.php?action=query"
            f"&titles={urllib.parse.quote(title)}&prop=extracts|info&inprop=url&explaintext=1&format=json"
        )
        e_data = _http_get_json(ext_url, timeout=5.0)
        pages = e_data.get("query", {}).get("pages", {}) if isinstance(e_data, dict) else {}
        for _, page in pages.items():
            extract = str(page.get("extract", "")).strip()
            fullurl = str(page.get("fullurl", "")).strip()
            if not extract or not fullurl:
                continue
            lines = extract.splitlines()
            body_blocks: List[str] = []
            for line in lines:
                s = line.strip()
                if s.startswith("=="):
                    low_s = s.lower()
                    if any(stop in low_s for stop in ("quellen", "weblinks", "einzelnachweise", "siehe auch")):
                        break
                    continue
                if len(s) >= 50:
                    body_blocks.append(s)
            paras = _chunk_press_paragraphs(body_blocks, max_paras=max_paras)
            if paras:
                out.append(
                    {
                        "source_key": "wikinews",
                        "source_name": "Wikinews Deutsch",
                        "title_de": _strip_html_text(title),
                        "source_url": fullurl,
                        "details_url": "",
                        "preview": " ".join(paras),
                        "raw_blocks": paras,
                    }
                )
    return out


def _pick_vocab_search_words(
    saved_words: List[Dict[str, Any]],
    target_word_id: Any = "auto",
    recent_word_ids: Optional[List[int]] = None,
) -> List[Dict[str, Any]]:
    valid = [
        w for w in (saved_words or [])
        if str(w.get("word", "")).strip()
        and " " not in str(w.get("word", "")).strip()
        and len(str(w.get("word", "")).strip()) >= 3
    ]
    if not valid or str(target_word_id) == "none":
        return []

    if str(target_word_id) not in ("", "auto", "None"):
        try:
            tid = int(target_word_id)
            exact = [w for w in valid if int(w.get("id", -1)) == tid]
            if exact:
                return exact
        except (TypeError, ValueError):
            pass

    recent_set = {int(x) for x in (recent_word_ids or []) if x is not None}
    scored: List[Tuple[Tuple[int, int, float], Dict[str, Any]]] = []
    for w in valid:
        wid = int(w.get("id", 0) or 0)
        in_recent = 1 if wid in recent_set else 0
        mastery = int(w.get("mastery", 0) or 0)
        scored.append(((in_recent, mastery, random.random()), w))
    scored.sort(key=lambda item: item[0])
    return [item[1] for item in scored[:5]]


def generate_story(
    saved_words: List[Dict[str, Any]],
    selected_word_ids: Optional[List[int]] = None,
    word_count: int = 5,
    topic: str = "all",
    level: str = "short",
    settings: Optional[Dict[str, Any]] = None,
    source: str = "all",
    seen_urls: Optional[Set[str]] = None,
    seen_titles: Optional[Set[str]] = None,
    recent_sources: Optional[List[str]] = None,
    target_word_id: Any = "auto",
    recent_word_ids: Optional[List[int]] = None,
) -> Dict[str, Any]:
    """Fetch an authentic German news/magazine article, prioritizing articles containing saved words."""
    length_mode = "full" if level in ("full", "B1") else "short"
    max_paras = 7 if length_mode == "full" else 4
    seen_u = seen_urls or set()
    seen_t = seen_titles or set()

    if source in ("tagesschau", "dw", "zdf"):
        source_order = [source] + [s for s in ("tagesschau", "dw", "zdf") if s != source]
    else:
        all_sources = ["tagesschau", "dw", "zdf"]
        last_src = (recent_sources[0] if recent_sources else "").lower()
        if "tagesschau" in last_src:
            source_order = ["dw", "zdf", "tagesschau"]
        elif "dw" in last_src:
            source_order = ["zdf", "tagesschau", "dw"]
        elif "zdf" in last_src:
            source_order = ["tagesschau", "dw", "zdf"]
        else:
            source_order = all_sources

    search_words = _pick_vocab_search_words(
        saved_words,
        target_word_id=target_word_id,
        recent_word_ids=recent_word_ids,
    )
    specific_mode = str(target_word_id) not in ("", "auto", "none", "None")

    chosen_article: Optional[Dict[str, Any]] = None
    chosen_paras: List[str] = []

    def _hydrate_and_slice(cand: Dict[str, Any], focus_kw: Optional[str] = None) -> Optional[List[str]]:
        if cand["source_key"] == "tagesschau":
            raw_paras = _hydrate_tagesschau_article(cand, max_paras=20)
        else:
            raw_paras = cand.get("raw_blocks") or []
        if not raw_paras:
            return None
        sliced = _select_paragraphs_around_matches(
            raw_paras,
            saved_words,
            max_paras=max_paras,
            focus_word=focus_kw,
        )
        full_cand_text = f"{cand['title_de']} " + " ".join(sliced)
        if focus_kw:
            rx = _build_german_word_regex(focus_kw)
            if rx and not rx.search(full_cand_text):
                return None
        elif not _match_saved_words_in_text(full_cand_text, saved_words):
            return None
        return sliced

    # Phase 1: Vocab-targeted search across real German news sources
    if search_words:
        # 1a. If user explicitly picked DW or ZDF, scan that live feed first for any vocab hit
        if source in ("dw", "zdf"):
            cands = (
                _fetch_dw_rss_candidates(topic, max_paras=max_paras)
                if source == "dw"
                else _fetch_zdf_candidates(max_paras=max_paras)
            )
            fresh = [
                c for c in cands
                if c.get("source_url") not in seen_u and c.get("title_de", "").lower() not in seen_t
            ]
            pool = fresh or cands
            focus_kw = search_words[0]["word"] if specific_mode else None
            pool.sort(
                key=lambda c: len(
                    _match_saved_words_in_text(
                        f"{c['title_de']} {c.get('preview', '')}",
                        [search_words[0]] if specific_mode else saved_words,
                    )
                ),
                reverse=True,
            )
            for cand in pool[:4]:
                sliced = _hydrate_and_slice(cand, focus_kw=focus_kw)
                if sliced:
                    chosen_article = cand
                    chosen_paras = sliced
                    break

        # 1b. Search Tagesschau live search API for saved words
        if not chosen_article:
            for sw in search_words[:4]:
                kw = str(sw.get("word", "")).strip()
                cands = _fetch_tagesschau_search_candidates(kw)
                fresh = [
                    c for c in cands
                    if c.get("source_url") not in seen_u and c.get("title_de", "").lower() not in seen_t
                ]
                for cand in (fresh or []):
                    sliced = _hydrate_and_slice(cand, focus_kw=kw)
                    if sliced:
                        chosen_article = cand
                        chosen_paras = sliced
                        break
                if chosen_article:
                    break

        # 1c. Search Wikinews DE archive (catches rarer nouns like Schmetterling, Regenschirm)
        if not chosen_article:
            for sw in search_words[:3]:
                kw = str(sw.get("word", "")).strip()
                cands = _fetch_wikinews_candidates(kw, max_paras=20)
                fresh = [
                    c for c in cands
                    if c.get("source_url") not in seen_u and c.get("title_de", "").lower() not in seen_t
                ]
                for cand in (fresh or cands):
                    sliced = _hydrate_and_slice(cand, focus_kw=kw)
                    if sliced:
                        chosen_article = cand
                        chosen_paras = sliced
                        break
                if chosen_article:
                    break

    # Phase 2: General live press rotation (if "none" selected or no vocab hit found)
    if not chosen_article:
        for src in source_order:
            if src == "tagesschau":
                cands = _fetch_tagesschau_candidates(topic)
            elif src == "dw":
                cands = _fetch_dw_rss_candidates(topic, max_paras=max_paras)
            else:
                cands = _fetch_zdf_candidates(max_paras=max_paras)

            fresh = [
                c for c in cands
                if c.get("source_url") not in seen_u and c.get("title_de", "").lower() not in seen_t
            ]
            pool = fresh or cands
            if not pool:
                continue

            pool.sort(
                key=lambda c: len(_match_saved_words_in_text(f"{c['title_de']} {c.get('preview', '')}", saved_words)),
                reverse=True,
            )

            for cand in pool[:4]:
                if cand["source_key"] == "tagesschau":
                    paras = _hydrate_tagesschau_article(cand, max_paras=max_paras)
                else:
                    paras = cand.get("raw_blocks") or []
                if paras:
                    chosen_article = cand
                    chosen_paras = paras
                    break
            if chosen_article:
                break

    if not chosen_article or not chosen_paras:
        raise ValueError("Không thể tải bài báo từ Tagesschau, DW, ZDF hoặc Wikinews lúc này. Vui lòng thử lại sau.")

    full_de = f"{chosen_article['title_de']} " + " ".join(chosen_paras)
    target_words = _match_saved_words_in_text(full_de, saved_words)

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        title_fut = ex.submit(_fetch_mymemory, chosen_article["title_de"], "vi", "de")
        para_futs = [ex.submit(_fetch_mymemory, p, "vi", "de") for p in chosen_paras]
        title_vi = title_fut.result(timeout=6.0) or chosen_article["title_de"]
        para_pairs = [
            {"de": p_de, "vi": (pf.result(timeout=6.0) or "")}
            for p_de, pf in zip(chosen_paras, para_futs)
        ]

    return {
        "title_de": chosen_article["title_de"],
        "title_vi": title_vi,
        "topic": topic,
        "level": chosen_article["source_name"],
        "source_name": chosen_article["source_name"],
        "source_url": chosen_article["source_url"],
        "word_ids": [tw["id"] for tw in target_words if tw.get("id")],
        "target_words": target_words,
        "paragraphs": para_pairs,
        "source": "press",
    }
