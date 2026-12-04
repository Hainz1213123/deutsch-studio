/* Browser-side backend for DeutschStudio (GitHub Pages / Static Hosting mode) */

(function () {
  const KEYS = {
    words: "deutschstudio_v1_words",
    stories: "deutschstudio_v1_stories",
    quizzes: "deutschstudio_v1_quizzes",
    settings: "deutschstudio_v1_settings",
    seeded: "deutschstudio_v1_seeded",
  };

  const STARTER_WORDS = [
    "Krankenhaus",
    "Schmetterling",
    "Handschuh",
    "Gemütlichkeit",
    "Fernweh",
    "anfangen",
  ];

  const GENDER_SUFFIX_RULES = [
    {
      suffixes: ["ung", "heit", "keit", "schaft", "tion", "sion", "tät", "ik", "ei", "thek", "anz", "enz", "ur"],
      article: "die",
      reason: "Hầu hết danh từ kết thúc bằng hậu tố này mang giống cái 'die'.",
    },
    {
      suffixes: ["chen", "lein", "ment", "um", "tum", "zeug"],
      article: "das",
      reason: "Danh từ kết thúc bằng hậu tố này thường mang giống trung 'das'.",
    },
    {
      suffixes: ["ling", "ismus", "or", "ig", "ich", "er"],
      article: "der",
      reason: "Danh từ kết thúc bằng hậu tố này thường mang giống đực 'der' (trừ vài ngoại lệ như das Wetter, das Fenster).",
    },
  ];

  const SEPARABLE_PREFIXES = {
    zusammen: "cùng nhau, hợp lại",
    zurück: "quay lại, trở về",
    weiter: "tiếp tục",
    vorbei: "đi ngang qua",
    heraus: "ra ngoài (hướng về phía người nói)",
    herein: "vào trong (hướng về phía người nói)",
    hinaus: "ra ngoài (xa người nói)",
    nach: "theo sau, lặp lại, kiểm tra",
    auf: "mở ra, hướng lên, hoàn toàn",
    aus: "ra ngoài, hoàn tất",
    ein: "vào trong, bắt đầu",
    an: "vào, hướng tới, bật lên",
    ab: "rời đi, giảm xuống, tắt",
    mit: "cùng với",
    vor: "trước, chuẩn bị trước",
    bei: "bên cạnh, tham gia",
    los: "bắt đầu, rời ra",
    um: "xung quanh, thay đổi",
  };

  const INSEPARABLE_PREFIXES = {
    ver: "biến đổi, hoàn toàn hoặc sai lệch (KHÔNG tách, quá khứ không có ge-)",
    be: "tác động lên đối tượng (KHÔNG tách, quá khứ không có ge-)",
    ent: "tách ra, loại bỏ, bắt đầu (KHÔNG tách, quá khứ không có ge-)",
    emp: "tiếp nhận, cảm nhận (KHÔNG tách, quá khứ không có ge-)",
    er: "đạt được kết quả, hoàn thành (KHÔNG tách, quá khứ không có ge-)",
    zer: "làm vỡ, tan rã (KHÔNG tách, quá khứ không có ge-)",
    miss: "sai, thất bại (KHÔNG tách, quá khứ không có ge-)",
  };

  const COMPOUND_ROOTS = {
    krankenhaus: ["bệnh viện", "das"],
    haus: ["ngôi nhà", "das"],
    zeit: ["thời gian", "die"],
    welt: ["thế giới", "die"],
    weg: ["con đường", "der"],
    arbeit: ["công việc", "die"],
    buch: ["quyển sách", "das"],
    hand: ["bàn tay", "die"],
    kopf: ["cái đầu", "der"],
    tag: ["ban ngày, ngày", "der"],
    wasser: ["nước", "das"],
    schule: ["trường học", "die"],
    zimmer: ["căn phòng", "das"],
    platz: ["quảng trường, chỗ", "der"],
    bahn: ["tàu, đường sắt", "die"],
    wort: ["từ ngữ", "das"],
    kraft: ["sức mạnh, năng lượng", "die"],
    licht: ["ánh sáng", "das"],
    land: ["đất nước, vùng đất", "das"],
    stadt: ["thành phố", "die"],
    freund: ["người bạn", "der"],
    liebe: ["tình yêu", "die"],
    angst: ["nỗi sợ", "die"],
    glück: ["hạnh phúc, may mắn", "das"],
    geld: ["tiền bạc", "das"],
    spiel: ["trò chơi", "das"],
    musik: ["âm nhạc", "die"],
    essen: ["đồ ăn, việc ăn", "das"],
    fahrt: ["chuyến đi", "die"],
    reise: ["chuyến du lịch", "die"],
    kunst: ["nghệ thuật", "die"],
    leben: ["cuộc sống", "das"],
    mensch: ["con người", "der"],
    tier: ["động vật", "das"],
    baum: ["cái cây", "der"],
    blume: ["bông hoa", "die"],
    sonne: ["mặt trời", "die"],
    nacht: ["ban đêm", "die"],
    himmel: ["bầu trời", "der"],
    schuh: ["chiếc giày", "der"],
    zeug: ["đồ vật, dụng cụ", "das"],
    tisch: ["cái bàn", "der"],
    stuhl: ["cái ghế", "der"],
    arzt: ["bác sĩ", "der"],
    kind: ["đứa trẻ", "das"],
    mutter: ["người mẹ", "die"],
    vater: ["người cha", "der"],
    sprache: ["ngôn ngữ", "die"],
    krank: ["ốm, bệnh", ""],
    fern: ["xa xôi", ""],
    weh: ["nỗi đau, nỗi nhớ", "das"],
    schlaf: ["giấc ngủ", "der"],
    traum: ["giấc mơ", "der"],
    feuer: ["ngọn lửa", "das"],
    wind: ["ngọn gió", "der"],
    schein: ["ánh sáng, giấy tờ", "der"],
    wörter: ["các từ ngữ", ""],
    jahr: ["năm", "das"],
    uhr: ["đồng hồ, giờ", "die"],
    brot: ["bánh mì", "das"],
    kaffee: ["cà phê", "der"],
    garten: ["khu vườn", "der"],
    fenster: ["cửa sổ", "das"],
    tür: ["cánh cửa", "die"],
    straße: ["con đường phố", "die"],
    meer: ["biển", "das"],
    berg: ["ngọn núi", "der"],
    wald: ["khu rừng", "der"],
    löwe: ["con sư tử", "der"],
    hund: ["con chó", "der"],
    katze: ["con mèo", "die"],
    vogel: ["con chim", "der"],
    apfel: ["quả táo", "der"],
    auto: ["xe ô tô", "das"],
    mond: ["mặt trăng", "der"],
    stern: ["ngôi sao", "der"],
    fisch: ["con cá", "der"],
    pferd: ["con ngựa", "das"],
    bär: ["con gấu", "der"],
  };

  const TOPIC_FRAMES = {
    alltag: {
      title_de: "Ein besonderer Tag im Alltag",
      title_vi: "Một ngày đặc biệt trong đời sống hằng ngày",
      intro: [
        "Heute war mein Tag ganz anders als sonst, aber voller kleiner Entdeckungen.",
        "Hôm nay một ngày của tôi thật khác thường ngày, nhưng đầy ắp những khám phá nho nhỏ.",
      ],
      connectors: [
        ["Am Morgen begann alles ganz ruhig.", "Vào buổi sáng, mọi thứ bắt đầu thật êm đềm."],
        ["Wenig später merkte ich etwas Interessantes:", "Một lát sau, tôi nhận ra một điều thú vị:"],
        ["Gegen Mittag dachte ich mir:", "Đến gần trưa, tôi thầm nghĩ:"],
        ["Am Nachmittag hatte ich noch Zeit.", "Buổi chiều tôi vẫn còn thêm thời gian."],
        ["Gegen Abend wurde alles noch gemütlicher.", "Về chiều tối, mọi thứ trở nên ấm áp hơn nữa."],
      ],
      outro: [
        "Am Ende des Tages habe ich all diese neuen deutschen Wörter stolz in mein Heft geschrieben.",
        "Cuối ngày, tôi tự hào ghi lại tất cả những từ tiếng Đức mới này vào sổ tay của mình.",
      ],
    },
    reise: {
      title_de: "Kleine Reise durch Deutschland",
      title_vi: "Chuyến du hành nho nhỏ qua nước Đức",
      intro: [
        "Mit meinem Rucksack startete ich früh am Morgen in eine neue Stadt.",
        "Với chiếc ba lô trên vai, tôi khởi hành từ sáng sớm tới một thành phố mới.",
      ],
      connectors: [
        ["Schon am ersten Halt fiel mir eine Sache auf:", "Ngay tại điểm dừng đầu tiên, tôi đã chú ý thấy một điều:"],
        ["Unterwegs beobachtete ich viele Menschen.", "Trên đường đi, tôi quan sát thấy rất nhiều người."],
        ["Nach einer kurzen Pause ging es weiter.", "Sau một khoảng nghỉ ngắn, hành trình lại tiếp tục."],
        ["Plötzlich entdeckte ich etwas Neues:", "Bất chợt, tôi phát hiện ra một điều mới mẻ:"],
        ["Kurz vor der Rückfahrt lächelte ich zufrieden.", "Ngay trước lúc quay về, tôi mỉm cười đầy hài lòng."],
      ],
      outro: [
        "Reisen öffnet nicht nur den Blick für die Welt, sondern macht jede Vokabel lebendig!",
        "Du lịch không chỉ mở mang tầm mắt ra thế giới mà còn làm từng từ vựng trở nên sống động!",
      ],
    },
    dialog: {
      title_de: "Ein Gespräch im Lieblingscafé",
      title_vi: "Cuộc trò chuyện tại quán cà phê yêu thích",
      intro: [
        "Lukas: Hallo Minh! Schön, dass wir uns heute treffen. Wie läuft dein Deutsch?",
        "Lukas: Chào Minh! Vui quá hôm nay tụi mình gặp được nhau. Việc học tiếng Đức của bạn sao rồi?",
      ],
      connectors: [
        ["Minh: Danke, richtig gut! Hör mal, ich habe heute ein tolles Beispiel gelernt:", "Minh: Cảm ơn bạn, tiến triển tốt lắm! Nghe này, hôm nay mình học được một ví dụ hay lắm:"],
        ["Lukas: Das klingt super! Und fällt dir noch ein Satz ein?", "Lukas: Nghe tuyệt đấy! Thế bạn còn nhớ thêm câu nào nữa không?"],
        ["Minh: Ja, pass auf:", "Minh: Có chứ, nghe đây:"],
        ["Lukas: Haha, genau so sprechen wir hier jeden Tag!", "Lukas: Haha, bọn mình ở đây ngày nào cũng nói y như vậy đấy!"],
        ["Minh: Und schau mal, dieses Wort benutze ich auch sehr gern:", "Minh: Với cả xem này, từ này mình cũng rất thích dùng:"],
      ],
      outro: [
        "Lukas: Perfekt! Wenn du so weiterübst, sprechen wir bald nur noch auf Deutsch.",
        "Lukas: Hoàn hảo! Nếu bạn cứ luyện tập như thế này, chẳng mấy chốc tụi mình sẽ chỉ nói chuyện bằng tiếng Đức thôi.",
      ],
    },
    lustig: {
      title_de: "Eine etwas verrückte Geschichte",
      title_vi: "Một câu chuyện hơi quái chiêu nhưng vui nhộn",
      intro: [
        "Manchmal passieren im Leben Dinge, die fast wie aus einem Film klingen.",
        "Đôi khi trong cuộc sống xảy ra những chuyện nghe chẳng khác gì phim ảnh.",
      ],
      connectors: [
        ["Zuerst schien alles völlig normal.", "Ban đầu mọi thứ trông có vẻ hoàn toàn bình thường."],
        ["Doch dann kam die erste Überraschung:", "Nhưng rồi điều bất ngờ đầu tiên ập tới:"],
        ["Niemand hatte damit gerechnet, aber genau das passierte:", "Chẳng ai ngờ tới, thế nhưng chính xác chuyện đó đã xảy ra:"],
        ["Ich musste laut lachen und dachte sofort:", "Tôi phải bật cười thành tiếng và nghĩ ngay:"],
        ["Am Schluss staunten sogar die Nachbarn.", "Cuối cùng đến cả hàng xóm cũng phải tròn mắt kinh ngạc."],
      ],
      outro: [
        "Seit diesem verrückten Tag vergesse ich keines dieser Wörter mehr!",
        "Kể từ cái ngày kỳ quặc đó, tôi chẳng bao giờ quên nổi một từ nào trong số này nữa!",
      ],
    },
  };

  let curatedCache = null;

  function nowIso() {
    return new Date().toISOString();
  }

  function readStorage(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (_) {
      return fallback;
    }
  }

  function writeStorage(key, val) {
    localStorage.setItem(key, JSON.stringify(val));
  }

  async function loadCuratedDictionary() {
    if (curatedCache) return curatedCache;
    try {
      const resp = await fetch("./dictionary.json");
      if (resp.ok) {
        curatedCache = await resp.json();
        return curatedCache;
      }
    } catch (_) {}
    curatedCache = [];
    return curatedCache;
  }

  async function ensureSeeded() {
    const dict = await loadCuratedDictionary();
    const seeded = localStorage.getItem(KEYS.seeded);
    const words = readStorage(KEYS.words, []);
    if (!seeded && words.length === 0 && dict.length > 0) {
      let nextId = 1;
      const seededWords = [];
      for (const name of STARTER_WORDS) {
        const entry = dict.find((d) => d.word.toLowerCase() === name.toLowerCase());
        if (entry) {
          const ts = nowIso();
          seededWords.push({
            id: nextId++,
            word: entry.word,
            article: entry.article || "",
            plural: entry.plural || "",
            part_of_speech: entry.part_of_speech || "",
            ipa: entry.ipa || "",
            level: entry.level || "A1",
            meaning_vi: entry.meaning_vi,
            meaning_en: entry.meaning_en || "",
            breakdown: entry.breakdown || "",
            examples: entry.examples || [],
            mnemonic: entry.mnemonic || "",
            image_url: entry.image_url || "",
            images: entry.images || [],
            video_url: entry.video_url || "",
            native_audio_url: entry.native_audio_url || "",
            notes: "",
            mastery: 0,
            times_reviewed: 0,
            times_correct: 0,
            next_review_at: ts,
            created_at: ts,
            updated_at: ts,
          });
        }
      }
      writeStorage(KEYS.words, seededWords);
      localStorage.setItem(KEYS.seeded, "1");
    }
  }

  function stripArticle(rawQuery) {
    const cleaned = String(rawQuery || "").trim().replace(/\s+/g, " ");
    const m = cleaned.match(/^(der|die|das|ein|eine)\s+(.+)$/i);
    if (m) return [m[1].toLowerCase(), m[2].trim()];
    return ["", cleaned];
  }

  function normalizeUmlauts(text) {
    return String(text || "")
      .normalize("NFC")
      .trim()
      .toLowerCase()
      .replace(/ä/g, "ae")
      .replace(/ö/g, "oe")
      .replace(/ü/g, "ue")
      .replace(/ß/g, "ss");
  }

  function stripDiacriticsSimple(text) {
    return String(text || "")
      .normalize("NFC")
      .trim()
      .toLowerCase()
      .replace(/ä/g, "a")
      .replace(/ö/g, "o")
      .replace(/ü/g, "u")
      .replace(/ß/g, "ss");
  }

  function applyGermanTypoFixes(text) {
    return stripDiacriticsSimple(text)
      .replace(/lichweise$/, "licherweise")
      .replace(/lichkeite$/, "lichkeit")
      .replace(/schafft$/, "schaft")
      .replace(/unng$/, "ung");
  }

  function similarityRatio(a, b) {
    const s1 = String(a || "");
    const s2 = String(b || "");
    if (!s1 && !s2) return 1;
    if (!s1 || !s2) return 0;
    if (s1 === s2) return 1;
    const m = s1.length;
    const n = s2.length;
    const dp = Array.from({ length: m + 1 }, () => Array(n + 1).fill(0));
    for (let i = 0; i <= m; i += 1) dp[i][0] = i;
    for (let j = 0; j <= n; j += 1) dp[0][j] = j;
    for (let i = 1; i <= m; i += 1) {
      for (let j = 1; j <= n; j += 1) {
        const cost = s1[i - 1] === s2[j - 1] ? 0 : 1;
        dp[i][j] = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost);
      }
    }
    return 1 - dp[m][n] / Math.max(m, n);
  }

  function findCuratedWord(dict, rawQuery) {
    const [, bare] = stripArticle(rawQuery);
    if (!bare) return null;
    const bareLower = bare.normalize("NFC").toLowerCase();
    const bareAscii = normalizeUmlauts(bare);
    for (const entry of dict) {
      if (entry.word.normalize("NFC").toLowerCase() === bareLower) return { ...entry };
    }
    for (const entry of dict) {
      if (normalizeUmlauts(entry.word) === bareAscii) return { ...entry };
    }
    return null;
  }

  function suggestCuratedWords(dict, rawQuery, maxResults = 5) {
    const [, bare] = stripArticle(rawQuery);
    if (!bare) return [];
    const qRaw = bare.normalize("NFC").toLowerCase();
    const qSimple = stripDiacriticsSimple(bare);
    const qTypo = applyGermanTypoFixes(bare);

    const scored = [];
    for (const entry of dict) {
      const w = entry.word;
      const wRaw = w.normalize("NFC").toLowerCase();
      const wSimple = stripDiacriticsSimple(w);
      const r1 = similarityRatio(qRaw, wRaw);
      const r2 = similarityRatio(qSimple, wSimple);
      const r3 = similarityRatio(qTypo, wSimple);
      const score = Math.max(r1, r2, r3 * 0.98);
      if (score >= 0.65) scored.push([w, Number(score.toFixed(4))]);
    }
    scored.sort((a, b) => b[1] - a[1]);
    return scored.slice(0, maxResults);
  }

  async function fetchJsonWithTimeout(url, options = {}, timeoutMs = 4000) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      const resp = await fetch(url, { ...options, signal: controller.signal });
      if (!resp.ok) return null;
      return await resp.json();
    } catch (_) {
      return null;
    } finally {
      clearTimeout(timer);
    }
  }

  async function fetchMyMemory(text, targetLang, sourceLang = "de") {
    const url = `https://api.mymemory.translated.net/get?q=${encodeURIComponent(text)}&langpair=${sourceLang}|${targetLang}`;
    const data = await fetchJsonWithTimeout(url);
    const translated = data?.responseData?.translatedText;
    if (translated && translated.trim().toLowerCase() !== text.trim().toLowerCase()) {
      return translated.trim();
    }
    return "";
  }

  async function checkLanguageToolDe(word) {
    const body = new URLSearchParams({ text: word, language: "de-DE" });
    const data = await fetchJsonWithTimeout(
      "https://api.languagetool.org/v2/check",
      {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded", Accept: "application/json" },
        body,
      },
      4000
    );
    if (!data) return { available: false, is_error: false, replacements: [], capitalization_fix: "" };
    const matches = data.matches || [];
    for (const m of matches) {
      const ruleId = String(m.rule?.id || "").toUpperCase();
      const issueType = String(m.rule?.issueType || "").toLowerCase();
      if (
        ruleId.includes("MORFOLOGIK") ||
        ruleId.includes("SPELLER") ||
        ruleId.includes("TYPO") ||
        issueType === "misspelling"
      ) {
        const repls = (m.replacements || []).map((r) => String(r.value || "").trim()).filter(Boolean).slice(0, 5);
        const capMatch = repls.find((r) => r.toLowerCase() === word.trim().toLowerCase()) || "";
        if (capMatch) {
          return { available: true, is_error: false, replacements: repls, capitalization_fix: capMatch };
        }
        return { available: true, is_error: true, replacements: repls, capitalization_fix: "" };
      }
    }
    return { available: true, is_error: false, replacements: [], capitalization_fix: "" };
  }

  function cleanWikitextSentence(raw) {
    return raw
      .replace(/<ref[^>]*>[\s\S]*?<\/ref>/g, "")
      .replace(/<ref[^/]*\/>/g, "")
      .replace(/\[\[[^\]|]+\|([^\]]+)\]\]/g, "$1")
      .replace(/\[\[([^\]]+)\]\]/g, "$1")
      .replace(/\{\{[^}]*\}\}/g, "")
      .replace(/'''|''/g, "")
      .replace(/\s+/g, " ")
      .trim();
  }

  function parseDeWiktionaryWikitext(title, wikitext) {
    const result = {
      exists_de: false,
      canonical_title: title,
      ipa: "",
      article: "",
      plural: "",
      part_of_speech: "",
      meaning_vi: "",
      meaning_en: "",
      examples: [],
    };
    if (!wikitext || !wikitext.includes("{{Sprache|Deutsch}}")) return result;
    const startIdx = wikitext.indexOf("{{Sprache|Deutsch}}");
    let section = wikitext.slice(startIdx);
    const nextLang = section.match(/\n==\s*[^=\n]+\(\{\{Sprache\|(?!Deutsch)[^}]+\}\}\)\s*==/);
    if (nextLang) section = section.slice(0, nextLang.index);
    result.exists_de = true;

    const posMap = {
      Substantiv: "Danh từ",
      Verb: "Động từ",
      Adjektiv: "Tính từ",
      Adverb: "Trạng từ",
      Konjunktion: "Liên từ",
      Präposition: "Giới từ",
      Pronomen: "Đại từ",
      Numerale: "Số từ",
      Interjektion: "Thán từ",
    };

    const wartMatch = section.match(/===\s*\{\{Wortart\|([^|}]+)\|Deutsch\}\}([^\n=]*)/);
    if (wartMatch) {
      const rawPos = wartMatch[1].trim();
      const tail = wartMatch[2] || "";
      result.part_of_speech = posMap[rawPos] || rawPos;
      if (tail.includes("{{m}}")) result.article = "der";
      else if (tail.includes("{{f}}")) result.article = "die";
      else if (tail.includes("{{n}}")) result.article = "das";
    }
    if (!result.article) {
      const gm = section.match(/\|Genus(?:\s*1)?\s*=\s*([mfn])\b/);
      if (gm) result.article = { m: "der", f: "die", n: "das" }[gm[1]] || "";
    }
    const pm = section.match(/\|Nominativ Plural(?:\s*1)?\s*=\s*([^\n|]+)/);
    if (pm) {
      const plRaw = pm[1].trim();
      if (plRaw && !["—", "-", "kein Plural"].includes(plRaw)) {
        result.plural = plRaw.toLowerCase().startsWith("die ") ? plRaw : `die ${plRaw}`;
      }
    }
    const ipaM = section.match(/\{\{Lautschrift\|([^}|]+)/);
    if (ipaM) result.ipa = `/${ipaM[1].trim()}/`;

    const viMatches = Array.from(section.matchAll(/\{\{Ü\|vi\|([^}|]+)/g)).map((m) => m[1].trim()).filter(Boolean);
    if (viMatches.length) result.meaning_vi = Array.from(new Set(viMatches)).slice(0, 3).join(", ");

    const enMatches = Array.from(section.matchAll(/\{\{Ü\|en\|([^}|]+)/g)).map((m) => m[1].trim()).filter(Boolean);
    if (enMatches.length) result.meaning_en = Array.from(new Set(enMatches)).slice(0, 3).join(", ");

    const exMatch = section.match(/\{\{Beispiele\}\}\s*\n([\s\S]*?)(?:\n\{\{|$)/);
    if (exMatch) {
      for (const line of exMatch[1].split("\n")) {
        const tr = line.trim();
        if (!tr.startsWith(":") || tr.includes("Beispiele fehlen")) continue;
        const cleaned = cleanWikitextSentence(tr.replace(/^:\[\d+[a-z]?\]\s*/, ""));
        if (cleaned.length >= 8 && cleaned.length <= 180) {
          result.examples.push(cleaned);
          if (result.examples.length >= 2) break;
        }
      }
    }
    return result;
  }

  async function fetchWiktionaryEntry(word) {
    const info = {
      available: false,
      exists_de: false,
      canonical_title: "",
      ipa: "",
      article: "",
      plural: "",
      part_of_speech: "",
      meaning_vi: "",
      meaning_en: "",
      examples: [],
    };
    const candidates = [word];
    if (word && word[0] === word[0].toLowerCase()) candidates.push(word[0].toUpperCase() + word.slice(1));
    else if (word && word[0] === word[0].toUpperCase()) candidates.push(word.toLowerCase());
    const titlesParam = Array.from(new Set(candidates)).join("|");
    const url = `https://de.wiktionary.org/w/api.php?action=query&prop=revisions&rvprop=content&rvslots=main&redirects=1&titles=${encodeURIComponent(titlesParam)}&format=json&origin=*`;
    const data = await fetchJsonWithTimeout(url);
    if (!data) return info;
    info.available = true;
    const pages = data.query?.pages || {};
    for (const [pid, page] of Object.entries(pages)) {
      if (String(pid) === "-1") continue;
      const rev = page.revisions?.[0];
      const wikitext = rev?.slots?.main?.["*"] || rev?.["*"] || "";
      const parsed = parseDeWiktionaryWikitext(page.title || word, wikitext);
      if (parsed.exists_de) return { available: true, ...parsed };
    }
    return info;
  }

  async function fetchWiktionarySuggestions(word) {
    const url = `https://de.wiktionary.org/w/api.php?action=query&list=search&srsearch=${encodeURIComponent(word)}&srinfo=suggestion&srlimit=5&format=json&origin=*`;
    const data = await fetchJsonWithTimeout(url);
    if (!data) return [];
    const sugs = [];
    const s = data.query?.searchinfo?.suggestion;
    if (s && !s.includes(" ")) sugs.push(s.trim());
    for (const item of data.query?.search || []) {
      const t = String(item.title || "").trim();
      if (t && !t.includes(" ") && !t.includes(":") && !sugs.includes(t)) sugs.push(t);
    }
    return sugs.slice(0, 5);
  }

  function isValidOfflineCompound(word) {
    const w = word.trim().toLowerCase();
    if (!w || !/^[a-zäöüß-]+$/.test(w)) return false;
    if (COMPOUND_ROOTS[w]) return true;
    const roots = Object.keys(COMPOUND_ROOTS).sort((a, b) => b.length - a.length);
    const prefixes = [...Object.keys(SEPARABLE_PREFIXES), ...Object.keys(INSEPARABLE_PREFIXES)].sort((a, b) => b.length - a.length);
    const suffixes = ["ungen", "ung", "heiten", "heit", "keiten", "keit", "schaften", "schaft", "chen", "lein", "ling"];
    const linkers = ["", "s", "es", "n", "en"];
    const memo = {};

    function canParse(pos, parts) {
      if (pos === w.length) return parts >= 2 || (parts === 1 && Boolean(COMPOUND_ROOTS[w]));
      if (pos in memo) return memo[pos];
      if (pos === 0) {
        for (const pref of prefixes) {
          if (w.startsWith(pref) && canParse(pref.length, parts + 1)) {
            memo[pos] = true;
            return true;
          }
        }
      }
      for (const root of roots) {
        if (w.startsWith(root, pos)) {
          const endPos = pos + root.length;
          for (const lnk of linkers) {
            if (lnk && !w.startsWith(lnk, endPos)) continue;
            if (canParse(endPos + lnk.length, parts + 1)) {
              memo[pos] = true;
              return true;
            }
          }
        }
      }
      if (parts >= 1) {
        for (const suf of suffixes) {
          if (w.startsWith(suf, pos) && pos + suf.length === w.length) {
            memo[pos] = true;
            return true;
          }
        }
      }
      memo[pos] = false;
      return false;
    }

    return canParse(0, 0);
  }

  function analyzeMorphology(word, userArticle = "") {
    const wClean = word.trim();
    const wLower = wClean.toLowerCase();
    const isCap = Boolean(wClean) && wClean[0] === wClean[0].toUpperCase() && wClean[0] !== wClean[0].toLowerCase();

    let detectedArticle = ["der", "die", "das"].includes(userArticle) ? userArticle : "";
    let genderReason = "";
    let pos = "Từ vựng";
    const breakdownParts = [];
    const tips = [];

    for (const rule of GENDER_SUFFIX_RULES) {
      const hit = rule.suffixes.find((s) => wLower.endsWith(s) && wLower.length > s.length + 2);
      if (hit) {
        if (!detectedArticle) detectedArticle = rule.article;
        genderReason = `Đuôi '-${hit}': ${rule.reason}`;
        pos = "Danh từ";
        break;
      }
    }

    const matched = [];
    for (const [root, [meaning, rootArt]] of Object.entries(COMPOUND_ROOTS)) {
      const idx = wLower.indexOf(root);
      if (idx !== -1 && root.length >= 3 && wLower !== root) {
        matched.push([idx, root, meaning, rootArt]);
      }
    }
    matched.sort((a, b) => a[0] - b[0] || b[1].length - a[1].length);
    const chosen = [];
    let lastEnd = -1;
    for (const item of matched) {
      if (item[0] >= lastEnd) {
        chosen.push(item);
        lastEnd = item[0] + item[1].length;
      }
    }
    if (chosen.length) {
      for (const [, root, meaning] of chosen) breakdownParts.push(`${root} (${meaning})`);
      const [, lastRoot, lastMeaning, lastArt] = chosen[chosen.length - 1];
      if (wLower.endsWith(lastRoot) && lastArt) {
        pos = "Danh từ";
        if (!detectedArticle) detectedArticle = lastArt;
        tips.push(`Từ ghép có thành phần cuối '${lastRoot}' (${lastMeaning}) nên mang giống '${lastArt} ${wClean}'.`);
      }
    }

    if (!isCap && (wLower.endsWith("en") || wLower.endsWith("ern") || wLower.endsWith("eln"))) {
      pos = "Động từ";
      detectedArticle = "";
      const sepKey = Object.keys(SEPARABLE_PREFIXES).sort((a, b) => b.length - a.length).find((p) => wLower.startsWith(p) && wLower.length > p.length + 3);
      if (sepKey) {
        pos = "Động từ (tách)";
        breakdownParts.push(`${sepKey}- (${SEPARABLE_PREFIXES[sepKey]}) + ${wClean.slice(sepKey.length)}`);
        tips.push(`Tiền tố tách '${sepKey}-': ở thì hiện tại sẽ tách ra cuối câu.`);
      } else {
        const insepKey = Object.keys(INSEPARABLE_PREFIXES).sort((a, b) => b.length - a.length).find((p) => wLower.startsWith(p) && wLower.length > p.length + 3);
        if (insepKey) {
          pos = "Động từ (không tách)";
          breakdownParts.push(`${insepKey}- (${INSEPARABLE_PREFIXES[insepKey]}) + ${wClean.slice(insepKey.length)}`);
          tips.push(`Tiền tố không tách '${insepKey}-': luôn dính liền và quá khứ phân từ không thêm 'ge-'.`);
        }
      }
    }

    if (isCap && pos === "Từ vựng") pos = "Danh từ";
    if (genderReason) tips.push(genderReason);

    const phonetic = [];
    if (wLower.includes("sch")) phonetic.push("'sch' đọc như 'sh'");
    if (wLower.includes("ei")) phonetic.push("'ei' đọc là 'ai'");
    if (wLower.includes("ie")) phonetic.push("'ie' đọc là 'i' kéo dài");
    if (wLower.includes("eu") || wLower.includes("äu")) phonetic.push("'eu/äu' đọc là 'oi'");
    if (/[äöü]/.test(wLower)) phonetic.push("chú ý phát âm tròn môi ở nguyên âm umlaut (ä/ö/ü)");
    if (phonetic.length) tips.push(`Mẹo phát âm: ${phonetic.join("; ")}.`);

    const breakdown = breakdownParts.length
      ? breakdownParts.join(" + ")
      : pos === "Danh từ"
      ? "Danh từ viết hoa chữ cái đầu theo quy tắc tiếng Đức."
      : "Ghi nhớ từ này cùng cụm câu ngắn để phản xạ nhanh.";

    if (!tips.length) {
      tips.push(`Hãy gắn từ '${wClean}' với một hình ảnh cụ thể trong đầu và đọc to 3 lần cùng câu ví dụ.`);
    }

    return { article: detectedArticle, part_of_speech: pos, breakdown, mnemonic: tips.join(" ") };
  }

  function buildFallbackExamples(word, article, meaningVi, pos) {
    if (pos.includes("Động từ")) {
      return [
        { de: `Ich möchte heute dieses Wort '${word}' im Gespräch benutzen.`, vi: `Hôm nay tôi muốn dùng từ '${word}' (${meaningVi}) trong hội thoại.` },
        { de: `Wir können das jeden Tag zusammen ${word}.`, vi: `Chúng ta có thể cùng nhau '${meaningVi}' (${word}) mỗi ngày.` },
      ];
    }
    if (pos.includes("Tính từ")) {
      return [
        { de: `Das finde ich heute wirklich sehr ${word.toLowerCase()}.`, vi: `Hôm nay tôi thấy điều đó thật sự rất ${meaningVi}.` },
        { de: `Ein ${word.toLowerCase()}er Moment macht den Tag viel schöner.`, vi: `Một khoảnh khắc ${meaningVi} khiến cả ngày trở nên tươi đẹp hơn.` },
      ];
    }
    const cap = word ? word[0].toUpperCase() + word.slice(1) : word;
    const phrase = article ? `${article} ${cap}` : cap;
    return [
      { de: `Auf Deutsch sagt man '${phrase}', wenn man über ${meaningVi} spricht.`, vi: `Trong tiếng Đức người ta nói '${phrase}' khi nhắc đến ${meaningVi}.` },
      { de: `Ich merke mir '${phrase}' mit einem klaren Bild im Kopf.`, vi: `Tôi ghi nhớ từ '${phrase}' (${meaningVi}) bằng một hình ảnh rõ ràng trong đầu.` },
    ];
  }

  async function fetchMedia(word, imageQuery = "") {
    const [, bare] = stripArticle(word);
    const searchTerm = (imageQuery || bare).trim();
    const images = [];
    const videos = [];
    let nativeAudioUrl = "";

    for (const [lang, term] of [["en", searchTerm], ["de", bare]]) {
      if (images.length >= 4 || !term) continue;
      const wikiUrl = `https://${lang}.wikipedia.org/api/rest_v1/page/summary/${encodeURIComponent(term.replace(/ /g, "_"))}`;
      const data = await fetchJsonWithTimeout(wikiUrl, {}, 3000);
      const thumb = data?.thumbnail?.source;
      if (thumb && !images.includes(thumb) && !thumb.toLowerCase().endsWith(".svg")) {
        images.push(thumb);
      }
    }

    if (images.length < 4 && searchTerm) {
      const cUrl = `https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6&gsrlimit=8&gsrsearch=${encodeURIComponent(searchTerm)}&prop=imageinfo&iiprop=url|mime&iiurlwidth=640&format=json&origin=*`;
      const cdata = await fetchJsonWithTimeout(cUrl, {}, 3500);
      const pages = cdata?.query?.pages || {};
      for (const page of Object.values(pages)) {
        const info = page.imageinfo?.[0];
        if (!info) continue;
        const url = info.thumburl || info.url || "";
        const titleLower = String(page.title || "").toLowerCase();
        if (
          ["image/jpeg", "image/png", "image/webp"].includes(info.mime) &&
          url &&
          !titleLower.includes("flag") &&
          !titleLower.includes("map") &&
          !titleLower.includes("icon") &&
          !images.includes(url)
        ) {
          images.push(url);
          if (images.length >= 4) break;
        }
      }
    }

    if (bare) {
      const cands = [bare, bare[0].toUpperCase() + bare.slice(1), bare.toLowerCase()];
      for (const cand of Array.from(new Set(cands))) {
        const aUrl = `https://commons.wikimedia.org/w/api.php?action=query&titles=${encodeURIComponent("File:De-" + cand + ".ogg")}&prop=imageinfo&iiprop=url&format=json&origin=*`;
        const adata = await fetchJsonWithTimeout(aUrl, {}, 3000);
        const pages = adata?.query?.pages || {};
        for (const [pid, page] of Object.entries(pages)) {
          if (pid !== "-1" && page.imageinfo?.[0]?.url) {
            nativeAudioUrl = page.imageinfo[0].url;
            break;
          }
        }
        if (nativeAudioUrl) break;
      }
    }

    const encodedBare = encodeURIComponent(bare);
    return {
      images: images.slice(0, 4),
      native_audio_url: nativeAudioUrl,
      commons_videos: videos,
      youglish_url: `https://youglish.com/pronounce/${encodedBare}/german`,
      youtube_search_url: `https://www.youtube.com/results?search_query=Deutsch+${encodedBare}+Beispiel+Aussprache`,
      dw_url: `https://learngerman.dw.com/de/search?search=${encodedBare}`,
    };
  }

  async function geminiGenerate(prompt, apiKey) {
    if (!apiKey) return null;
    const url = `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=${encodeURIComponent(apiKey)}`;
    const data = await fetchJsonWithTimeout(
      url,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          contents: [{ parts: [{ text: prompt }] }],
          generationConfig: { temperature: 0.6, responseMimeType: "application/json" },
        }),
      },
      12000
    );
    const text = data?.candidates?.[0]?.content?.parts?.[0]?.text;
    if (!text) return null;
    try {
      const cleaned = text.trim().replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/, "");
      return JSON.parse(cleaned);
    } catch (_) {
      return null;
    }
  }

  async function resolveValidNonGemini(dict, bare, userArt) {
    const curated = findCuratedWord(dict, userArt ? `${userArt} ${bare}` : bare);
    if (curated) {
      const media = await fetchMedia(curated.word, curated.image_query || "");
      return {
        ...curated,
        source: "curated",
        was_corrected: false,
        original_query: bare,
        suggestions: [],
        ...media,
      };
    }

    const wiki = await fetchWiktionaryEntry(bare);
    const ltRes = await checkLanguageToolDe(bare);
    const isVerifiedOnline = Boolean(wiki.exists_de || (ltRes.available && !ltRes.is_error));
    const allOffline = !wiki.available && !ltRes.available;
    const topCurated = allOffline ? suggestCuratedWords(dict, bare, 1) : [];
    const likelyTypoOffline = Boolean(topCurated.length && topCurated[0][1] >= 0.85 && !COMPOUND_ROOTS[bare.toLowerCase()]);

    if (isVerifiedOnline || (allOffline && !likelyTypoOffline && isValidOfflineCompound(bare))) {
      if (ltRes.capitalization_fix && !wiki.canonical_title) wiki.canonical_title = ltRes.capitalization_fix;
      const lookupTerm = wiki.canonical_title || bare;
      let meaningEn = wiki.meaning_en || (await fetchMyMemory(lookupTerm, "en"));
      let meaningVi = wiki.meaning_vi || (await fetchMyMemory(lookupTerm, "vi"));
      if (!meaningVi && wiki.article) meaningVi = await fetchMyMemory(`${wiki.article} ${lookupTerm}`, "vi");
      if (!meaningVi && meaningEn) meaningVi = await fetchMyMemory(meaningEn, "vi", "en");

      if (isVerifiedOnline && !wiki.exists_de && !meaningVi && !meaningEn) return null;

      const morph = analyzeMorphology(bare, wiki.article || userArt);
      let pos = wiki.part_of_speech || morph.part_of_speech;
      let article = wiki.article || (pos !== "Danh từ" ? "" : morph.article);
      const lowerBare = bare.toLowerCase();
      if (COMPOUND_ROOTS[lowerBare]) {
        const [rVi, rArt] = COMPOUND_ROOTS[lowerBare];
        if (!meaningVi) meaningVi = rVi;
        if (rArt && !article) article = rArt;
        if (rArt && pos === "Từ vựng") pos = "Danh từ";
      } else if (!meaningVi && meaningEn) {
        meaningVi = meaningEn;
      } else if (!meaningVi) {
        meaningVi = morph.breakdown;
      }

      if (["der", "die", "das"].includes(article) && pos === "Từ vựng") pos = "Danh từ";
      const canonicalWord = wiki.canonical_title || (pos === "Danh từ" && bare ? bare[0].toUpperCase() + bare.slice(1) : bare);

      const examples = [];
      for (const exDe of (wiki.examples || []).slice(0, 2)) {
        const exVi = await fetchMyMemory(exDe, "vi");
        examples.push({ de: exDe, vi: exVi || `Ví dụ sử dụng '${canonicalWord}'.` });
      }
      const finalExamples = examples.length ? examples : buildFallbackExamples(canonicalWord, article, meaningVi, pos);
      const imgQ = meaningEn || canonicalWord;
      const media = await fetchMedia(canonicalWord, imgQ);

      return {
        word: canonicalWord,
        article,
        plural: wiki.plural || "",
        part_of_speech: pos,
        ipa: wiki.ipa || "",
        level: "A2",
        meaning_vi: meaningVi,
        meaning_en: meaningEn,
        breakdown: morph.breakdown,
        examples: finalExamples,
        mnemonic: morph.mnemonic,
        image_query: imgQ,
        source: "smart_analyzer",
        was_corrected: false,
        original_query: bare,
        suggestions: [],
        ...media,
      };
    }
    return null;
  }

  async function findBestCorrection(dict, bare, ltRes, wikiSugs) {
    const candidates = [];
    for (const r of ltRes.replacements || []) {
      if (r && !r.includes(" ") && r.toLowerCase() !== bare.toLowerCase()) candidates.push(r);
    }
    for (const [w] of suggestCuratedWords(dict, bare, 5)) {
      if (w.toLowerCase() !== bare.toLowerCase()) candidates.push(w);
    }
    for (const ws of wikiSugs || []) {
      if (ws && !ws.includes(" ") && ws.toLowerCase() !== bare.toLowerCase()) candidates.push(ws);
    }
    if (/lichweise$/i.test(bare)) {
      const fixed = bare.replace(/lichweise$/i, "licherweise");
      const forms = [fixed];
      for (const [plain, uml] of [["a", "ä"], ["o", "ö"], ["u", "ü"]]) {
        const idx = fixed.toLowerCase().indexOf(plain);
        if (idx !== -1) forms.push(fixed.slice(0, idx) + uml + fixed.slice(idx + 1));
      }
      for (const hf of forms) {
        const cur = findCuratedWord(dict, hf);
        if (cur) candidates.push(cur.word);
      }
    }

    const seen = new Set();
    const unique = [];
    for (const c of candidates) {
      const cl = c.trim();
      if (cl && !seen.has(cl.toLowerCase()) && cl.toLowerCase() !== bare.toLowerCase()) {
        seen.add(cl.toLowerCase());
        unique.push(cl);
      }
    }

    const qSimple = stripDiacriticsSimple(bare);
    const qTypo = applyGermanTypoFixes(bare);
    const ranked = [];
    for (const c of unique) {
      const cSimple = stripDiacriticsSimple(c);
      const baseSim = Math.max(
        similarityRatio(bare.toLowerCase(), c.toLowerCase()),
        similarityRatio(qSimple, cSimple),
        similarityRatio(qTypo, cSimple) * 0.99
      );
      if (baseSim >= 0.62) {
        const curatedBonus = findCuratedWord(dict, c) ? 0.08 : 0;
        ranked.push([c, baseSim + curatedBonus]);
      }
    }
    ranked.sort((a, b) => b[1] - a[1]);
    if (!ranked.length) return [null, []];
    return [ranked[0][0], ranked.slice(1, 5).map((x) => x[0])];
  }

  function findSavedWord(wordText, article = "") {
    const words = readStorage(KEYS.words, []);
    const wl = String(wordText || "").trim().toLowerCase();
    const al = String(article || "").trim().toLowerCase();
    return (
      words.find((w) => w.word.toLowerCase() === wl && String(w.article || "").toLowerCase() === al) ||
      words.find((w) => w.word.toLowerCase() === wl) ||
      null
    );
  }

  function getStats() {
    const words = readStorage(KEYS.words, []);
    const quizzes = readStorage(KEYS.quizzes, []);
    const stories = readStorage(KEYS.stories, []);
    const totalQ = quizzes.reduce((s, q) => s + Number(q.total_questions || 0), 0);
    const totalOk = quizzes.reduce((s, q) => s + Number(q.correct_answers || 0), 0);
    return {
      total_words: words.length,
      mastered_words: words.filter((w) => Number(w.mastery || 0) >= 4).length,
      need_review: words.filter((w) => Number(w.mastery || 0) < 3).length,
      quiz_sessions: quizzes.length,
      avg_accuracy: totalQ ? Math.round((totalOk / totalQ) * 100) : 0,
      total_stories: stories.length,
    };
  }

  function getSettings(includeSecret = false) {
    const raw = readStorage(KEYS.settings, { gemini_api_key: "", tts_speed: 0.95, tts_voice: "" });
    const key = raw.gemini_api_key || "";
    const masked = key ? (key.length > 8 ? `${key.slice(0, 4)}••••${key.slice(-4)}` : "••••") : "";
    const out = {
      has_gemini_key: Boolean(key),
      gemini_api_key_masked: masked,
      tts_speed: Number(raw.tts_speed || 0.95),
      tts_voice: raw.tts_voice || "",
    };
    if (includeSecret) out.gemini_api_key = key;
    return out;
  }

  async function handleLookup(query) {
    const [userArt, bare] = stripArticle(query);
    if (!bare || !/[A-Za-zÄÖÜäöüß]/.test(bare)) {
      throw new Error("Vui lòng nhập từ tiếng Đức hợp lệ cần tra.");
    }
    const dict = await loadCuratedDictionary();
    const settings = getSettings(true);

    if (settings.gemini_api_key) {
      const prompt = `Bạn là giáo viên tiếng Đức nghiêm túc và thân thiện dạy cho người Việt Nam.
Hãy kiểm tra từ người dùng nhập: "${query}".
QUY TẮC BẮT BUỘC:
1. Kiểm tra xem từ này có phải từ tiếng Đức có thật và đúng chính tả không.
2. Nếu từ viết SAI chính tả, hãy tự động sửa thành từ ĐÚNG và đặt "was_corrected": true, "original_query": "${bare}", "is_valid": true.
3. Nếu chuỗi nhập vào là vô nghĩa hoặc KHÔNG tồn tại trong tiếng Đức, trả về "is_valid": false và danh sách "suggestions" nếu có.
Trả về ĐÚNG 1 JSON object hợp lệ:
{
  "is_valid": true,
  "was_corrected": false,
  "original_query": "${bare}",
  "suggestions": [],
  "word": "từ chuẩn",
  "article": "der | die | das | ",
  "plural": "số nhiều hoặc chia thì",
  "part_of_speech": "Danh từ | Động từ | Tính từ | Trạng từ",
  "ipa": "/IPA/",
  "level": "A1 | A2 | B1",
  "meaning_vi": "nghĩa tiếng Việt",
  "meaning_en": "English meaning",
  "breakdown": "cấu tạo từ",
  "examples": [{"de": "...", "vi": "..."}],
  "mnemonic": "mẹo dễ nhớ",
  "image_query": "2-3 English keywords"
}`;
      const ai = await geminiGenerate(prompt, settings.gemini_api_key);
      if (ai) {
        if (ai.is_valid === false) {
          return {
            not_found: true,
            original_query: bare,
            message: `Từ '${bare}' không có trong từ điển tiếng Đức hoặc viết sai chính tả.`,
            suggestions: (ai.suggestions || []).slice(0, 5),
          };
        }
        if (ai.word && ai.meaning_vi) {
          const media = await fetchMedia(ai.word, ai.image_query || "");
          const saved = findSavedWord(ai.word, ai.article || "");
          return {
            not_found: false,
            result: {
              ...ai,
              source: "gemini",
              was_corrected: Boolean(ai.was_corrected) && ai.word.toLowerCase() !== bare.toLowerCase(),
              original_query: bare,
              saved_id: saved ? saved.id : null,
              ...media,
            },
          };
        }
      }
    }

    const resolved = await resolveValidNonGemini(dict, bare, userArt);
    if (resolved) {
      const saved = findSavedWord(resolved.word, resolved.article || "");
      resolved.saved_id = saved ? saved.id : null;
      return { not_found: false, result: resolved };
    }

    const ltRes = await checkLanguageToolDe(bare);
    const wikiSugs = await fetchWiktionarySuggestions(bare);
    const [best, others] = await findBestCorrection(dict, bare, ltRes, wikiSugs);
    if (best) {
      const corrected = await resolveValidNonGemini(dict, best, userArt);
      if (corrected) {
        corrected.was_corrected = true;
        corrected.original_query = bare;
        corrected.suggestions = others.slice(0, 4);
        const saved = findSavedWord(corrected.word, corrected.article || "");
        corrected.saved_id = saved ? saved.id : null;
        return { not_found: false, result: corrected };
      }
    }

    const allSugs = Array.from(new Set([...(best ? [best] : []), ...others, ...wikiSugs])).filter(Boolean);
    return {
      not_found: true,
      original_query: bare,
      message: `Từ '${bare}' không có trong từ điển tiếng Đức hoặc viết sai chính tả.`,
      suggestions: allSugs.slice(0, 5),
    };
  }

  function shuffle(arr) {
    const copy = [...arr];
    for (let i = copy.length - 1; i > 0; i -= 1) {
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  }

  async function generateQuiz(mode = "meaning", count = 8) {
    const savedWords = readStorage(KEYS.words, []);
    if (!savedWords.length) {
      return {
        mode,
        questions: [],
        message: "Sổ từ của bạn đang trống. Hãy tra và lưu ít nhất 1 từ trước khi làm Quiz nhé!",
      };
    }
    const dict = await loadCuratedDictionary();
    const limit = Math.max(1, Math.min(20, Number(count || 8)));
    const prioritized = [...savedWords].sort(
      (a, b) => Number(a.mastery || 0) - Number(b.mastery || 0) || Number(a.times_reviewed || 0) - Number(b.times_reviewed || 0)
    );
    const meaningPool = Array.from(
      new Set([...savedWords.map((w) => w.meaning_vi), ...dict.map((c) => c.meaning_vi)].filter(Boolean))
    );

    if (mode === "article") {
      let nouns = prioritized.filter((w) => ["der", "die", "das"].includes(w.article));
      let msg = "";
      if (!nouns.length) {
        nouns = dict.filter((c) => ["der", "die", "das"].includes(c.article)).slice(0, limit).map((c) => ({ ...c, id: null }));
        msg = "Bạn chưa lưu danh từ nào có der/die/das, nên hệ thống dùng tạm danh từ mẫu để bạn luyện tập.";
      }
      const chosen = shuffle(nouns.slice(0, limit));
      return {
        mode,
        message: msg,
        questions: chosen.map((w, idx) => ({
          id: idx + 1,
          type: "article",
          word_id: w.id,
          prompt: "Chọn mạo từ đúng cho danh từ:",
          word: w.word,
          meaning_vi: w.meaning_vi,
          ipa: w.ipa || "",
          options: ["der", "die", "das"],
          answer: w.article,
          mnemonic: w.mnemonic || "",
        })),
      };
    }

    if (mode === "listening") {
      const chosen = shuffle(prioritized.slice(0, limit));
      return {
        mode,
        message: "",
        questions: chosen.map((w, idx) => ({
          id: idx + 1,
          type: "listening",
          word_id: w.id,
          prompt: "Nghe phát âm và gõ lại đúng từ tiếng Đức:",
          word: w.word,
          article: w.article || "",
          meaning_vi: w.meaning_vi,
          answer: w.word,
          mnemonic: w.mnemonic || "",
        })),
      };
    }

    if (mode === "fill") {
      const candidates = prioritized.filter((w) => (w.examples || []).length > 0);
      if (!candidates.length) {
        return { mode, questions: [], message: "Các từ đã lưu chưa có câu ví dụ để tạo bài tập điền chỗ trống." };
      }
      const wordPool = Array.from(new Set([...savedWords.map((w) => w.word), ...dict.map((c) => c.word)]));
      const chosen = shuffle(candidates.slice(0, limit));
      return {
        mode,
        message: "",
        questions: chosen.map((w, idx) => {
          const ex = w.examples[0];
          const target = w.word;
          const esc = target.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
          const pat = new RegExp(esc, "i");
          const blanked = pat.test(ex.de) ? ex.de.replace(pat, "_____") : `_____ — ${ex.de}`;
          const distractors = shuffle(wordPool.filter((x) => x.toLowerCase() !== target.toLowerCase())).slice(0, 3);
          const options = shuffle([target, ...distractors]);
          return {
            id: idx + 1,
            type: "fill",
            word_id: w.id,
            prompt: "Chọn từ đúng điền vào chỗ trống:",
            sentence_blank: blanked,
            sentence_full: ex.de,
            sentence_vi: ex.vi,
            options,
            answer: target,
            mnemonic: w.mnemonic || "",
          };
        }),
      };
    }

    if (mode === "flashcard") {
      return {
        mode,
        message: "",
        questions: prioritized.slice(0, limit).map((w, idx) => ({
          id: idx + 1,
          type: "flashcard",
          word_id: w.id,
          word: w.word,
          article: w.article || "",
          ipa: w.ipa || "",
          meaning_vi: w.meaning_vi,
          mnemonic: w.mnemonic || "",
          examples: w.examples || [],
        })),
      };
    }

    const chosen = shuffle(prioritized.slice(0, limit));
    return {
      mode: "meaning",
      message: "",
      questions: chosen.map((w, idx) => {
        const distractors = shuffle(meaningPool.filter((m) => m.toLowerCase() !== w.meaning_vi.toLowerCase())).slice(0, 3);
        const options = shuffle([w.meaning_vi, ...distractors]);
        return {
          id: idx + 1,
          type: "meaning",
          word_id: w.id,
          prompt: "Từ này có nghĩa tiếng Việt là gì?",
          word: w.word,
          article: w.article || "",
          display_word: w.article ? `${w.article} ${w.word}` : w.word,
          ipa: w.ipa || "",
          options,
          answer: w.meaning_vi,
          mnemonic: w.mnemonic || "",
        };
      }),
    };
  }

  async function generateStory(payload) {
    const savedWords = readStorage(KEYS.words, []);
    if (!savedWords.length) {
      throw new Error("Sổ từ đang trống. Hãy lưu vài từ vựng trước khi tạo đoạn văn tổng hợp.");
    }
    const wordIds = payload.word_ids;
    let chosen = wordIds && wordIds.length ? savedWords.filter((w) => wordIds.includes(w.id)) : [];
    if (!chosen.length) {
      chosen = shuffle(savedWords).slice(0, Math.max(2, Math.min(savedWords.length, Number(payload.word_count || 5))));
    }
    const topic = payload.topic || "alltag";
    const level = payload.level || "A2";
    const targetWords = chosen.map((w) => ({
      id: w.id,
      word: w.word,
      article: w.article || "",
      meaning_vi: w.meaning_vi,
      mnemonic: w.mnemonic || "",
      ipa: w.ipa || "",
    }));

    const settings = getSettings(true);
    let draft = null;
    if (settings.gemini_api_key) {
      const brief = chosen.map((w) => `${w.article ? w.article + " " : ""}${w.word} (${w.meaning_vi})`).join(", ");
      const prompt = `Hãy viết một đoạn văn ngắn tiếng Đức trình độ ${level}, chủ đề ${topic}, lồng ghép tự nhiên các từ: ${brief}. Trả về JSON {"title_de":"...","title_vi":"...","paragraphs":[{"de":"...","vi":"..."}]}.`;
      const ai = await geminiGenerate(prompt, settings.gemini_api_key);
      if (ai?.paragraphs?.length) {
        draft = {
          title_de: ai.title_de || "Meine deutsche Geschichte",
          title_vi: ai.title_vi || "Câu chuyện tiếng Đức của tôi",
          topic,
          level,
          word_ids: chosen.map((w) => w.id),
          target_words: targetWords,
          paragraphs: ai.paragraphs,
        };
      }
    }

    if (!draft) {
      const frame = TOPIC_FRAMES[topic] || TOPIC_FRAMES.alltag;
      const paragraphs = [{ de: frame.intro[0], vi: frame.intro[1] }];
      chosen.forEach((w, idx) => {
        const [connDe, connVi] = frame.connectors[idx % frame.connectors.length];
        const ex = (w.examples || [])[0];
        const artW = w.article ? `${w.article} ${w.word}` : w.word;
        const exDe = ex?.de || `Dabei spielte '${artW}' eine wichtige Rolle.`;
        const exVi = ex?.vi || `Trong lúc đó, '${artW}' (${w.meaning_vi}) đóng một vai trò quan trọng.`;
        paragraphs.push({ de: `${connDe} ${exDe}`, vi: `${connVi} ${exVi}` });
      });
      paragraphs.push({ de: frame.outro[0], vi: frame.outro[1] });
      draft = {
        title_de: frame.title_de,
        title_vi: frame.title_vi,
        topic,
        level,
        word_ids: chosen.map((w) => w.id),
        target_words: targetWords,
        paragraphs,
      };
    }

    const stories = readStorage(KEYS.stories, []);
    const nextId = stories.reduce((m, s) => Math.max(m, Number(s.id || 0)), 0) + 1;
    const savedStory = { id: nextId, ...draft, created_at: nowIso() };
    writeStorage(KEYS.stories, [savedStory, ...stories]);
    return savedStory;
  }

  window.DeutschClientBackend = {
    async handle(url, options = {}) {
      await ensureSeeded();
      const method = String(options.method || "GET").toUpperCase();
      const body = options.body ? JSON.parse(options.body) : {};
      const cleanUrl = url.split("?")[0];

      if (cleanUrl === "/api/health") {
        return { ok: true, mode: "static" };
      }
      if (cleanUrl === "/api/words" && method === "GET") {
        return { words: readStorage(KEYS.words, []) };
      }
      if (cleanUrl === "/api/words" && method === "POST") {
        if (!body.word || !body.meaning_vi) throw new Error("Thiếu từ hoặc nghĩa tiếng Việt.");
        const words = readStorage(KEYS.words, []);
        const ts = nowIso();
        const existingIdx = words.findIndex(
          (w) =>
            w.word.toLowerCase() === String(body.word).trim().toLowerCase() &&
            String(w.article || "").toLowerCase() === String(body.article || "").trim().toLowerCase()
        );
        if (existingIdx !== -1) {
          words[existingIdx] = { ...words[existingIdx], ...body, updated_at: ts };
          writeStorage(KEYS.words, words);
          return { word: words[existingIdx] };
        }
        const nextId = words.reduce((m, w) => Math.max(m, Number(w.id || 0)), 0) + 1;
        const created = {
          id: nextId,
          word: String(body.word).trim(),
          article: String(body.article || "").trim(),
          plural: body.plural || "",
          part_of_speech: body.part_of_speech || "",
          ipa: body.ipa || "",
          level: body.level || "A1",
          meaning_vi: String(body.meaning_vi).trim(),
          meaning_en: body.meaning_en || "",
          breakdown: body.breakdown || "",
          examples: body.examples || [],
          mnemonic: body.mnemonic || "",
          image_url: body.image_url || "",
          images: body.images || [],
          video_url: body.video_url || "",
          native_audio_url: body.native_audio_url || "",
          mastery: 0,
          times_reviewed: 0,
          times_correct: 0,
          created_at: ts,
          updated_at: ts,
        };
        writeStorage(KEYS.words, [created, ...words]);
        return { word: created };
      }
      if (cleanUrl.startsWith("/api/words/")) {
        const id = Number(cleanUrl.split("/").pop());
        const words = readStorage(KEYS.words, []);
        const idx = words.findIndex((w) => w.id === id);
        if (idx === -1) throw new Error("Không tìm thấy từ vựng.");
        if (method === "GET") return { word: words[idx] };
        if (method === "PUT") {
          words[idx] = { ...words[idx], ...body, updated_at: nowIso() };
          writeStorage(KEYS.words, words);
          return { word: words[idx] };
        }
        if (method === "DELETE") {
          writeStorage(KEYS.words, words.filter((w) => w.id !== id));
          return { deleted: true };
        }
      }
      if (cleanUrl === "/api/stats") return getStats();
      if (cleanUrl === "/api/settings" && method === "GET") return getSettings(false);
      if (cleanUrl === "/api/settings" && method === "POST") {
        const cur = readStorage(KEYS.settings, { gemini_api_key: "", tts_speed: 0.95, tts_voice: "" });
        if ("gemini_api_key" in body && !String(body.gemini_api_key || "").includes("••••")) {
          cur.gemini_api_key = String(body.gemini_api_key || "").trim();
        }
        if ("tts_speed" in body) cur.tts_speed = Number(body.tts_speed || 0.95);
        if ("tts_voice" in body) cur.tts_voice = String(body.tts_voice || "");
        writeStorage(KEYS.settings, cur);
        return getSettings(false);
      }
      if (cleanUrl === "/api/export") {
        return {
          app: "DeutschStudio",
          exported_at: nowIso(),
          words: readStorage(KEYS.words, []),
          stories: readStorage(KEYS.stories, []),
        };
      }
      if (cleanUrl === "/api/import" && method === "POST") {
        const list = Array.isArray(body.words) ? body.words : [];
        let added = 0;
        let updated = 0;
        for (const item of list) {
          if (!item?.word || !item?.meaning_vi) continue;
          const had = Boolean(findSavedWord(item.word, item.article || ""));
          await this.handle("/api/words", { method: "POST", body: JSON.stringify(item) });
          if (had) updated += 1;
          else added += 1;
        }
        return { added, updated };
      }
      if (cleanUrl === "/api/seed" && method === "POST") {
        const dict = await loadCuratedDictionary();
        let added = 0;
        for (const entry of dict) {
          if (added >= 12) break;
          if (!findSavedWord(entry.word, entry.article || "")) {
            await this.handle("/api/words", { method: "POST", body: JSON.stringify(entry) });
            added += 1;
          }
        }
        return { added };
      }
      if (cleanUrl === "/api/lookup" && method === "POST") {
        return handleLookup(body.query || "");
      }
      if (cleanUrl === "/api/quiz/generate" && method === "POST") {
        return generateQuiz(body.mode || "meaning", body.count || 8);
      }
      if (cleanUrl === "/api/quiz/submit" && method === "POST") {
        const results = Array.isArray(body.results) ? body.results : [];
        const words = readStorage(KEYS.words, []);
        for (const r of results) {
          if (!r.word_id) continue;
          const w = words.find((x) => x.id === Number(r.word_id));
          if (!w) continue;
          w.times_reviewed = Number(w.times_reviewed || 0) + 1;
          if (r.correct) {
            w.mastery = Math.min(5, Number(w.mastery || 0) + 1);
            w.times_correct = Number(w.times_correct || 0) + 1;
          } else {
            w.mastery = Math.max(0, Number(w.mastery || 0) - 1);
          }
          w.updated_at = nowIso();
        }
        writeStorage(KEYS.words, words);
        const quizzes = readStorage(KEYS.quizzes, []);
        const total = results.length;
        const correct = results.filter((r) => r.correct).length;
        const session = {
          id: quizzes.length + 1,
          mode: body.mode || "meaning",
          total_questions: total,
          correct_answers: correct,
          created_at: nowIso(),
        };
        writeStorage(KEYS.quizzes, [session, ...quizzes]);
        return {
          summary: {
            session_id: session.id,
            mode: session.mode,
            total_questions: total,
            correct_answers: correct,
            accuracy: total ? Math.round((correct / total) * 100) : 0,
          },
          stats: getStats(),
        };
      }
      if (cleanUrl === "/api/stories" && method === "GET") {
        return { stories: readStorage(KEYS.stories, []) };
      }
      if (cleanUrl === "/api/stories/generate" && method === "POST") {
        return { story: await generateStory(body) };
      }
      if (cleanUrl.startsWith("/api/stories/") && method === "DELETE") {
        const id = Number(cleanUrl.split("/").pop());
        const stories = readStorage(KEYS.stories, []);
        writeStorage(KEYS.stories, stories.filter((s) => s.id !== id));
        return { deleted: true };
      }
      throw new Error(`Endpoint không được hỗ trợ ở chế độ tĩnh: ${cleanUrl}`);
    },
  };
})();
