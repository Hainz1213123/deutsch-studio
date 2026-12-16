/* DeutschStudio Frontend Logic */

const state = {
  words: [],
  stories: [],
  stats: {},
  settings: {
    tts_speed: 0.95,
    tts_voice: "",
    has_gemini_key: false,
    quiz_level: "B1-B2",
    b2c1_unlocked: false,
  },
  currentLookup: null,
  activeFilter: "all",
  quiz: {
    mode: "mixed",
    level: "B1-B2",
    questions: [],
    index: 0,
    results: [],
    answered: false,
    flipped: false,
  },
  pronounceWord: null,
  activeStory: null,
  showStoryTranslation: true,
  mediaRecorder: null,
  recordedChunks: [],
  ygWidget: null,
};

const ICONS = {
  speaker: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/></svg>`,
  slow: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>`,
  check: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>`,
};

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function showToast(msg) {
  const toast = document.getElementById("toast");
  toast.textContent = msg;
  toast.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => toast.classList.add("hidden"), 2800);
}

let backendMode = null;

async function detectBackendMode() {
  if (backendMode) return backendMode;
  const host = window.location.hostname;
  const isLocalHost = host === "127.0.0.1" || host === "localhost";
  if (!isLocalHost) {
    backendMode = "static";
    return backendMode;
  }
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 800);
  try {
    const resp = await fetch("./api/health", { signal: controller.signal });
    const data = await resp.json().catch(() => ({}));
    if (resp.ok && data.ok && data.mode !== "static") {
      backendMode = "server";
      return backendMode;
    }
  } catch (_) {}
  finally {
    clearTimeout(timer);
  }
  backendMode = "static";
  return backendMode;
}

async function api(url, options = {}) {
  const mode = await detectBackendMode();
  if (mode === "static" && window.DeutschClientBackend) {
    return window.DeutschClientBackend.handle(url, options);
  }
  const cfg = {
    headers: { "Content-Type": "application/json" },
    ...options,
  };
  const relUrl = url.startsWith("/") ? `.${url}` : url;
  const resp = await fetch(relUrl, cfg);
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    throw new Error(data.error || `Lỗi ${resp.status}`);
  }
  return data;
}

function articleClass(article) {
  const a = (article || "").toLowerCase().trim();
  if (a.startsWith("der")) return "der";
  if (a.startsWith("die")) return "die";
  if (a.startsWith("das")) return "das";
  return "other";
}

function renderStyledWordHtml(word, article) {
  const safeWord = escapeHtml(word);
  if (!article) return safeWord;
  const cls = articleClass(article);
  return `<span class="gender-prefix ${cls}">${escapeHtml(article)}</span> ${safeWord}`;
}

/* ==================== AUDIO / TTS ==================== */

function getGermanVoices() {
  if (!("speechSynthesis" in window)) return [];
  const voices = window.speechSynthesis.getVoices() || [];
  return voices.filter((v) => v.lang.toLowerCase().startsWith("de"));
}

function populateVoiceSelect() {
  const sel = document.getElementById("ttsVoiceSelect");
  const voices = getGermanVoices();
  sel.innerHTML = `<option value="">Tự động chọn giọng tiếng Đức tốt nhất</option>`;
  voices.forEach((v) => {
    const opt = document.createElement("option");
    opt.value = v.name;
    opt.textContent = `${v.name} (${v.lang})`;
    if (state.settings.tts_voice === v.name) opt.selected = true;
    sel.appendChild(opt);
  });
}

function speakGerman(text, rateOverride = null) {
  if (!text) return;
  if (!("speechSynthesis" in window)) {
    showToast("Trình duyệt không hỗ trợ đọc tự động (Web Speech API).");
    return;
  }
  window.speechSynthesis.cancel();
  const utter = new SpeechSynthesisUtterance(text);
  utter.lang = "de-DE";
  utter.rate = rateOverride !== null ? rateOverride : Number(state.settings.tts_speed || 0.95);
  const voices = getGermanVoices();
  if (voices.length) {
    const preferred =
      voices.find((v) => v.name === state.settings.tts_voice) ||
      voices.find((v) => v.lang === "de-DE") ||
      voices[0];
    if (preferred) utter.voice = preferred;
  }
  window.speechSynthesis.speak(utter);
}

function playNativeAudio(url, fallbackText) {
  if (!url) {
    speakGerman(fallbackText);
    return;
  }
  const audio = new Audio(url);
  audio.play().catch(() => speakGerman(fallbackText));
}

/* ==================== NAVIGATION ==================== */

function switchView(viewName) {
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.view === viewName);
  });
  document.querySelectorAll(".view").forEach((sec) => {
    sec.classList.toggle("active", sec.id === `view-${viewName}`);
  });
  if (viewName === "vocab") {
    refreshWordsAndStats();
  } else if (viewName === "pronounce") {
    renderPronounceSidebar();
  } else if (viewName === "story") {
    renderStoryWordSelect();
    loadStories();
  }
}

/* ==================== DATA LOADING ==================== */

async function refreshWordsAndStats() {
  try {
    const [wRes, sRes] = await Promise.all([api("/api/words"), api("/api/stats")]);
    state.words = wRes.words || [];
    state.stats = sRes || {};
    document.getElementById("navWordCount").textContent = state.words.length;
    document.getElementById("statTotalWords").textContent = state.stats.total_words ?? state.words.length;
    document.getElementById("statMasteredWords").textContent = state.stats.mastered_words ?? 0;
    document.getElementById("statNeedReview").textContent = state.stats.need_review ?? 0;
    document.getElementById("statAvgAccuracy").textContent = `${state.stats.avg_accuracy ?? 0}%`;
    renderVocabGrid();
    renderPronounceSidebar();
    renderStoryWordSelect();
  } catch (err) {
    showToast(err.message);
  }
}

/* ==================== VIEW 1: LOOKUP ==================== */

async function performLookup(rawQuery) {
  const query = (rawQuery || "").trim();
  if (!query) {
    showToast("Hãy nhập từ tiếng Đức cần tra.");
    return;
  }
  document.getElementById("lookupInput").value = query;
  document.getElementById("lookupLoading").classList.remove("hidden");
  document.getElementById("lookupResultArea").classList.add("hidden");
  document.getElementById("lookupCorrectionBanner").classList.add("hidden");
  document.getElementById("lookupNotFoundCard").classList.add("hidden");

  try {
    const data = await api("/api/lookup", {
      method: "POST",
      body: JSON.stringify({ query }),
    });
    if (data.not_found) {
      state.currentLookup = null;
      renderLookupNotFound(data);
      return;
    }
    state.currentLookup = data.result;
    renderLookupResult(state.currentLookup);
  } catch (err) {
    showToast(err.message);
  } finally {
    document.getElementById("lookupLoading").classList.add("hidden");
  }
}

function renderSuggestionChips(containerEl, labelText, suggestions) {
  const list = (suggestions || []).filter(Boolean);
  if (!list.length) {
    containerEl.classList.add("hidden");
    containerEl.innerHTML = "";
    return;
  }
  containerEl.classList.remove("hidden");
  containerEl.innerHTML = `
    <span class="helper-label">${escapeHtml(labelText)}</span>
    ${list
      .map(
        (s, idx) =>
          `${idx > 0 ? '<span class="dot-sep" aria-hidden="true">·</span>' : ""}<button type="button" class="text-suggestion-btn" data-alt-lookup="${escapeHtml(s)}">${escapeHtml(s)}</button>`
      )
      .join("")}
  `;
  containerEl.querySelectorAll("[data-alt-lookup]").forEach((btn) => {
    btn.addEventListener("click", () => performLookup(btn.dataset.altLookup));
  });
}

function renderLookupNotFound(data) {
  document.getElementById("lookupResultArea").classList.add("hidden");
  document.getElementById("lookupCorrectionBanner").classList.add("hidden");
  const card = document.getElementById("lookupNotFoundCard");
  card.classList.remove("hidden");
  document.getElementById("lookupNotFoundTitle").textContent =
    `Không nhận dạng được từ "${data.original_query || ""}"`;
  document.getElementById("lookupNotFoundMsg").textContent =
    data.message || "Từ bạn nhập không có trong từ điển tiếng Đức hoặc sai chính tả quá nhiều. Vui lòng kiểm tra lại.";
  renderSuggestionChips(
    document.getElementById("lookupNotFoundSuggestions"),
    "Có phải bạn muốn tìm:",
    data.suggestions || []
  );
}

function renderLookupResult(item) {
  if (!item) return;
  document.getElementById("lookupNotFoundCard").classList.add("hidden");
  document.getElementById("lookupResultArea").classList.remove("hidden");

  const corrBanner = document.getElementById("lookupCorrectionBanner");
  if (item.was_corrected && item.original_query) {
    corrBanner.classList.remove("hidden");
    document.getElementById("lookupInput").value = item.word;
    document.getElementById("lookupCorrectionText").innerHTML =
      `<strong>Đã tự động sửa chính tả:</strong> "${escapeHtml(item.original_query)}" không có trong từ điển, đã sửa thành <strong>${escapeHtml(item.word)}</strong>`;
    renderSuggestionChips(
      document.getElementById("lookupAltSuggestions"),
      "Hoặc có phải ý bạn là:",
      item.suggestions || []
    );
  } else {
    corrBanner.classList.add("hidden");
  }

  const srcMap = {
    curated: "Từ điển tinh chọn",
    gemini: "AI Gemini",
    smart_analyzer: "Phân tích thông minh",
  };
  const metaParts = [
    item.part_of_speech || "Từ vựng",
    item.level || "A1",
    srcMap[item.source] || "Từ điển",
  ];
  document.getElementById("resMetaLine").textContent = metaParts.join(" · ");

  document.getElementById("resWordHeading").innerHTML = renderStyledWordHtml(
    item.word,
    item.article
  );
  document.getElementById("resIpa").textContent = item.ipa || "";
  document.getElementById("resPlural").textContent = item.plural ? `Dạng khác: ${item.plural}` : "";

  document.getElementById("resMeaningVi").textContent = item.meaning_vi || "";
  document.getElementById("resMeaningEn").textContent = item.meaning_en
    ? `Tiếng Anh: ${item.meaning_en}`
    : "";
  document.getElementById("resBreakdown").textContent = item.breakdown || "";

  document.getElementById("resMnemonicText").textContent = item.mnemonic || "";
  const editArea = document.getElementById("resMnemonicEdit");
  editArea.value = item.mnemonic || "";
  editArea.classList.add("hidden");
  document.getElementById("resMnemonicText").classList.remove("hidden");

  // Native audio
  const nativeBtn = document.getElementById("resNativeAudioBtn");
  if (item.native_audio_url) {
    nativeBtn.classList.remove("hidden");
  } else {
    nativeBtn.classList.add("hidden");
  }

  // Examples
  const exList = document.getElementById("resExamplesList");
  const examples = item.examples || [];
  exList.innerHTML = examples
    .map(
      (ex, idx) => `
      <div class="example-item">
        <div>
          <div class="example-de">${escapeHtml(ex.de)}</div>
          <div class="example-vi">${escapeHtml(ex.vi)}</div>
        </div>
        <div class="example-audio-btns">
          <button type="button" class="mini-audio-btn" data-speak-idx="${idx}" data-rate="0.95" title="Nghe chuẩn">${ICONS.speaker}</button>
          <button type="button" class="mini-audio-btn" data-speak-idx="${idx}" data-rate="0.65" title="Nghe chậm">${ICONS.slow}</button>
        </div>
      </div>`
    )
    .join("");

  exList.querySelectorAll("[data-speak-idx]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const idx = Number(btn.dataset.speakIdx);
      const rate = Number(btn.dataset.rate);
      speakGerman(examples[idx]?.de || "", rate);
    });
  });

  // Save button state
  const saveBtn = document.getElementById("saveWordBtn");
  saveBtn.textContent = item.saved_id ? "Đã lưu · Cập nhật sổ từ" : "Lưu vào sổ từ";

  // Images & Videos
  renderLookupImages(item);
  renderLookupVideos(item);

  document.getElementById("quickPronounceStatus").textContent =
    "Nhấn micro để đọc từ này bằng tiếng Đức";
}

function renderLookupImages(item) {
  const images = item.images || [];
  const mainImg = document.getElementById("resMainImage");
  const fallback = document.getElementById("resImageFallback");
  const strip = document.getElementById("resThumbStrip");

  fallback.className = `visual-fallback-card ${articleClass(item.article)}`;
  document.getElementById("vfArticle").textContent = item.article || item.part_of_speech || "";
  document.getElementById("vfWord").textContent = item.word;
  document.getElementById("vfMeaning").textContent = item.meaning_vi || "";

  const chosen = item.image_url || images[0] || "";
  if (chosen) {
    mainImg.src = chosen;
    mainImg.classList.remove("hidden");
    fallback.classList.add("hidden");
    mainImg.onerror = () => {
      mainImg.classList.add("hidden");
      fallback.classList.remove("hidden");
    };
  } else {
    mainImg.classList.add("hidden");
    fallback.classList.remove("hidden");
  }

  strip.innerHTML = images
    .map(
      (url, i) =>
        `<img src="${escapeHtml(url)}" class="thumb-item ${url === chosen ? "active" : ""}" data-thumb-url="${escapeHtml(url)}" alt="Ảnh ${i + 1}" />`
    )
    .join("");

  strip.querySelectorAll(".thumb-item").forEach((imgEl) => {
    imgEl.addEventListener("click", () => {
      const url = imgEl.dataset.thumbUrl;
      state.currentLookup.image_url = url;
      renderLookupImages(state.currentLookup);
    });
  });

  document.getElementById("customImageUrlInput").value = item.image_url || "";
}

function renderLookupVideos(item) {
  document.getElementById("youglishExternalLink").href = item.youglish_url || "#";
  document.getElementById("youtubeSearchLink").href = item.youtube_search_url || "#";
  document.getElementById("dwSearchLink").href = item.dw_url || "#";

  const commonsBox = document.getElementById("commonsVideoBox");
  const vids = item.commons_videos || [];
  if (vids.length) {
    commonsBox.classList.remove("hidden");
    commonsBox.innerHTML = vids
      .map(
        (v) => `
        <div style="margin-bottom:10px;">
          <div class="muted-text" style="margin-bottom:4px;">${escapeHtml(v.title)}</div>
          <video controls style="width:100%; border-radius:10px;" src="${escapeHtml(v.url)}"></video>
        </div>`
      )
      .join("");
  } else {
    commonsBox.classList.add("hidden");
    commonsBox.innerHTML = "";
  }

  const ygHost = document.getElementById("youglishWidgetHost");
  ygHost.innerHTML = `
    <p class="muted-text">Nhấn nút bên dưới để tải video người Đức phát âm từ "<strong>${escapeHtml(item.word)}</strong>".</p>
    <button type="button" class="btn btn-primary" id="loadYouglishBtn">Tải video YouGlish</button>
  `;
  document.getElementById("loadYouglishBtn").addEventListener("click", () => {
    loadYouGlishWidget(item.word);
  });

  const frameWrap = document.getElementById("customVideoFrameWrap");
  document.getElementById("customVideoUrlInput").value = item.video_url || "";
  if (item.video_url) {
    embedCustomYouTube(item.video_url);
  } else {
    frameWrap.classList.add("hidden");
    frameWrap.innerHTML = "";
  }
}

function loadYouGlishWidget(word) {
  const host = document.getElementById("youglishWidgetHost");
  host.innerHTML = `<div id="yg-widget-mount"></div>`;

  const startWidget = () => {
    if (window.YG && typeof window.YG.Widget === "function") {
      try {
        state.ygWidget = new window.YG.Widget("yg-widget-mount", {
          width: 420,
          components: 8415,
          events: {
            onError: () => {
              host.innerHTML = `<p class="muted-text">Không tải được widget nhúng. Bạn hãy nhấn "Mở tab mới ↗" ở trên để xem video YouGlish.</p>`;
            },
          },
        });
        state.ygWidget.fetch(word, "german");
        return;
      } catch (_) {}
    }
    host.innerHTML = `<p class="muted-text">Chưa kết nối được YouGlish trực tiếp. Nhấn "Mở tab mới ↗" để xem video phát âm.</p>`;
  };

  if (window.YG) {
    startWidget();
    return;
  }
  const script = document.createElement("script");
  script.src = "https://youglish.com/public/emb/widget.js";
  script.async = true;
  script.onload = startWidget;
  script.onerror = () => {
    host.innerHTML = `<p class="muted-text">Không có kết nối tới YouGlish. Nhấn "Mở tab mới ↗" hoặc dán link YouTube bên dưới.</p>`;
  };
  document.body.appendChild(script);
}

function extractYouTubeId(url) {
  if (!url) return "";
  const m = url.match(/(?:youtube\.com\/(?:watch\?v=|embed\/|shorts\/)|youtu\.be\/)([A-Za-z0-9_-]{6,15})/);
  return m ? m[1] : "";
}

function embedCustomYouTube(url) {
  const wrap = document.getElementById("customVideoFrameWrap");
  const vid = extractYouTubeId(url);
  if (!vid) {
    showToast("Link YouTube chưa đúng định dạng.");
    return;
  }
  wrap.classList.remove("hidden");
  wrap.innerHTML = `<iframe src="https://www.youtube-nocookie.com/embed/${escapeHtml(vid)}" allowfullscreen title="Video học từ vựng"></iframe>`;
}

async function saveCurrentLookupWord() {
  const item = state.currentLookup;
  if (!item) return;
  const editArea = document.getElementById("resMnemonicEdit");
  const mnemonic = !editArea.classList.contains("hidden")
    ? editArea.value.trim()
    : item.mnemonic;

  const payload = {
    word: item.word,
    article: item.article || "",
    plural: item.plural || "",
    part_of_speech: item.part_of_speech || "",
    ipa: item.ipa || "",
    level: item.level || "A1",
    meaning_vi: item.meaning_vi,
    meaning_en: item.meaning_en || "",
    breakdown: item.breakdown || "",
    examples: item.examples || [],
    mnemonic: mnemonic || "",
    image_url: item.image_url || (item.images && item.images[0]) || "",
    images: item.images || [],
    video_url: item.video_url || "",
    native_audio_url: item.native_audio_url || "",
  };

  try {
    const res = await api("/api/words", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    state.currentLookup.saved_id = res.word.id;
    state.currentLookup.mnemonic = res.word.mnemonic;
    document.getElementById("resMnemonicText").textContent = res.word.mnemonic;
    document.getElementById("saveWordBtn").textContent = "Đã lưu · Cập nhật sổ từ";
    showToast(`Đã lưu "${res.word.word}" vào sổ từ!`);
    await refreshWordsAndStats();
    triggerAutoSync();
  } catch (err) {
    showToast(err.message);
  }
}

/* ==================== VIEW 2: VOCAB BOOK ==================== */

function renderMasteryMeter(level) {
  const val = Math.max(0, Math.min(5, Number(level || 0)));
  let bars = "";
  for (let i = 0; i < 5; i += 1) {
    bars += `<span class="mastery-bar ${i < val ? "filled" : ""}"></span>`;
  }
  return `<span class="mastery-meter" title="Độ thành thạo ${val}/5" aria-label="Độ thành thạo ${val} trên 5">${bars}</span>`;
}

function renderVocabGrid() {
  const grid = document.getElementById("vocabGrid");
  const empty = document.getElementById("vocabEmpty");
  const q = (document.getElementById("vocabSearchInput").value || "").trim().toLowerCase();
  const filter = state.activeFilter;

  const filtered = state.words.filter((w) => {
    if (filter === "der" || filter === "die" || filter === "das") {
      if ((w.article || "").toLowerCase() !== filter) return false;
    } else if (filter === "other") {
      if (["der", "die", "das"].includes((w.article || "").toLowerCase())) return false;
    } else if (filter === "need_review") {
      if ((w.mastery || 0) >= 3) return false;
    }
    if (q) {
      const hay = `${w.word} ${w.meaning_vi} ${w.mnemonic}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  if (!filtered.length) {
    grid.innerHTML = "";
    empty.classList.remove("hidden");
    return;
  }

  empty.classList.add("hidden");
  grid.innerHTML = filtered
    .map((w) => {
      const cls = articleClass(w.article);
      const monogram = escapeHtml(w.word.slice(0, 2).toUpperCase());
      const mediaHtml = w.image_url
        ? `<img src="${escapeHtml(w.image_url)}" alt="${escapeHtml(w.word)}" loading="lazy" /><div class="vocab-monogram hidden">${monogram}</div>`
        : `<div class="vocab-monogram">${monogram}</div>`;
      return `
        <article class="vocab-card ${cls}">
          <div class="vocab-card-media">
            ${mediaHtml}
          </div>
          <div class="vocab-card-body">
            <div class="vocab-card-top">
              <span class="vocab-pos-text">${escapeHtml(w.part_of_speech || "Từ vựng")} · ${escapeHtml(w.level || "A1")}</span>
              ${renderMasteryMeter(w.mastery)}
            </div>
            <h3 class="vocab-word-title">${renderStyledWordHtml(w.word, w.article)}</h3>
            <div class="vocab-meaning">${escapeHtml(w.meaning_vi)}</div>
            <div class="vocab-mnemonic-snippet">${escapeHtml(w.mnemonic || "Chưa có mẹo ghi nhớ")}</div>
          </div>
          <div class="vocab-card-footer">
            <button type="button" class="mini-audio-btn" data-vc-speak="${w.id}">${ICONS.speaker}<span>Nghe</span></button>
            <div class="btn-row">
              <button type="button" class="text-link-btn" data-vc-view="${w.id}">Chi tiết</button>
              <button type="button" class="text-link-btn" data-vc-edit="${w.id}">Sửa</button>
              <button type="button" class="text-link-btn" style="color:var(--die);" data-vc-del="${w.id}">Xóa</button>
            </div>
          </div>
        </article>
      `;
    })
    .join("");

  grid.querySelectorAll(".vocab-card-media img").forEach((imgEl) => {
    imgEl.addEventListener("error", () => {
      imgEl.classList.add("hidden");
      imgEl.nextElementSibling?.classList.remove("hidden");
    });
  });

  grid.querySelectorAll("[data-vc-speak]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const w = state.words.find((x) => x.id === Number(btn.dataset.vcSpeak));
      if (w) speakGerman(w.article ? `${w.article} ${w.word}` : w.word);
    });
  });

  grid.querySelectorAll("[data-vc-view]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const w = state.words.find((x) => x.id === Number(btn.dataset.vcView));
      if (!w) return;
      state.currentLookup = {
        ...w,
        saved_id: w.id,
        youglish_url: `https://youglish.com/pronounce/${encodeURIComponent(w.word)}/german`,
        youtube_search_url: `https://www.youtube.com/results?search_query=Deutsch+${encodeURIComponent(w.word)}+Beispiel`,
        dw_url: `https://learngerman.dw.com/de/search?search=${encodeURIComponent(w.word)}`,
        source: "curated",
      };
      switchView("lookup");
      renderLookupResult(state.currentLookup);
    });
  });

  grid.querySelectorAll("[data-vc-edit]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const w = state.words.find((x) => x.id === Number(btn.dataset.vcEdit));
      if (w) openEditWordModal(w);
    });
  });

  grid.querySelectorAll("[data-vc-del]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = Number(btn.dataset.vcDel);
      const delTarget = state.words.find((x) => x.id === id);
      try {
        await api(`/api/words/${id}`, { method: "DELETE" });
        if (delTarget) window.DeutschSync?.recordDeletion(delTarget.word, delTarget.article);
        showToast("Đã xóa từ khỏi sổ.");
        await refreshWordsAndStats();
        triggerAutoSync();
      } catch (err) {
        showToast(err.message);
      }
    });
  });
}

function openEditWordModal(w) {
  document.getElementById("editWordId").value = w.id;
  document.getElementById("editArticleSelect").value = w.article || "";
  document.getElementById("editWordInput").value = w.word || "";
  document.getElementById("editMeaningInput").value = w.meaning_vi || "";
  document.getElementById("editMnemonicInput").value = w.mnemonic || "";
  document.getElementById("editImageInput").value = w.image_url || "";
  document.getElementById("editWordModal").classList.remove("hidden");
}

/* ==================== VIEW 3: QUIZ ==================== */

function syncQuizLevelUI(level, unlocked) {
  const activeLevel = level === "B2-C1" ? "B2-C1" : "B1-B2";
  state.quiz.level = activeLevel;
  document.querySelectorAll(".quiz-level-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.quizLevel === activeLevel);
  });
  const levelText = document.getElementById("quizLevelText");
  if (levelText) {
    levelText.textContent = `Trình độ: ${activeLevel}`;
  }
  const note = document.getElementById("quizLevelNote");
  if (note) {
    if (unlocked || activeLevel === "B2-C1") {
      note.textContent =
        activeLevel === "B2-C1"
          ? "Đang bật B2-C1: hội thoại tự nhiên hơn, tốc độ nghe nhanh hơn và yêu cầu nhớ giống danh từ."
          : "Đã mở khóa B2-C1. Bạn có thể chuyển qua lại giữa B1-B2 và B2-C1 bất kỳ lúc nào.";
    } else {
      note.textContent = "Đạt từ 70% ở B1-B2 sẽ tự động nâng cấp lên B2-C1.";
    }
  }
}

function formatDialogueHtml(text, highlightWord = "") {
  const escaped = escapeHtml(text || "");
  if (/_{4,}/.test(escaped)) {
    return escaped.replace(/_{4,}/g, '<span class="dialogue-blank">______</span>');
  }
  if (highlightWord) {
    const cleanTarget = String(highlightWord).trim();
    if (cleanTarget) {
      const escapedTarget = escapeHtml(cleanTarget).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      const re = new RegExp(`(${escapedTarget}[a-zäöüß]*)`, "i");
      return escaped.replace(re, '<mark class="dialogue-highlight">$1</mark>');
    }
  }
  return escaped;
}

function normalizeQuizInput(val) {
  return String(val || "")
    .trim()
    .replace(/\s+/g, " ")
    .toLowerCase();
}

async function startQuiz() {
  const mode = state.quiz.mode;
  const level = state.quiz.level || "B1-B2";
  const count = Number(document.getElementById("quizCountSelect").value || 8);
  const setupMsg = document.getElementById("quizSetupMsg");
  const startBtn = document.getElementById("startQuizBtn");
  setupMsg.classList.add("hidden");
  if (startBtn) {
    startBtn.disabled = true;
    startBtn.textContent = "Đang soạn câu hội thoại...";
  }

  try {
    const data = await api("/api/quiz/generate", {
      method: "POST",
      body: JSON.stringify({ mode, count, level }),
    });
    if (data.message) {
      setupMsg.textContent = data.message;
      setupMsg.classList.remove("hidden");
    }
    if (!data.questions || !data.questions.length) {
      return;
    }
    state.quiz.level = data.level || level;
    state.quiz.questions = data.questions;
    state.quiz.index = 0;
    state.quiz.results = [];
    state.quiz.answered = false;
    state.quiz.flipped = false;

    document.getElementById("quizSetupCard").classList.add("hidden");
    document.getElementById("quizSummaryCard").classList.add("hidden");
    document.getElementById("quizRunnerCard").classList.remove("hidden");
    renderQuizQuestion();
  } catch (err) {
    showToast(err.message);
  } finally {
    if (startBtn) {
      startBtn.disabled = false;
      startBtn.textContent = "Bắt đầu luyện tập";
    }
  }
}

function renderQuizQuestion() {
  const qList = state.quiz.questions;
  const idx = state.quiz.index;
  const q = qList[idx];
  state.quiz.answered = false;
  state.quiz.flipped = false;

  const qLevel = q.level || state.quiz.level || "B1-B2";
  const correctSoFar = state.quiz.results.filter((r) => r.correct).length;
  document.getElementById("quizLiveScore").textContent = `Đúng: ${correctSoFar}`;
  document.getElementById("quizProgressText").textContent = `Câu ${idx + 1} / ${qList.length}`;
  document.getElementById("quizLevelText").textContent = `Trình độ: ${qLevel}`;
  document.getElementById("quizProgressFill").style.width = `${((idx + 1) / qList.length) * 100}%`;
  document.getElementById("quizFeedbackBox").classList.add("hidden");
  document.getElementById("quizNextBtn").classList.add("hidden");

  const shortcutHint = document.getElementById("quizShortcutHint");
  shortcutHint.textContent =
    q.type === "flashcard"
      ? "Phím tắt: Space lật thẻ"
      : q.type === "listening" || (q.type === "dialogue" && q.require_typing)
      ? "Phím tắt: Enter kiểm tra / tiếp tục"
      : "Phím tắt: 1-4 chọn · Enter tiếp tục";

  const body = document.getElementById("quizQuestionBody");

  if (q.type === "flashcard") {
    body.innerHTML = `
      <div class="flashcard-box" id="flashcardBox">
        <span class="muted-text">Tự nhớ lại nghĩa và ngữ cảnh trước khi nhấn thẻ (hoặc Space)</span>
        <div class="quiz-question-title">${renderStyledWordHtml(q.word, q.article)}</div>
        <button type="button" class="btn btn-audio" id="fcSpeakBtn" style="margin-top:12px;">${ICONS.speaker}<span>Nghe phát âm</span></button>
        <div id="flashcardBack" class="hidden" style="margin-top:18px; border-top:1px solid var(--border); padding-top:16px; width:100%;">
          <div style="font-size:1.25rem; font-weight:700; color:var(--das);">${escapeHtml(q.meaning_vi)}</div>
          ${q.ipa ? `<div class="ipa-text" style="margin-top:4px;">${escapeHtml(q.ipa)}</div>` : ""}
          ${q.context_de ? `<div style="margin-top:10px; font-weight:600;">${escapeHtml(q.context_de)}</div>` : ""}
          ${q.context_vi ? `<div class="muted-text" style="margin-top:4px;">${escapeHtml(q.context_vi)}</div>` : ""}
          <div class="muted-text" style="margin-top:8px;">Mẹo nhớ: ${escapeHtml(q.mnemonic || "Chưa có mẹo")}</div>
        </div>
      </div>
      <div class="summary-actions hidden" id="fcJudgeRow" style="margin-top:16px;">
        <button type="button" class="btn btn-danger" id="fcForgotBtn">Chưa nhớ rõ</button>
        <button type="button" class="btn btn-save" id="fcKnewBtn">Đã nhớ tốt</button>
      </div>
    `;
    document.getElementById("fcSpeakBtn").addEventListener("click", (e) => {
      e.stopPropagation();
      speakGerman(q.word);
    });
    document.getElementById("flashcardBox").addEventListener("click", () => {
      state.quiz.flipped = true;
      document.getElementById("flashcardBack").classList.remove("hidden");
      document.getElementById("fcJudgeRow").classList.remove("hidden");
    });
    document.getElementById("fcForgotBtn").addEventListener("click", () => recordQuizAnswer(q, false, "Chưa nhớ"));
    document.getElementById("fcKnewBtn").addEventListener("click", () => recordQuizAnswer(q, true, "Đã nhớ"));
    return;
  }

  if (q.type === "listening") {
    const speed = q.speed || 0.95;
    const placeholder = q.require_article
      ? "Gõ der/die/das + danh từ (hoặc từ nếu không phải danh từ)..."
      : "Gõ lại từ tiếng Đức bạn nghe được...";
    body.innerHTML = `
      <p class="muted-text">${escapeHtml(q.prompt)}</p>
      <div class="listening-audio-stage">
        <div class="btn-row">
          <button type="button" class="btn btn-audio" id="qlPlayDialogueBtn">${ICONS.speaker}<span>Nghe hội thoại (${speed}x)</span></button>
          <button type="button" class="btn btn-secondary" id="qlSlowDialogueBtn">${ICONS.slow}<span>Nghe chậm (0.65x)</span></button>
          <button type="button" class="btn btn-secondary" id="qlPlayWordBtn">${ICONS.speaker}<span>Nghe riêng từ cần gõ</span></button>
        </div>
        <p class="listening-audio-note">${
          q.require_article
            ? "Cấp độ B2-C1: Tự nhớ đúng mạo từ đi kèm (der/die/das) cho danh từ."
            : "Không hiện chữ hay gợi ý nghĩa trước khi kiểm tra."
        }</p>
      </div>
      <form id="qlForm" style="margin-top:12px;">
        <div class="inline-input-row">
          <input type="text" id="qlInput" placeholder="${placeholder}" autocomplete="off" />
          <button type="submit" class="btn btn-primary" id="qlSubmitBtn">Kiểm tra</button>
        </div>
      </form>
      <div class="umlaut-bar" style="margin-top:10px;">
        <span class="helper-label">Ký tự Đức:</span>
        <button type="button" class="umlaut-btn" data-target="qlInput" data-char="ä">ä</button>
        <button type="button" class="umlaut-btn" data-target="qlInput" data-char="ö">ö</button>
        <button type="button" class="umlaut-btn" data-target="qlInput" data-char="ü">ü</button>
        <button type="button" class="umlaut-btn" data-target="qlInput" data-char="ß">ß</button>
        <button type="button" class="umlaut-btn" data-target="qlInput" data-char="Ä">Ä</button>
        <button type="button" class="umlaut-btn" data-target="qlInput" data-char="Ö">Ö</button>
        <button type="button" class="umlaut-btn" data-target="qlInput" data-char="Ü">Ü</button>
      </div>
    `;
    bindUmlautButtons(body);
    document.getElementById("qlPlayDialogueBtn").addEventListener("click", () => speakGerman(q.audio_dialogue, speed));
    document.getElementById("qlSlowDialogueBtn").addEventListener("click", () => speakGerman(q.audio_dialogue, 0.65));
    document.getElementById("qlPlayWordBtn").addEventListener("click", () =>
      speakGerman(q.audio_target || q.word, speed)
    );
    setTimeout(() => speakGerman(q.audio_dialogue, speed), 180);
    document.getElementById("qlInput").focus();

    document.getElementById("qlForm").addEventListener("submit", (e) => {
      e.preventDefault();
      if (state.quiz.answered) return;
      const raw = normalizeQuizInput(document.getElementById("qlInput").value);
      const expected = normalizeQuizInput(q.answer);
      const ok = q.require_article
        ? raw === expected
        : raw.replace(/^(der|die|das)\s+/i, "") === expected.replace(/^(der|die|das)\s+/i, "");
      recordQuizAnswer(q, ok, raw);
    });
    return;
  }

  if (q.type === "dialogue") {
    const typingHtml = q.require_typing
      ? `
        <form id="qdForm" style="margin-top:12px;">
          <div class="inline-input-row">
            <input type="text" id="qdInput" placeholder="Gõ chính xác từ còn thiếu trong lời thoại..." autocomplete="off" />
            <button type="submit" class="btn btn-primary" id="qdSubmitBtn">Kiểm tra</button>
          </div>
        </form>
        <div class="umlaut-bar" style="margin-top:10px;">
          <span class="helper-label">Ký tự Đức:</span>
          <button type="button" class="umlaut-btn" data-target="qdInput" data-char="ä">ä</button>
          <button type="button" class="umlaut-btn" data-target="qdInput" data-char="ö">ö</button>
          <button type="button" class="umlaut-btn" data-target="qdInput" data-char="ü">ü</button>
          <button type="button" class="umlaut-btn" data-target="qdInput" data-char="ß">ß</button>
          <button type="button" class="umlaut-btn" data-target="qdInput" data-char="Ä">Ä</button>
          <button type="button" class="umlaut-btn" data-target="qdInput" data-char="Ö">Ö</button>
          <button type="button" class="umlaut-btn" data-target="qdInput" data-char="Ü">Ü</button>
        </div>`
      : `
        <div class="quiz-options-grid">
          ${(q.options || [])
            .map(
              (opt, i) => `
              <button type="button" class="quiz-option-btn" data-opt-idx="${i}">
                <span class="quiz-opt-key">${i + 1}.</span>
                <span>${escapeHtml(opt)}</span>
              </button>`
            )
            .join("")}
        </div>`;

    const dialogueHtml = q.speaker_a
      ? `
        <div class="dialogue-turn">
          <span class="dialogue-speaker">A:</span>
          <span class="dialogue-line">${escapeHtml(q.speaker_a)}</span>
        </div>
        <div class="dialogue-turn">
          <span class="dialogue-speaker">B:</span>
          <span class="dialogue-line">${formatDialogueHtml(q.speaker_b_blank)}</span>
        </div>`
      : `
        <div class="dialogue-turn">
          <span class="dialogue-line">${formatDialogueHtml(q.speaker_b_blank)}</span>
        </div>`;

    body.innerHTML = `
      <p class="muted-text">${escapeHtml(q.prompt)}</p>
      <div class="dialogue-card">
        ${dialogueHtml}
      </div>
      ${typingHtml}
    `;

    if (q.require_typing) {
      bindUmlautButtons(body);
      document.getElementById("qdInput").focus();
      document.getElementById("qdForm").addEventListener("submit", (e) => {
        e.preventDefault();
        if (state.quiz.answered) return;
        const typed = normalizeQuizInput(document.getElementById("qdInput").value);
        const accepted = (q.accepted_answers && q.accepted_answers.length ? q.accepted_answers : [q.answer]).map(
          normalizeQuizInput
        );
        const ok = accepted.includes(typed);
        recordQuizAnswer(q, ok, typed);
      });
    } else {
      body.querySelectorAll(".quiz-option-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          if (state.quiz.answered) return;
          const chosen = q.options[Number(btn.dataset.optIdx)];
          const ok = chosen === q.answer;
          body.querySelectorAll(".quiz-option-btn").forEach((b, i) => {
            b.disabled = true;
            if (q.options[i] === q.answer) b.classList.add("correct");
            else if (b === btn && !ok) b.classList.add("wrong");
          });
          recordQuizAnswer(q, ok, chosen);
        });
      });
    }
    return;
  }

  // Multiple-choice modes: article (sentence context) and meaning (dialogue context)
  let stageHtml = "";
  if (q.type === "article") {
    stageHtml = `
      <div class="dialogue-card">
        <div class="dialogue-turn">
          <span class="dialogue-line">${formatDialogueHtml(q.sentence_blank)}</span>
        </div>
      </div>`;
  } else if (!q.speaker_a && (!q.speaker_b_full || q.speaker_b_full === q.word)) {
    stageHtml = `
      <div class="quiz-question-title">${renderStyledWordHtml(q.word, q.article)}</div>
      <div class="btn-row">
        <button type="button" class="mini-audio-btn" id="qMcSpeakBtn">${ICONS.speaker}<span>Nghe từ</span></button>
      </div>`;
  } else {
    stageHtml = `
      <div class="dialogue-card">
        ${
          q.speaker_a
            ? `<div class="dialogue-turn">
                <span class="dialogue-speaker">A:</span>
                <span class="dialogue-line">${escapeHtml(q.speaker_a)}</span>
              </div>`
            : ""
        }
        <div class="dialogue-turn">
          ${q.speaker_a ? '<span class="dialogue-speaker">B:</span>' : ""}
          <span class="dialogue-line">${formatDialogueHtml(q.speaker_b_full || q.word, q.matched_form || q.word)}</span>
        </div>
      </div>
      <div class="btn-row">
        <button type="button" class="mini-audio-btn" id="qMcSpeakBtn">${ICONS.speaker}<span>Nghe ${
      q.speaker_a ? "hội thoại" : "câu"
    }</span></button>
      </div>`;
  }

  body.innerHTML = `
    <p class="muted-text">${escapeHtml(q.prompt)}</p>
    ${stageHtml}
    <div class="quiz-options-grid">
      ${(q.options || [])
        .map(
          (opt, i) => `
          <button type="button" class="quiz-option-btn" data-opt-idx="${i}">
            <span class="quiz-opt-key">${i + 1}.</span>
            <span>${escapeHtml(opt)}</span>
          </button>`
        )
        .join("")}
    </div>
  `;

  const mcSpeak = document.getElementById("qMcSpeakBtn");
  if (mcSpeak) {
    mcSpeak.addEventListener("click", () => {
      const fullLine = `${q.speaker_a || ""} ${q.speaker_b_full || q.word}`.trim();
      speakGerman(fullLine);
    });
  }

  body.querySelectorAll(".quiz-option-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (state.quiz.answered) return;
      const chosen = q.options[Number(btn.dataset.optIdx)];
      const ok = chosen === q.answer;
      body.querySelectorAll(".quiz-option-btn").forEach((b, i) => {
        b.disabled = true;
        if (q.options[i] === q.answer) b.classList.add("correct");
        else if (b === btn && !ok) b.classList.add("wrong");
      });
      recordQuizAnswer(q, ok, chosen);
    });
  });
}

function recordQuizAnswer(q, correct, userAnswer) {
  state.quiz.answered = true;
  state.quiz.results.push({
    word_id: q.word_id,
    correct: Boolean(correct),
    user_answer: userAnswer,
  });

  ["qlInput", "qdInput", "qlSubmitBtn", "qdSubmitBtn"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) {
      el.disabled = true;
      el.blur();
    }
  });

  const correctSoFar = state.quiz.results.filter((r) => r.correct).length;
  document.getElementById("quizLiveScore").textContent = `Đúng: ${correctSoFar}`;

  if (q.type === "flashcard") {
    advanceQuiz();
    return;
  }

  const detailLines = [];
  if (q.speaker_a && q.speaker_b_full) {
    detailLines.push(`<div><strong>Hội thoại đầy đủ:</strong> A: ${escapeHtml(q.speaker_a)} / B: ${escapeHtml(q.speaker_b_full)}</div>`);
  } else if (q.dialogue_transcript && q.dialogue_transcript !== q.word) {
    detailLines.push(`<div><strong>Câu/hội thoại đầy đủ:</strong> ${escapeHtml(q.dialogue_transcript)}</div>`);
  } else if (!q.speaker_a && q.speaker_b_full && q.speaker_b_full !== q.word) {
    const inflectedNote =
      q.matched_form && q.matched_form.toLowerCase() !== String(q.answer || "").toLowerCase()
        ? ` (Dạng chia trong câu: ${escapeHtml(q.matched_form)})`
        : "";
    detailLines.push(`<div><strong>Câu đầy đủ:</strong> ${escapeHtml(q.speaker_b_full)}${inflectedNote}</div>`);
  } else if (q.sentence_full) {
    detailLines.push(`<div><strong>Câu hoàn chỉnh:</strong> ${escapeHtml(q.sentence_full)}</div>`);
  }
  if (q.translation_vi) {
    detailLines.push(`<div><strong>Dịch nghĩa:</strong> ${escapeHtml(q.translation_vi)}</div>`);
  }
  if (q.word && q.meaning_vi && q.type !== "meaning") {
    const fullWord = q.article ? `${q.article} ${q.word}` : q.word;
    detailLines.push(`<div><strong>Từ mục tiêu:</strong> ${escapeHtml(fullWord)} (${escapeHtml(q.meaning_vi)})</div>`);
  }
  if (q.grammar_note) {
    detailLines.push(`<div><strong>Ngữ pháp:</strong> ${escapeHtml(q.grammar_note)}</div>`);
  }
  if (q.mnemonic) {
    detailLines.push(`<div><strong>Mẹo nhớ:</strong> ${escapeHtml(q.mnemonic)}</div>`);
  }

  const fb = document.getElementById("quizFeedbackBox");
  fb.className = `quiz-feedback ${correct ? "ok" : "bad"}`;
  fb.classList.remove("hidden");
  fb.innerHTML = `
    <div><strong>${correct ? "Chính xác!" : `Chưa đúng. Đáp án đúng là: "${escapeHtml(q.answer)}"`}</strong></div>
    ${detailLines.length ? `<div class="feedback-detail-list">${detailLines.join("")}</div>` : ""}
  `;
  const nextBtn = document.getElementById("quizNextBtn");
  nextBtn.textContent =
    state.quiz.index + 1 >= state.quiz.questions.length ? "Xem kết quả" : "Câu tiếp theo →";
  nextBtn.classList.remove("hidden");
}

async function advanceQuiz() {
  if (state.quiz.index + 1 < state.quiz.questions.length) {
    state.quiz.index += 1;
    renderQuizQuestion();
    return;
  }
  try {
    const res = await api("/api/quiz/submit", {
      method: "POST",
      body: JSON.stringify({
        mode: state.quiz.mode,
        level: state.quiz.level,
        results: state.quiz.results,
      }),
    });
    const sum = res.summary;
    document.getElementById("quizRunnerCard").classList.add("hidden");
    document.getElementById("quizSummaryCard").classList.remove("hidden");
    document.getElementById("quizSummaryScore").textContent = `${sum.correct_answers}/${sum.total_questions}`;

    const banner = document.getElementById("quizLevelUpBanner");
    if (sum.leveled_up) {
      banner.textContent = `Chúc mừng! Bạn đạt ${sum.accuracy}% ở ${sum.level} và đã mở khóa độ khó ${sum.next_level} cho các lượt Quiz tiếp theo.`;
      banner.classList.remove("hidden");
      state.settings.quiz_level = sum.next_level || "B2-C1";
      state.settings.b2c1_unlocked = true;
      syncQuizLevelUI(state.settings.quiz_level, true);
    } else {
      banner.classList.add("hidden");
    }

    document.getElementById("quizSummaryMessage").textContent =
      `Trình độ ${sum.level || state.quiz.level}: Độ chính xác ${sum.accuracy}%. Mức độ thành thạo của các từ đã được lưu lại.`;
    await refreshWordsAndStats();
    triggerAutoSync();
  } catch (err) {
    showToast(err.message);
  }
}

/* ==================== VIEW 4: PRONUNCIATION ==================== */

function renderPronounceSidebar() {
  const list = document.getElementById("pronounceWordList");
  const filter = (document.getElementById("pronounceFilterInput").value || "").trim().toLowerCase();
  const filtered = state.words.filter((w) =>
    `${w.word} ${w.meaning_vi}`.toLowerCase().includes(filter)
  );

  if (!state.pronounceWord && state.words.length) {
    state.pronounceWord = state.words[0];
  }

  list.innerHTML = filtered
    .map(
      (w) => `
      <button type="button" class="pronounce-word-item ${state.pronounceWord?.id === w.id ? "active" : ""}" data-pr-id="${w.id}">
        <span class="pr-item-left">
          <span class="gender-dot ${articleClass(w.article)}" aria-hidden="true"></span>
          <span><strong>${escapeHtml(w.word)}</strong> <small class="muted-text">${escapeHtml(w.article || "")}</small></span>
        </span>
        <span>${ICONS.speaker}</span>
      </button>`
    )
    .join("");

  list.querySelectorAll("[data-pr-id]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const w = state.words.find((x) => x.id === Number(btn.dataset.prId));
      if (w) selectPronounceWord(w);
    });
  });

  if (state.pronounceWord) {
    selectPronounceWord(state.pronounceWord, false);
  }
}

function selectPronounceWord(w, rerenderList = true) {
  state.pronounceWord = w;
  if (rerenderList) renderPronounceSidebar();

  document.getElementById("prMetaLine").textContent = [
    w.part_of_speech || "Từ vựng",
    w.level || "A1",
  ].join(" · ");
  document.getElementById("prWordTitle").innerHTML = renderStyledWordHtml(w.word, w.article);
  document.getElementById("prIpa").textContent = w.ipa || "";
  document.getElementById("prMeaning").textContent = `${w.meaning_vi}${w.mnemonic ? " · Mẹo nhớ: " + w.mnemonic : ""}`;

  const nativeBtn = document.getElementById("prPlayNativeBtn");
  if (w.native_audio_url) nativeBtn.classList.remove("hidden");
  else nativeBtn.classList.add("hidden");

  const sentList = document.getElementById("prSentencesList");
  const examples = w.examples || [];
  sentList.innerHTML = examples.length
    ? examples
        .map(
          (ex, i) => `
          <div class="example-item">
            <div>
              <div class="example-de">${escapeHtml(ex.de)}</div>
              <div class="example-vi">${escapeHtml(ex.vi)}</div>
            </div>
            <div class="example-audio-btns">
              <button type="button" class="mini-audio-btn" data-pr-ex="${i}" data-rate="0.95">${ICONS.speaker}</button>
              <button type="button" class="mini-audio-btn" data-pr-ex="${i}" data-rate="0.65">${ICONS.slow}</button>
            </div>
          </div>`
        )
        .join("")
    : `<p class="muted-text">Từ này chưa có câu ví dụ.</p>`;

  sentList.querySelectorAll("[data-pr-ex]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const ex = examples[Number(btn.dataset.prEx)];
      speakGerman(ex?.de || "", Number(btn.dataset.rate));
    });
  });
}

function levenshteinSimilarity(a, b) {
  const s1 = a.toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, "").trim();
  const s2 = b.toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, "").trim();
  if (!s1 || !s2) return 0;
  if (s1 === s2) return 100;
  const m = s1.length;
  const n = s2.length;
  const dp = Array.from({ length: m + 1 }, () => Array(n + 1).fill(0));
  for (let i = 0; i <= m; i++) dp[i][0] = i;
  for (let j = 0; j <= n; j++) dp[0][j] = j;
  for (let i = 1; i <= m; i++) {
    for (let j = 1; j <= n; j++) {
      const cost = s1[i - 1] === s2[j - 1] ? 0 : 1;
      dp[i][j] = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost);
    }
  }
  return Math.max(0, Math.round((1 - dp[m][n] / Math.max(m, n)) * 100));
}

function runGermanSpeechCheck(targetWord, onResult) {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    onResult({
      supported: false,
      message: "Trình duyệt này chưa hỗ trợ Web Speech Recognition (khuyên dùng Chrome/Edge hoặc dùng nút Ghi âm ở mục 3).",
    });
    return;
  }
  const rec = new SpeechRec();
  rec.lang = "de-DE";
  rec.interimResults = false;
  rec.maxAlternatives = 3;

  rec.onresult = (event) => {
    const alts = Array.from(event.results[0] || []).map((r) => r.transcript);
    const best = alts[0] || "";
    const bestScore = Math.max(
      ...alts.map((t) => Math.max(levenshteinSimilarity(t, targetWord), levenshteinSimilarity(t.replace(/^(der|die|das)\s+/i, ""), targetWord)))
    );
    onResult({ supported: true, transcript: best, score: bestScore });
  };

  rec.onerror = (event) => {
    onResult({
      supported: true,
      error: `Không thu được giọng nói (${event.error}). Hãy kiểm tra quyền micro.`,
    });
  };

  rec.start();
}

async function toggleRecording() {
  const recBtn = document.getElementById("prRecordBtn");
  const stopBtn = document.getElementById("prStopRecordBtn");
  const player = document.getElementById("prRecordedAudio");

  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    showToast("Trình duyệt không hỗ trợ ghi âm micro.");
    return;
  }

  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    state.recordedChunks = [];
    const mr = new MediaRecorder(stream);
    state.mediaRecorder = mr;

    mr.ondataavailable = (e) => {
      if (e.data.size > 0) state.recordedChunks.push(e.data);
    };
    mr.onstop = () => {
      stream.getTracks().forEach((t) => t.stop());
      const blob = new Blob(state.recordedChunks, { type: "audio/webm" });
      player.src = URL.createObjectURL(blob);
      player.classList.remove("hidden");
      recBtn.classList.remove("hidden");
      stopBtn.classList.add("hidden");
    };

    mr.start();
    recBtn.classList.add("hidden");
    stopBtn.classList.remove("hidden");
    setTimeout(() => {
      if (mr.state === "recording") mr.stop();
    }, 8000);
  } catch (_) {
    showToast("Không truy cập được micro. Vui lòng cấp quyền cho trình duyệt.");
  }
}

/* ==================== VIEW 5: SYNTHESIZED STORIES ==================== */

function renderStoryWordSelect() {
  const sel = document.getElementById("storyTargetWordSelect");
  if (!sel) return;
  const prev = sel.value || "auto";
  const singleWords = (state.words || []).filter((w) => {
    const clean = String(w?.word || "").trim();
    return clean && !clean.includes(" ") && clean.length >= 3;
  });
  let html = `
    <option value="auto">Tự động chọn từ trong sổ của bạn</option>
    <option value="none">Tin mới nhất (không lọc theo từ)</option>`;
  if (singleWords.length) {
    html += `<optgroup label="Chọn 1 từ cụ thể trong sổ">`;
    html += singleWords
      .map((w) => {
        const label = w.article ? `${w.article} ${w.word}` : w.word;
        return `<option value="${w.id}">${escapeHtml(label)}</option>`;
      })
      .join("");
    html += `</optgroup>`;
  }
  sel.innerHTML = html;
  const hasPrev = Array.from(sel.options).some((o) => o.value === prev);
  sel.value = hasPrev ? prev : "auto";
}

async function loadStories() {
  try {
    const data = await api("/api/stories");
    state.stories = data.stories || [];
    renderStoryHistory();
    if (!state.activeStory && state.stories.length) {
      renderActiveStory(state.stories[0]);
    }
  } catch (err) {
    showToast(err.message);
  }
}

async function handleGenerateStory() {
  const payload = {
    target_word_id: document.getElementById("storyTargetWordSelect")?.value || "auto",
    source: document.getElementById("storySourceSelect")?.value || "all",
    topic: document.getElementById("storyTopicSelect")?.value || "all",
    length: document.getElementById("storyLevelSelect")?.value || "short",
  };

  const btn = document.getElementById("generateStoryBtn");
  btn.disabled = true;
  btn.textContent = "Đang tải bài báo Đức...";
  try {
    const data = await api("/api/stories/generate", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    renderActiveStory(data.story);
    await loadStories();
    showToast(`Đã tải bài báo từ ${data.story.source_name || data.story.level || "báo Đức"}!`);
    triggerAutoSync();
  } catch (err) {
    showToast(err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "Tải bài báo mới";
  }
}

function buildUiGermanWordRegex(word, globalFlag = false) {
  const clean = String(word || "").trim();
  if (!clean || clean.includes(" ") || clean.length < 3) return null;
  const low = clean.toLowerCase();
  const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const variants = [esc(low)];
  if (low.length >= 5) {
    for (const [base, umlaut] of [
      ["haus", "häus"],
      ["baum", "bäum"],
      ["mann", "männ"],
      ["land", "länd"],
      ["buch", "büch"],
    ]) {
      if (low.includes(base)) variants.push(esc(low.replaceAll(base, umlaut)));
    }
    if (low.length >= 6 && low.endsWith("en")) {
      const stem = low.slice(0, -2);
      if (stem.length >= 4) variants.push(`${esc(stem)}[a-zäöüß]{0,4}`);
    }
    const alt = Array.from(new Set(variants)).join("|");
    return new RegExp(
      `(?<![A-Za-zÄÖÜäöüß])(?:${alt})[a-zäöüß]*(?![A-Za-zÄÖÜäöüß])`,
      globalFlag ? "gi" : "i"
    );
  }
  return new RegExp(
    `(?<![A-Za-zÄÖÜäöüß])${esc(low)}[a-zäöüß]{0,3}(?![A-Za-zÄÖÜäöüß])`,
    globalFlag ? "gi" : "i"
  );
}

function highlightTargetWordsHtml(text, targetWords) {
  const raw = String(text || "");
  if (!raw) return "";
  const sorted = [...(targetWords || [])].sort((a, b) => String(b.word || "").length - String(a.word || "").length);
  const ranges = [];
  for (const tw of sorted) {
    const clean = String(tw?.word || "").trim();
    const rx = buildUiGermanWordRegex(clean, true);
    if (!rx) continue;
    let m;
    while ((m = rx.exec(raw)) !== null) {
      const start = m.index;
      const end = start + m[0].length;
      if (!ranges.some((r) => !(end <= r.start || start >= r.end))) {
        ranges.push({ start, end, word: clean });
      }
      if (m[0].length === 0) break;
    }
  }
  if (!ranges.length) return escapeHtml(raw);
  ranges.sort((a, b) => a.start - b.start);
  let out = "";
  let cursor = 0;
  for (const r of ranges) {
    if (r.start > cursor) out += escapeHtml(raw.slice(cursor, r.start));
    out += `<span class="story-highlight" data-tw-word="${escapeHtml(r.word)}">${escapeHtml(raw.slice(r.start, r.end))}</span>`;
    cursor = r.end;
  }
  if (cursor < raw.length) out += escapeHtml(raw.slice(cursor));
  return out;
}

function renderActiveStory(story) {
  if (!story) return;
  state.activeStory = story;
  document.getElementById("storyEmptyHint").classList.add("hidden");
  document.getElementById("storyActiveContent").classList.remove("hidden");
  document.getElementById("storyWordInspector").classList.add("hidden");

  const topicNames = {
    all: "Tổng hợp",
    inland: "Nước Đức & Đời sống",
    wissen: "Khoa học & Công nghệ",
    kultur: "Văn hóa & Xã hội",
    wirtschaft: "Kinh tế & Việc làm",
    ausland: "Thế giới",
    alltag: "Đời sống hằng ngày",
    reise: "Du lịch",
    dialog: "Hội thoại",
    lustig: "Truyện vui",
  };
  const sourceTitle = story.source_name || story.level || "Báo tiếng Đức";
  document.getElementById("storyMetaLine").textContent = `${sourceTitle} · ${topicNames[story.topic] || story.topic}`;

  const srcLink = document.getElementById("storySourceLink");
  if (srcLink) {
    if (story.source_url) {
      srcLink.href = story.source_url;
      srcLink.classList.remove("hidden");
    } else {
      srcLink.classList.add("hidden");
    }
  }

  document.getElementById("storyTitleDe").textContent = story.title_de;
  document.getElementById("storyTitleVi").textContent = story.title_vi;

  // Match dynamically against both story.target_words and user's live saved state.words
  const mergedTargetMap = new Map();
  for (const tw of [...(story.target_words || []), ...(state.words || [])]) {
    if (!tw?.word) continue;
    const wk = String(tw.word).trim().toLowerCase();
    if (!mergedTargetMap.has(wk)) mergedTargetMap.set(wk, tw);
  }
  const fullDeText = `${story.title_de} ${(story.paragraphs || []).map((p) => p.de).join(" ")}`;
  const matchedInArticle = Array.from(mergedTargetMap.values()).filter((tw) => {
    const rx = buildUiGermanWordRegex(tw?.word || "", false);
    return rx ? rx.test(fullDeText) : false;
  });

  const chips = document.getElementById("storyUsedWordsChips");
  if (matchedInArticle.length) {
    chips.innerHTML = matchedInArticle
      .map(
        (tw, idx) =>
          `${idx > 0 ? '<span class="dot-sep" aria-hidden="true">·</span>' : ""}<button type="button" class="text-suggestion-btn" data-chip-word="${escapeHtml(tw.word)}">${escapeHtml(tw.article ? `${tw.article} ${tw.word}` : tw.word)}</button>`
      )
      .join("");
  } else {
    chips.innerHTML = `<span class="muted-text">Chưa trùng từ nào trong sổ hiện tại. Nhấp đúp một từ tiếng Đức bất kỳ trong bài để tra và lưu ngay!</span>`;
  }

  chips.querySelectorAll("[data-chip-word]").forEach((btn) => {
    btn.addEventListener("click", () => showWordInspector(btn.dataset.chipWord));
  });

  const paras = document.getElementById("storyParagraphs");
  paras.innerHTML = (story.paragraphs || [])
    .map(
      (p) => `
      <div class="story-para-block">
        <div class="story-para-de">${highlightTargetWordsHtml(p.de, matchedInArticle)}</div>
        <div class="story-para-vi ${state.showStoryTranslation ? "" : "hidden"}">${escapeHtml(p.vi)}</div>
      </div>`
    )
    .join("");

  paras.querySelectorAll(".story-highlight").forEach((span) => {
    span.addEventListener("click", () => showWordInspector(span.dataset.twWord));
  });
}

function showWordInspector(wordName) {
  const story = state.activeStory;
  if (!story) return;
  const tw =
    (story.target_words || []).find((x) => x.word.toLowerCase() === wordName.toLowerCase()) ||
    state.words.find((x) => x.word.toLowerCase() === wordName.toLowerCase());
  if (!tw) return;

  const ins = document.getElementById("storyWordInspector");
  ins.classList.remove("hidden");
  document.getElementById("insWord").innerHTML = renderStyledWordHtml(tw.word, tw.article);
  document.getElementById("insIpa").textContent = tw.ipa || "";
  document.getElementById("insMeaning").textContent = tw.meaning_vi;
  document.getElementById("insMnemonic").textContent = tw.mnemonic ? `Mẹo nhớ: ${tw.mnemonic}` : "";
  document.getElementById("insSpeakBtn").onclick = () =>
    speakGerman(tw.article ? `${tw.article} ${tw.word}` : tw.word);
}

function speakActiveStory(rate) {
  const story = state.activeStory;
  if (!story) return;
  const fullText = [story.title_de, ...(story.paragraphs || []).map((p) => p.de)].join(". ");
  speakGerman(fullText, rate);
  document.getElementById("storyStopSpeakBtn").classList.remove("hidden");
}

function renderStoryHistory() {
  const list = document.getElementById("storyHistoryList");
  if (!state.stories.length) {
    list.innerHTML = `<p class="muted-text">Chưa có đoạn văn nào được tạo.</p>`;
    return;
  }
  list.innerHTML = state.stories
    .map(
      (st) => `
      <div class="story-history-item">
        <div style="cursor:pointer; flex:1;" data-open-story="${st.id}">
          <strong>${escapeHtml(st.title_de)}</strong>
          <div class="muted-text">${escapeHtml(st.title_vi)} · ${(st.target_words || []).length} từ</div>
        </div>
        <button type="button" class="text-link-btn" style="color:var(--die);" data-del-story="${st.id}">Xóa</button>
      </div>`
    )
    .join("");

  list.querySelectorAll("[data-open-story]").forEach((el) => {
    el.addEventListener("click", () => {
      const st = state.stories.find((x) => x.id === Number(el.dataset.openStory));
      if (st) renderActiveStory(st);
    });
  });

  list.querySelectorAll("[data-del-story]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await api(`/api/stories/${Number(btn.dataset.delStory)}`, { method: "DELETE" });
        await loadStories();
        showToast("Đã xóa đoạn văn.");
      } catch (err) {
        showToast(err.message);
      }
    });
  });
}

/* ==================== SETTINGS & HELPERS ==================== */

function bindUmlautButtons(root = document) {
  root.querySelectorAll(".umlaut-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = document.getElementById(btn.dataset.target);
      if (!target) return;
      const ch = btn.dataset.char || "";
      const start = target.selectionStart ?? target.value.length;
      const end = target.selectionEnd ?? target.value.length;
      target.value = target.value.slice(0, start) + ch + target.value.slice(end);
      target.focus();
      target.setSelectionRange(start + ch.length, start + ch.length);
    });
  });
}

async function loadSettings() {
  try {
    const s = await api("/api/settings");
    state.settings = s;
    document.getElementById("geminiKeyInput").value = s.gemini_api_key_masked || "";
    document.getElementById("ttsSpeedRange").value = s.tts_speed || 0.95;
    document.getElementById("ttsSpeedLabel").textContent = `${s.tts_speed || 0.95}x`;
    populateVoiceSelect();
    syncQuizLevelUI(s.quiz_level || "B1-B2", Boolean(s.b2c1_unlocked));
  } catch (_) {}
}

/* ==================== BOOTSTRAP ==================== */

document.addEventListener("DOMContentLoaded", async () => {
  bindUmlautButtons(document);

  if ("speechSynthesis" in window) {
    populateVoiceSelect();
    window.speechSynthesis.onvoiceschanged = populateVoiceSelect;
  }

  // Sticky topbar separation on scroll
  window.addEventListener(
    "scroll",
    () => {
      document.getElementById("topbar").classList.toggle("scrolled", window.scrollY > 8);
    },
    { passive: true }
  );

  // Global keyboard shortcuts (/, Esc, Quiz 1-4/Enter/Space)
  document.addEventListener("keydown", (e) => {
    const activeTag = document.activeElement?.tagName;
    const isTyping = activeTag === "INPUT" || activeTag === "TEXTAREA" || activeTag === "SELECT";

    if (e.key === "Escape") {
      document.getElementById("settingsModal").classList.add("hidden");
      document.getElementById("editWordModal").classList.add("hidden");
      return;
    }

    if (e.key === "/" && !isTyping) {
      e.preventDefault();
      switchView("lookup");
      const inp = document.getElementById("lookupInput");
      inp.focus();
      inp.select();
      return;
    }

    const quizRunner = document.getElementById("quizRunnerCard");
    if (!quizRunner.classList.contains("hidden") && !isTyping) {
      const q = state.quiz.questions[state.quiz.index];
      if (!q) return;

      if (q.type === "flashcard" && e.code === "Space" && !state.quiz.flipped) {
        e.preventDefault();
        document.getElementById("flashcardBox")?.click();
        return;
      }

      if (!state.quiz.answered && ["1", "2", "3", "4"].includes(e.key)) {
        const optIdx = Number(e.key) - 1;
        const btn = document.querySelector(`.quiz-option-btn[data-opt-idx="${optIdx}"]`);
        if (btn && !btn.disabled) btn.click();
        return;
      }

      if (e.key === "Enter" && state.quiz.answered) {
        const nextBtn = document.getElementById("quizNextBtn");
        if (nextBtn && !nextBtn.classList.contains("hidden")) {
          e.preventDefault();
          nextBtn.click();
        }
      }
    }
  });

  // Nav bindings
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });
  document.getElementById("brandHomeBtn").addEventListener("click", () => switchView("lookup"));

  // Lookup bindings
  document.getElementById("lookupForm").addEventListener("submit", (e) => {
    e.preventDefault();
    performLookup(document.getElementById("lookupInput").value);
  });
  document.querySelectorAll("[data-lookup]").forEach((btn) => {
    btn.addEventListener("click", () => performLookup(btn.dataset.lookup));
  });

  document.getElementById("resSpeakNormalBtn").addEventListener("click", () => {
    if (state.currentLookup) speakGerman(state.currentLookup.word, 0.95);
  });
  document.getElementById("resSpeakSlowBtn").addEventListener("click", () => {
    if (state.currentLookup) speakGerman(state.currentLookup.word, 0.65);
  });
  document.getElementById("resNativeAudioBtn").addEventListener("click", () => {
    if (state.currentLookup) {
      playNativeAudio(state.currentLookup.native_audio_url, state.currentLookup.word);
    }
  });

  document.getElementById("editMnemonicToggleBtn").addEventListener("click", () => {
    document.getElementById("resMnemonicText").classList.toggle("hidden");
    document.getElementById("resMnemonicEdit").classList.toggle("hidden");
  });

  document.getElementById("saveWordBtn").addEventListener("click", saveCurrentLookupWord);
  document.getElementById("goToPronounceBtn").addEventListener("click", () => {
    if (state.currentLookup) {
      state.pronounceWord = state.currentLookup;
      switchView("pronounce");
      selectPronounceWord(state.currentLookup, false);
    }
  });

  document.getElementById("quickPronounceBtn").addEventListener("click", () => {
    if (!state.currentLookup) return;
    const statusEl = document.getElementById("quickPronounceStatus");
    statusEl.textContent = "Đang nghe tiếng Đức...";
    runGermanSpeechCheck(state.currentLookup.word, (res) => {
      if (!res.supported || res.error) {
        statusEl.textContent = res.message || res.error;
      } else {
        statusEl.textContent = `Bạn nói: "${res.transcript}" (Độ khớp: ${res.score}%)`;
      }
    });
  });

  // Media tabs
  document.querySelectorAll(".media-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".media-tab").forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      const target = tab.dataset.mediaTab;
      document.getElementById("mediaPaneImages").classList.toggle("active", target === "images");
      document.getElementById("mediaPaneVideo").classList.toggle("active", target === "video");
    });
  });

  document.getElementById("applyCustomImageBtn").addEventListener("click", () => {
    const url = document.getElementById("customImageUrlInput").value.trim();
    if (!state.currentLookup) return;
    state.currentLookup.image_url = url;
    renderLookupImages(state.currentLookup);
    showToast("Đã cập nhật hình minh họa (nhớ bấm Lưu vào sổ từ nếu muốn giữ lại).");
  });

  document.getElementById("applyCustomVideoBtn").addEventListener("click", () => {
    const url = document.getElementById("customVideoUrlInput").value.trim();
    if (!state.currentLookup) return;
    state.currentLookup.video_url = url;
    embedCustomYouTube(url);
  });

  // Vocab filters
  document.getElementById("vocabSearchInput").addEventListener("input", renderVocabGrid);
  document.querySelectorAll(".filter-pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      document.querySelectorAll(".filter-pill").forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
      state.activeFilter = pill.dataset.filter;
      renderVocabGrid();
    });
  });
  document.getElementById("vocabGoLookupBtn").addEventListener("click", () => switchView("lookup"));

  // Modal backdrop click close
  ["settingsModal", "editWordModal"].forEach((id) => {
    const el = document.getElementById(id);
    el.addEventListener("click", (e) => {
      if (e.target === el) el.classList.add("hidden");
    });
  });

  // Edit word modal
  document.getElementById("closeEditWordBtn").addEventListener("click", () => {
    document.getElementById("editWordModal").classList.add("hidden");
  });
  document.getElementById("saveEditWordBtn").addEventListener("click", async () => {
    const id = Number(document.getElementById("editWordId").value);
    try {
      await api(`/api/words/${id}`, {
        method: "PUT",
        body: JSON.stringify({
          article: document.getElementById("editArticleSelect").value,
          word: document.getElementById("editWordInput").value.trim(),
          meaning_vi: document.getElementById("editMeaningInput").value.trim(),
          mnemonic: document.getElementById("editMnemonicInput").value.trim(),
          image_url: document.getElementById("editImageInput").value.trim(),
        }),
      });
      document.getElementById("editWordModal").classList.add("hidden");
      showToast("Đã cập nhật từ vựng!");
      await refreshWordsAndStats();
      triggerAutoSync();
    } catch (err) {
      showToast(err.message);
    }
  });

  // Quiz bindings
  document.querySelectorAll(".quiz-level-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const nextLevel = btn.dataset.quizLevel === "B2-C1" ? "B2-C1" : "B1-B2";
      syncQuizLevelUI(nextLevel, Boolean(state.settings.b2c1_unlocked) || nextLevel === "B2-C1");
      try {
        const updated = await api("/api/settings", {
          method: "POST",
          body: JSON.stringify({ quiz_level: nextLevel }),
        });
        state.settings = updated;
      } catch (_) {}
    });
  });
  document.querySelectorAll(".quiz-mode-card").forEach((card) => {
    card.addEventListener("click", () => {
      document.querySelectorAll(".quiz-mode-card").forEach((c) => c.classList.remove("active"));
      card.classList.add("active");
      state.quiz.mode = card.dataset.mode;
    });
  });
  document.getElementById("startQuizBtn").addEventListener("click", startQuiz);
  document.getElementById("quizNextBtn").addEventListener("click", advanceQuiz);
  document.getElementById("quitQuizBtn").addEventListener("click", () => {
    document.getElementById("quizRunnerCard").classList.add("hidden");
    document.getElementById("quizSetupCard").classList.remove("hidden");
  });
  document.getElementById("quizRetryBtn").addEventListener("click", startQuiz);
  document.getElementById("quizBackSetupBtn").addEventListener("click", () => {
    document.getElementById("quizSummaryCard").classList.add("hidden");
    document.getElementById("quizSetupCard").classList.remove("hidden");
  });

  // Pronounce bindings
  document.getElementById("pronounceFilterInput").addEventListener("input", renderPronounceSidebar);
  document.getElementById("prPlayNormalBtn").addEventListener("click", () => {
    if (state.pronounceWord) speakGerman(state.pronounceWord.word, 0.95);
  });
  document.getElementById("prPlaySlowBtn").addEventListener("click", () => {
    if (state.pronounceWord) speakGerman(state.pronounceWord.word, 0.65);
  });
  document.getElementById("prPlayNativeBtn").addEventListener("click", () => {
    if (state.pronounceWord) playNativeAudio(state.pronounceWord.native_audio_url, state.pronounceWord.word);
  });
  document.getElementById("prStartSpeechBtn").addEventListener("click", () => {
    if (!state.pronounceWord) return;
    const status = document.getElementById("prSpeechStatus");
    const box = document.getElementById("prSpeechResult");
    status.textContent = "Đang lắng nghe giọng tiếng Đức của bạn...";
    box.classList.add("hidden");
    runGermanSpeechCheck(state.pronounceWord.word, (res) => {
      box.classList.remove("hidden");
      if (!res.supported || res.error) {
        status.textContent = "Hoàn tất";
        box.innerHTML = `<span class="muted-text">${escapeHtml(res.message || res.error)}</span>`;
      } else {
        status.textContent = "Đã chấm điểm!";
        const badge = res.score >= 80 ? "Tuyệt vời!" : res.score >= 55 ? "Khá tốt, thử lại chậm hơn chút nữa." : "Nghe lại mẫu và đọc rõ hơn nhé.";
        box.innerHTML = `
          <div><strong>Bạn đã đọc:</strong> ${escapeHtml(res.transcript)}</div>
          <div style="margin-top:4px;"><strong>Độ chính xác:</strong> ${res.score}% (${badge})</div>
        `;
      }
    });
  });
  document.getElementById("prRecordBtn").addEventListener("click", toggleRecording);
  document.getElementById("prStopRecordBtn").addEventListener("click", () => {
    if (state.mediaRecorder && state.mediaRecorder.state === "recording") {
      state.mediaRecorder.stop();
    }
  });

  // Story (Real German Press Reader) bindings
  document.getElementById("generateStoryBtn").addEventListener("click", handleGenerateStory);
  document.getElementById("storyParagraphs").addEventListener("dblclick", () => {
    const sel = String(window.getSelection?.()?.toString() || "")
      .trim()
      .replace(/^[^\p{L}]+|[^\p{L}]+$/gu, "");
    if (sel && sel.length >= 2 && !sel.includes(" ")) {
      switchView("lookup");
      performLookup(sel);
    }
  });
  document.getElementById("storySpeakBtn").addEventListener("click", () => speakActiveStory(0.95));
  document.getElementById("storySpeakSlowBtn").addEventListener("click", () => speakActiveStory(0.65));
  document.getElementById("storyStopSpeakBtn").addEventListener("click", () => {
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    document.getElementById("storyStopSpeakBtn").classList.add("hidden");
  });
  document.getElementById("toggleTranslationBtn").addEventListener("click", () => {
    state.showStoryTranslation = !state.showStoryTranslation;
    document.querySelectorAll(".story-para-vi").forEach((el) => {
      el.classList.toggle("hidden", !state.showStoryTranslation);
    });
  });
  document.getElementById("insCloseBtn").addEventListener("click", () => {
    document.getElementById("storyWordInspector").classList.add("hidden");
  });

  // Settings Modal
  document.getElementById("openSettingsBtn").addEventListener("click", () => {
    loadSettings();
    document.getElementById("settingsModal").classList.remove("hidden");
  });
  document.getElementById("closeSettingsBtn").addEventListener("click", () => {
    document.getElementById("settingsModal").classList.add("hidden");
  });
  document.getElementById("ttsSpeedRange").addEventListener("input", (e) => {
    document.getElementById("ttsSpeedLabel").textContent = `${e.target.value}x`;
  });
  document.getElementById("saveSettingsBtn").addEventListener("click", async () => {
    try {
      const updated = await api("/api/settings", {
        method: "POST",
        body: JSON.stringify({
          gemini_api_key: document.getElementById("geminiKeyInput").value.trim(),
          tts_voice: document.getElementById("ttsVoiceSelect").value,
          tts_speed: Number(document.getElementById("ttsSpeedRange").value || 0.95),
        }),
      });
      state.settings = updated;
      document.getElementById("settingsModal").classList.add("hidden");
      showToast("Đã lưu cài đặt!");
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById("seedBonusBtn").addEventListener("click", async () => {
    try {
      const res = await api("/api/seed", { method: "POST", body: "{}" });
      showToast(`Đã nạp thêm ${res.added} từ mẫu vào sổ từ!`);
      await refreshWordsAndStats();
      triggerAutoSync();
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById("syncNowBtn").addEventListener("click", () => runCloudSync(true));
  document.getElementById("vocabSyncBtn").addEventListener("click", () => runCloudSync(true));
  document.getElementById("disconnectSyncBtn").addEventListener("click", () => {
    window.DeutschSync?.disconnect();
    const inp = document.getElementById("gistTokenInput");
    if (inp) inp.value = "";
    renderSyncUI();
    showToast("Đã ngắt đồng bộ GitHub Gist.");
  });

  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && window.DeutschSync?.shouldPullOnFocus()) {
      runCloudSync(false);
    }
  });

  document.getElementById("exportDataBtn").addEventListener("click", async () => {
    try {
      const data = await api("/api/export");
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `deutschstudio-backup-${new Date().toISOString().slice(0, 10)}.json`;
      a.click();
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById("importDataInput").addEventListener("change", async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const text = await file.text();
      const parsed = JSON.parse(text);
      const res = await api("/api/import", {
        method: "POST",
        body: JSON.stringify({ words: parsed.words || parsed }),
      });
      showToast(`Đã nhập ${res.added} từ mới, cập nhật ${res.updated} từ.`);
      await refreshWordsAndStats();
      triggerAutoSync();
    } catch (err) {
      showToast("File JSON không hợp lệ: " + err.message);
    }
    e.target.value = "";
  });

  // Initial load
  await detectBackendMode();
  await Promise.all([loadSettings(), refreshWordsAndStats()]);
  renderSyncUI();
  if (window.DeutschSync?.isConnected()) {
    await runCloudSync(false);
  }
  performLookup("Krankenhaus");
});

function formatSyncTime(iso) {
  if (!iso) return "";
  try {
    return new Date(iso).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" });
  } catch (_) {
    return "";
  }
}

function renderSyncUI(overrideMsg = "", stateClass = "") {
  if (!window.DeutschSync) return;
  const st = window.DeutschSync.getStatus();
  const statusEl = document.getElementById("gistSyncStatus");
  const tokenEl = document.getElementById("gistTokenInput");
  const disconnectBtn = document.getElementById("disconnectSyncBtn");
  const syncNowBtn = document.getElementById("syncNowBtn");
  const vocabSyncBtn = document.getElementById("vocabSyncBtn");

  if (tokenEl && st.connected && !tokenEl.value.trim()) {
    tokenEl.value = st.masked_token;
  }
  if (disconnectBtn) disconnectBtn.classList.toggle("hidden", !st.connected);
  if (syncNowBtn) syncNowBtn.textContent = st.connected ? "Đồng bộ ngay" : "Kết nối & Đồng bộ ngay";

  if (vocabSyncBtn) {
    vocabSyncBtn.classList.toggle("hidden", !st.connected);
    if (st.connected) {
      const t = formatSyncTime(st.last_synced_at);
      vocabSyncBtn.textContent = st.syncing
        ? "Đang đồng bộ..."
        : t
        ? `Đồng bộ chung · ${st.username} (${t})`
        : `Đồng bộ chung · ${st.username}`;
    }
  }

  if (statusEl) {
    statusEl.className = `sync-status-line ${stateClass || (st.connected ? "ok" : "muted-text")}`;
    if (overrideMsg) {
      statusEl.textContent = overrideMsg;
    } else if (st.connected) {
      const t = formatSyncTime(st.last_synced_at);
      statusEl.textContent = `Đã kết nối tài khoản ${st.username}${t ? ` (đồng bộ lúc ${t})` : ""}. Mọi máy dùng chung token này sẽ tự hợp nhất sổ từ.`;
    } else {
      statusEl.textContent = "Chưa bật đồng bộ chung (đang lưu riêng trên thiết bị này).";
    }
  }
}

function triggerAutoSync() {
  if (!window.DeutschSync?.isConnected()) return;
  window.DeutschSync.scheduleAutoSync({
    apiFn: api,
    useStaticBackend: backendMode === "static",
    onDone: async () => {
      renderSyncUI();
      await Promise.all([loadSettings(), refreshWordsAndStats()]);
    },
  });
}

async function runCloudSync(interactive = true) {
  if (!window.DeutschSync) return;
  const syncBtn = document.getElementById("syncNowBtn");
  const vocabBtn = document.getElementById("vocabSyncBtn");
  const tokenInput = document.getElementById("gistTokenInput");
  if (syncBtn) {
    syncBtn.disabled = true;
    syncBtn.textContent = "Đang đồng bộ...";
  }
  if (vocabBtn) vocabBtn.disabled = true;

  try {
    const res = await window.DeutschSync.syncNow({
      apiFn: api,
      useStaticBackend: backendMode === "static",
      interactive,
      tokenOverride: tokenInput ? tokenInput.value : null,
    });
    if (res?.ok) {
      await Promise.all([loadSettings(), refreshWordsAndStats()]);
      renderSyncUI("", "ok");
      if (interactive) {
        showToast(`Đã đồng bộ chung ${res.words_count} từ qua GitHub Gist!`);
      }
    }
  } catch (err) {
    renderSyncUI(err.message, "err");
    if (interactive) showToast(err.message);
  } finally {
    if (syncBtn) syncBtn.disabled = false;
    if (vocabBtn) vocabBtn.disabled = false;
    const st = window.DeutschSync.getStatus();
    if (syncBtn) syncBtn.textContent = st.connected ? "Đồng bộ ngay" : "Kết nối & Đồng bộ ngay";
  }
}
