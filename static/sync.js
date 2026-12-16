/* Cross-device shared vocabulary synchronization via GitHub Secret Gist */

(function () {
  const SYNC_STORAGE_KEY = "deutschstudio_v1_gist_sync";
  const GIST_FILENAME = "deutschstudio-sync.json";
  const TOMBSTONE_TTL_MS = 90 * 24 * 60 * 60 * 1000;

  let syncTimer = null;
  let syncInFlight = false;
  let pendingResync = false;
  let onAutoDoneCallback = null;

  function nowIso() {
    return new Date().toISOString();
  }

  function parseTs(iso) {
    if (!iso) return 0;
    const ms = Date.parse(iso);
    return Number.isFinite(ms) ? ms : 0;
  }

  function wordKey(word, article) {
    return `${String(word || "").trim().toLowerCase()}|${String(article || "").trim().toLowerCase()}`;
  }

  function storyKey(st) {
    return `${String(st?.title_de || "").trim().toLowerCase()}|${String(st?.created_at || "").trim()}`;
  }

  function readSyncState() {
    try {
      const raw = localStorage.getItem(SYNC_STORAGE_KEY);
      const parsed = raw ? JSON.parse(raw) : {};
      return {
        token: String(parsed.token || ""),
        gist_id: String(parsed.gist_id || ""),
        username: String(parsed.username || ""),
        last_synced_at: String(parsed.last_synced_at || ""),
        deleted_words: parsed.deleted_words && typeof parsed.deleted_words === "object" ? parsed.deleted_words : {},
      };
    } catch (_) {
      return { token: "", gist_id: "", username: "", last_synced_at: "", deleted_words: {} };
    }
  }

  function writeSyncState(next) {
    localStorage.setItem(SYNC_STORAGE_KEY, JSON.stringify(next));
  }

  function pruneTombstones(tombstones) {
    const cutoff = Date.now() - TOMBSTONE_TTL_MS;
    const clean = {};
    for (const [k, tsIso] of Object.entries(tombstones || {})) {
      const ms = parseTs(tsIso);
      if (ms > cutoff) clean[k] = tsIso;
    }
    return clean;
  }

  function maskToken(tok) {
    if (!tok) return "";
    if (tok.length <= 10) return "••••••••";
    return `${tok.slice(0, 4)}••••••••${tok.slice(-4)}`;
  }

  function getStatus() {
    const st = readSyncState();
    return {
      connected: Boolean(st.token),
      gist_id: st.gist_id,
      username: st.username,
      last_synced_at: st.last_synced_at,
      masked_token: maskToken(st.token),
      syncing: syncInFlight,
    };
  }

  function isConnected() {
    return Boolean(readSyncState().token);
  }

  function recordDeletion(word, article) {
    const key = wordKey(word, article);
    if (!key || key === "|") return;
    const st = readSyncState();
    st.deleted_words = pruneTombstones({
      ...(st.deleted_words || {}),
      [key]: nowIso(),
    });
    writeSyncState(st);
  }

  function disconnect() {
    localStorage.removeItem(SYNC_STORAGE_KEY);
    if (syncTimer) {
      clearTimeout(syncTimer);
      syncTimer = null;
    }
    pendingResync = false;
  }

  function mergeWordPair(a, b) {
    const aTs = Math.max(parseTs(a.updated_at), parseTs(a.created_at));
    const bTs = Math.max(parseTs(b.updated_at), parseTs(b.created_at));
    const primary = aTs >= bTs ? a : b;
    const secondary = aTs >= bTs ? b : a;
    return {
      ...secondary,
      ...primary,
      mnemonic: primary.mnemonic || secondary.mnemonic || "",
      image_url: primary.image_url || secondary.image_url || "",
      examples: primary.examples && primary.examples.length ? primary.examples : secondary.examples || [],
      native_audio_url: primary.native_audio_url || secondary.native_audio_url || "",
      mastery: Math.max(Number(a.mastery || 0), Number(b.mastery || 0)),
      times_reviewed: Math.max(Number(a.times_reviewed || 0), Number(b.times_reviewed || 0)),
      times_correct: Math.max(Number(a.times_correct || 0), Number(b.times_correct || 0)),
      updated_at: aTs >= bTs ? (primary.updated_at || nowIso()) : (primary.updated_at || nowIso()),
    };
  }

  function mergeDatasets(localData, remoteData, localTombstones) {
    const mergedTombstones = pruneTombstones({
      ...(remoteData?.deleted_words || {}),
      ...(localTombstones || {}),
    });
    for (const [k, tsIso] of Object.entries(remoteData?.deleted_words || {})) {
      if (parseTs(mergedTombstones[k]) < parseTs(tsIso)) {
        mergedTombstones[k] = tsIso;
      }
    }

    const byKey = new Map();
    const ingest = (list) => {
      for (const w of Array.isArray(list) ? list : []) {
        if (!w || !w.word || !w.meaning_vi) continue;
        const k = wordKey(w.word, w.article);
        const delTs = parseTs(mergedTombstones[k]);
        const wordTs = Math.max(parseTs(w.updated_at), parseTs(w.created_at));
        if (delTs && delTs >= wordTs) continue;
        if (byKey.has(k)) {
          byKey.set(k, mergeWordPair(byKey.get(k), w));
        } else {
          byKey.set(k, { ...w });
        }
      }
    };

    ingest(localData?.words);
    ingest(remoteData?.words);

    const mergedWords = Array.from(byKey.values()).sort((a, b) => {
      const tDiff = Math.max(parseTs(b.updated_at), parseTs(b.created_at)) - Math.max(parseTs(a.updated_at), parseTs(a.created_at));
      if (tDiff !== 0) return tDiff;
      return Number(b.id || 0) - Number(a.id || 0);
    });

    const storyMap = new Map();
    for (const st of [...(localData?.stories || []), ...(remoteData?.stories || [])]) {
      if (!st || !st.title_de) continue;
      const sk = storyKey(st);
      if (!storyMap.has(sk)) storyMap.set(sk, st);
    }
    const mergedStories = Array.from(storyMap.values())
      .sort((a, b) => parseTs(b.created_at) - parseTs(a.created_at))
      .slice(0, 50);

    const b2c1Unlocked = Boolean(localData?.b2c1_unlocked || remoteData?.b2c1_unlocked);
    const quizLevel =
      localData?.quiz_level === "B2-C1" || (b2c1Unlocked && remoteData?.quiz_level === "B2-C1")
        ? "B2-C1"
        : "B1-B2";

    return {
      version: 1,
      app: "DeutschStudio",
      updated_at: nowIso(),
      words: mergedWords,
      stories: mergedStories,
      quiz_level: quizLevel,
      b2c1_unlocked: b2c1Unlocked,
      deleted_words: mergedTombstones,
    };
  }

  async function githubRequest(url, token, options = {}) {
    let resp;
    try {
      resp = await fetch(url, {
        ...options,
        headers: {
          Authorization: `Bearer ${token}`,
          Accept: "application/vnd.github+json",
          ...(options.body ? { "Content-Type": "application/json" } : {}),
          ...(options.headers || {}),
        },
      });
    } catch (_) {
      throw new Error("Không thể kết nối GitHub Gist. Dữ liệu vẫn được lưu an toàn trên máy.");
    }
    if (resp.status === 401 || resp.status === 403) {
      throw new Error("Token GitHub không hợp lệ hoặc chưa tick quyền 'gist'.");
    }
    if (resp.status === 404) {
      const err = new Error("Gist không tồn tại.");
      err.status = 404;
      throw err;
    }
    if (!resp.ok) {
      throw new Error(`Lỗi GitHub Gist (${resp.status}).`);
    }
    return resp.json();
  }

  async function readGistContent(gistObj, token) {
    const fileObj = gistObj?.files?.[GIST_FILENAME];
    if (!fileObj) return null;
    let rawText = fileObj.content || "";
    if (fileObj.truncated && fileObj.raw_url) {
      const rawResp = await fetch(fileObj.raw_url, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (rawResp.ok) rawText = await rawResp.text();
    }
    if (!rawText.trim()) return null;
    try {
      return JSON.parse(rawText);
    } catch (_) {
      return null;
    }
  }

  async function readLocalDataset(apiFn, useStaticBackend) {
    const [exp, sett] = await Promise.all([apiFn("/api/export"), apiFn("/api/settings")]);
    return {
      words: exp.words || [],
      stories: exp.stories || [],
      quiz_level: sett.quiz_level || "B1-B2",
      b2c1_unlocked: Boolean(sett.b2c1_unlocked),
      isStatic: useStaticBackend,
    };
  }

  async function applyMergedLocally(merged, apiFn, useStaticBackend, localWordsBefore) {
    if (useStaticBackend) {
      await apiFn("/api/sync/apply", {
        method: "POST",
        body: JSON.stringify({
          words: merged.words,
          stories: merged.stories,
          quiz_level: merged.quiz_level,
          b2c1_unlocked: merged.b2c1_unlocked,
        }),
      });
      return;
    }

    // Local Python backend fallback: import missing/updated words and delete tombstoned words
    await apiFn("/api/import", {
      method: "POST",
      body: JSON.stringify({ words: merged.words }),
    });
    const mergedKeys = new Set(merged.words.map((w) => wordKey(w.word, w.article)));
    for (const lw of localWordsBefore || []) {
      const k = wordKey(lw.word, lw.article);
      if (!mergedKeys.has(k) && lw.id) {
        await apiFn(`/api/words/${lw.id}`, { method: "DELETE" });
      }
    }
  }

  async function syncNow({ apiFn, useStaticBackend = true, interactive = false, tokenOverride = null } = {}) {
    if (syncInFlight) {
      pendingResync = true;
      return { ok: false, busy: true };
    }

    const st = readSyncState();
    const rawToken =
      tokenOverride && !String(tokenOverride).includes("••••")
        ? String(tokenOverride).trim()
        : st.token;

    if (!rawToken) {
      if (interactive) {
        throw new Error("Vui lòng dán GitHub Token (có quyền gist) trước khi đồng bộ.");
      }
      return { ok: false, skipped: true };
    }

    syncInFlight = true;
    try {
      const localData = await readLocalDataset(apiFn, useStaticBackend);
      let gistId = st.gist_id;
      let gistObj = null;

      if (gistId) {
        try {
          gistObj = await githubRequest(`https://api.github.com/gists/${encodeURIComponent(gistId)}`, rawToken);
        } catch (err) {
          if (err.status === 404) {
            gistId = "";
            gistObj = null;
          } else {
            throw err;
          }
        }
      }

      if (!gistId) {
        const list = await githubRequest("https://api.github.com/gists?per_page=100", rawToken);
        const existing = Array.isArray(list) ? list.find((g) => Boolean(g?.files?.[GIST_FILENAME])) : null;
        if (existing) {
          gistId = existing.id;
          gistObj = await githubRequest(`https://api.github.com/gists/${encodeURIComponent(gistId)}`, rawToken);
        }
      }

      let remoteData = null;
      if (gistObj) {
        remoteData = await readGistContent(gistObj, rawToken);
      }

      const merged = mergeDatasets(localData, remoteData, st.deleted_words);

      if (gistId) {
        const updatedGist = await githubRequest(`https://api.github.com/gists/${encodeURIComponent(gistId)}`, rawToken, {
          method: "PATCH",
          body: JSON.stringify({
            description: "DeutschStudio Shared Vocabulary Sync",
            files: {
              [GIST_FILENAME]: {
                content: JSON.stringify(merged, null, 2),
              },
            },
          }),
        });
        gistObj = updatedGist;
      } else {
        const createdGist = await githubRequest("https://api.github.com/gists", rawToken, {
          method: "POST",
          body: JSON.stringify({
            description: "DeutschStudio Shared Vocabulary Sync",
            public: false,
            files: {
              [GIST_FILENAME]: {
                content: JSON.stringify(merged, null, 2),
              },
            },
          }),
        });
        gistId = createdGist.id;
        gistObj = createdGist;
      }

      await applyMergedLocally(merged, apiFn, useStaticBackend, localData.words);

      const syncedAt = nowIso();
      const username = String(gistObj?.owner?.login || st.username || "GitHub");
      writeSyncState({
        token: rawToken,
        gist_id: gistId,
        username,
        last_synced_at: syncedAt,
        deleted_words: merged.deleted_words,
      });

      return {
        ok: true,
        gist_id: gistId,
        username,
        last_synced_at: syncedAt,
        words_count: merged.words.length,
      };
    } finally {
      syncInFlight = false;
      if (pendingResync) {
        pendingResync = false;
        setTimeout(() => {
          syncNow({ apiFn, useStaticBackend, interactive: false })
            .then((res) => {
              if (res?.ok && typeof onAutoDoneCallback === "function") onAutoDoneCallback(res);
            })
            .catch(() => {});
        }, 300);
      }
    }
  }

  function scheduleAutoSync({ apiFn, useStaticBackend = true, onDone = null } = {}) {
    if (!isConnected()) return;
    if (typeof onDone === "function") onAutoDoneCallback = onDone;
    if (syncTimer) clearTimeout(syncTimer);
    syncTimer = setTimeout(async () => {
      syncTimer = null;
      try {
        const res = await syncNow({ apiFn, useStaticBackend, interactive: false });
        if (res?.ok && typeof onAutoDoneCallback === "function") {
          onAutoDoneCallback(res);
        }
      } catch (_) {}
    }, 900);
  }

  function shouldPullOnFocus() {
    const st = readSyncState();
    if (!st.token) return false;
    const elapsed = Date.now() - parseTs(st.last_synced_at);
    return elapsed > 30 * 1000;
  }

  window.DeutschSync = {
    getStatus,
    isConnected,
    recordDeletion,
    disconnect,
    syncNow,
    scheduleAutoSync,
    shouldPullOnFocus,
  };
})();
