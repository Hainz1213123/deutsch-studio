"""Core lookup, media, quiz, and story synthesis services for DeutschStudio."""

from __future__ import annotations

import difflib
import json
import os
import random
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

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


def generate_quiz(
    saved_words: List[Dict[str, Any]], mode: str = "meaning", count: int = 8
) -> Dict[str, Any]:
    """Generate interactive quiz questions across 5 modes from saved words."""
    if not saved_words:
        return {
            "mode": mode,
            "questions": [],
            "message": "Sổ từ của bạn đang trống. Hãy tra và lưu ít nhất 1 từ trước khi làm Quiz nhé!",
        }

    count = max(1, min(20, int(count)))
    # Prioritize lower mastery & older reviews
    prioritized = sorted(
        saved_words,
        key=lambda w: (int(w.get("mastery", 0)), int(w.get("times_reviewed", 0))),
    )

    # Distractor pool from saved words + curated dictionary
    meaning_pool: List[str] = []
    for w in saved_words:
        if w.get("meaning_vi"):
            meaning_pool.append(w["meaning_vi"])
    for c in CURATED_DICTIONARY:
        if c["meaning_vi"] not in meaning_pool:
            meaning_pool.append(c["meaning_vi"])

    questions: List[Dict[str, Any]] = []

    if mode == "article":
        nouns = [w for w in prioritized if w.get("article") in ("der", "die", "das")]
        practice_note = ""
        if not nouns:
            # Practice with curated nouns if user hasn't saved any nouns yet
            nouns = [
                {**c, "id": None}
                for c in CURATED_DICTIONARY
                if c.get("article") in ("der", "die", "das")
            ][:count]
            practice_note = "Bạn chưa lưu danh từ nào có der/die/das, nên hệ thống dùng tạm danh từ mẫu để bạn luyện tập."
        chosen = nouns[:count]
        random.shuffle(chosen)
        for idx, w in enumerate(chosen, start=1):
            questions.append(
                {
                    "id": idx,
                    "type": "article",
                    "word_id": w.get("id"),
                    "prompt": f"Chọn mạo từ đúng cho danh từ:",
                    "word": w["word"],
                    "meaning_vi": w["meaning_vi"],
                    "ipa": w.get("ipa", ""),
                    "options": ["der", "die", "das"],
                    "answer": w["article"],
                    "mnemonic": w.get("mnemonic", ""),
                    "breakdown": w.get("breakdown", ""),
                }
            )
        return {"mode": mode, "questions": questions, "message": practice_note}

    if mode == "listening":
        chosen = prioritized[:count]
        random.shuffle(chosen)
        for idx, w in enumerate(chosen, start=1):
            questions.append(
                {
                    "id": idx,
                    "type": "listening",
                    "word_id": w.get("id"),
                    "prompt": "Nghe phát âm và gõ lại đúng từ tiếng Đức:",
                    "word": w["word"],
                    "article": w.get("article", ""),
                    "meaning_vi": w["meaning_vi"],
                    "native_audio_url": w.get("native_audio_url", ""),
                    "answer": w["word"],
                    "mnemonic": w.get("mnemonic", ""),
                }
            )
        return {"mode": mode, "questions": questions, "message": ""}

    if mode == "fill":
        candidates = [w for w in prioritized if w.get("examples")]
        if not candidates:
            return {
                "mode": mode,
                "questions": [],
                "message": "Các từ đã lưu chưa có câu ví dụ để tạo bài tập điền chỗ trống.",
            }
        chosen = candidates[:count]
        random.shuffle(chosen)
        word_choices_pool = [w["word"] for w in saved_words] + [
            c["word"] for c in CURATED_DICTIONARY
        ]
        for idx, w in enumerate(chosen, start=1):
            examples = w.get("examples", [])
            ex = examples[0]
            sentence_de = ex.get("de", "")
            sentence_vi = ex.get("vi", "")
            target = w["word"]
            # Try replacing exact word or case-insensitive stem match
            pattern = re.compile(re.escape(target), re.IGNORECASE)
            if pattern.search(sentence_de):
                blanked = pattern.sub("_____", sentence_de, count=1)
            else:
                # Fallback: blank out the longest matching stem
                stem = target[: max(4, len(target) - 2)]
                stem_pat = re.compile(r"\b" + re.escape(stem) + r"\w*", re.IGNORECASE)
                if stem_pat.search(sentence_de):
                    blanked = stem_pat.sub("_____", sentence_de, count=1)
                else:
                    blanked = f"_____ ({w.get('article', '')}) — {sentence_de}"

            distractors = [x for x in word_choices_pool if x.lower() != target.lower()]
            distractors = list(dict.fromkeys(distractors))
            random.shuffle(distractors)
            options = [target] + distractors[:3]
            random.shuffle(options)

            questions.append(
                {
                    "id": idx,
                    "type": "fill",
                    "word_id": w.get("id"),
                    "prompt": "Chọn từ đúng điền vào chỗ trống:",
                    "sentence_blank": blanked,
                    "sentence_full": sentence_de,
                    "sentence_vi": sentence_vi,
                    "options": options,
                    "answer": target,
                    "mnemonic": w.get("mnemonic", ""),
                }
            )
        return {"mode": mode, "questions": questions, "message": ""}

    if mode == "flashcard":
        chosen = prioritized[:count]
        for idx, w in enumerate(chosen, start=1):
            questions.append(
                {
                    "id": idx,
                    "type": "flashcard",
                    "word_id": w.get("id"),
                    "word": w["word"],
                    "article": w.get("article", ""),
                    "plural": w.get("plural", ""),
                    "ipa": w.get("ipa", ""),
                    "meaning_vi": w["meaning_vi"],
                    "mnemonic": w.get("mnemonic", ""),
                    "examples": w.get("examples", []),
                    "image_url": w.get("image_url", ""),
                    "native_audio_url": w.get("native_audio_url", ""),
                }
            )
        return {"mode": mode, "questions": questions, "message": ""}

    # Default: "meaning" multiple choice
    chosen = prioritized[:count]
    random.shuffle(chosen)
    for idx, w in enumerate(chosen, start=1):
        correct_meaning = w["meaning_vi"]
        distractors = [m for m in meaning_pool if m.lower() != correct_meaning.lower()]
        random.shuffle(distractors)
        options = [correct_meaning] + distractors[:3]
        random.shuffle(options)
        display_word = (
            f"{w['article']} {w['word']}".strip() if w.get("article") else w["word"]
        )
        questions.append(
            {
                "id": idx,
                "type": "meaning",
                "word_id": w.get("id"),
                "prompt": "Từ này có nghĩa tiếng Việt là gì?",
                "word": w["word"],
                "article": w.get("article", ""),
                "display_word": display_word,
                "ipa": w.get("ipa", ""),
                "options": options,
                "answer": correct_meaning,
                "mnemonic": w.get("mnemonic", ""),
                "examples": w.get("examples", [])[:1],
            }
        )
    return {"mode": "meaning", "questions": questions, "message": ""}


TOPIC_FRAMES: Dict[str, Dict[str, Any]] = {
    "alltag": {
        "title_de": "Ein besonderer Tag im Alltag",
        "title_vi": "Một ngày đặc biệt trong đời sống hằng ngày",
        "intro": (
            "Heute war mein Tag ganz anders als sonst, aber voller kleiner Entdeckungen.",
            "Hôm nay một ngày của tôi thật khác thường ngày, nhưng đầy ắp những khám phá nho nhỏ.",
        ),
        "connectors": [
            ("Am Morgen begann alles ganz ruhig.", "Vào buổi sáng, mọi thứ bắt đầu thật êm đềm."),
            ("Wenig später merkte ich etwas Interessantes:", "Một lát sau, tôi nhận ra một điều thú vị:"),
            ("Gegen Mittag dachte ich mir:", "Đến gần trưa, tôi thầm nghĩ:"),
            ("Am Nachmittag hatte ich noch Zeit.", "Buổi chiều tôi vẫn còn thêm thời gian."),
            ("Gegen Abend wurde alles noch gemütlicher.", "Về chiều tối, mọi thứ trở nên ấm áp hơn nữa."),
        ],
        "outro": (
            "Am Ende des Tages habe ich all diese neuen deutschen Wörter stolz in mein Heft geschrieben.",
            "Cuối ngày, tôi tự hào ghi lại tất cả những từ tiếng Đức mới này vào sổ tay của mình.",
        ),
    },
    "reise": {
        "title_de": "Kleine Reise durch Deutschland",
        "title_vi": "Chuyến du hành nho nhỏ qua nước Đức",
        "intro": (
            "Mit meinem Rucksack startete ich früh am Morgen in eine neue Stadt.",
            "Với chiếc ba lô trên vai, tôi khởi hành từ sáng sớm tới một thành phố mới.",
        ),
        "connectors": [
            ("Schon am ersten Halt fiel mir eine Sache auf:", "Ngay tại điểm dừng đầu tiên, tôi đã chú ý thấy một điều:"),
            ("Unterwegs beobachtete ich viele Menschen.", "Trên đường đi, tôi quan sát thấy rất nhiều người."),
            ("Nach einer kurzen Pause ging es weiter.", "Sau một khoảng nghỉ ngắn, hành trình lại tiếp tục."),
            ("Plötzlich entdeckte ich etwas Neues:", "Bất chợt, tôi phát hiện ra một điều mới mẻ:"),
            ("Kurz vor der Rückfahrt lächelte ich zufrieden.", "Ngay trước lúc quay về, tôi mỉm cười đầy hài lòng."),
        ],
        "outro": (
            "Reisen öffnet nicht nur den Blick für die Welt, sondern macht jede Vokabel lebendig!",
            "Du lịch không chỉ mở mang tầm mắt ra thế giới mà còn làm từng từ vựng trở nên sống động!",
        ),
    },
    "dialog": {
        "title_de": "Ein Gespräch im Lieblingscafé",
        "title_vi": "Cuộc trò chuyện tại quán cà phê yêu thích",
        "intro": (
            "Lukas: Hallo Minh! Schön, dass wir uns heute treffen. Wie läuft dein Deutsch?",
            "Lukas: Chào Minh! Vui quá hôm nay tụi mình gặp được nhau. Việc học tiếng Đức của bạn sao rồi?",
        ),
        "connectors": [
            ("Minh: Danke, richtig gut! Hör mal, ich habe heute ein tolles Beispiel gelernt:", "Minh: Cảm ơn bạn, tiến triển tốt lắm! Nghe này, hôm nay mình học được một ví dụ hay lắm:"),
            ("Lukas: Das klingt super! Und fällt dir noch ein Satz ein?", "Lukas: Nghe tuyệt đấy! Thế bạn còn nhớ thêm câu nào nữa không?"),
            ("Minh: Ja, pass auf:", "Minh: Có chứ, nghe đây:"),
            ("Lukas: Haha, genau so sprechen wir hier jeden Tag!", "Lukas: Haha, bọn mình ở đây ngày nào cũng nói y như vậy đấy!"),
            ("Minh: Und schau mal, dieses Wort benutze ich auch sehr gern:", "Minh: Với cả xem này, từ này mình cũng rất thích dùng:"),
        ],
        "outro": (
            "Lukas: Perfekt! Wenn du so weiterübst, sprechen wir bald nur noch auf Deutsch.",
            "Lukas: Hoàn hảo! Nếu bạn cứ luyện tập như thế này, chẳng mấy chốc tụi mình sẽ chỉ nói chuyện bằng tiếng Đức thôi.",
        ),
    },
    "lustig": {
        "title_de": "Eine etwas verrückte Geschichte",
        "title_vi": "Một câu chuyện hơi quái chiêu nhưng vui nhộn",
        "intro": (
            "Manchmal passieren im Leben Dinge, die fast wie aus einem Film klingen.",
            "Đôi khi trong cuộc sống xảy ra những chuyện nghe chẳng khác gì phim ảnh.",
        ),
        "connectors": [
            ("Zuerst schien alles völlig normal.", "Ban đầu mọi thứ trông có vẻ hoàn toàn bình thường."),
            ("Doch dann kam die erste Überraschung:", "Nhưng rồi điều bất ngờ đầu tiên ập tới:"),
            ("Niemand hatte damit gerechnet, aber genau das passierte:", "Chẳng ai ngờ tới, thế nhưng chính xác chuyện đó đã xảy ra:"),
            ("Ich musste laut lachen und dachte sofort:", "Tôi phải bật cười thành tiếng và nghĩ ngay:"),
            ("Am Schluss staunten sogar die Nachbarn.", "Cuối cùng đến cả hàng xóm cũng phải tròn mắt kinh ngạc."),
        ],
        "outro": (
            "Seit diesem verrückten Tag vergesse ich keines dieser Wörter mehr!",
            "Kể từ cái ngày kỳ quặc đó, tôi chẳng bao giờ quên nổi một từ nào trong số này nữa!",
        ),
    },
}


def generate_story(
    saved_words: List[Dict[str, Any]],
    selected_word_ids: Optional[List[int]] = None,
    word_count: int = 5,
    topic: str = "alltag",
    level: str = "A2",
    settings: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Synthesize a German reading passage using a subset of learned words."""
    if not saved_words:
        raise ValueError("Sổ từ đang trống. Hãy lưu vài từ vựng trước khi tạo đoạn văn tổng hợp.")

    if selected_word_ids:
        id_set = {int(x) for x in selected_word_ids}
        chosen = [w for w in saved_words if w["id"] in id_set]
    else:
        chosen = []

    if not chosen:
        # Pick a balanced random subset (doesn't need to include all words!)
        pool = list(saved_words)
        random.shuffle(pool)
        limit = max(2, min(len(pool), int(word_count or 5)))
        chosen = pool[:limit]

    target_words = [
        {
            "id": w["id"],
            "word": w["word"],
            "article": w.get("article", ""),
            "meaning_vi": w["meaning_vi"],
            "mnemonic": w.get("mnemonic", ""),
            "ipa": w.get("ipa", ""),
        }
        for w in chosen
    ]

    api_key = (settings or {}).get("gemini_api_key", "")
    topic_label = {
        "alltag": "Đời sống hằng ngày",
        "reise": "Du lịch khám phá",
        "dialog": "Hội thoại tự nhiên giữa hai người bạn",
        "lustig": "Câu chuyện hài hước dễ nhớ",
    }.get(topic, "Đời sống hằng ngày")

    if api_key:
        words_brief = ", ".join(
            f"{(w.get('article') + ' ') if w.get('article') else ''}{w['word']} ({w['meaning_vi']})"
            for w in chosen
        )
        prompt = f"""Hãy viết một đoạn văn ngắn hoặc hội thoại tiếng Đức trình độ {level}, chủ đề "{topic_label}", lồng ghép tự nhiên các từ sau: {words_brief}.
Không cần ép quá cứng nhắc, có thể chia thành 3-5 đoạn ngắn mạch lạc, kèm bản dịch tiếng Việt từng đoạn sát nghĩa.
Trả về ĐÚNG 1 JSON object hợp lệ:
{{
  "title_de": "Tiêu đề tiếng Đức",
  "title_vi": "Tiêu đề tiếng Việt",
  "paragraphs": [
    {{"de": "Đoạn văn tiếng Đức 1", "vi": "Bản dịch tiếng Việt 1"}},
    {{"de": "Đoạn văn tiếng Đức 2", "vi": "Bản dịch tiếng Việt 2"}}
  ]
}}"""
        ai_story = _gemini_generate(prompt, api_key)
        if ai_story and ai_story.get("paragraphs"):
            return {
                "title_de": ai_story.get("title_de", "Meine deutsche Geschichte"),
                "title_vi": ai_story.get("title_vi", "Câu chuyện tiếng Đức của tôi"),
                "topic": topic,
                "level": level,
                "word_ids": [w["id"] for w in chosen],
                "target_words": target_words,
                "paragraphs": ai_story["paragraphs"],
                "source": "gemini",
            }

    # Offline / Keyless Smart Story Composer
    frame = TOPIC_FRAMES.get(topic, TOPIC_FRAMES["alltag"])
    connectors = frame["connectors"]
    paragraphs: List[Dict[str, str]] = [
        {"de": frame["intro"][0], "vi": frame["intro"][1]}
    ]

    for idx, w in enumerate(chosen):
        conn_de, conn_vi = connectors[idx % len(connectors)]
        examples = w.get("examples") or []
        if examples:
            ex_de = examples[0].get("de", "").strip()
            ex_vi = examples[0].get("vi", "").strip()
        else:
            art_w = f"{w['article']} {w['word']}".strip() if w.get("article") else w["word"]
            ex_de = f"Dabei spielte '{art_w}' eine wichtige Rolle."
            ex_vi = f"Trong lúc đó, '{art_w}' ({w['meaning_vi']}) đóng một vai trò quan trọng."

        if topic == "dialog":
            paragraphs.append({"de": f"{conn_de} {ex_de}", "vi": f"{conn_vi} {ex_vi}"})
        else:
            paragraphs.append({"de": f"{conn_de} {ex_de}", "vi": f"{conn_vi} {ex_vi}"})

    paragraphs.append({"de": frame["outro"][0], "vi": frame["outro"][1]})

    return {
        "title_de": frame["title_de"],
        "title_vi": frame["title_vi"],
        "topic": topic,
        "level": level,
        "word_ids": [w["id"] for w in chosen],
        "target_words": target_words,
        "paragraphs": paragraphs,
        "source": "composer",
    }
