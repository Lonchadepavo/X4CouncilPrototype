(() => {
  "use strict";

  const state = {
    config: null,
    roster: { max_active: 4, advisors: [] },
    models: [],
    llmPresets: [],
    sessionsData: { active_id: null, sessions: [] },
    mcp: {},
    mcpLogs: [],
    targetAdvisors: [], // [] = full council; [id] = direct 1x; [id1, id2, ...] = partial sub-council
    reportMode: false,
    liveMode: false,
    deliberateMode: false,
    delibPhase: null,
    activeDelib: null,
    delibStatusEl: null,
    delibModalOpen: false,
    delibModalTab: "live",
    snapshot: null,
    busy: false,
    thinkingAdvisorId: null,
    speakingAdvisorId: null,
    turnStartedAt: 0,
    turnTimerId: null,
    streamingMsgEl: null,
    streamingAdvisor: null,
    streamingText: "",
    streamingTools: [],
    ttsSpeaking: false,
    ttsPaused: false,
    ttsQueue: [], // [{ text, voice, advisorId, advisorName }]
    ttsSessionId: 1,
    ttsAbort: null,
    ttsAudio: null,
    ttsObjectUrl: null,
    ttsPlaySettle: null,
    ttsVolume: 1.0,
    ttsRateOverride: null,
    audioCtx: null,
    audioAnalyser: null,
    audioRafId: null,
    commsFilterNodes: null,
    voiceFilterNodes: null,
    activeVoiceFilter: "none",
    neuralTtsAvailable: false,
    neuralVoices: [],
    localVoices: [],
    kokoroVoices: [],
    localTtsStatus: null,
    campaign: null,
    affiliations: {},
    archetypes: [],
    alertsState: null,
    snapshotDiff: null,
    sttAvailable: false,
    miniHud: false,
    sfxEnabled: localStorage.getItem("x4_sfx_enabled") !== "false",
    glitchAdvisorId: null,
    lastAlertLevel: "nominal",
    missionViewOpen: false,
    mcTab: "objectives",
    mcSelectedGoalId: null,
    mcGoalFormMode: null,
    mcGoalFilter: "open",
    mcGoalSearch: "",
    mcTaskFilterStatus: "pending",
    mcTaskFilterGoal: "all",
    mcTaskFilterSeat: "all",
    mcEditingTaskId: null,
    mcEditingChrId: null,
    mcChrFilterCat: "all",
    cachedSnapshotDetails: null,
    activeView: "council",
    assetsTab: "fleets",
    delibTab: "live",
    alertsTab: "rules",
    reportsFilterCat: "all",
    reportsQuery: "",
    selectedReportSubPath: null,
    reportsList: [],
    fleetPlans: null,
    plannerUiState: {},
    eventSource: null,
  };

  const $ = (id) => document.getElementById(id);

  const els = {
    navBtns: document.querySelectorAll(".nav-btn[data-view]"),
    viewPanes: document.querySelectorAll(".view-pane"),
    topbarViewTitle: $("topbar-view-title"),
    selSessionQuick: $("sel-session-quick"),
    bridgeAlertPill: $("bridge-alert-pill"),
    railTargetCount: $("rail-target-count"),
    railMissionsCount: $("rail-missions-count"),
    railAssetsCount: $("rail-assets-count"),
    railAlertsCount: $("rail-alerts-count"),
    railDelibBadge: $("rail-delib-badge"),
    railReportsCount: $("rail-reports-count"),
    assetsStage: $("assets-stage"),
    alertsStage: $("alerts-stage"),
    delibStage: $("delib-stage"),
    reportsStage: $("reports-stage"),
    btnEditIdentity: $("btn-edit-identity"),
    btnTopbarIdentity: $("btn-topbar-identity"),
    btnSysUploadLogo: $("btn-sys-upload-logo"),
    btnSysResetLogo: $("btn-sys-reset-logo"),
    btnSaveIdentitySys: $("btn-save-identity-sys"),
    sysOrgInput: $("sys-org-input"),
    sysCouncilInput: $("sys-council-input"),
    orgLogoFile: $("org-logo-file"),
    btnRailLogo: $("btn-rail-logo"),
    themeBtns: document.querySelectorAll("[data-set-universe]"),
    commsMain: document.querySelector(".comms-main"),
    missionControlView: $("mission-control-view"),
    btnActiveObjectivePill: $("btn-active-objective-pill"),
    councilCard: $("council-card"),
    councilActiveCount: $("council-active-count"),
    councilGrid: $("council-grid"),
    btnSidebarAllCouncil: $("btn-sidebar-all-council"),
    btnManageCouncil: $("btn-manage-council"),
    btnAddAdvisor: $("btn-add-advisor"),
    agentBadge: $("agent-state-badge"),
    officerStatusText: $("officer-status-text"),
    btnTtsToggle: $("btn-tts-toggle"),
    btnSfxToggle: $("btn-sfx-toggle"),
    btnTtsPause: $("btn-tts-pause"),
    btnTtsSkip: $("btn-tts-skip"),
    btnTtsStop: $("btn-tts-stop"),
    rngTtsVol: $("rng-tts-vol"),
    rngTtsRate: $("rng-tts-rate"),
    lblHudRate: $("lbl-hud-rate"),
    btnFleetInspector: $("btn-fleet-inspector"),
    btnCampaign: $("btn-campaign"),
    btnAlerts: $("btn-alerts"),
    btnMiniHud: $("btn-mini-hud"),
    miniHudStrip: $("mini-hud-strip"),
    miniHudPortraits: $("mini-hud-portraits"),
    miniMcpDot: $("mini-mcp-dot"),
    miniAlertPill: $("mini-alert-pill"),
    btnMiniTts: $("btn-mini-tts"),
    btnMiniSfx: $("btn-mini-sfx"),
    btnExitMiniHud: $("btn-exit-mini-hud"),
    mcpLedDot: $("mcp-led-dot"),
    mcpLedLabel: $("mcp-led-label"),
    valMcpServer: $("val-mcp-server"),
    valX4Link: $("val-x4-link"),
    valX4Tick: $("val-x4-tick"),
    valX4Snapshot: $("val-x4-snapshot"),
    btnMcpStart: $("btn-mcp-start"),
    btnMcpStop: $("btn-mcp-stop"),
    btnMcpToggle: $("btn-mcp-toggle"),
    btnSnapshotRefresh: $("btn-snapshot-refresh"),
    btnUnstickCall: $("btn-unstick-call"),
    btnMcpRefresh: $("btn-mcp-refresh"),
    btnMcpLogs: $("btn-mcp-logs"),
    btnMcpUnstick: $("btn-mcp-unstick"),
    chkAutoMcp: $("chk-auto-mcp"),
    ttsLedDot: $("tts-led-dot"),
    ttsLedLabel: $("tts-led-label"),
    valGpuVram: $("val-gpu-vram"),
    valTtsWorker: $("val-tts-worker"),
    selTtsEngine: $("sel-tts-engine"),
    btnTtsUnload: $("btn-tts-unload"),
    sessionsList: $("sessions-list"),
    btnNewSession: $("btn-new-session"),
    btnCompactConv: $("btn-compact-conv"),
    btnLinkConv: $("btn-link-conv"),
    activeSessionTitle: $("active-session-title"),
    corpEmblem: $("corp-emblem"),
    selUniverse: $("sel-universe"),
    selAlertProfile: $("sel-alert-profile"),
    targetModeBadge: $("target-mode-badge"),
    btnDiffPill: $("btn-diff-pill"),
    diffBanner: $("diff-banner"),
    diffBannerTag: $("diff-banner-tag"),
    diffBannerText: $("diff-banner-text"),
    btnDiffSnooze: $("btn-diff-snooze"),
    btnDiffOpen: $("btn-diff-open"),
    btnDiffDismiss: $("btn-diff-dismiss"),
    lastUsageLabel: $("last-usage-label"),
    btnInternalDelib: $("btn-internal-delib"),
    btnReports: $("btn-reports"),
    btnSettings: $("btn-settings"),
    btnExitApp: $("btn-exit-app"),
    chatFeed: $("chat-feed"),
    btnResetCouncil: $("btn-reset-council"),
    btnDelibMode: $("btn-delib-mode"),
    btnLiveMode: $("btn-live-mode"),
    btnReportMode: $("btn-report-mode"),
    quickPrompts: $("quick-prompts"),
    composerForm: $("composer-form"),
    chatInput: $("chat-input"),
    btnStt: $("btn-stt"),
    btnStopDelib: $("btn-stop-delib"),
    btnCancel: $("btn-cancel"),
    btnSend: $("btn-send"),
    modalBackdrop: $("modal-backdrop"),
    modalCard: document.querySelector(".modal-card"),
    modalTitle: $("modal-title"),
    modalBody: $("modal-body"),
    modalFooter: $("modal-footer"),
    modalClose: $("modal-close"),
    toastStack: $("toast-stack"),
  };

  function toast(msg, durationMs = null) {
    const el = document.createElement("div");
    el.className = "toast";
    el.textContent = msg;
    els.toastStack.appendChild(el);
    const ms = durationMs ?? (/^[⚠ℹ]|Error/i.test(String(msg)) ? 9000 : 3500);
    setTimeout(() => el.remove(), ms);
  }

  async function api(path, options = {}) {
    const res = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
    return data;
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function getActiveAdvisors() {
    const list = (state.roster?.advisors || []).filter((a) => a.active);
    list.sort((a, b) => (a.is_lead ? 0 : 1) - (b.is_lead ? 0 : 1));
    return list.slice(0, state.roster?.max_active || 4);
  }

  function getAdvisorById(id) {
    return (state.roster?.advisors || []).find((a) => a.id === id) || null;
  }

  function renderMarkdown(md) {
    if (!md) return "";
    const codeBlocks = [];
    const text = String(md).replace(/```(\w*)\n([\s\S]*?)```/g, (_, _lang, code) => {
      const idx = codeBlocks.length;
      codeBlocks.push(`<pre><code>${escapeHtml(code.trimEnd())}</code></pre>`);
      return `\u0000CODE${idx}\u0000`;
    });
    const lines = text.split(/\r?\n/);
    const out = [];
    let inUl = false, inOl = false, inTable = false;

    const closeLists = () => {
      if (inUl) { out.push("</ul>"); inUl = false; }
      if (inOl) { out.push("</ol>"); inOl = false; }
      if (inTable) { out.push("</tbody></table>"); inTable = false; }
    };
    const inlineFmt = (s) => {
      let esc = escapeHtml(s);
      esc = esc.replace(/`([^`]+)`/g, "<code>$1</code>");
      esc = esc.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
      esc = esc.replace(/\*([^*]+)\*/g, "<em>$1</em>");
      return esc;
    };

    for (let i = 0; i < lines.length; i++) {
      const trimmed = lines[i].trim();
      const codeMatch = trimmed.match(/^\u0000CODE(\d+)\u0000$/);
      if (codeMatch) { closeLists(); out.push(codeBlocks[Number(codeMatch[1])]); continue; }
      if (!trimmed) { closeLists(); continue; }
      if (trimmed.startsWith("|") && trimmed.endsWith("|")) {
        const cells = trimmed.slice(1, -1).split("|").map((c) => c.trim());
        const nextLine = (lines[i + 1] || "").trim();
        if (!inTable && /^\|[\s:|-]+\|$/.test(nextLine)) {
          closeLists();
          out.push("<table><thead><tr>" + cells.map((c) => `<th>${inlineFmt(c)}</th>`).join("") + "</tr></thead><tbody>");
          inTable = true;
          i++;
          continue;
        }
        if (inTable) { out.push("<tr>" + cells.map((c) => `<td>${inlineFmt(c)}</td>`).join("") + "</tr>"); continue; }
      }
      const hMatch = trimmed.match(/^(#{1,4})\s+(.+)$/);
      if (hMatch) { closeLists(); out.push(`<h${hMatch[1].length}>${inlineFmt(hMatch[2])}</h${hMatch[1].length}>`); continue; }
      if (trimmed.startsWith("> ")) { closeLists(); out.push(`<blockquote>${inlineFmt(trimmed.slice(2))}</blockquote>`); continue; }
      const ulMatch = trimmed.match(/^[-*]\s+(.+)$/);
      if (ulMatch) {
        if (inOl) { out.push("</ol>"); inOl = false; }
        if (inTable) { out.push("</tbody></table>"); inTable = false; }
        if (!inUl) { out.push("<ul>"); inUl = true; }
        out.push(`<li>${inlineFmt(ulMatch[1])}</li>`);
        continue;
      }
      const olMatch = trimmed.match(/^\d+\.\s+(.+)$/);
      if (olMatch) {
        if (inUl) { out.push("</ul>"); inUl = false; }
        if (inTable) { out.push("</tbody></table>"); inTable = false; }
        if (!inOl) { out.push("<ol>"); inOl = true; }
        out.push(`<li>${inlineFmt(olMatch[1])}</li>`);
        continue;
      }
      closeLists();
      out.push(`<p>${inlineFmt(trimmed)}</p>`);
    }
    closeLists();
    return out.join("\n").replace(/\u0000CODE(\d+)\u0000/g, (_, idx) => codeBlocks[Number(idx)]);
  }

  // ---------------- Council Grid & Officer State ----------------
  function normalizeTargetAdvisors() {
    const actives = getActiveAdvisors();
    const activeIds = new Set(actives.map((a) => a.id));
    const cleaned = (Array.isArray(state.targetAdvisors) ? state.targetAdvisors : [])
      .filter((id, idx, arr) => activeIds.has(id) && arr.indexOf(id) === idx);
    state.targetAdvisors = cleaned.length >= actives.length ? [] : cleaned;
    return state.targetAdvisors;
  }

  function getTargetedAdvisors() {
    const actives = getActiveAdvisors();
    const sel = normalizeTargetAdvisors();
    if (!sel.length) return actives;
    const selSet = new Set(sel);
    return actives.filter((a) => selSet.has(a.id));
  }

  function playBridgeSfx(kind = "select") {
    if (!state.sfxEnabled) return;
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      if (!state.audioCtx) state.audioCtx = new AC();
      const ctx = state.audioCtx;
      if (ctx.state === "suspended") ctx.resume().catch(() => {});
      const now = ctx.currentTime;
      const tone = (freq, dur, delay = 0, type = "sine", vol = 0.036) => {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = type;
        osc.frequency.setValueAtTime(freq, now + delay);
        gain.gain.setValueAtTime(0.0001, now + delay);
        gain.gain.exponentialRampToValueAtTime(vol, now + delay + 0.01);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + delay + dur);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start(now + delay);
        osc.stop(now + delay + dur + 0.01);
      };
      if (kind === "nav") { tone(720, 0.048, 0, "triangle", 0.028); }
      else if (kind === "select") { tone(560, 0.042, 0, "sine", 0.028); tone(860, 0.045, 0.04, "sine", 0.025); }
      else if (kind === "tx") { tone(490, 0.05, 0, "sine", 0.034); tone(760, 0.06, 0.05, "sine", 0.032); }
      else if (kind === "alert") { tone(620, 0.09, 0, "sawtooth", 0.024); tone(490, 0.11, 0.11, "sawtooth", 0.024); }
      else if (kind === "snap") { tone(920, 0.04, 0, "sine", 0.028); tone(1180, 0.055, 0.045, "sine", 0.028); }
      else { tone(640, 0.05, 0, "sine", 0.026); }
    } catch (_) {}
  }

  function syncSfxToggleUi() {
    const on = Boolean(state.sfxEnabled);
    if (els.btnSfxToggle) {
      els.btnSfxToggle.setAttribute("aria-pressed", String(on));
      els.btnSfxToggle.textContent = on ? "🔔" : "🔕";
    }
    if (els.btnMiniSfx) {
      els.btnMiniSfx.textContent = on ? "🔔" : "🔕";
    }
  }

  function setMiniHud(enabled) {
    state.miniHud = Boolean(enabled);
    playBridgeSfx("nav");
    if (state.miniHud && state.activeView !== "council") switchView("council");
    document.body.classList.toggle("is-mini-hud", state.miniHud);
    renderMiniHudPortraits();
    if (state.miniHud && els.chatFeed) {
      els.chatFeed.scrollTop = els.chatFeed.scrollHeight;
    }
  }

  function renderMiniHudPortraits() {
    if (!els.miniHudPortraits) return;
    const actives = getActiveAdvisors();
    const sel = normalizeTargetAdvisors();
    const isFull = sel.length === 0;
    const cols = Math.max(1, Math.min(actives.length, 4));
    els.miniHudPortraits.style.gridTemplateColumns = `repeat(${cols}, minmax(0, 1fr))`;
    els.miniHudPortraits.innerHTML = actives
      .map((a) => {
        const targeted = isFull || sel.includes(a.id);
        const thinking = state.busy && state.thinkingAdvisorId === a.id;
        const speaking = state.ttsSpeaking && state.speakingAdvisorId === a.id;
        const glitch = state.glitchAdvisorId === a.id;
        const col = a.color || "#38bdf8";
        return `
          <button type="button"
                  class="mini-portrait-btn ${targeted ? "is-targeted" : ""} ${thinking ? "is-thinking" : ""} ${speaking ? "is-speaking" : ""} ${glitch ? "is-glitching" : ""}"
                  data-mini-adv="${escapeHtml(a.id)}"
                  style="--adv-color:${escapeHtml(col)};border-color:${speaking || targeted ? escapeHtml(col) : "var(--border)"}"
                  title="Clic para seleccionar/filtrar a ${escapeHtml(a.name)}">
            <div class="mini-portrait-wrap">
              <img src="${escapeHtml(a.avatar || "/assets/advisor-avatar.jpg")}" alt="${escapeHtml(a.name)}" class="mini-portrait-img" />
              <div class="avatar-scanlines"></div>
            </div>
            <div class="mini-portrait-meta">
              <div class="mini-portrait-name" style="color:${speaking ? escapeHtml(col) : "var(--text)"}">${escapeHtml(a.name.split(" ")[0])}</div>
              <div class="mini-portrait-tag" style="color:${speaking ? escapeHtml(col) : "var(--text-dim)"}">${speaking ? "TX LIVE" : escapeHtml(a.short_tag || "ASESOR")}</div>
            </div>
            ${speaking || thinking ? '<div class="waveform" style="margin-top:0;height:11px;"><span></span><span></span><span></span></div>' : ""}
          </button>
        `;
      })
      .join("");
    els.miniHudPortraits.querySelectorAll("[data-mini-adv]").forEach((btn) => {
      btn.addEventListener("click", () => toggleTargetAdvisor(btn.dataset.miniAdv));
    });
  }

  function toggleTargetAdvisor(id) {
    playBridgeSfx("select");
    const actives = getActiveAdvisors();
    const cur = normalizeTargetAdvisors();
    if (cur.includes(id)) {
      state.targetAdvisors = cur.filter((x) => x !== id);
    } else {
      const next = [...cur, id];
      state.targetAdvisors = next.length >= actives.length ? [] : next;
    }
    renderCouncilGrid();
  }

  function renderCouncilGrid() {
    const actives = getActiveAdvisors();
    if (els.councilActiveCount) els.councilActiveCount.textContent = String(actives.length);
    if (els.councilGrid) els.councilGrid.classList.toggle("single", actives.length <= 1);

    const sel = normalizeTargetAdvisors();
    const univKey = state.config?.universe === "swi" ? "swi" : "vanilla";

    els.councilGrid.innerHTML = actives
      .map((a) => {
        const targeted = sel.includes(a.id);
        const thinking = state.thinkingAdvisorId === a.id;
        const speaking = state.speakingAdvisorId === a.id && state.ttsSpeaking;
        const glitch = state.glitchAdvisorId === a.id;
        const loreCode = String(a.short_tag || a.name || "ADV").replace(/[^A-Z0-9]/gi, "").slice(0, 5) || "ADV";
        return `
          <div class="advisor-tile ${targeted ? "is-targeted" : ""} ${thinking ? "is-thinking" : ""} ${speaking ? "is-speaking" : ""} ${glitch ? "is-glitching" : ""}"
               data-adv-id="${escapeHtml(a.id)}"
               style="--adv-color:${escapeHtml(a.color || "#38bdf8")}"
               title="Clic para añadir o quitar a ${escapeHtml(a.name)} de la consulta (sin ninguno marcado = toda la mesa)">
            <div class="tile-left">
              <div class="tile-avatar-wrap">
                <img src="${escapeHtml(a.avatar || "/assets/advisor-avatar.jpg")}" alt="${escapeHtml(a.name)}" class="tile-avatar-img" />
                <div class="avatar-scanlines"></div>
              </div>
              <div class="tile-meta">
                <div class="tile-code-row">
                  <span class="tile-tag">${speaking ? `${escapeHtml(a.short_tag || "ASESOR")} // TX` : escapeHtml(a.short_tag || "ASESOR")}</span>
                  <span class="lore-script-row" data-adv-lore="${escapeHtml(loreCode)}"></span>
                </div>
                <span class="tile-name">${escapeHtml(a.name)}</span>
                <span class="tile-sub">${escapeHtml(a.role)}</span>
              </div>
            </div>
            <div class="tile-right">
              <span class="tile-select-badge" aria-hidden="true">${targeted ? "✓" : ""}</span>
              <div class="waveform" data-wave-for="${escapeHtml(a.id)}">
                <span></span><span></span><span></span><span></span><span></span><span></span>
              </div>
            </div>
          </div>
        `;
      })
      .join("");

    if (window.X4Tactical) {
      els.councilGrid.querySelectorAll("[data-adv-lore]").forEach((el) => {
        window.X4Tactical.renderLoreScript(el, el.dataset.advLore || "", univKey, "sm");
      });
    }

    els.councilGrid.querySelectorAll(".advisor-tile").forEach((tile) => {
      tile.addEventListener("click", () => {
        toggleTargetAdvisor(tile.dataset.advId);
      });
    });

    renderTargetState();
    refreshOfficerState();
  }

  function renderTargetState() {
    const actives = getActiveAdvisors();
    const sel = normalizeTargetAdvisors();
    const targeted = getTargetedAdvisors();
    const isFullCouncil = sel.length === 0;
    if (els.railTargetCount) {
      els.railTargetCount.textContent = `${isFullCouncil ? actives.length : targeted.length}/${actives.length}`;
    }
    if (els.btnResetCouncil) {
      els.btnResetCouncil.hidden = isFullCouncil;
    }
    if (els.btnSidebarAllCouncil) {
      els.btnSidebarAllCouncil.hidden = isFullCouncil;
    }

    if (isFullCouncil) {
      els.targetModeBadge.textContent = `MESA COMPLETA (${actives.length})`;
      els.chatInput.placeholder = "Dirige tu consulta al consejo (clic en retratos para elegir 1 o varios, o usa @Nombre)... Enter para enviar";
    } else if (targeted.length === 1) {
      const adv = targeted[0];
      els.targetModeBadge.textContent = `DIRECTO 1x: ${adv ? adv.name.toUpperCase() : ""}`;
      els.chatInput.placeholder = `Consulta directa (1x) para ${adv ? adv.name : ""}... Enter para enviar`;
    } else {
      const shortNames = targeted.map((a) => a.name.split(" ")[0]).join(" + ");
      const fullNames = targeted.map((a) => a.name).join(", ");
      els.targetModeBadge.textContent = `SUBMESA (${targeted.length}): ${shortNames.toUpperCase()}`;
      els.chatInput.placeholder = `Consulta para ${targeted.length} consejeros (${fullNames})... Enter para enviar`;
    }

    if (els.btnDelibMode) {
      const canDelib = targeted.length >= 2;
      els.btnDelibMode.classList.toggle("is-muted", !canDelib);
      els.btnDelibMode.title = canDelib
        ? "Deliberación interna: los consejeros seleccionados debaten en privado antes de enviarte sus respuestas finales"
        : "En consulta directa 1x no hay debate interno; añade otro consejero o vuelve a Toda la Mesa para deliberar";
    }
  }

  function refreshOfficerState() {
    els.councilCard.classList.toggle("is-thinking", state.busy);
    els.councilCard.classList.toggle("is-speaking", !state.busy && state.ttsSpeaking);

    els.councilGrid.querySelectorAll(".advisor-tile").forEach((tile) => {
      const id = tile.dataset.advId;
      tile.classList.toggle("is-thinking", state.busy && state.thinkingAdvisorId === id);
      tile.classList.toggle("is-speaking", state.ttsSpeaking && state.speakingAdvisorId === id);
      tile.classList.toggle("is-glitching", state.glitchAdvisorId === id);
    });
    renderMiniHudPortraits();

    if (state.busy) {
      const adv = getAdvisorById(state.thinkingAdvisorId);
      els.agentBadge.textContent = "DELIBERANDO";
      els.officerStatusText.textContent = adv
        ? `${adv.name} está preparando su informe...`
        : "El consejo está analizando telemetría...";
    } else if (state.ttsSpeaking) {
      const adv = getAdvisorById(state.speakingAdvisorId);
      els.agentBadge.textContent = state.ttsPaused ? "EN PAUSA" : "TRANSMITIENDO";
      els.officerStatusText.textContent = adv ? `Habla ${adv.name}` : "Comunicación de voz en curso...";
    } else if (state.mcp.connected) {
      els.agentBadge.textContent = "ENLACE ACTIVO";
      els.officerStatusText.textContent = "Telemetría en vivo con X4: Foundations operativa";
    } else {
      els.agentBadge.textContent = "EN ESPERA";
      els.officerStatusText.textContent = "Consejo en espera de directivas";
    }

    if (els.btnTtsPause) {
      els.btnTtsPause.disabled = !state.ttsSpeaking;
      els.btnTtsPause.textContent = state.ttsPaused ? "▶" : "⏸";
    }
    if (els.btnTtsSkip) {
      els.btnTtsSkip.disabled = !state.ttsSpeaking;
    }
  }

  // ---------------- Multi-Voice Neural TTS ----------------
  function stripForSpeech(md) {
    let txt = String(md || "")
      .replace(/```[\s\S]*?```/g, " ")
      .replace(/`([^`]+)`/g, "$1")
      .replace(/!\[[^\]]*\]\([^)]*\)/g, " ")
      .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
      .replace(/^#{1,6}\s*/gm, "");

    // Normalize ***bold-italic*** to *italic* and unwrap **bold** so remaining *...* are pure italics
    txt = txt
      .replace(/\*\*\*([^*\n]+)\*\*\*/g, "*$1*")
      .replace(/\*\*([^*\n]+)\*\*/g, "$1");

    // 1. Remove standalone italicized stage-direction lines (*...* or _..._)
    txt = txt
      .replace(/^[ \t]*\*([^*\n]+)\*[ \t]*$/gm, " ")
      .replace(/^[ \t]*_([^_\n]+)_[ \t]*$/gm, " ");

    // 2. Remove inline italicized roleplay/action descriptions while keeping normal short emphasis
    const STAGE_CUE_RE = /\b(?:emite|resuena|proyecta|ajusta|vibra|inclina|mira|suspira|sisea|gruñe|chasquea|parpade\w*|zumb\w*|pulsa|exhala|sonríe|frunce|asiente|observa|teclea|señala|golpea|modula|carraspea|tono|collar|modulador|implante|vocoder|sintetizador|fotorreceptor|óptica|escama|garra|mandíbula|tentáculo)\b/i;
    const filterItalic = (_, inner) => {
      const trimmed = inner.trim();
      const wc = trimmed.split(/\s+/).filter(Boolean).length;
      if (wc >= 4 || STAGE_CUE_RE.test(trimmed)) return " ";
      return trimmed;
    };
    txt = txt
      .replace(/\*([^*\n]+?)\*/g, filterItalic)
      .replace(/_([^_\n]+?)_/g, filterItalic);

    // 3. Remove bracketed/parenthetical stage cues
    txt = txt
      .replace(/\[[^\n\]]{2,90}\]/g, (m) => (STAGE_CUE_RE.test(m) || m.split(/\s+/).length >= 3 ? " " : m))
      .replace(/\(([^)\n]{4,120})\)/g, (m, inner) => (STAGE_CUE_RE.test(inner) ? " " : m));

    // 4. Remove un-italicized third-person hardware/body narration sentences
    txt = txt.replace(
      /(^|[.!?]\s+)(?:El|La|Su|Un|Una|Los|Las)\s+(?:collar|modulador|implante|vocoder|sintetizador|fotorreceptor|óptica|garra|garganta|escama|visor|unidad|droide|armadura)\b[^.!?\n]{4,220}?\b(?:emite|resuena|proyecta|ajusta|vibra|zumb\w*|parpade\w*|inclina|gira|pulsa|modula|sisea|carraspea)\b[^.!?\n]*[.!?]?/gi,
      "$1 "
    );

    return txt
      .replace(/[*_~>|]/g, " ")
      .replace(/\s+([.,;:!?])/g, "$1")
      .replace(/\s+/g, " ")
      .trim();
  }

  function splitIntoChunks(text, maxLen = 250, firstMaxLen = null) {
    const sentences = text.match(/[^.!?;\n]+[.!?;]?/g) || [text];
    const chunks = [];
    let current = "";
    for (const s of sentences) {
      const piece = s.trim();
      if (!piece) continue;
      const cap = (chunks.length === 0 && firstMaxLen) ? firstMaxLen : maxLen;
      if ((current + " " + piece).trim().length > cap && current) {
        chunks.push(current.trim());
        current = piece;
      } else {
        current = (current + " " + piece).trim();
      }
    }
    if (current) chunks.push(current);
    return chunks;
  }

  function getTtsEngine() {
    const cfgEngine = state.config?.tts?.engine;
    if (cfgEngine === "kokoro" || cfgEngine === "xtts") return "kokoro";
    if (cfgEngine === "local") return "local";
    return state.neuralTtsAvailable ? "edge" : "local";
  }

  function refreshLocalVoices() {
    if (!("speechSynthesis" in window)) return;
    const all = window.speechSynthesis.getVoices() || [];
    state.localVoices = [...all].sort((a, b) => {
      const aEs = a.lang.toLowerCase().startsWith("es") ? 0 : 1;
      const bEs = b.lang.toLowerCase().startsWith("es") ? 0 : 1;
      if (aEs !== bEs) return aEs - bEs;
      return a.name.localeCompare(b.name);
    });
  }

  const VOICE_FILTER_OPTIONS = [
    { id: "none", label: "Normal (Humano / Sin filtro)" },
    { id: "split_gravel", label: "Split (Gutural rasposo / Corsario)" },
    { id: "teladi_sibilant", label: "Teladi (Reptiliano sibilante)" },
    { id: "paranid_triad", label: "Paranid (Modulador tridimensional)" },
    { id: "boron_aquatic", label: "Boron (Traductor acuático)" },
    { id: "droid_vocoder", label: "Droide / IA (Vocoder metálico)" },
  ];

  function makeSaturationCurve(drive = 2.0) {
    const n = 256;
    const curve = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const x = (i * 2) / n - 1;
      curve[i] = Math.tanh(x * drive) / Math.tanh(drive);
    }
    return curve;
  }

  async function ensureAudioGraph(audioEl) {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    if (!state.audioCtx) state.audioCtx = new AudioCtx();
    if (state.audioCtx.state === "suspended") {
      try { await state.audioCtx.resume(); } catch (_) {}
    }
    // Never trap <audio> inside a suspended MediaElementSourceNode before autoplay unlock
    if (state.audioCtx.state !== "running" && !audioEl._sourceNode) return;
    if (!state.audioAnalyser) {
      const analyser = state.audioCtx.createAnalyser();
      analyser.fftSize = 64;
      analyser.smoothingTimeConstant = 0.72;
      state.audioAnalyser = analyser;
    }
    if (!audioEl._sourceNode) {
      const ctx = state.audioCtx;
      const src = ctx.createMediaElementSource(audioEl);

      // Stage 1: Optional radio/comms EQ (global comms_fx toggle)
      const commsPre = ctx.createGain();
      const dryGain = ctx.createGain();
      const fxGain = ctx.createGain();
      const hp = ctx.createBiquadFilter();
      hp.type = "highpass";
      hp.frequency.value = 260;
      const lp = ctx.createBiquadFilter();
      lp.type = "lowpass";
      lp.frequency.value = 4400;
      const peak = ctx.createBiquadFilter();
      peak.type = "peaking";
      peak.frequency.value = 1850;
      peak.Q.value = 1.4;
      peak.gain.value = 4.0;

      src.connect(dryGain);
      dryGain.connect(commsPre);
      src.connect(hp);
      hp.connect(lp);
      lp.connect(peak);
      peak.connect(fxGain);
      fxGain.connect(commsPre);

      // Stage 2: Per-advisor alien voice DSP buses
      const buses = {};
      const mkBus = (key) => {
        const g = ctx.createGain();
        g.gain.value = 0.0;
        g.connect(state.audioAnalyser);
        buses[key] = g;
        return g;
      };

      // 1) Normal / human
      const busNone = mkBus("none");
      commsPre.connect(busNone);

      // 2) Split: deep warm chest resonance (sin zumbido AM)
      const busSplit = mkBus("split_gravel");
      const spLow = ctx.createBiquadFilter();
      spLow.type = "lowshelf";
      spLow.frequency.value = 165;
      spLow.gain.value = 6.0;
      const spThroat = ctx.createBiquadFilter();
      spThroat.type = "peaking";
      spThroat.frequency.value = 370;
      spThroat.Q.value = 1.4;
      spThroat.gain.value = 3.5;
      const spSat = ctx.createWaveShaper();
      spSat.curve = makeSaturationCurve(1.65);
      commsPre.connect(spLow);
      spLow.connect(spThroat);
      spThroat.connect(spSat);
      spSat.connect(busSplit);

      // 3) Teladi: crisp high-sibilance lizard resonance + micro-slapback double palate
      const busTeladi = mkBus("teladi_sibilant");
      const telHp = ctx.createBiquadFilter();
      telHp.type = "highpass";
      telHp.frequency.value = 230;
      const telSibil = ctx.createBiquadFilter();
      telSibil.type = "peaking";
      telSibil.frequency.value = 2750;
      telSibil.Q.value = 2.1;
      telSibil.gain.value = 6.5;
      const telDelay = ctx.createDelay(0.05);
      telDelay.delayTime.value = 0.013;
      const telLfo = ctx.createOscillator();
      telLfo.frequency.value = 6.5;
      const telLfoDepth = ctx.createGain();
      telLfoDepth.gain.value = 0.0012;
      telLfo.connect(telLfoDepth);
      telLfoDepth.connect(telDelay.delayTime);
      telLfo.start();
      const telWet = ctx.createGain();
      telWet.gain.value = 0.45;
      const telDry = ctx.createGain();
      telDry.gain.value = 0.78;
      commsPre.connect(telHp);
      telHp.connect(telSibil);
      telSibil.connect(telDry);
      telDry.connect(busTeladi);
      telSibil.connect(telDelay);
      telDelay.connect(telWet);
      telWet.connect(busTeladi);

      // 4) Paranid: limpio coro tridimensional sin zumbido metálico de 72 Hz
      const busParanid = mkBus("paranid_triad");
      const parBody = ctx.createBiquadFilter();
      parBody.type = "peaking";
      parBody.frequency.value = 1150;
      parBody.Q.value = 1.6;
      parBody.gain.value = 4.5;
      const parDry = ctx.createGain();
      parDry.gain.value = 0.72;
      const parD1 = ctx.createDelay(0.06);
      parD1.delayTime.value = 0.013;
      const parD2 = ctx.createDelay(0.06);
      parD2.delayTime.value = 0.025;
      const parLfo = ctx.createOscillator();
      parLfo.frequency.value = 2.0;
      const parLfoD1 = ctx.createGain();
      parLfoD1.gain.value = 0.0012;
      parLfo.connect(parLfoD1);
      parLfoD1.connect(parD1.delayTime);
      parLfoD1.connect(parD2.delayTime);
      parLfo.start();
      const parHarm = ctx.createGain();
      parHarm.gain.value = 0.42;
      commsPre.connect(parBody);
      parBody.connect(parDry);
      parDry.connect(busParanid);
      parBody.connect(parD1);
      parBody.connect(parD2);
      parD1.connect(parHarm);
      parD2.connect(parHarm);
      parHarm.connect(busParanid);

      // 5) Boron: liquid modulated formant + aquatic chamber echo
      const busBoron = mkBus("boron_aquatic");
      const borDry = ctx.createGain();
      borDry.gain.value = 0.65;
      const borBp = ctx.createBiquadFilter();
      borBp.type = "bandpass";
      borBp.frequency.value = 980;
      borBp.Q.value = 1.9;
      const borLfo = ctx.createOscillator();
      borLfo.frequency.value = 4.6;
      const borDepth = ctx.createGain();
      borDepth.gain.value = 420;
      borLfo.connect(borDepth);
      borDepth.connect(borBp.frequency);
      borLfo.start();
      const borWet = ctx.createGain();
      borWet.gain.value = 0.72;
      const borDel = ctx.createDelay(0.1);
      borDel.delayTime.value = 0.032;
      const borFb = ctx.createGain();
      borFb.gain.value = 0.25;
      borBp.connect(borDel);
      borDel.connect(borFb);
      borFb.connect(borDel);
      commsPre.connect(borDry);
      borDry.connect(busBoron);
      commsPre.connect(borBp);
      borBp.connect(borWet);
      borDel.connect(borWet);
      borWet.connect(busBoron);

      // 6) Droid / AI vocoder: metallic comb resonator + tight bandwidth
      const busDroid = mkBus("droid_vocoder");
      const drHp = ctx.createBiquadFilter();
      drHp.type = "highpass";
      drHp.frequency.value = 420;
      const drLp = ctx.createBiquadFilter();
      drLp.type = "lowpass";
      drLp.frequency.value = 3200;
      const drComb = ctx.createDelay(0.05);
      drComb.delayTime.value = 0.0085;
      const drFb = ctx.createGain();
      drFb.gain.value = 0.52;
      drComb.connect(drFb);
      drFb.connect(drComb);
      const drSat = ctx.createWaveShaper();
      drSat.curve = makeSaturationCurve(1.8);
      const drDry = ctx.createGain();
      drDry.gain.value = 0.7;
      const drWet = ctx.createGain();
      drWet.gain.value = 0.48;
      commsPre.connect(drHp);
      drHp.connect(drLp);
      drLp.connect(drSat);
      drSat.connect(drDry);
      drDry.connect(busDroid);
      drSat.connect(drComb);
      drComb.connect(drWet);
      drWet.connect(busDroid);

      state.audioAnalyser.connect(ctx.destination);
      audioEl._sourceNode = src;
      state.commsFilterNodes = { dryGain, fxGain };
      state.voiceFilterNodes = buses;
    }
    applyCommsFxGain();
    applyVoiceFilterGain(state.activeVoiceFilter || "none");
  }

  function applyCommsFxGain() {
    if (!state.commsFilterNodes) return;
    const fxOn = Boolean(state.config?.tts?.comms_fx);
    state.commsFilterNodes.dryGain.gain.value = fxOn ? 0.0 : 1.0;
    state.commsFilterNodes.fxGain.gain.value = fxOn ? 1.15 : 0.0;
  }

  function applyVoiceFilterGain(filterId = "none") {
    const chosen = VOICE_FILTER_OPTIONS.some((o) => o.id === filterId) ? filterId : "none";
    state.activeVoiceFilter = chosen;
    if (!state.voiceFilterNodes) return;
    for (const [key, gainNode] of Object.entries(state.voiceFilterNodes)) {
      gainNode.gain.value = key === chosen ? 1.0 : 0.0;
    }
  }

  function startWaveformLoop() {
    stopWaveformLoop();
    const waveEl = state.speakingAdvisorId
      ? els.councilGrid.querySelector(`[data-wave-for="${CSS.escape(state.speakingAdvisorId)}"]`)
      : null;
    if (!waveEl) return;
    const bars = Array.from(waveEl.querySelectorAll("span"));
    if (!state.audioAnalyser || !bars.length) {
      waveEl.classList.add("is-css-anim");
      return;
    }
    waveEl.classList.remove("is-css-anim");
    const bins = new Uint8Array(state.audioAnalyser.frequencyBinCount);
    const tick = () => {
      if (!state.ttsSpeaking) {
        bars.forEach((b) => (b.style.height = "3px"));
        state.audioRafId = null;
        return;
      }
      state.audioAnalyser.getByteFrequencyData(bins);
      for (let i = 0; i < bars.length; i++) {
        const val = bins[(i * 2) % bins.length] || 0;
        const h = Math.max(3, Math.min(12, Math.round(3 + (val / 255) * 9)));
        bars[i].style.height = `${h}px`;
      }
      state.audioRafId = requestAnimationFrame(tick);
    };
    state.audioRafId = requestAnimationFrame(tick);
  }

  function stopWaveformLoop() {
    if (state.audioRafId) {
      cancelAnimationFrame(state.audioRafId);
      state.audioRafId = null;
    }
    els.councilGrid.querySelectorAll(".waveform").forEach((w) => {
      w.classList.remove("is-css-anim");
      w.querySelectorAll("span").forEach((b) => (b.style.height = "3px"));
    });
  }

  let activeTtsSession = null;

  function stopSpeech() {
    state.ttsSessionId++;
    state.ttsQueue = [];
    state.ttsSpeaking = false;
    state.ttsPaused = false;
    state.speakingAdvisorId = null;
    activeTtsSession = null;
    if (state.ttsAbort) {
      state.ttsAbort.abort();
      state.ttsAbort = null;
    }
    if (state.ttsPlaySettle) {
      const settle = state.ttsPlaySettle;
      state.ttsPlaySettle = null;
      settle();
    }
    if (state.ttsAudio) {
      state.ttsAudio.onplaying = null;
      state.ttsAudio.onended = null;
      state.ttsAudio.onerror = null;
      state.ttsAudio.onabort = null;
      state.ttsAudio.pause();
      state.ttsAudio.removeAttribute("src");
      state.ttsAudio.load();
    }
    if (state.ttsObjectUrl) {
      URL.revokeObjectURL(state.ttsObjectUrl);
      state.ttsObjectUrl = null;
    }
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    stopWaveformLoop();
    refreshOfficerState();
  }

  function renderLocalTtsStatus(tst) {
    state.localTtsStatus = tst || {};
    if (!els.valGpuVram || !els.valTtsWorker) return;

    if (tst?.gpu_available) {
      const freeGb = (Number(tst.gpu_vram_free_mb || 0) / 1024).toFixed(1);
      const totalGb = (Number(tst.gpu_vram_total_mb || 0) / 1024).toFixed(1);
      const minFree = Number(state.config?.tts?.min_free_vram_mb || 650);
      els.valGpuVram.textContent = `${freeGb} / ${totalGb} GB`;
      els.valGpuVram.className = `telemetry-val mono ${Number(tst.gpu_vram_free_mb || 0) >= minFree ? "ok" : "warn"}`;
      els.valGpuVram.title = `${tst.gpu_name || "GPU"} • Uso actual: ${tst.gpu_vram_used_mb} MB / ${tst.gpu_vram_total_mb} MB`;
    } else {
      els.valGpuVram.textContent = "SIN CUDA";
      els.valGpuVram.className = "telemetry-val mono warn";
    }

    const activeEngine = getTtsEngine();
    if (tst?.loading) {
      els.ttsLedDot.className = "led-dot warn";
      els.ttsLedLabel.textContent = "CARGANDO…";
      els.valTtsWorker.textContent = "CARGANDO";
      els.valTtsWorker.className = "telemetry-val mono warn";
    } else if (tst?.loaded) {
      els.ttsLedDot.className = "led-dot ok";
      els.ttsLedLabel.textContent = tst.device === "cuda" ? "ACTIVO GPU" : "ACTIVO CPU";
      const mb = tst.device === "cuda" && tst.vram_allocated_mb
        ? `${tst.vram_allocated_mb} MB VRAM`
        : tst.ram_allocated_mb
          ? `${tst.ram_allocated_mb} MB RAM`
          : (tst.device || "CPU");
      const ttl = tst.idle_seconds_left ? ` • ${tst.idle_seconds_left}s` : "";
      els.valTtsWorker.textContent = `${mb}${ttl}`;
      els.valTtsWorker.className = "telemetry-val mono ok";
    } else if (activeEngine === "edge") {
      els.ttsLedDot.className = "led-dot ok";
      els.ttsLedLabel.textContent = "EDGE + DSP";
      els.valTtsWorker.textContent = "0 MB (ESPAÑA)";
      els.valTtsWorker.className = "telemetry-val mono ok";
    } else if (activeEngine === "local") {
      els.ttsLedDot.className = "led-dot";
      els.ttsLedLabel.textContent = "SISTEMA SAPI";
      els.valTtsWorker.textContent = "0 MB (LOCAL)";
      els.valTtsWorker.className = "telemetry-val mono ok";
    } else if (!tst?.installed) {
      els.ttsLedDot.className = "led-dot warn";
      els.ttsLedLabel.textContent = "NO INSTALADO";
      els.valTtsWorker.textContent = "SIN KOKORO";
      els.valTtsWorker.className = "telemetry-val mono warn";
    } else {
      els.ttsLedDot.className = "led-dot";
      els.ttsLedLabel.textContent = "EN REPOSO";
      els.valTtsWorker.textContent = "0 MB (LIBRE)";
      els.valTtsWorker.className = "telemetry-val mono ok";
    }

    if (els.btnTtsUnload) els.btnTtsUnload.disabled = !tst?.loaded && !tst?.loading;
    if (els.selTtsEngine && state.config?.tts?.engine) {
      els.selTtsEngine.value = getTtsEngine();
    }
  }

  async function fetchNeuralChunk(text, voice, rate, pitch, signal, extra = {}) {
    const res = await fetch("/api/tts/speak", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text,
        voice,
        rate,
        pitch,
        engine: extra.engine || getTtsEngine(),
        local_speaker: extra.localSpeaker || "blend:if_sara=0.70,bf_emma=0.30",
        voice_filter: extra.voiceFilter || "none",
      }),
      signal,
    });
    if (!res.ok) throw new Error(`TTS HTTP ${res.status}`);
    const engineUsed = res.headers.get("X-TTS-Engine-Used") || "edge";
    const notice = res.headers.get("X-TTS-Notice") || "";
    const blob = await res.blob();
    return { blob, engineUsed, notice };
  }

  let squelchNoiseBuffer = null;

  function getSquelchNoiseBuffer(ctx) {
    if (squelchNoiseBuffer && squelchNoiseBuffer.sampleRate === ctx.sampleRate) {
      return squelchNoiseBuffer;
    }
    const len = Math.floor(ctx.sampleRate * 0.28);
    const buf = ctx.createBuffer(1, len, ctx.sampleRate);
    const data = buf.getChannelData(0);
    let b0 = 0;
    let b1 = 0;
    for (let i = 0; i < len; i++) {
      const w = Math.random() * 2 - 1;
      b0 = 0.72 * b0 + w * 0.28;
      b1 = 0.35 * b1 + b0 * 0.65;
      data[i] = Math.max(-1, Math.min(1, w * 0.65 + b1 * 0.55));
    }
    squelchNoiseBuffer = buf;
    return buf;
  }

  function waitTtsDelay(ms, sessionId) {
    if (!ms || ms <= 0) return Promise.resolve(true);
    return new Promise((resolve) => {
      if (sessionId != null && sessionId !== state.ttsSessionId) return resolve(false);
      let done = false;
      let timer = null;
      const settle = (reason) => {
        if (done) return;
        done = true;
        if (timer) clearTimeout(timer);
        if (state.ttsPlaySettle === cancelHandler) state.ttsPlaySettle = null;
        resolve(reason !== "skip" && (sessionId == null || sessionId === state.ttsSessionId));
      };
      const cancelHandler = (reason) => settle(reason);
      state.ttsPlaySettle = cancelHandler;
      timer = setTimeout(() => settle(null), ms);
    });
  }

  async function playCommsSquelch(kind = "open", holdMs = 0, sessionId = null) {
    if (state.config?.tts?.squelch_fx !== false) {
      try {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (AudioCtx) {
          if (!state.audioCtx) state.audioCtx = new AudioCtx();
          const ctx = state.audioCtx;
          if (ctx.state === "suspended") await ctx.resume().catch(() => {});
          const now = ctx.currentTime;
          const dur = kind === "open" ? 0.16 : 0.12;
          const vol = Math.max(0.05, Math.min(0.28, 0.16 * Number(state.ttsVolume ?? 1)));

          // Bandpass RF static burst ("kshhk")
          const src = ctx.createBufferSource();
          src.buffer = getSquelchNoiseBuffer(ctx);
          const hp = ctx.createBiquadFilter();
          hp.type = "highpass";
          hp.frequency.setValueAtTime(620, now);

          const bp = ctx.createBiquadFilter();
          bp.type = "bandpass";
          bp.Q.setValueAtTime(kind === "open" ? 1.8 : 2.2, now);
          if (kind === "open") {
            bp.frequency.setValueAtTime(1450, now);
            bp.frequency.exponentialRampToValueAtTime(2250, now + dur * 0.7);
          } else {
            bp.frequency.setValueAtTime(1950, now);
            bp.frequency.exponentialRampToValueAtTime(980, now + dur);
          }

          const nGain = ctx.createGain();
          nGain.gain.setValueAtTime(0.0001, now);
          nGain.gain.linearRampToValueAtTime(vol, now + 0.008);
          nGain.gain.setValueAtTime(vol * 0.78, now + dur * 0.42);
          nGain.gain.exponentialRampToValueAtTime(0.0001, now + dur);

          src.connect(hp);
          hp.connect(bp);
          bp.connect(nGain);
          nGain.connect(ctx.destination);
          src.start(now);
          src.stop(now + dur + 0.01);

          // Short damped mechanical PTT relay click
          const clickOsc = ctx.createOscillator();
          const clickBp = ctx.createBiquadFilter();
          const clickGain = ctx.createGain();
          clickOsc.type = "triangle";
          clickOsc.frequency.setValueAtTime(kind === "open" ? 280 : 210, now);
          clickOsc.frequency.exponentialRampToValueAtTime(95, now + 0.018);
          clickBp.type = "bandpass";
          clickBp.frequency.setValueAtTime(1150, now);
          clickBp.Q.setValueAtTime(1.4, now);
          clickGain.gain.setValueAtTime(vol * 0.42, now);
          clickGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.022);
          clickOsc.connect(clickBp);
          clickBp.connect(clickGain);
          clickGain.connect(ctx.destination);
          clickOsc.start(now);
          clickOsc.stop(now + 0.025);
        }
      } catch (_) {}
    }
    if (holdMs > 0) {
      return waitTtsDelay(holdMs, sessionId);
    }
    return true;
  }

  function skipCurrentSpeaker() {
    if (!state.ttsSpeaking) return;
    state.ttsPaused = false;
    if (state.ttsAbort) {
      state.ttsAbort.abort();
      state.ttsAbort = null;
    }
    if (state.ttsPlaySettle) {
      const settle = state.ttsPlaySettle;
      state.ttsPlaySettle = null;
      settle("skip");
    }
    if (state.ttsAudio) {
      state.ttsAudio.onplaying = null;
      state.ttsAudio.onended = null;
      state.ttsAudio.onerror = null;
      state.ttsAudio.onabort = null;
      state.ttsAudio.pause();
      state.ttsAudio.removeAttribute("src");
      state.ttsAudio.load();
    }
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  }

  function togglePauseSpeech() {
    if (!state.ttsSpeaking) return;
    state.ttsPaused = !state.ttsPaused;
    if (state.ttsAudio && state.ttsAudio.src) {
      if (state.ttsPaused) state.ttsAudio.pause();
      else state.ttsAudio.play().catch(() => {});
    }
    if ("speechSynthesis" in window) {
      if (state.ttsPaused) window.speechSynthesis.pause();
      else window.speechSynthesis.resume();
    }
    refreshOfficerState();
  }

  function playBlob(blob, sessionId, advisorId, voiceFilter = "none") {
    return new Promise((resolve, reject) => {
      if (sessionId !== state.ttsSessionId) return resolve();
      if (!state.ttsAudio) state.ttsAudio = new Audio();
      const audio = state.ttsAudio;

      // Clear previous listeners and pause before swapping src so stale load events cannot fire early
      audio.onplaying = null;
      audio.onended = null;
      audio.onerror = null;
      audio.onabort = null;
      if (!audio.paused) audio.pause();

      if (state.ttsObjectUrl) {
        URL.revokeObjectURL(state.ttsObjectUrl);
        state.ttsObjectUrl = null;
      }
      const url = URL.createObjectURL(blob);
      state.ttsObjectUrl = url;
      audio.volume = Math.max(0.05, Math.min(1.0, Number(state.ttsVolume ?? 1.0)));
      state.activeVoiceFilter = voiceFilter || "none";

      let settled = false;
      const matchesCurrentSrc = () => audio.currentSrc === url || audio.src === url;
      const finish = (err = null) => {
        if (settled) return;
        settled = true;
        if (state.ttsPlaySettle === cancelWait) state.ttsPlaySettle = null;
        audio.onplaying = null;
        audio.onended = null;
        audio.onerror = null;
        audio.onabort = null;
        if (err === "skip") resolve("skip");
        else if (err && sessionId === state.ttsSessionId) reject(err);
        else resolve();
      };
      const cancelWait = (reason) => finish(reason === "skip" ? "skip" : null);
      state.ttsPlaySettle = cancelWait;

      // Never wire audio.onabort -> finish(): Chromium queues an async "abort" event for the prior
      // src whenever audio.src is reassigned across chunks, which otherwise resolves playBlob() at ~1ms!
      // Intentional stops/skips already invoke state.ttsPlaySettle directly.
      audio.src = url;
      audio.onplaying = () => {
        if (settled || sessionId !== state.ttsSessionId || !matchesCurrentSrc()) return;
        state.ttsSpeaking = true;
        state.speakingAdvisorId = advisorId;
        refreshOfficerState();
        startWaveformLoop();
      };
      audio.onended = () => {
        if (settled || !matchesCurrentSrc()) return;
        finish(null);
      };
      audio.onerror = () => {
        if (settled || !matchesCurrentSrc()) return;
        finish(new Error("Audio playback error"));
      };
      Promise.resolve(ensureAudioGraph(audio))
        .catch(() => {})
        .finally(() => {
          if (settled) return;
          if (sessionId !== state.ttsSessionId) return finish(null);
          applyVoiceFilterGain(state.activeVoiceFilter);
          audio.play().catch((err) => {
            if (settled) return;
            if (sessionId !== state.ttsSessionId) return finish(null);
            finish(err);
          });
        });
    });
  }

  async function processTtsQueue(sessionId) {
    if (sessionId !== state.ttsSessionId || activeTtsSession === sessionId) return;
    activeTtsSession = sessionId;
    try {
      while (state.ttsQueue.length && sessionId === state.ttsSessionId) {
        const item = state.ttsQueue.shift();
        const engine = item.engineOverride || getTtsEngine();
        const maxChunkLen = engine === "kokoro" ? 300 : engine === "edge" ? 260 : 210;
        const firstChunkLen = engine === "kokoro" ? 150 : engine === "edge" ? 160 : 150;
        const chunks = splitIntoChunks(item.cleanText, maxChunkLen, firstChunkLen);
        if (!chunks.length) continue;

        state.speakingAdvisorId = item.advisorId || null;
        state.ttsSpeaking = true;
        refreshOfficerState();

        const rateScale = state.ttsRateOverride ? (Number(state.ttsRateOverride) / 1.05) : 1.0;
        const rate = Math.max(0.75, Math.min(1.5, Number(item.rate ?? state.config?.tts?.rate ?? 1.05) * rateScale));
        const pitch = Number(item.pitch ?? state.config?.tts?.pitch ?? 0.98);

        if (engine === "kokoro" || (engine === "edge" && state.neuralTtsAvailable)) {
          const voice = item.voice || state.config?.tts?.voice_name || "es-ES-XimenaNeural";
          const extra = {
            engine,
            localSpeaker: item.localSpeaker || "ef_dora",
            voiceFilter: item.voiceFilter || "none",
          };
          const controller = new AbortController();
          state.ttsAbort = controller;
          try {
            let shownNotice = false;
            const prefetched = new Map();
            const scheduleChunk = (idx) => {
              if (idx < chunks.length && !prefetched.has(idx)) {
                prefetched.set(idx, fetchNeuralChunk(chunks[idx], voice, rate, pitch, controller.signal, extra));
              }
            };
            const isKokoroCpu = engine === "kokoro" && String(state.localTtsStatus?.device || "").startsWith("cpu");
            const ahead = isKokoroCpu ? 1 : 2;
            if (item._prefetchedChunk0 && item._prefetchedEngine === engine) {
              prefetched.set(0, item._prefetchedChunk0);
            } else {
              scheduleChunk(0);
            }
            for (let k = 1; k <= ahead; k++) scheduleChunk(k);

            const proceedOpen = await playCommsSquelch("open", 1100, sessionId);
            if (!proceedOpen || sessionId !== state.ttsSessionId) continue;

            let skippedTurn = false;
            for (let i = 0; i < chunks.length; i++) {
              if (sessionId !== state.ttsSessionId) break;
              for (let k = 1; k <= ahead; k++) scheduleChunk(i + k);
              // Pre-synthesize first chunk of next queued advisor only on final chunk (avoids saturating queue)
              if (i === chunks.length - 1 && state.ttsQueue.length > 0) {
                const nextItem = state.ttsQueue[0];
                if (!nextItem._prefetchedChunk0) {
                  const nextChunks = splitIntoChunks(nextItem.cleanText, maxChunkLen, firstChunkLen);
                  if (nextChunks.length) {
                    const nextRate = Math.max(0.75, Math.min(1.5, Number(nextItem.rate ?? state.config?.tts?.rate ?? 1.05) * rateScale));
                    const nextPitch = Number(nextItem.pitch ?? state.config?.tts?.pitch ?? 0.98);
                    const nextVoice = nextItem.voice || state.config?.tts?.voice_name || "es-ES-XimenaNeural";
                    const nextExtra = {
                      engine,
                      localSpeaker: nextItem.localSpeaker || "ef_dora",
                      voiceFilter: nextItem.voiceFilter || "none",
                    };
                    nextItem._prefetchedEngine = engine;
                    nextItem._prefetchedChunk0 = fetchNeuralChunk(
                      nextChunks[0], nextVoice, nextRate, nextPitch, controller.signal, nextExtra
                    ).catch(() => null);
                  }
                }
              }

              const chunkRes = await prefetched.get(i);
              if (!chunkRes) throw new Error("Fallo en chunk TTS");
              const { blob, engineUsed, notice } = chunkRes;
              if (sessionId !== state.ttsSessionId) break;
              if (notice && !shownNotice) {
                shownNotice = true;
                toast(`ℹ Respaldo TTS: ${notice}`);
              }
              // Python already applies studio alien DSP when engineUsed is kokoro/xtts/*-dsp
              const webFilter = (
                engineUsed === "kokoro" || engineUsed === "xtts" || String(engineUsed || "").endsWith("-dsp")
              ) ? "none" : (item.voiceFilter || "none");
              const resPlay = await playBlob(blob, sessionId, item.advisorId, webFilter);
              if (resPlay === "skip") { skippedTurn = true; break; }
            }
            if (!skippedTurn && sessionId === state.ttsSessionId) {
              await playCommsSquelch("close", 280, sessionId);
            }
          } catch (err) {
            if (err?.name === "AbortError" || sessionId !== state.ttsSessionId) break;
            if (state.ttsPlaySettle === null && state.ttsSpeaking === false) break;
            toast(`⚠ Error TTS (${err?.message || "fallo de enlace"}) — cambiando a respaldo.`);
            if (engine === "kokoro" && state.neuralTtsAvailable) {
              try {
                const edgeExtra = { ...extra, engine: "edge" };
                for (let i = 0; i < chunks.length; i++) {
                  if (sessionId !== state.ttsSessionId) break;
                  const { blob, engineUsed } = await fetchNeuralChunk(chunks[i], voice, rate, pitch, controller.signal, edgeExtra);
                  const fbFilter = String(engineUsed || "").endsWith("-dsp") ? "none" : (item.voiceFilter || "none");
                  const resFb = await playBlob(blob, sessionId, item.advisorId, fbFilter);
                  if (resFb === "skip") break;
                }
                continue;
              } catch (_) {}
            }
            await speakChunksLocal(chunks, sessionId, item.advisorId, rate, pitch);
          }
        } else {
          const proceedOpen = await playCommsSquelch("open", 1100, sessionId);
          if (!proceedOpen || sessionId !== state.ttsSessionId) continue;
          await speakChunksLocal(chunks, sessionId, item.advisorId, rate, pitch);
          if (sessionId === state.ttsSessionId) {
            await playCommsSquelch("close", 280, sessionId);
          }
        }
      }
    } finally {
      if (activeTtsSession === sessionId) {
        activeTtsSession = null;
        if (sessionId === state.ttsSessionId && !state.ttsQueue.length) {
          state.ttsSpeaking = false;
          state.speakingAdvisorId = null;
          stopWaveformLoop();
          refreshOfficerState();
        }
      }
    }
  }

  function speakChunksLocal(chunks, sessionId, advisorId, rate = 1.05, pitch = 0.98) {
    return new Promise((resolve) => {
      if (!("speechSynthesis" in window)) return resolve();
      let idx = 0;
      let done = false;
      const finish = () => {
        if (done) return;
        done = true;
        if (state.ttsPlaySettle === finish) state.ttsPlaySettle = null;
        resolve();
      };
      state.ttsPlaySettle = finish;
      const next = () => {
        if (done || sessionId !== state.ttsSessionId || idx >= chunks.length) return finish();
        const utter = new SpeechSynthesisUtterance(chunks[idx++]);
        const voice = state.localVoices.find((v) => v.lang.toLowerCase().startsWith("es")) || state.localVoices[0];
        if (voice) utter.voice = voice;
        utter.lang = voice?.lang || "es-ES";
        utter.rate = rate;
        utter.pitch = pitch;
        utter.onstart = () => {
          if (done || sessionId !== state.ttsSessionId) return;
          state.ttsSpeaking = true;
          state.speakingAdvisorId = advisorId;
          refreshOfficerState();
          const w = advisorId && els.councilGrid.querySelector(`[data-wave-for="${CSS.escape(advisorId)}"]`);
          if (w) w.classList.add("is-css-anim");
        };
        utter.onend = next;
        utter.onerror = finish;
        window.speechSynthesis.speak(utter);
      };
      next();
    });
  }

  function enqueueSpeech(rawText, advisor = null, interruptQueue = true, forceSpeak = false) {
    const ttsCfg = state.config?.tts || {};
    if (!forceSpeak && !ttsCfg.enabled) return;
    const cleanText = stripForSpeech(rawText);
    if (!cleanText) return;
    if (interruptQueue) {
      stopSpeech();
    }
    const sid = state.ttsSessionId;
    const rosterAdv = (!advisor?.isPreview && advisor?.id) ? getAdvisorById(advisor.id) : null;
    state.ttsQueue.push({
      cleanText,
      engineOverride: advisor?.engineOverride || null,
      voice: rosterAdv?.voice || advisor?.voice || ttsCfg.voice_name || "es-ES-XimenaNeural",
      localSpeaker: rosterAdv?.local_speaker || advisor?.local_speaker || "blend:if_sara=0.70,bf_emma=0.30",
      voiceFilter: rosterAdv?.voice_filter || advisor?.voice_filter || "none",
      rate: rosterAdv?.rate ?? advisor?.rate ?? ttsCfg.rate ?? 1.05,
      pitch: rosterAdv?.pitch ?? advisor?.pitch ?? ttsCfg.pitch ?? 0.98,
      advisorId: advisor?.id || null,
    });
    processTtsQueue(sid);
  }

  // ---------------- MCP Status ----------------
  function renderMcpStatus(st) {
    state.mcp = st || {};
    const running = Boolean(st?.mcp_running);
    const connected = Boolean(st?.connected);
    const ticking = Boolean(st?.ticking);
    const saveLoaded = Boolean(st?.savegame_loaded);

    els.valMcpServer.textContent = running ? (st.managed ? `ACTIVO (PID ${st.pid})` : "ACTIVO (EXTERNO)") : "DETENIDO";
    els.valMcpServer.className = `telemetry-val mono ${running ? "ok" : "bad"}`;

    els.valX4Link.textContent = connected ? "CONECTADO" : "SIN CONEXIÓN";
    els.valX4Link.className = `telemetry-val mono ${connected ? "ok" : running ? "warn" : "bad"}`;

    if (!connected) { els.valX4Tick.textContent = "—"; els.valX4Tick.className = "telemetry-val mono"; }
    else if (!saveLoaded) { els.valX4Tick.textContent = "SIN PARTIDA"; els.valX4Tick.className = "telemetry-val mono warn"; }
    else if (st.paused) { els.valX4Tick.textContent = "PAUSADO"; els.valX4Tick.className = "telemetry-val mono warn"; }
    else if (!ticking) { els.valX4Tick.textContent = "2º PLANO (STALL)"; els.valX4Tick.className = "telemetry-val mono warn"; }
    else { els.valX4Tick.textContent = "OPERATIVO"; els.valX4Tick.className = "telemetry-val mono ok"; }

    if (running && connected && saveLoaded && ticking) {
      els.mcpLedDot.className = "led-dot ok";
      els.mcpLedLabel.textContent = "TELEMETRÍA OK";
      if (els.miniMcpDot) els.miniMcpDot.className = "led-dot ok";
    } else if (running) {
      els.mcpLedDot.className = "led-dot warn";
      els.mcpLedLabel.textContent = connected ? "ESPERANDO TICK" : "ESPERANDO X4";
      if (els.miniMcpDot) els.miniMcpDot.className = "led-dot warn";
    } else {
      els.mcpLedDot.className = "led-dot bad";
      els.mcpLedLabel.textContent = "OFFLINE";
      if (els.miniMcpDot) els.miniMcpDot.className = "led-dot bad";
    }
    els.btnMcpStart.disabled = running;
    els.btnMcpStop.disabled = false;
    els.btnMcpStop.title = running
      ? (st.managed ? `Detener servidor MCP (PID ${st.pid})` : "Detener instancia externa de MCP en puerto 8766/8765")
      : "Intentar detener cualquier proceso MCP residual en puertos 8766/8765";
    if (els.btnMcpToggle) {
      els.btnMcpToggle.disabled = false;
      els.btnMcpToggle.setAttribute("aria-pressed", running ? "true" : "false");
      els.btnMcpToggle.textContent = running ? "🔌 ON" : "🔌 OFF";
      els.btnMcpToggle.title = running ? "Apagar servidor MCP de X4" : "Encender servidor MCP de X4";
    }
    refreshOfficerState();
    syncTacticalBridge();
  }

  function renderSnapshotStatus(snap) {
    const prevId = state.snapshot?.snapshot_id || null;
    state.snapshot = snap || { has_snapshot: false };
    const nextId = state.snapshot?.snapshot_id || null;
    if (prevId !== nextId) {
      state.cachedSnapshotDetails = null;
      if (state.missionViewOpen) {
        if (state.mcTab === "x4missions") loadX4MissionsForMissionControl(false);
        else renderCampaignHudIndicators();
      }
      if (state.activeView === "assets") {
        loadAndRenderAssets(false);
      }
    }
    if (els.railAssetsCount) {
      if (state.snapshot.has_snapshot) {
        els.railAssetsCount.textContent = `${state.snapshot.ships_count ?? 0}N/${state.snapshot.stations_count ?? 0}E`;
      } else {
        els.railAssetsCount.textContent = "0N/0E";
      }
    }
    if (els.valX4Snapshot) {
      if (!state.snapshot.has_snapshot) {
        els.valX4Snapshot.textContent = "SIN CACHÉ";
        els.valX4Snapshot.className = "telemetry-val mono warn";
        els.valX4Snapshot.title = "Pulsa 📸 Caché o envía una consulta con X4 abierto para capturar un snapshot (0 tokens de IA).";
      } else {
        const ts = Date.parse(state.snapshot.captured_at || "");
        const ageSec = Number.isFinite(ts) ? Math.max(0, Math.round((Date.now() - ts) / 1000)) : null;
        let ageLabel = "OK";
        if (ageSec !== null) {
          if (ageSec < 60) ageLabel = `${ageSec}s`;
          else if (ageSec < 3600) ageLabel = `${Math.floor(ageSec / 60)}m`;
          else ageLabel = `${Math.floor(ageSec / 3600)}h`;
        }
        const ships = state.snapshot.ships_count ?? 0;
        const stations = state.snapshot.stations_count ?? 0;
        els.valX4Snapshot.textContent = `${ageLabel} • ${ships}N/${stations}E`;
        els.valX4Snapshot.className = "telemetry-val mono ok";
        els.valX4Snapshot.title = `Snapshot ${state.snapshot.snapshot_id} (${state.snapshot.captured_at})\nCaja: ${(state.snapshot.player_money || 0).toLocaleString("es-ES")} Cr | ${ships} naves | ${stations} estaciones | ${state.snapshot.missions_count || 0} misiones`;
      }
    }
    syncTacticalBridge();
  }

  function formatCompactCr(delta) {
    const abs = Math.abs(delta);
    const sign = delta >= 0 ? "+" : "-";
    if (abs >= 1e6) return `${sign}${(abs / 1e6).toFixed(1)}M Cr`;
    if (abs >= 1e3) return `${sign}${Math.round(abs / 1e3)}K Cr`;
    return `${sign}${abs} Cr`;
  }

  function renderSnapshotDiff(diff) {
    state.snapshotDiff = diff || null;
    const alerts = Array.isArray(diff?.alerts) ? diff.alerts : [];
    const lines = Array.isArray(diff?.summary_lines) ? diff.summary_lines : [];
    const hasDiff = Boolean(diff?.has_diff || alerts.length);

    if (els.btnDiffPill) {
      els.btnDiffPill.classList.remove("has-changes", "has-alerts");
      if (!hasDiff) {
        els.btnDiffPill.textContent = "📡 Cambios: OK";
        els.btnDiffPill.title = "Detector de cambios en caché X4 (sin variaciones recientes) — Clic para abrir Cambios y Misiones";
      } else {
        const parts = [];
        if (alerts.length) parts.push(`⚠ ${alerts.length} alerta${alerts.length > 1 ? "s" : ""}`);
        if (Math.abs(Number(diff.delta_money || 0)) >= 1000) parts.push(formatCompactCr(Number(diff.delta_money)));
        if (diff.lost_count) parts.push(`-${diff.lost_count} nave${diff.lost_count > 1 ? "s" : ""}`);
        if (diff.added_count) parts.push(`+${diff.added_count} nave${diff.added_count > 1 ? "s" : ""}`);
        if (diff.damaged_count) parts.push(`${diff.damaged_count} dañadas`);
        els.btnDiffPill.textContent = `📡 ${parts.join(" • ") || "Cambios"}`;
        els.btnDiffPill.classList.add(alerts.length ? "has-alerts" : "has-changes");
        els.btnDiffPill.title = `${lines.join("\n") || "Cambios detectados"}\n\nClic para abrir Cambios y Misiones`;
      }
    }

    if (els.diffBanner) {
      const key = JSON.stringify([lines, alerts.map((a) => `${a.title}:${a.message}`)]);
      const dismissed = state.diffDismissedKey && state.diffDismissedKey === key;
      if (!hasDiff || dismissed) {
        els.diffBanner.hidden = true;
      } else {
        els.diffBanner.hidden = false;
        els.diffBanner.dataset.diffKey = key;
        els.diffBanner.classList.toggle("has-alerts", alerts.length > 0);
        if (els.diffBannerTag) {
          els.diffBannerTag.textContent = alerts.length ? `⚠ ${alerts.length} ALERTA` : "📡 CAMBIOS";
        }
        const msg = alerts.length
          ? alerts.slice(0, 2).map((a) => `${a.title}: ${a.message}`).join("  |  ")
          : lines.slice(0, 3).join("  •  ");
        if (els.diffBannerText) els.diffBannerText.textContent = msg;
        state.latestAlertTarget = alerts.length
          ? {
              kind: alerts[0].entity_kind || (alerts[0].rule_id ? "rule" : "topic"),
              target_id: alerts[0].entity_id || alerts[0].rule_id || alerts[0].topic || "alerts",
              target_name: alerts[0].entity_name || alerts[0].title || "Alerta",
              reason: alerts[0].title || "Asumido desde banner",
            }
          : null;
        if (els.btnDiffSnooze) els.btnDiffSnooze.hidden = !state.latestAlertTarget;
      }
    }
    syncTacticalBridge();
  }

  // ---------------- Sessions & Chat ----------------
  function getActiveSession() {
    const id = state.sessionsData.active_id;
    return state.sessionsData.sessions.find((s) => s.id === id) || state.sessionsData.sessions[0] || null;
  }

  function renderSessions() {
    const active = getActiveSession();
    if (els.sessionsList) {
      els.sessionsList.innerHTML = "";
      for (const s of state.sessionsData.sessions) {
        const row = document.createElement("div");
        row.className = `session-item ${active && s.id === active.id ? "active" : ""}`;
        row.innerHTML = `
          <span class="session-name" title="${escapeHtml(s.title)}">${escapeHtml(s.title)}</span>
          <button type="button" class="session-del" title="Eliminar sesión">✕</button>
        `;
        row.addEventListener("click", async (e) => {
          if (e.target.closest(".session-del")) return;
          if (state.busy) { toast("Espera o interrumpe la deliberación actual."); return; }
          const res = await api("/api/sessions/select", { method: "POST", body: JSON.stringify({ session_id: s.id }) });
          state.sessionsData = res.sessions;
          renderSessions();
          renderChat();
        });
        row.querySelector(".session-del").addEventListener("click", async (e) => {
          e.stopPropagation();
          if (state.busy) return;
          const res = await api("/api/sessions/delete", { method: "POST", body: JSON.stringify({ session_id: s.id }) });
          state.sessionsData = res.sessions;
          renderSessions();
          renderChat();
        });
        els.sessionsList.appendChild(row);
      }
    }
    if (els.selSessionQuick) {
      els.selSessionQuick.innerHTML = (state.sessionsData?.sessions || [])
        .map((s) => `<option value="${escapeHtml(s.id)}" ${active && s.id === active.id ? "selected" : ""}>Canal: ${escapeHtml(s.title)}</option>`)
        .join("");
    }
    if (active && els.activeSessionTitle) els.activeSessionTitle.textContent = active.title;
  }

  function createMessageCard(role, content, opts = {}) {
    const { tools = [], isError = false, advisor = null, interrupts = null, responseFormat = "voice" } = opts;
    const card = document.createElement("article");
    card.className = `msg-card ${role}${isError ? " error" : ""}`;
    const advColor = advisor?.color || "#38bdf8";
    if (role === "assistant" && !isError) {
      card.style.setProperty("--msg-accent", advColor);
    }

    const reportPill = responseFormat === "report" ? `<span class="report-badge">📄 INFORME</span>` : "";
    const activeUniverse = state.config?.universe === "swi" ? "swi" : "vanilla";
    const userCallsign = activeUniverse === "swi" ? "COMANDANTE // SWI PROTOTYPE" : "DIRECTOR // X4 COUNCIL";
    const senderHtml =
      role === "user"
        ? `<span class="msg-speaker"><span class="msg-sender">${userCallsign}</span>${reportPill}</span>`
        : `
          ${advisor?.avatar ? `<img src="${escapeHtml(advisor.avatar)}" alt="" class="msg-mini-avatar" />` : ""}
          <span class="msg-sender">${escapeHtml(advisor?.name || "OFICIAL DE INTELIGENCIA")}</span>
          ${advisor?.role ? `<span class="msg-role-pill">${escapeHtml(advisor.role)}</span>` : ""}
          ${reportPill}
          ${interrupts ? `<span class="interrupt-badge">⚡ INTERRUMPE A ${escapeHtml(interrupts)}</span>` : ""}
        `;

    card.innerHTML = `
      <div class="msg-header">
        <div class="msg-speaker">${senderHtml}</div>
        <div class="msg-actions">
          ${role === "assistant" && !isError ? '<button type="button" class="hud-btn hud-btn-xs btn-msg-speak" title="Leer en voz alta">🔊 Leer</button>' : ""}
          ${role === "assistant" && !isError ? '<button type="button" class="hud-btn hud-btn-xs btn-msg-pin" title="Fijar en Bitácora de campaña">📌</button>' : ""}
          ${role === "assistant" && !isError ? '<button type="button" class="hud-btn hud-btn-xs btn-msg-task" title="Añadir puntos a Checklist del Comandante">☑</button>' : ""}
          <button type="button" class="hud-btn hud-btn-xs btn-msg-copy" title="Copiar texto">📋</button>
        </div>
      </div>
      <div class="msg-tools" ${tools.length ? "" : "hidden"}></div>
      <div class="msg-body"></div>
    `;

    renderToolPills(card.querySelector(".msg-tools"), tools);
    card.querySelector(".msg-body").innerHTML = isError ? `<p>${escapeHtml(content)}</p>` : renderMarkdown(content);
    card.dataset.rawText = content;

    card.querySelector(".btn-msg-copy")?.addEventListener("click", () => {
      navigator.clipboard.writeText(card.dataset.rawText || "").then(() => toast("Mensaje copiado"));
    });
    card.querySelector(".btn-msg-speak")?.addEventListener("click", () => {
      enqueueSpeech(card.dataset.rawText || "", advisor, true, true);
    });
    card.querySelector(".btn-msg-pin")?.addEventListener("click", async () => {
      try {
        const snippet = (card.dataset.rawText || "").replace(/\s+/g, " ").trim().slice(0, 360);
        const res = await api("/api/campaign/chronicle/add", {
          method: "POST",
          body: JSON.stringify({ text: snippet, author: advisor?.name || "Consejo" }),
        });
        state.campaign = res.campaign;
        toast("📌 Fijado en Bitácora de campaña.");
      } catch (err) { toast(err.message); }
    });
    card.querySelector(".btn-msg-task")?.addEventListener("click", async () => {
      try {
        const res = await api("/api/campaign/checklist/add", {
          method: "POST",
          body: JSON.stringify({ extract_from: card.dataset.rawText || "", source: advisor?.name || "Consejo" }),
        });
        state.campaign = res.campaign;
        toast("☑ Tareas añadidas a 🎯 Campaña.");
      } catch (err) { toast(err.message); }
    });
    return card;
  }

  function renderToolPills(container, tools) {
    if (!tools || !tools.length) {
      container.hidden = true;
      container.innerHTML = "";
      return;
    }
    container.hidden = false;
    container.innerHTML = tools
      .map((t) => {
        const active = t.state === "ACTIVE";
        const dur = t.duration_seconds ? ` (${t.duration_seconds.toFixed(1)}s)` : "";
        return `<span class="tool-pill ${active ? "active" : ""}">${active ? "⚙" : "✓"} ${escapeHtml(t.display_name || t.tool_name)}${dur}</span>`;
      })
      .join("");
  }

  function renderChat() {
    const active = getActiveSession();
    els.chatFeed.innerHTML = "";
    const msgs = active?.messages || [];
    if (!msgs.length) {
      els.chatFeed.innerHTML = `
        <div class="empty-state">
          <h3>X4 Council Prototype — Mesa Lista</h3>
          <p>Prototipo experimental de consejo estratégico con hasta <strong>4 consejeros</strong> especializados. El portavoz recopila la telemetría de X4 en una lectura compartida y cada especialista interviene con su propia personalidad y voz.</p>
          <p>Haz clic en cualquier retrato para hablarle directamente (consumo 1x) o escribe <code>@Nombre</code>.</p>
        </div>
      `;
      return;
    }
    for (const m of msgs) {
      const adv = m.advisor_id
        ? {
            id: m.advisor_id,
            name: m.advisor_name,
            role: m.advisor_role,
            short_tag: m.advisor_tag,
            color: m.advisor_color,
            avatar: m.advisor_avatar,
            voice: m.advisor_voice,
            local_speaker: m.advisor_local_speaker || getAdvisorById(m.advisor_id)?.local_speaker || "Alma María",
            voice_filter: m.advisor_voice_filter || getAdvisorById(m.advisor_id)?.voice_filter || "none",
            rate: m.advisor_rate,
            pitch: m.advisor_pitch,
          }
        : null;
      els.chatFeed.appendChild(
        createMessageCard(m.role, m.content, {
          tools: m.tools || [],
          advisor: adv,
          interrupts: m.interrupts || null,
          responseFormat: m.meta?.response_format || "voice",
        })
      );
    }
    els.chatFeed.scrollTop = els.chatFeed.scrollHeight;
  }

  function updateProgressPlaceholder() {
    if (!state.streamingMsgEl || state.streamingText) return;
    const elapsed = state.turnStartedAt ? ((Date.now() - state.turnStartedAt) / 1000).toFixed(1) : "0.0";
    const steps = state.streamingTools.length;
    const activeTool = [...state.streamingTools].reverse().find((t) => t.state === "ACTIVE");
    const lastTool = activeTool || state.streamingTools[state.streamingTools.length - 1];
    const who = state.streamingAdvisor?.name || "Consejero";
    const detail = lastTool
      ? `${escapeHtml(who)} • Paso ${steps} (${escapeHtml(lastTool.display_name || lastTool.tool_name)})`
      : `${escapeHtml(who)} • Analizando contexto`;
    state.streamingMsgEl.querySelector(".msg-body").innerHTML =
      `<p class="mono" style="color:var(--text-dim);font-size:12.5px;display:flex;align-items:center;"><span class="waveform inline-wait-wave"><span></span><span></span><span></span><span></span></span><span>${detail} • ${elapsed}s…</span></p>`;
  }

  function stopProgressTimer() {
    if (state.turnTimerId) {
      clearInterval(state.turnTimerId);
      state.turnTimerId = null;
    }
  }

  function updateDelibControls() {
    const inPrivate = Boolean(state.busy && (state.delibPhase === "triage" || state.delibPhase === "internal"));
    if (els.btnStopDelib) els.btnStopDelib.hidden = !inPrivate;
    if (els.btnInternalDelib) {
      els.btnInternalDelib.classList.toggle("delib-btn-live", inPrivate);
    }
    if (els.railDelibBadge) {
      els.railDelibBadge.textContent = inPrivate ? "VIVO" : "HIST";
      els.railDelibBadge.classList.toggle("danger", inPrivate);
    }
  }

  async function stopInternalDeliberation() {
    try {
      await api("/api/chat/stop-deliberation", { method: "POST", body: "{}" });
      toast("Cortando debate interno: recopilando respuesta final...");
    } catch (err) {
      toast(err.message);
    }
  }

  function renderDelibStatusBanner(done = false) {
    if (!state.activeDelib) return;
    if (!state.delibStatusEl || !state.delibStatusEl.isConnected) {
      state.delibStatusEl = document.createElement("div");
      state.delibStatusEl.className = "delib-status-card";
      els.chatFeed.appendChild(state.delibStatusEl);
    }
    const el = state.delibStatusEl;
    const d = state.activeDelib;
    const nTurns = (d.turns || []).length;
    el.classList.toggle("is-done", Boolean(done));
    if (done) {
      const stopTag = d.stopped_early ? " (detenida por Director)" : "";
      el.innerHTML = `
        <span class="mono" style="font-size:11.5px;color:var(--text-dim)">🗣 Mesa interna cerrada${escapeHtml(stopTag)} • ${nTurns} intervención(es) privadas</span>
        <button type="button" class="hud-btn hud-btn-xs" data-delib-act="open">👁 Ver acta interna</button>
      `;
    } else {
      const phaseTxt =
        state.delibPhase === "triage"
          ? "Fase 1: Triaje de la Líder"
          : `Fase 2: Debate privado (Ronda ${d.round || 1}/${d.max_rounds || 2})`;
      const cur = d.streamingTurn ? ` • ${d.streamingTurn.advisor_name} hablando...` : "";
      el.innerHTML = `
        <div style="display:flex;flex-direction:column;gap:2px">
          <strong style="font-size:12px;color:#ddd6fe">🧠 ${escapeHtml(phaseTxt)}${escapeHtml(cur)}</strong>
          <span class="mono" style="font-size:11px;color:var(--text-dim)">Intervenciones privadas: ${nTurns} • En segundo plano (sin TTS)</span>
        </div>
        <div style="display:flex;gap:6px;flex-wrap:wrap">
          <button type="button" class="hud-btn hud-btn-xs" data-delib-act="open">👁 Ver mesa en vivo</button>
          <button type="button" class="hud-btn hud-btn-xs hud-btn-warn" data-delib-act="stop">⏹ Cortar debate y responder</button>
        </div>
      `;
    }
    el.querySelector('[data-delib-act="open"]')?.addEventListener("click", () => {
      openInternalDelibModal("live").catch((err) => toast(err.message));
    });
    el.querySelector('[data-delib-act="stop"]')?.addEventListener("click", () => {
      stopInternalDeliberation();
    });
    els.chatFeed.scrollTop = els.chatFeed.scrollHeight;
  }

  function setBusy(busy) {
    state.busy = busy;
    els.btnSend.disabled = busy;
    els.btnCancel.hidden = !busy;
    if (!busy) {
      state.thinkingAdvisorId = null;
      state.delibPhase = null;
      stopProgressTimer();
    }
    updateDelibControls();
    refreshOfficerState();
  }

  // ---------------- SSE ----------------
  function connectEvents() {
    if (state.eventSource) state.eventSource.close();
    const es = new EventSource("/api/events");
    state.eventSource = es;

    es.addEventListener("hello", (e) => {
      const data = JSON.parse(e.data);
      if (data.mcp) renderMcpStatus(data.mcp);
      if (data.snapshot) renderSnapshotStatus(data.snapshot);
      if (data.snapshot_diff !== undefined) renderSnapshotDiff(data.snapshot_diff);
      if (data.tts_status) renderLocalTtsStatus(data.tts_status);
      if (data.agent) {
        state.thinkingAdvisorId = data.agent.active_advisor_id || null;
        state.delibPhase = data.agent.deliberation_phase || null;
        if (data.agent.active_deliberation) {
          state.activeDelib = { ...data.agent.active_deliberation, streamingTurn: null };
        }
        setBusy(Boolean(data.agent.busy));
      }
    });

    es.addEventListener("snapshot_updated", (e) => {
      const payload = JSON.parse(e.data);
      renderSnapshotStatus(payload);
      if (payload.diff !== undefined) renderSnapshotDiff(payload.diff);
    });
    es.addEventListener("tts_status", (e) => renderLocalTtsStatus(JSON.parse(e.data)));

    es.addEventListener("roster_updated", (e) => {
      state.roster = JSON.parse(e.data);
      renderCouncilGrid();
      if (typeof renderQuickPrompts === "function") renderQuickPrompts();
    });

    es.addEventListener("mcp_status", (e) => renderMcpStatus(JSON.parse(e.data)));

    es.addEventListener("mcp_log", (e) => {
      const { line } = JSON.parse(e.data);
      state.mcpLogs.push(line);
      if (state.mcpLogs.length > 300) state.mcpLogs.shift();
      const box = document.getElementById("modal-mcp-log-box");
      if (box) { box.textContent = state.mcpLogs.join("\n"); box.scrollTop = box.scrollHeight; }
    });

    es.addEventListener("turn_start", (e) => {
      const data = JSON.parse(e.data);
      const empty = els.chatFeed.querySelector(".empty-state");
      if (empty) empty.remove();
      const s = state.sessionsData.sessions.find((x) => x.id === data.session_id);
      if (s && data.user_message) {
        s.messages.push(data.user_message);
        if (s.messages.length === 1) {
          s.title = data.user_message.content.slice(0, 42);
          renderSessions();
        }
      }
      setBusy(true);
    });

    es.addEventListener("advisor_turn_start", (e) => {
      const data = JSON.parse(e.data);
      state.streamingAdvisor = data.advisor;
      state.thinkingAdvisorId = data.advisor?.id || null;
      state.glitchAdvisorId = data.advisor?.id || null;
      state.streamingText = "";
      state.streamingTools = [];
      state.turnStartedAt = Date.now();
      playBridgeSfx("tx");
      const card = createMessageCard("assistant", "", {
        advisor: data.advisor,
        responseFormat: data.response_format || "voice",
      });
      card.classList.add("is-glitching");
      state.streamingMsgEl = card;
      els.chatFeed.appendChild(card);
      updateProgressPlaceholder();
      stopProgressTimer();
      state.turnTimerId = setInterval(updateProgressPlaceholder, 250);
      els.chatFeed.scrollTop = els.chatFeed.scrollHeight;
      refreshOfficerState();
      setTimeout(() => {
        if (state.glitchAdvisorId === (data.advisor?.id || null)) {
          state.glitchAdvisorId = null;
          refreshOfficerState();
        }
      }, 280);
    });

    es.addEventListener("advisor_turn_skipped", () => {
      if (state.streamingMsgEl) {
        state.streamingMsgEl.remove();
        state.streamingMsgEl = null;
      }
      stopProgressTimer();
    });

    es.addEventListener("tool_update", (e) => {
      const { tool } = JSON.parse(e.data);
      const existing = state.streamingTools.find((t) => t.step_index === tool.step_index && tool.step_index != null);
      if (existing) Object.assign(existing, tool);
      else state.streamingTools.push(tool);
      if (state.streamingMsgEl) {
        renderToolPills(state.streamingMsgEl.querySelector(".msg-tools"), state.streamingTools);
        updateProgressPlaceholder();
        els.chatFeed.scrollTop = els.chatFeed.scrollHeight;
      }
    });

    es.addEventListener("text_delta", (e) => {
      const { delta } = JSON.parse(e.data);
      state.streamingText += delta;
      stopProgressTimer();
      if (state.streamingMsgEl) {
        state.streamingMsgEl.dataset.rawText = state.streamingText;
        state.streamingMsgEl.querySelector(".msg-body").innerHTML = renderMarkdown(state.streamingText);
        els.chatFeed.scrollTop = els.chatFeed.scrollHeight;
      }
    });

    es.addEventListener("advisor_turn_done", (e) => {
      const data = JSON.parse(e.data);
      const finalText = data.response || state.streamingText;
      const s = state.sessionsData.sessions.find((x) => x.id === data.session_id);
      if (s && data.message) s.messages.push(data.message);
      if (state.streamingMsgEl) {
        state.streamingMsgEl.dataset.rawText = finalText;
        if (data.interrupts) {
          const spk = state.streamingMsgEl.querySelector(".msg-speaker");
          if (spk && !spk.querySelector(".interrupt-badge")) {
            spk.insertAdjacentHTML("beforeend", `<span class="interrupt-badge">⚡ INTERRUMPE A ${escapeHtml(data.interrupts)}</span>`);
          }
        }
        state.streamingMsgEl.querySelector(".msg-body").innerHTML = renderMarkdown(finalText);
        renderToolPills(state.streamingMsgEl.querySelector(".msg-tools"), data.tools || state.streamingTools);
      }
      state.streamingMsgEl = null;
      stopProgressTimer();

      if (
        (data.response_format || "voice") !== "report" &&
        state.config?.tts?.enabled &&
        state.config?.tts?.auto_speak
      ) {
        // Queue sequentially so multiple advisors speak one after another in order
        enqueueSpeech(finalText, data.advisor, false);
      }
    });

    es.addEventListener("report_saved", (e) => {
      const rep = JSON.parse(e.data);
      toast(`📄 Informe guardado: ${rep.rel_path}`);
    });

    es.addEventListener("campaign_updated", (e) => {
      const data = JSON.parse(e.data);
      if (data.campaign) state.campaign = data.campaign;
      const actions = Array.isArray(data.actions) ? data.actions : [];
      if (actions.length) {
        toast(`🎯 Centro de Misiones (${data.advisor_name || "Consejo"}): ${actions.join(" • ")}`);
      }
      renderCampaignHudIndicators();
      if (state.missionViewOpen) {
        const ae = document.activeElement;
        const isTypingHere = Boolean(
          ae && els.missionControlView?.contains(ae) && ["INPUT", "TEXTAREA", "SELECT"].includes(ae.tagName)
        );
        if (!isTypingHere && !state.mcGoalFormMode && !state.mcEditingTaskId && !state.mcEditingChrId) {
          renderMissionControl();
        }
      }
    });

    es.addEventListener("passive_alerts", (e) => {
      const payload = JSON.parse(e.data);
      if (payload.diff) renderSnapshotDiff(payload.diff);
      const rawAlerts = payload.alerts || [];
      if (!rawAlerts.length || state.config?.passive_alerts === false) return;

      const prioRank = (a) => {
        const p = String(a?.priority || (a?.level === "warn" ? "normal" : "low")).toLowerCase();
        return p === "high" ? 0 : p === "normal" ? 1 : 2;
      };
      const sorted = [...rawAlerts].sort((a, b) => prioRank(a) - prioRank(b));
      const allowInterrupt = state.config?.passive_alerts_interrupt !== false;
      let didInterruptBatch = false;

      for (const al of sorted.slice(0, 4)) {
        const prio = String(al.priority || (al.level === "warn" ? "normal" : "low")).toLowerCase();
        const isPriority = prio === "high";
        const icon = isPriority ? "🚨" : (al.level === "warn" ? "⚠" : "ℹ");
        toast(`${icon} ${al.title}: ${al.message}`);

        const shouldSpeak = al.speak === true || (
          al.speak !== false && Boolean(state.config?.passive_alerts_voice || (isPriority && allowInterrupt))
        );
        const canSpeakNow = !state.busy || (isPriority && allowInterrupt);
        if (shouldSpeak && state.config?.tts?.enabled && canSpeakNow) {
          const adv = getAdvisorById(al.advisor_id) || state.roster?.advisors?.[0];
          const isAudioActive = Boolean(state.ttsSpeaking || state.ttsQueue.length > 0 || activeTtsSession !== null);
          const shouldInterrupt = isPriority && allowInterrupt && !didInterruptBatch && isAudioActive;
          if (shouldInterrupt) didInterruptBatch = true;
          enqueueSpeech(al.message, adv, shouldInterrupt, false);
        }
      }
    });

    es.addEventListener("alerts_updated", (e) => {
      try {
        const data = JSON.parse(e.data);
        if (data.alerts_state) {
          state.alertsState = data.alerts_state;
          renderAlertsButtonBadge();
          if (state.activeView === "alerts") {
            openAlertsModal(state.alertsTab || "rules").catch(() => {});
          }
        }
      } catch {}
    });

    es.addEventListener("identity_updated", (e) => {
      try {
        const data = JSON.parse(e.data);
        if (data.org_identity && state.config) {
          state.config.org_identity = data.org_identity;
          syncTacticalBridge();
        }
      } catch {}
    });

    es.addEventListener("fleet_plans_updated", (e) => {
      try {
        const data = JSON.parse(e.data);
        if (data.fleet_plans) {
          state.fleetPlans = data.fleet_plans;
          if (state.activeView === "assets") loadAndRenderAssets(false);
        }
        if (Array.isArray(data.actions) && data.actions.length) {
          toast(`📋 ${data.advisor_name || "Consejo"}: ${data.actions.join(", ")}`);
        }
      } catch {}
    });

    es.addEventListener("profile_switched", (e) => {
      const data = JSON.parse(e.data);
      if (data.config) state.config = data.config;
      if (data.roster) state.roster = data.roster;
      if (data.sessions) state.sessionsData = data.sessions;
      if (data.campaign) state.campaign = data.campaign;
      if (data.fleet_plans) {
        state.fleetPlans = data.fleet_plans;
        state.plannerUiState = {};
      }
      if (data.alerts_state) {
        state.alertsState = data.alerts_state;
        renderAlertsButtonBadge();
      }
      applyUniverseTheme(data.universe || "vanilla");
      renderCouncilGrid();
      renderTargetState();
      renderSessions();
      renderChat();
      renderSnapshotStatus(data.snapshot || { has_snapshot: false });
      renderSnapshotDiff(data.snapshot_diff || null);
      state.cachedSnapshotDetails = null;
      state.mcSelectedGoalId = null;
      state.mcGoalFormMode = null;
      renderCampaignHudIndicators();
      if (state.missionViewOpen) renderMissionControl();
      if (state.activeView === "assets") loadAndRenderAssets(false);
      refreshReportsBadge().catch(() => {});
      if (state.activeView === "reports") openReportsModal().catch(() => {});
    });

    es.addEventListener("council_done", (e) => {
      const data = JSON.parse(e.data);
      const repNote = data.saved_report ? ` • 📄 ${data.saved_report.rel_path}` : "";
      const tokStr = (data.total_tokens || 0).toLocaleString("es-ES");
      if (els.lastUsageLabel) {
        els.lastUsageLabel.textContent = `${data.elapsed_seconds}s • +${tokStr} tokens turno${repNote}`;
      }
      if (data.saved_report) {
        refreshReportsBadge().catch(() => {});
        if (state.activeView === "reports") openReportsModal(data.saved_report.sub_path).catch(() => {});
      }
      const stances = Array.isArray(data.stances) && data.stances.length
        ? data.stances
        : (Array.isArray(data.consensus?.stances) ? data.consensus.stances : []);
      if (stances.length >= 2) {
        if (window.X4Tactical) {
          const html = window.X4Tactical.buildConsensusBannerHtml(
            data.consensus,
            stances,
            state.config?.universe || "vanilla"
          );
          if (html) {
            const tpl = document.createElement("template");
            tpl.innerHTML = html.trim();
            if (tpl.content.firstElementChild) {
              els.chatFeed.appendChild(tpl.content.firstElementChild);
            }
          }
        } else {
          const card = document.createElement("div");
          card.className = "stance-card";
          card.innerHTML = `<div class="stance-header">⚖ POSTURA DEL CONSEJO</div>`;
          els.chatFeed.appendChild(card);
        }
        els.chatFeed.scrollTop = els.chatFeed.scrollHeight;
      }
      state.streamingMsgEl = null;
      state.lastUsageUpdated = true;
      state.delibPhase = null;
      setBusy(false);
    });

    es.addEventListener("internal_delib_start", (e) => {
      const data = JSON.parse(e.data);
      state.delibPhase = "triage";
      state.activeDelib = {
        id: data.delib_id,
        user_prompt: data.user_prompt || "",
        phase: "triage",
        round: 0,
        max_rounds: data.max_rounds || 2,
        stopped_early: false,
        turns: [],
        streamingTurn: null,
      };
      state.delibStatusEl = null;
      updateDelibControls();
      renderDelibStatusBanner(false);
      refreshLiveDelibModal();
    });

    es.addEventListener("internal_delib_phase", (e) => {
      const data = JSON.parse(e.data);
      state.delibPhase = data.phase || null;
      if (state.activeDelib && state.activeDelib.id === data.delib_id) {
        state.activeDelib.phase = data.phase || state.activeDelib.phase;
        if (data.round != null) state.activeDelib.round = data.round;
        if (data.stopped_early) state.activeDelib.stopped_early = true;
      }
      updateDelibControls();
      renderDelibStatusBanner(data.phase === "final");
      refreshLiveDelibModal();
    });

    es.addEventListener("internal_turn_start", (e) => {
      const data = JSON.parse(e.data);
      if (!state.activeDelib || state.activeDelib.id !== data.delib_id) return;
      state.thinkingAdvisorId = data.advisor?.id || null;
      state.activeDelib.round = data.round ?? state.activeDelib.round;
      state.activeDelib.streamingTurn = {
        turn_id: data.turn_id,
        round: data.round || 0,
        kind: data.kind || "comment",
        advisor_id: data.advisor?.id || "",
        advisor_name: data.advisor?.name || "Consejero",
        advisor_tag: data.advisor?.short_tag || "",
        advisor_color: data.advisor?.color || "#38bdf8",
        text: "",
      };
      renderDelibStatusBanner(false);
      refreshOfficerState();
      refreshLiveDelibModal();
    });

    es.addEventListener("internal_delta", (e) => {
      const data = JSON.parse(e.data);
      if (!state.activeDelib || state.activeDelib.id !== data.delib_id) return;
      if (state.activeDelib.streamingTurn && state.activeDelib.streamingTurn.turn_id === data.turn_id) {
        state.activeDelib.streamingTurn.text += data.delta || "";
        const bodyEl = document.getElementById("delib-streaming-body");
        if (bodyEl) {
          bodyEl.innerHTML = renderMarkdown(state.activeDelib.streamingTurn.text);
          const feed = document.getElementById("delib-live-feed");
          if (feed) feed.scrollTop = feed.scrollHeight;
        }
      }
    });

    es.addEventListener("internal_turn_done", (e) => {
      const data = JSON.parse(e.data);
      if (!state.activeDelib || state.activeDelib.id !== data.delib_id) return;
      state.activeDelib.streamingTurn = null;
      if (data.turn) state.activeDelib.turns.push(data.turn);
      renderDelibStatusBanner(false);
      refreshLiveDelibModal();
    });

    es.addEventListener("internal_turn_skipped", (e) => {
      const data = JSON.parse(e.data);
      if (state.activeDelib && state.activeDelib.id === data.delib_id) {
        state.activeDelib.streamingTurn = null;
        refreshLiveDelibModal();
      }
    });

    es.addEventListener("internal_delib_stopped", (e) => {
      const data = JSON.parse(e.data);
      if (state.activeDelib && state.activeDelib.id === data.delib_id) {
        state.activeDelib.stopped_early = true;
        state.activeDelib.streamingTurn = null;
      }
      renderDelibStatusBanner(true);
      refreshLiveDelibModal();
    });

    es.addEventListener("internal_delib_ready", () => {
      renderDelibStatusBanner(true);
      refreshLiveDelibModal();
    });

    es.addEventListener("turn_cancelled", () => {
      state.streamingMsgEl = null;
      state.delibPhase = null;
      if (state.activeDelib) state.activeDelib.streamingTurn = null;
      setBusy(false);
      toast("Deliberación interrumpida.");
    });

    es.addEventListener("advisor_warning", (e) => {
      const data = JSON.parse(e.data);
      if (state.streamingMsgEl) {
        state.streamingMsgEl.remove();
        state.streamingMsgEl = null;
      }
      stopProgressTimer();
      const who = data.advisor?.name || "Consejero";
      els.chatFeed.appendChild(
        createMessageCard("assistant", `⚠ ${who} no pudo responder en este turno: ${data.error}`, {
          isError: true,
          advisor: data.advisor || null,
        })
      );
      els.chatFeed.scrollTop = els.chatFeed.scrollHeight;
    });

    es.addEventListener("turn_error", (e) => {
      const data = JSON.parse(e.data);
      if (state.activeDelib) {
        state.activeDelib.streamingTurn = null;
        if (state.delibPhase === "triage" || state.delibPhase === "internal") {
          renderDelibStatusBanner(true);
          refreshLiveDelibModal();
        }
      }
      if (state.streamingMsgEl) {
        state.streamingMsgEl.classList.add("error");
        state.streamingMsgEl.querySelector(".msg-body").innerHTML = `<p>Error: ${escapeHtml(data.error)}</p>`;
      } else {
        els.chatFeed.appendChild(createMessageCard("assistant", `Error: ${data.error}`, { isError: true }));
      }
      state.streamingMsgEl = null;
      state.delibPhase = null;
      setBusy(false);
    });
  }

  // ---------------- Modals ----------------
  function openModal(title, bodyHtml, footerButtons = [], opts = {}) {
    els.modalTitle.textContent = title;
    els.modalBody.innerHTML = bodyHtml;
    els.modalFooter.innerHTML = "";
    if (els.modalCard) {
      els.modalCard.classList.toggle("modal-wide", Boolean(opts.wide));
    }
    for (const btn of footerButtons) {
      const b = document.createElement("button");
      b.type = "button";
      b.className = `hud-btn ${btn.cls || ""}`;
      b.textContent = btn.label;
      b.addEventListener("click", btn.onClick);
      els.modalFooter.appendChild(b);
    }
    els.modalBackdrop.hidden = false;
  }

  function closeModal() {
    els.modalBackdrop.hidden = true;
    state.delibModalOpen = false;
    if (els.modalCard) els.modalCard.classList.remove("modal-wide");
  }

  function renderAlertsButtonBadge() {
    const sys = state.alertsState?.system_rules || {};
    if (els.selAlertProfile) {
      const p = String(sys.sensitivity_profile || "balanced");
      if (["flight", "balanced", "management"].includes(p)) {
        els.selAlertProfile.value = p;
      }
    }
    if (els.btnAlerts) {
      const rules = state.alertsState?.custom_rules || [];
      const activeCount = rules.filter((r) => r.enabled !== false).length;
      const snoozedCount = (state.alertsState?.snoozed || []).length;
      els.btnAlerts.title = `Sensor de Amenazas • ${activeCount} reglas activas • ${snoozedCount} silenciadas`;
    }
    syncTacticalBridge();
  }

  function triggerDownloadJson(filename, obj) {
    const blob = new Blob([JSON.stringify(obj, null, 2)], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  async function readImageFileAsDataUrl(file) {
    if (!file) return "";
    if (file.size > 2_400_000) throw new Error("La imagen supera el límite de 2.4 MB.");
    return new Promise((resolve, reject) => {
      const fr = new FileReader();
      fr.onload = () => resolve(String(fr.result || ""));
      fr.onerror = () => reject(new Error("No se pudo leer la imagen."));
      fr.readAsDataURL(file);
    });
  }

  async function exportAdvisorPackage(id) {
    const res = await api(`/api/advisors/export?id=${encodeURIComponent(id)}`);
    const pkg = res.advisor || {};
    const slug = String(pkg.id_hint || pkg.name || id).toLowerCase().replace(/[^a-z0-9_-]+/g, "-");
    triggerDownloadJson(`${slug}.advisor.json`, pkg);
    toast(`📤 Exportado: ${pkg.name || id}`);
  }

  function openManageCouncilModal() {
    const advisors = state.roster?.advisors || [];
    const activeCount = advisors.filter((a) => a.active).length;
    const rowsHtml = advisors
      .map(
        (a) => `
        <div class="roster-row">
          <img src="${escapeHtml(a.avatar || "/assets/advisor-avatar.jpg")}" alt="" />
          <div>
            <div style="font-weight:700;color:${escapeHtml(a.color)}">${escapeHtml(a.name)} <span class="mono" style="font-size:10px;color:var(--text-dim)">[${escapeHtml(a.short_tag)}]</span>${a.is_lead ? ' <span class="mono" style="font-size:10px;color:#38bdf8">★ LÍDER</span>' : ""}</div>
            <div style="font-size:12px;color:var(--text-dim)">${escapeHtml(a.role)} • ${escapeHtml(a.model || state.config?.default_model || "global")} • ${escapeHtml(a.voice)}</div>
            <div class="mono" style="font-size:10.5px;color:var(--text-muted)">${escapeHtml(a.personality_file)}</div>
          </div>
          <div class="inline-actions">
            <button type="button" class="hud-btn hud-btn-xs ${a.active ? "hud-btn-primary" : ""}" data-act="toggle" data-id="${escapeHtml(a.id)}" data-next="${!a.active}">
              ${a.active ? "Activo ✓" : "Activar"}
            </button>
            <button type="button" class="hud-btn hud-btn-xs" data-act="edit" data-id="${escapeHtml(a.id)}">📝 Editar</button>
            <button type="button" class="hud-btn hud-btn-xs" data-act="export" data-id="${escapeHtml(a.id)}" title="Exportar JSON portable">📤</button>
            <button type="button" class="hud-btn hud-btn-xs hud-btn-danger" data-act="delete" data-id="${escapeHtml(a.id)}" title="Eliminar consejero">✕</button>
          </div>
        </div>
      `
      )
      .join("");

    openModal(
      `GESTIÓN DEL CONSEJO (${activeCount}/${state.roster.max_active || 4} ACTIVOS)`,
      `<p style="margin:0;color:var(--text-dim);font-size:12.5px">Crea, importa (.json / .md), exporta o elimina consejeros a placer (hasta 4 activos simultáneos).</p>${rowsHtml}`,
      [
        { label: "📥 Importar consejero", onClick: () => openImportAdvisorModal() },
        { label: "+ Añadir consejero", cls: "hud-btn-primary", onClick: () => openCreateAdvisorModal() },
        { label: "Cerrar", onClick: closeModal },
      ]
    );

    els.modalBody.querySelectorAll("button[data-act]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = btn.dataset.id;
        const act = btn.dataset.act;
        try {
          if (act === "toggle") {
            const res = await api("/api/advisors/toggle", {
              method: "POST",
              body: JSON.stringify({ id, active: btn.dataset.next === "true" }),
            });
            state.roster = res.roster;
            renderCouncilGrid();
            renderQuickPrompts();
            openManageCouncilModal();
          } else if (act === "edit") {
            await openEditAdvisorModal(id);
          } else if (act === "export") {
            await exportAdvisorPackage(id);
          } else if (act === "delete") {
            const res = await api("/api/advisors/delete", {
              method: "POST",
              body: JSON.stringify({ id }),
            });
            state.roster = res.roster;
            state.targetAdvisors = state.targetAdvisors.filter((tid) => tid !== id);
            renderCouncilGrid();
            renderTargetState();
            renderQuickPrompts();
            openManageCouncilModal();
          }
        } catch (err) {
          toast(err.message);
        }
      });
    });
  }

  function buildPortraitSelectOptions(currentAvatar) {
    const builtIns = [
      ["/assets/swi-intel.jpg", "SWI Chiss Inteligencia (Cian)"],
      ["/assets/swi-war.jpg", "SWI Trandoshan Guerra (Ámbar)"],
      ["/assets/swi-trade.jpg", "SWI Falleen Comercio (Esmeralda)"],
      ["/assets/swi-rd.jpg", "SWI Droide Táctico I+D (Carmesí)"],
      ["/assets/advisor-avatar.jpg", "X4 Inteligencia (Cian)"],
      ["/assets/advisor-war.jpg", "X4 Split Guerra (Ámbar)"],
      ["/assets/advisor-trade.jpg", "X4 Teladi Comercio (Esmeralda)"],
      ["/assets/advisor-rd.jpg", "X4 Paranid I+D (Violeta)"],
    ];
    const hasCustom = currentAvatar && !builtIns.some(([u]) => u === currentAvatar);
    return [
      ...(hasCustom ? [`<option value="${escapeHtml(currentAvatar)}" selected>🖼 Imagen personalizada actual</option>`] : []),
      `<optgroup label="Star Wars Interworlds">${builtIns.slice(0, 4).map(([u, l]) => `<option value="${u}" ${currentAvatar === u ? "selected" : ""}>${l}</option>`).join("")}</optgroup>`,
      `<optgroup label="X4 Vanilla">${builtIns.slice(4).map(([u, l]) => `<option value="${u}" ${currentAvatar === u ? "selected" : ""}>${l}</option>`).join("")}</optgroup>`,
    ].join("");
  }

  async function openEditAdvisorModal(id) {
    const adv = getAdvisorById(id);
    if (!adv) return;
    const pRes = await api(`/api/advisors/personality?id=${encodeURIComponent(id)}`);
    const voiceOpts = (state.neuralVoices || [])
      .map((v) => `<option value="${escapeHtml(v.id)}" ${v.id === adv.voice ? "selected" : ""}>${escapeHtml(v.name)}</option>`)
      .join("");
    const modelDatalist = (state.models || [])
      .map((m) => `<option value="${escapeHtml(m.id)}">${escapeHtml(m.label)}</option>`)
      .join("");
    const defModel = state.config?.default_model || "llama3.1:8b";

    const advRate = adv.rate ?? 1.05;
    const advPitch = adv.pitch ?? 0.98;
    const advFilter = adv.voice_filter || "none";
    const filterOpts = VOICE_FILTER_OPTIONS
      .map((o) => `<option value="${o.id}" ${o.id === advFilter ? "selected" : ""}>${escapeHtml(o.label)}</option>`)
      .join("");
    const localSp = adv.local_speaker || "blend:if_sara=0.70,bf_emma=0.30";
    const localSpOpts = (state.kokoroVoices || [])
      .map((v) => `<option value="${escapeHtml(v.id)}" ${v.id === localSp ? "selected" : ""}>${escapeHtml(v.name)}</option>`)
      .join("");
    let uploadedAvatarData = "";

    openModal(
      `EDITAR CONSEJERO — ${adv.name.toUpperCase()}`,
      `
        <div class="slider-grid">
          <div class="field-row"><label>Nombre</label><input id="ed-name" class="hud-input" value="${escapeHtml(adv.name)}" /></div>
          <div class="field-row"><label>Especialidad</label><input id="ed-role" class="hud-input" value="${escapeHtml(adv.role)}" /></div>
        </div>
        <div class="slider-grid">
          <div class="field-row"><label>Etiqueta</label><input id="ed-tag" class="hud-input mono" value="${escapeHtml(adv.short_tag)}" /></div>
          <div class="field-row"><label>Color</label><input id="ed-color" type="color" class="hud-input" style="height:34px;padding:2px" value="${escapeHtml(adv.color)}" /></div>
        </div>
        <div class="slider-grid" style="align-items:end">
          <div class="field-row">
            <label>Retrato preset</label>
            <select id="ed-avatar" class="hud-select">${buildPortraitSelectOptions(adv.avatar)}</select>
          </div>
          <div class="field-row">
            <label>Subir imagen propia (opcional)</label>
            <div style="display:flex;align-items:center;gap:8px">
              <img id="ed-avatar-preview" src="${escapeHtml(adv.avatar || "/assets/advisor-avatar.jpg")}" alt="" style="width:34px;height:34px;border-radius:6px;object-fit:cover;border:1px solid var(--border)" />
              <input id="ed-avatar-file" type="file" accept="image/*" class="hud-input" style="padding:4px;font-size:11.5px" />
            </div>
          </div>
        </div>
        <div class="slider-grid">
          <div class="field-row"><label>Modelo (vacío = ${escapeHtml(defModel)})</label><input id="ed-model" list="dl-ed-models" class="hud-input mono" placeholder="Heredar (${escapeHtml(defModel)})" value="${escapeHtml(adv.model || "")}" /><datalist id="dl-ed-models">${modelDatalist}</datalist></div>
          <div class="field-row"><label>Voz española (Edge Neural)</label><select id="ed-voice" class="hud-select">${voiceOpts}</select></div>
        </div>
        <div class="slider-grid">
          <div class="field-row"><label>Voz offline (Kokoro)</label><select id="ed-local-speaker" class="hud-select">${localSpOpts}</select></div>
          <div class="field-row"><label>Filtro alienígena / DSP</label><select id="ed-voice-filter" class="hud-select">${filterOpts}</select></div>
        </div>
        <div class="slider-grid" style="align-items:end">
          <div class="field-row">
            <label for="ed-rate">Velocidad <span id="lbl-ed-rate" class="mono">${Number(advRate).toFixed(2)}x</span></label>
            <input type="range" id="ed-rate" min="0.75" max="1.5" step="0.05" value="${advRate}" />
          </div>
          <div class="field-row">
            <label for="ed-pitch">Tono (solo Edge/SAPI) <span id="lbl-ed-pitch" class="mono">${Number(advPitch).toFixed(2)}</span></label>
            <input type="range" id="ed-pitch" min="0.75" max="1.25" step="0.02" value="${advPitch}" />
          </div>
        </div>
        <div class="slider-grid" style="align-items:end">
          <div class="field-row">
            <label for="ed-test-engine">Comparar motor en prueba</label>
            <select id="ed-test-engine" class="hud-select">
              <option value="">Motor activo (${getTtsEngine().toUpperCase()})</option>
              <option value="edge">☁ Edge Neural (ES España + DSP)</option>
              <option value="kokoro">⚡ Kokoro Offline (GPU/CPU)</option>
            </select>
          </div>
          <div class="field-row">
            <label for="ed-test-phrase">Frase de prueba</label>
            <select id="ed-test-phrase" class="hud-select">
              <option value="default">Presentación del consejero</option>
              <option value="combat">Alerta de combate y escolta</option>
              <option value="trade">Informe económico y rutas</option>
            </select>
          </div>
        </div>
        <div class="inline-actions">
          <button type="button" class="hud-btn hud-btn-sm" id="btn-ed-test-voice">🔊 Probar esta voz</button>
          <button type="button" class="hud-btn hud-btn-sm hud-btn-warn" id="btn-ed-stop-voice">⏹ Silenciar</button>
        </div>
        <label class="checkbox-row">
          <input type="checkbox" id="ed-lead" ${adv.is_lead ? "checked" : ""} />
          <span>Portavoz líder (coordina el triaje y el dossier compartido)</span>
        </label>
        <div class="field-row">
          <label for="ed-speech-style">Cadencia / estilo de habla del personaje (opcional)</label>
          <input id="ed-speech-style" class="hud-input" placeholder="ej. Frases cortas, habla en tercera persona, tono aristocrático..." value="${escapeHtml(adv.speech_style || "")}" />
        </div>
        <div class="field-row">
          <label>Archivo de personalidad (${escapeHtml(adv.personality_file)})</label>
          <textarea id="ed-personality" class="hud-textarea">${escapeHtml(pRes.content || "")}</textarea>
        </div>
      `,
      [
        { label: "Volver", onClick: openManageCouncilModal },
        { label: "📤 Exportar (.json)", onClick: () => exportAdvisorPackage(id).catch((e) => toast(e.message)) },
        {
          label: "Guardar cambios",
          cls: "hud-btn-primary",
          onClick: async () => {
            const payload = {
              id,
              name: $("ed-name").value.trim(),
              role: $("ed-role").value.trim(),
              short_tag: $("ed-tag").value.trim(),
              color: $("ed-color").value,
              avatar: $("ed-avatar").value,
              model: $("ed-model").value,
              voice: $("ed-voice").value,
              local_speaker: $("ed-local-speaker").value,
              voice_filter: $("ed-voice-filter").value,
              rate: Number($("ed-rate").value),
              pitch: Number($("ed-pitch").value),
              is_lead: $("ed-lead").checked,
              speech_style: $("ed-speech-style").value.trim(),
              personality_text: $("ed-personality").value,
            };
            if (uploadedAvatarData) payload.avatar_data = uploadedAvatarData;
            const res = await api("/api/advisors/update", {
              method: "POST",
              body: JSON.stringify(payload),
            });
            state.roster = res.roster;
            renderCouncilGrid();
            renderQuickPrompts();
            openManageCouncilModal();
            toast("Consejero actualizado.");
          },
        },
      ]
    );

    $("ed-avatar")?.addEventListener("change", () => {
      uploadedAvatarData = "";
      $("ed-avatar-preview").src = $("ed-avatar").value;
    });
    $("ed-avatar-file")?.addEventListener("change", async (ev) => {
      try {
        const f = ev.target.files?.[0];
        if (!f) return;
        uploadedAvatarData = await readImageFileAsDataUrl(f);
        $("ed-avatar-preview").src = uploadedAvatarData;
      } catch (err) { toast(err.message); }
    });
    $("ed-rate").addEventListener("input", () => { $("lbl-ed-rate").textContent = `${Number($("ed-rate").value).toFixed(2)}x`; });
    $("ed-pitch").addEventListener("input", () => { $("lbl-ed-pitch").textContent = Number($("ed-pitch").value).toFixed(2); });
    $("btn-ed-test-voice").addEventListener("click", () => {
      const nm = $("ed-name").value.trim() || adv.name;
      const rl = $("ed-role").value.trim() || adv.role;
      const kind = $("ed-test-phrase").value;
      const sampleText = kind === "combat"
        ? `Atención, Director: contacto hostil sin escolta en la puerta norte. Recomiendo desplegar corbetas de inmediato.`
        : kind === "trade"
          ? `Señor Director, expansión de rutas comerciales lista; podemos invertir doce millones de créditos en este ciclo.`
          : `Aquí ${nm}, ${rl}. Enlace de voz calibrado, Director.`;
      const engOv = $("ed-test-engine").value || null;
      enqueueSpeech(
        sampleText,
        {
          id,
          isPreview: true,
          engineOverride: engOv,
          voice: $("ed-voice").value,
          local_speaker: $("ed-local-speaker").value,
          voice_filter: $("ed-voice-filter").value,
          rate: Number($("ed-rate").value),
          pitch: Number($("ed-pitch").value),
        },
        true,
        true
      );
    });
    $("btn-ed-stop-voice").addEventListener("click", stopSpeech);
  }

  function openCreateAdvisorModal() {
    const voiceOpts = (state.neuralVoices || [])
      .map((v) => `<option value="${escapeHtml(v.id)}">${escapeHtml(v.name)}</option>`)
      .join("");
    const modelDatalist = (state.models || [])
      .map((m) => `<option value="${escapeHtml(m.id)}">${escapeHtml(m.label)}</option>`)
      .join("");
    const defModel = state.config?.default_model || "llama3.1:8b";

    const filterOpts = VOICE_FILTER_OPTIONS
      .map((o) => `<option value="${o.id}">${escapeHtml(o.label)}</option>`)
      .join("");
    const localSpOpts = (state.kokoroVoices || [])
      .map((v) => `<option value="${escapeHtml(v.id)}">${escapeHtml(v.name)}</option>`)
      .join("");
    const archOpts = [
      `<option value="">— Personalizado desde cero —</option>`,
      ...(state.archetypes || []).map((a) => `<option value="${escapeHtml(a.id)}">${escapeHtml(a.label)}</option>`),
    ].join("");

    const isSwi = state.config?.universe === "swi";
    const defAvatar = isSwi ? "/assets/swi-intel.jpg" : "/assets/advisor-avatar.jpg";
    let uploadedAvatarData = "";

    openModal(
      "AÑADIR NUEVO CONSEJERO",
      `
        <div class="field-row">
          <label for="new-archetype">Plantilla rápida de arquetipo / especie (opcional)</label>
          <select id="new-archetype" class="hud-select">${archOpts}</select>
        </div>
        <div class="slider-grid">
          <div class="field-row"><label>Nombre</label><input id="new-name" class="hud-input" placeholder="ej. Nulu-Po / TX-11" /></div>
          <div class="field-row"><label>Especialidad</label><input id="new-role" class="hud-input" placeholder="ej. Ciencia Boron / Logística Imperial" /></div>
        </div>
        <div class="slider-grid">
          <div class="field-row"><label>Etiqueta corta</label><input id="new-tag" class="hud-input mono" placeholder="ej. CIENCIA" /></div>
          <div class="field-row"><label>Color</label><input id="new-color" type="color" class="hud-input" style="height:34px;padding:2px" value="#38bdf8" /></div>
        </div>
        <div class="slider-grid" style="align-items:end">
          <div class="field-row"><label>Retrato preset</label>
            <select id="new-avatar" class="hud-select">${buildPortraitSelectOptions(defAvatar)}</select>
          </div>
          <div class="field-row"><label>O subir imagen propia</label>
            <div style="display:flex;align-items:center;gap:8px">
              <img id="new-avatar-preview" src="${defAvatar}" alt="" style="width:34px;height:34px;border-radius:6px;object-fit:cover;border:1px solid var(--border)" />
              <input id="new-avatar-file" type="file" accept="image/*" class="hud-input" style="padding:4px;font-size:11.5px" />
            </div>
          </div>
        </div>
        <div class="slider-grid">
          <div class="field-row"><label>Modelo (vacío = ${escapeHtml(defModel)})</label><input id="new-model" list="dl-new-models" class="hud-input mono" placeholder="Heredar (${escapeHtml(defModel)})" value="" /><datalist id="dl-new-models">${modelDatalist}</datalist></div>
          <div class="field-row"><label>Voz española (Edge Neural)</label><select id="new-voice" class="hud-select">${voiceOpts}</select></div>
        </div>
        <div class="slider-grid">
          <div class="field-row"><label>Voz offline (Kokoro)</label><select id="new-local-speaker" class="hud-select">${localSpOpts}</select></div>
          <div class="field-row"><label>Filtro alienígena / DSP</label><select id="new-voice-filter" class="hud-select">${filterOpts}</select></div>
        </div>
        <div class="slider-grid">
          <div class="field-row">
            <label for="new-rate">Velocidad <span id="lbl-new-rate" class="mono">1.05x</span></label>
            <input type="range" id="new-rate" min="0.75" max="1.5" step="0.05" value="1.05" />
          </div>
          <div class="field-row">
            <label for="new-pitch">Tono (solo Edge/SAPI) <span id="lbl-new-pitch" class="mono">0.98</span></label>
            <input type="range" id="new-pitch" min="0.75" max="1.25" step="0.02" value="0.98" />
          </div>
        </div>
        <div class="inline-actions">
          <button type="button" class="hud-btn hud-btn-sm" id="btn-new-test-voice">🔊 Probar esta voz</button>
          <label class="checkbox-row" style="margin:0"><input type="checkbox" id="new-lead" /><span>Nombrar Portavoz Líder</span></label>
        </div>
        <div class="field-row">
          <label for="new-speech-style">Cadencia / estilo de habla (opcional)</label>
          <input id="new-speech-style" class="hud-input" placeholder="ej. Frases breves, tono analítico, habla formal..." />
        </div>
        <div class="field-row">
          <label>Personalidad / Sesgos / Procedencia (Markdown, opcional — se genera plantilla si se deja vacío)</label>
          <textarea id="new-personality" class="hud-textarea" style="min-height:110px" placeholder="# Perfil de Personalidad..."></textarea>
        </div>
      `,
      [
        { label: "Cancelar", onClick: closeModal },
        {
          label: "Crear consejero",
          cls: "hud-btn-primary",
          onClick: async () => {
            try {
              const payload = {
                name: $("new-name").value.trim(),
                role: $("new-role").value.trim(),
                short_tag: $("new-tag").value.trim(),
                color: $("new-color").value,
                avatar: $("new-avatar").value,
                model: $("new-model").value,
                voice: $("new-voice").value,
                local_speaker: $("new-local-speaker").value,
                voice_filter: $("new-voice-filter").value,
                rate: Number($("new-rate").value),
                pitch: Number($("new-pitch").value),
                is_lead: $("new-lead").checked,
                speech_style: $("new-speech-style").value.trim(),
                personality_text: $("new-personality").value,
              };
              if (uploadedAvatarData) payload.avatar_data = uploadedAvatarData;
              const res = await api("/api/advisors/create", {
                method: "POST",
                body: JSON.stringify(payload),
              });
              state.roster = res.roster;
              renderCouncilGrid();
              renderQuickPrompts();
              closeModal();
              toast(`Consejero ${res.advisor.name} creado.`);
            } catch (err) {
              toast(err.message);
            }
          },
        },
      ]
    );

    $("new-avatar")?.addEventListener("change", () => {
      uploadedAvatarData = "";
      $("new-avatar-preview").src = $("new-avatar").value;
    });
    $("new-avatar-file")?.addEventListener("change", async (ev) => {
      try {
        const f = ev.target.files?.[0];
        if (!f) return;
        uploadedAvatarData = await readImageFileAsDataUrl(f);
        $("new-avatar-preview").src = uploadedAvatarData;
      } catch (err) { toast(err.message); }
    });
    $("new-archetype")?.addEventListener("change", () => {
      const tpl = (state.archetypes || []).find((a) => a.id === $("new-archetype").value);
      if (!tpl) return;
      $("new-name").value = tpl.name_hint || "";
      $("new-role").value = tpl.role || "";
      $("new-tag").value = tpl.short_tag || "";
      if (tpl.color) $("new-color").value = tpl.color;
      $("new-avatar").value = tpl.avatar || defAvatar;
      uploadedAvatarData = "";
      $("new-avatar-preview").src = $("new-avatar").value;
      if (tpl.voice) $("new-voice").value = tpl.voice;
      if (tpl.local_speaker) $("new-local-speaker").value = tpl.local_speaker;
      if (tpl.voice_filter) $("new-voice-filter").value = tpl.voice_filter;
      $("new-rate").value = tpl.rate ?? 1.05;
      $("lbl-new-rate").textContent = `${Number($("new-rate").value).toFixed(2)}x`;
      $("new-pitch").value = tpl.pitch ?? 0.98;
      $("lbl-new-pitch").textContent = Number($("new-pitch").value).toFixed(2);
      if (!$("new-personality").value.trim() && tpl.personality) {
        $("new-personality").value = tpl.personality;
      }
    });
    $("new-rate").addEventListener("input", () => { $("lbl-new-rate").textContent = `${Number($("new-rate").value).toFixed(2)}x`; });
    $("new-pitch").addEventListener("input", () => { $("lbl-new-pitch").textContent = Number($("new-pitch").value).toFixed(2); });
    $("btn-new-test-voice").addEventListener("click", () => {
      enqueueSpeech(
        `Aquí ${$("new-name").value.trim() || "el nuevo consejero"}, listo para incorporarse a la mesa.`,
        {
          voice: $("new-voice").value,
          local_speaker: $("new-local-speaker").value,
          voice_filter: $("new-voice-filter").value,
          rate: Number($("new-rate").value),
          pitch: Number($("new-pitch").value),
        },
        true,
        true
      );
    });
  }

  function openImportAdvisorModal() {
    let loadedFilename = "";
    let uploadedAvatarData = "";
    openModal(
      "IMPORTAR CONSEJERO (.JSON / .MD)",
      `
        <p style="margin:0;color:var(--text-dim);font-size:12.5px">Sube un paquete <code>.advisor.json</code> exportado (individual o lista), o un archivo <code>.md</code> de personalidad (con o sin cabecera YAML).</p>
        <div class="slider-grid">
          <div class="field-row">
            <label for="imp-file">Archivo .json o .md</label>
            <input id="imp-file" type="file" accept=".json,.md,.markdown,.txt" class="hud-input" style="padding:5px;font-size:12px" />
          </div>
          <div class="field-row">
            <label for="imp-avatar-file">Avatar personalizado (opcional)</label>
            <input id="imp-avatar-file" type="file" accept="image/*" class="hud-input" style="padding:5px;font-size:12px" />
          </div>
        </div>
        <div class="slider-grid">
          <div class="field-row"><label>Nombre (opcional si ya viene en el archivo)</label><input id="imp-name" class="hud-input" placeholder="Auto-detectado del .json / .md" /></div>
          <div class="field-row"><label>Especialidad (opcional)</label><input id="imp-role" class="hud-input" placeholder="Auto-detectada del .json / .md" /></div>
        </div>
        <div class="slider-grid">
          <div class="field-row"><label>Etiqueta corta (opcional)</label><input id="imp-tag" class="hud-input mono" placeholder="ej. LOGÍSTICA" /></div>
          <div class="field-row"><label>Color (opcional)</label><input id="imp-color" type="color" class="hud-input" style="height:34px;padding:2px" value="#38bdf8" /></div>
        </div>
        <div class="field-row">
          <label for="imp-raw">Contenido JSON o Markdown</label>
          <textarea id="imp-raw" class="hud-textarea" style="min-height:170px" placeholder='Pega aquí el JSON exportado o el contenido Markdown (# Nombre — Especialidad)...'></textarea>
        </div>
      `,
      [
        { label: "Volver", onClick: openManageCouncilModal },
        {
          label: "📥 Importar al Consejo",
          cls: "hud-btn-primary",
          onClick: async () => {
            try {
              const rawText = $("imp-raw").value.trim();
              if (!rawText) { toast("Selecciona un archivo o pega contenido JSON/Markdown."); return; }
              const body = {
                raw_text: rawText,
                filename: loadedFilename,
                name: $("imp-name").value.trim(),
                role: $("imp-role").value.trim(),
                short_tag: $("imp-tag").value.trim(),
                color: $("imp-color").value,
              };
              if (uploadedAvatarData) body.avatar_data = uploadedAvatarData;
              const res = await api("/api/advisors/import", {
                method: "POST",
                body: JSON.stringify(body),
              });
              state.roster = res.roster;
              renderCouncilGrid();
              renderQuickPrompts();
              openManageCouncilModal();
              const names = (res.imported || []).map((a) => a.name).join(", ");
              toast(`📥 Importado: ${names}`);
            } catch (err) {
              toast(err.message);
            }
          },
        },
      ]
    );

    $("imp-file")?.addEventListener("change", (ev) => {
      const f = ev.target.files?.[0];
      if (!f) return;
      loadedFilename = f.name || "";
      const fr = new FileReader();
      fr.onload = () => {
        const txt = String(fr.result || "");
        $("imp-raw").value = txt;
        try {
          const j = JSON.parse(txt);
          const first = Array.isArray(j) ? j[0] : (Array.isArray(j?.advisors) ? j.advisors[0] : j);
          if (first && typeof first === "object") {
            if (first.name && !$("imp-name").value) $("imp-name").value = first.name;
            if (first.role && !$("imp-role").value) $("imp-role").value = first.role;
            if (first.short_tag && !$("imp-tag").value) $("imp-tag").value = first.short_tag;
            if (first.color) $("imp-color").value = first.color;
          }
        } catch {}
      };
      fr.readAsText(f, "utf-8");
    });
    $("imp-avatar-file")?.addEventListener("change", async (ev) => {
      try {
        const f = ev.target.files?.[0];
        if (f) uploadedAvatarData = await readImageFileAsDataUrl(f);
      } catch (err) { toast(err.message); }
    });
  }

  // ---------------- Send ----------------
  async function sendMessage(text, overrideTargets = null) {
    const clean = text.trim();
    if (!clean || state.busy) return;
    if (state.missionViewOpen) setMissionControlOpen(false);
    stopSpeech();

    const active = getActiveSession();
    const empty = els.chatFeed.querySelector(".empty-state");
    if (empty) empty.remove();

    const fmt = state.reportMode ? "report" : "voice";
    playBridgeSfx("tx");
    els.chatFeed.appendChild(createMessageCard("user", clean, { responseFormat: fmt }));
    els.chatFeed.scrollTop = els.chatFeed.scrollHeight;
    els.chatInput.value = "";
    els.chatInput.style.height = "auto";
    setBusy(true);

    const chosenTargets = Array.isArray(overrideTargets) && overrideTargets.length
      ? overrideTargets
      : (normalizeTargetAdvisors().length ? [...state.targetAdvisors] : null);
    const effectiveCount = chosenTargets ? chosenTargets.length : getActiveAdvisors().length;
    const isSingle = Boolean(chosenTargets && chosenTargets.length === 1);
    const payload = {
      text: clean,
      session_id: active?.id,
      target_advisor: isSingle ? chosenTargets[0] : "council",
      response_format: fmt,
      telemetry_mode: state.liveMode ? "live" : "cache",
      deliberate: Boolean(state.deliberateMode && effectiveCount >= 2),
    };
    if (chosenTargets && chosenTargets.length >= 2) {
      payload.target_advisors = chosenTargets;
    }

    try {
      await api("/api/chat/send", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    } catch (err) {
      setBusy(false);
      els.chatFeed.appendChild(createMessageCard("assistant", err.message, { isError: true }));
    }
  }

  function encodeWav16k(floatSamples, inputRate) {
    const ratio = inputRate / 16000;
    const outLen = Math.max(1, Math.floor(floatSamples.length / ratio));
    const buf = new ArrayBuffer(44 + outLen * 2);
    const view = new DataView(buf);
    const writeStr = (off, s) => { for (let i = 0; i < s.length; i++) view.setUint8(off + i, s.charCodeAt(i)); };
    writeStr(0, "RIFF");
    view.setUint32(4, 36 + outLen * 2, true);
    writeStr(8, "WAVE");
    writeStr(12, "fmt ");
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 1, true);
    view.setUint32(24, 16000, true);
    view.setUint32(28, 32000, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true);
    writeStr(36, "data");
    view.setUint32(40, outLen * 2, true);
    let offset = 44;
    for (let i = 0; i < outLen; i++) {
      const sample = Math.max(-1, Math.min(1, floatSamples[Math.floor(i * ratio)] || 0));
      view.setInt16(offset, sample < 0 ? sample * 0x8000 : sample * 0x7fff, true);
      offset += 2;
    }
    return new Blob([view], { type: "audio/wav" });
  }

  function setupSpeechRecognition() {
    const canMic = Boolean(navigator.mediaDevices?.getUserMedia);
    const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!state.sttAvailable && !Rec) return;
    if (!canMic && !Rec) return;

    els.btnStt.hidden = false;
    let recording = false;
    let micStream = null;
    let micCtx = null;
    let micProc = null;
    let chunks = [];

    const stopAndTranscribe = async () => {
      if (!recording) return;
      recording = false;
      els.btnStt.classList.remove("is-recording");
      els.btnStt.textContent = "⏳";
      try {
        if (micProc) micProc.disconnect();
        if (micStream) micStream.getTracks().forEach((t) => t.stop());
        const sr = micCtx ? micCtx.sampleRate : 48000;
        if (micCtx) micCtx.close().catch(() => {});
        const total = chunks.reduce((a, b) => a + b.length, 0);
        const merged = new Float32Array(total);
        let pos = 0;
        for (const c of chunks) { merged.set(c, pos); pos += c.length; }
        chunks = [];
        if (total < sr * 0.25) { toast("Audio demasiado corto."); return; }
        const wavBlob = encodeWav16k(merged, sr);
        const res = await fetch("/api/stt/transcribe?lang=es", {
          method: "POST",
          headers: { "Content-Type": "audio/wav" },
          body: wavBlob,
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.error || "Error transcribiendo");
        if (data.text) {
          els.chatInput.value = (els.chatInput.value + " " + data.text).trim();
          if (state.config?.stt_auto_send && !state.busy) {
            sendMessage(els.chatInput.value);
          }
        } else {
          toast("No se detectó voz clara.");
        }
      } catch (err) {
        toast(`⚠ Dictado: ${err.message}`);
      } finally {
        els.btnStt.textContent = "🎙";
      }
    };

    const toggleRecord = async () => {
      if (state.sttAvailable && canMic) {
        if (recording) {
          await stopAndTranscribe();
          return;
        }
        try {
          chunks = [];
          micStream = await navigator.mediaDevices.getUserMedia({ audio: true });
          const AudioCtx = window.AudioContext || window.webkitAudioContext;
          micCtx = new AudioCtx();
          const src = micCtx.createMediaStreamSource(micStream);
          micProc = micCtx.createScriptProcessor(4096, 1, 1);
          micProc.onaudioprocess = (ev) => {
            if (recording) chunks.push(new Float32Array(ev.inputBuffer.getChannelData(0)));
          };
          src.connect(micProc);
          micProc.connect(micCtx.destination);
          recording = true;
          els.btnStt.classList.add("is-recording");
          els.btnStt.textContent = "🔴";
        } catch (err) {
          toast(`⚠ Micrófono: ${err.message}`);
        }
        return;
      }
      if (Rec) {
        const rec = new Rec();
        rec.lang = "es-ES";
        rec.onresult = (ev) => {
          const t = ev.results?.[0]?.[0]?.transcript || "";
          if (t) els.chatInput.value = (els.chatInput.value + " " + t).trim();
        };
        rec.start();
      }
    };

    els.btnStt.addEventListener("click", toggleRecord);
    document.addEventListener("keydown", (e) => {
      if (e.ctrlKey && e.code === "Space") {
        e.preventDefault();
        toggleRecord();
      }
    });
  }

  function buildSeatSelectOptionsHtml(selectedVal) {
    const cur = String(selectedVal || "");
    const seen = new Set();
    const opts = [];
    for (const a of (state.roster?.advisors || [])) {
      const tag = String(a.short_tag || "").trim().toUpperCase();
      if (!tag || seen.has(tag)) continue;
      seen.add(tag);
      opts.push(`<option value="${escapeHtml(tag)}" ${cur === tag ? "selected" : ""}>${escapeHtml(a.short_tag)} (${escapeHtml(a.name)})</option>`);
    }
    if (cur && cur !== "COUNCIL" && cur !== "all" && !seen.has(cur.toUpperCase())) {
      opts.push(`<option value="${escapeHtml(cur)}" selected>${escapeHtml(cur)}</option>`);
    }
    return opts.join("");
  }

  function resolveSeatTargets(seatsCsv) {
    const tokens = String(seatsCsv || "").split(",").map((s) => s.trim()).filter(Boolean);
    const active = getActiveAdvisors();
    const advisors = active.length ? active : (state.roster?.advisors || []);
    const ids = [];
    for (const rawTok of tokens) {
      const tok = rawTok.toUpperCase();
      if (tok === "ALL" || tok === "COUNCIL" || tok === "MESA") {
        for (const a of advisors) {
          if (!ids.includes(a.id)) ids.push(a.id);
        }
        continue;
      }
      let match = advisors.find((a) => String(a.id || "").toUpperCase() === tok);
      if (!match) {
        match = advisors.find((a) => {
          const tag = String(a.short_tag || "").toUpperCase();
          const role = String(a.role || "").toLowerCase();
          if (tok === "EXPANSIÓN" || tok === "ASTILLERO") return tag.includes("EXPANSI") || tag.includes("ASTILLERO") || tag.includes("I+D") || role.includes("estacion") || role.includes("astillero");
          if (tok === "INTEL") return a.is_lead || tag.includes("INTEL") || role.includes("intel");
          return tag.includes(tok) || role.includes(tok.toLowerCase());
        });
      }
      if (match && !ids.includes(match.id)) ids.push(match.id);
    }
    return ids.length ? ids : null;
  }

  function renderQuickPrompts(universe) {
    if (!els.quickPrompts) return;
    const key = (universe || state.config?.universe || "vanilla") === "swi" ? "swi" : "vanilla";
    const active = getActiveAdvisors();
    if (!active.length) {
      els.quickPrompts.innerHTML = "";
      return;
    }
    const chips = [];
    for (const a of active) {
      const tagU = String(a.short_tag || "").toUpperCase();
      const roleL = String(a.role || "").toLowerCase();
      if (a.is_lead || tagU.includes("INTEL")) {
        chips.push({
          seats: a.id,
          label: key === "swi" ? `🛰 Situación` : `📊 Situación`,
          title: `Enviar a ${a.name} (${a.role})`,
          prompt: key === "swi"
            ? "Dame un informe estratégico de nuestra fuerza actual: créditos, sectores controlados, misiones y amenazas en el Borde."
            : "Dame un informe ejecutivo del estado actual de la corporación: créditos, activos, misiones y alertas prioritarias.",
        });
      } else if (tagU.includes("GUERRA") || tagU.includes("CORSARI") || roleL.includes("guerra") || roleL.includes("defensa")) {
        chips.push({
          seats: a.id,
          label: key === "swi" ? `⚔ ${a.short_tag || "Flotas"}` : `🛡 ${a.short_tag || "Flotas"}`,
          title: `Enviar a ${a.name} (${a.role})`,
          prompt: "Revisa nuestras naves, escoltas, cobertura de satélites y amenazas visibles bajo niebla de guerra.",
        });
      } else if (tagU.includes("COMERCIO") || tagU.includes("SINDICATO") || roleL.includes("comercio") || roleL.includes("arbitraje")) {
        chips.push({
          seats: a.id,
          label: `💰 ${a.short_tag || "Comercio"}`,
          title: `Enviar a ${a.name} (${a.role})`,
          prompt: "Analiza nuestras naves comerciales, mineros, almacenes y oportunidades de margen rápido o rutas mejorables.",
        });
      } else if (tagU.includes("EXPANSI") || tagU.includes("ASTILLERO") || tagU.includes("I+D") || roleL.includes("estacion") || roleL.includes("astillero")) {
        chips.push({
          seats: a.id,
          label: key === "swi" ? `🏗 ${a.short_tag || "Astilleros"}` : `🏭 ${a.short_tag || "I+D"}`,
          title: `Enviar a ${a.name} (${a.role})`,
          prompt: "Audita el estado de nuestras estaciones, almacenamiento, administradores e investigación y desarrollo.",
        });
      } else {
        chips.push({
          seats: a.id,
          label: `💬 ${a.short_tag || a.name}`,
          title: `Enviar a ${a.name} (${a.role})`,
          prompt: `Analiza la situación actual desde tu especialidad (${a.role}) y dime qué prioridad recomiendas.`,
        });
      }
    }
    if (active.length >= 2) {
      chips.push({
        seats: "ALL",
        label: key === "swi" ? "💡 Cumbre" : "💡 Debate",
        title: `Debate abierto con los ${active.length} consejeros activos`,
        prompt: "¿Qué expansión, operación de flota o inversión estratégica conviene priorizar ahora con nuestra caja actual?",
      });
    }
    els.quickPrompts.innerHTML = chips
      .map(
        (c) => `<button type="button" class="chip-btn" data-seats="${escapeHtml(c.seats)}" data-prompt="${escapeHtml(c.prompt)}" title="${escapeHtml(c.title)}">${escapeHtml(c.label)}</button>`
      )
      .join("");
  }

  const VIEW_TITLES = {
    council: "Puente de Mando",
    missions: "Misiones y Directiva",
    assets: "Activos, Flotas y Planificación",
    alerts: "Sensor de Amenazas",
    delib: "Mesa Interna Privada",
    reports: "Archivo y Visualizador de Informes",
    system: "Sistema, MCP, Voz e Identidad",
  };

  function syncTacticalBridge() {
    if (!window.X4Tactical) return;
    const univ = state.config?.universe === "swi" ? "swi" : "vanilla";
    const id = window.X4Tactical.syncIdentityDom(state.config, univ);
    if (els.sysOrgInput && document.activeElement !== els.sysOrgInput) {
      els.sysOrgInput.value = id.org_name;
    }
    if (els.sysCouncilInput && document.activeElement !== els.sysCouncilInput) {
      els.sysCouncilInput.value = id.council_name;
    }
    const alertLevel = window.X4Tactical.syncBridgeAlertState(state.snapshot, state.snapshotDiff, state.mcp);
    if (alertLevel !== state.lastAlertLevel) {
      if (alertLevel === "red" || (alertLevel === "amber" && state.lastAlertLevel === "nominal")) {
        playBridgeSfx("alert");
      }
      state.lastAlertLevel = alertLevel;
    }
    window.X4Tactical.syncCreditsBay(univ, state.mcp, state.snapshot, state.snapshotDiff);
    window.X4Tactical.renderHoloVisor(univ, state.mcp, state.snapshot, state.snapshotDiff);
  }

  async function loadAndRenderAssets(forceRefresh = false) {
    if (!els.assetsStage || !window.X4Tactical) return;
    try {
      if (forceRefresh) {
        toast("Actualizando telemetría de activos (0 tokens)...");
        const ref = await api("/api/snapshot/refresh", { method: "POST", body: "{}" });
        if (ref.snapshot) renderSnapshotStatus(ref.snapshot);
        if (ref.diff) renderSnapshotDiff(ref.diff);
      }
      const [details, fpRes] = await Promise.all([
        api("/api/snapshot/details"),
        state.fleetPlans ? Promise.resolve({ fleet_plans: state.fleetPlans }) : api("/api/fleet-plans").catch(() => ({ fleet_plans: null })),
      ]);
      state.cachedSnapshotDetails = details;
      if (fpRes?.fleet_plans) state.fleetPlans = fpRes.fleet_plans;

      const postPlan = async (url, payload, msg) => {
        try {
          const r = await api(url, { method: "POST", body: JSON.stringify(payload) });
          if (r.fleet_plans) state.fleetPlans = r.fleet_plans;
          if (msg) toast(msg);
          loadAndRenderAssets(false);
        } catch (err) {
          toast(err.message);
        }
      };

      window.X4Tactical.renderAssetsStage(
        els.assetsStage,
        details,
        state.config?.universe || "vanilla",
        {
          activeTab: state.assetsTab || "fleets",
          fleetPlans: state.fleetPlans || { ship_templates: [], fleet_orgs: [], build_plans: [] },
          catalogShips: state.alertsState?.known_catalog?.ships || [],
          plannerUiState: state.plannerUiState,
          onTabChange: (tab) => {
            state.assetsTab = tab;
          },
          onRefreshSnapshot: () => loadAndRenderAssets(true),
          onAskCouncil: (prompt, seat = "COUNCIL") => {
            switchView("council");
            dispatchToCouncilFromMission(prompt, { seat, autoSend: false });
          },
          plannerActions: {
            saveTemplate: (template) => postPlan("/api/fleet-plans/template/save", { template }, "Plantilla de nave guardada."),
            deleteTemplate: (id) => postPlan("/api/fleet-plans/template/delete", { id }, "Plantilla eliminada."),
            saveFleetOrg: (fleet) => postPlan("/api/fleet-plans/org/save", { fleet }, "Flota administrativa guardada."),
            deleteFleetOrg: (id) => postPlan("/api/fleet-plans/org/delete", { id }, "Flota administrativa eliminada."),
            saveBuildPlan: (plan) => postPlan("/api/fleet-plans/build/save", { plan }, "Proyecto de flota guardado."),
            deleteBuildPlan: (id) => postPlan("/api/fleet-plans/build/delete", { id }, "Proyecto eliminado."),
            sendPlanToMissions: async (plan) => {
              try {
                const desc = (plan.items || []).map((i) => `${i.qty_target}x ${i.ship_model} (${i.role})`).join(", ");
                const res = await api("/api/campaign/objectives/save", {
                  method: "POST",
                  body: JSON.stringify({
                    title: `Construir flota: ${plan.name}`,
                    summary: `${plan.purpose ? plan.purpose + " — " : ""}${desc}`,
                    seat: "GUERRA",
                    priority: plan.priority || "normal",
                    status: "active",
                  }),
                });
                if (res.campaign) state.campaign = res.campaign;
                renderCampaignHudIndicators();
                toast(`🎯 Proyecto "${plan.name}" enviado al Centro de Misiones.`);
              } catch (err) {
                toast(err.message);
              }
            },
          },
        }
      );
    } catch (err) {
      toast(err.message);
    }
  }

  function switchView(viewId, subTab = null) {
    const valid = ["council", "missions", "assets", "alerts", "delib", "reports", "system"];
    const target = valid.includes(viewId) ? viewId : "council";
    if (state.activeView !== target) playBridgeSfx("nav");
    state.activeView = target;
    state.missionViewOpen = target === "missions";
    if (!els.modalBackdrop?.hidden) closeModal();

    els.navBtns?.forEach((b) => {
      b.classList.toggle("is-active", b.dataset.view === target);
    });
    els.viewPanes?.forEach((p) => {
      p.classList.toggle("is-active", p.id === `view-${target}`);
    });
    if (els.topbarViewTitle) {
      els.topbarViewTitle.textContent = VIEW_TITLES[target] || "Puente de Mando";
    }
    if (els.missionControlView) {
      els.missionControlView.hidden = target !== "missions";
    }
    renderCampaignHudIndicators();

    if (target === "missions") {
      if (subTab && ["objectives", "tasks", "chronicle", "x4missions"].includes(subTab)) {
        state.mcTab = subTab;
      }
      _loadAndRenderMissions().catch((err) => toast(err.message));
    } else if (target === "assets") {
      if (subTab && ["fleets", "org", "templates", "planner", "ships", "stations", "sectors", "diff"].includes(subTab)) {
        state.assetsTab = subTab;
      }
      loadAndRenderAssets(false);
    } else if (target === "alerts") {
      openAlertsModal(subTab || state.alertsTab || "rules").catch((err) => toast(err.message));
    } else if (target === "delib") {
      openInternalDelibModal(subTab || state.delibTab || "live").catch((err) => toast(err.message));
    } else if (target === "reports") {
      openReportsModal(subTab || null).catch((err) => toast(err.message));
    } else if (target === "system") {
      syncTacticalBridge();
    }
  }

  async function saveOrgIdentity(patch) {
    const univ = state.config?.universe === "swi" ? "swi" : "vanilla";
    const res = await api("/api/identity", {
      method: "POST",
      body: JSON.stringify({ universe: univ, ...patch }),
    });
    if (res.org_identity && state.config) {
      state.config.org_identity = res.org_identity;
    }
    syncTacticalBridge();
    return res;
  }

  function readAndCompressLogoFile(file) {
    return new Promise((resolve, reject) => {
      if (!file) return reject(new Error("Archivo no seleccionado"));
      const reader = new FileReader();
      reader.onerror = () => reject(new Error("No se pudo leer la imagen."));
      reader.onload = () => {
        const rawUrl = String(reader.result || "");
        if (file.type === "image/svg+xml" && rawUrl.length <= 120000) {
          resolve(rawUrl);
          return;
        }
        const img = new Image();
        img.onerror = () => resolve(rawUrl);
        img.onload = () => {
          const maxDim = 256;
          const scale = Math.min(1, maxDim / Math.max(img.width || maxDim, img.height || maxDim));
          const w = Math.max(1, Math.round((img.width || maxDim) * scale));
          const h = Math.max(1, Math.round((img.height || maxDim) * scale));
          const canvas = document.createElement("canvas");
          canvas.width = w;
          canvas.height = h;
          const ctx2d = canvas.getContext("2d");
          ctx2d.clearRect(0, 0, w, h);
          ctx2d.drawImage(img, 0, 0, w, h);
          resolve(canvas.toDataURL("image/png"));
        };
        img.src = rawUrl;
      };
      reader.readAsDataURL(file);
    });
  }

  let pendingLogoTarget = null;
  function triggerLogoFilePicker(onDone = null) {
    pendingLogoTarget = onDone;
    if (els.orgLogoFile) {
      els.orgLogoFile.value = "";
      els.orgLogoFile.click();
    }
  }

  function openIdentityModal() {
    const univ = state.config?.universe === "swi" ? "swi" : "vanilla";
    const cur = window.X4Tactical
      ? window.X4Tactical.getOrgIdentity(state.config, univ)
      : { org_name: "ORGANIZACIÓN", council_name: "CONSEJO", logo: "" };
    let draftLogo = cur.logo || "";

    openModal(
      `IDENTIDAD DEL MANDO (${univ === "swi" ? "STAR WARS INTERWORLDS" : "X4 VANILLA"})`,
      `
        <div class="field-row">
          <label for="mod-org-name">Nombre de Organización / Facción</label>
          <input type="text" id="mod-org-name" class="hud-input" value="${escapeHtml(cur.org_name)}" maxlength="48" />
        </div>
        <div class="field-row">
          <label for="mod-council-name">Nombre de la Mesa del Consejo</label>
          <input type="text" id="mod-council-name" class="hud-input" value="${escapeHtml(cur.council_name)}" maxlength="48" />
        </div>
        <div class="logo-picker-row">
          <div style="display:flex;align-items:center;gap:10px;">
            <div class="emblem-ring ${draftLogo ? "has-logo" : ""}" id="modal-logo-preview-ring" style="cursor:default;">
              <img id="modal-logo-preview-img" src="${draftLogo ? escapeHtml(draftLogo) : ""}" alt="Logo" />
              <span class="mono" style="font-size:10px;color:var(--text-dim);">DEF</span>
            </div>
            <span style="font-size:12px;">Logo personalizado de facción (o emblema por defecto)</span>
          </div>
          <div style="display:flex;gap:6px;">
            <button type="button" class="hud-btn hud-btn-xs" id="mod-btn-upload-logo">📤 Subir</button>
            <button type="button" class="hud-btn hud-btn-xs" id="mod-btn-reset-logo">↺ Defecto</button>
          </div>
        </div>
      `,
      [
        { label: "Cancelar", onClick: closeModal },
        {
          label: "Guardar Identidad",
          cls: "hud-btn-primary",
          onClick: async () => {
            const org_name = ($("mod-org-name")?.value || "").trim() || cur.org_name;
            const council_name = ($("mod-council-name")?.value || "").trim() || cur.council_name;
            try {
              await saveOrgIdentity({ org_name, council_name, logo: draftLogo });
              closeModal();
              toast("Identidad táctica actualizada.");
            } catch (err) {
              toast(err.message);
            }
          },
        },
      ]
    );

    $("mod-btn-upload-logo")?.addEventListener("click", () => {
      triggerLogoFilePicker((dataUri) => {
        draftLogo = dataUri;
        const ring = $("modal-logo-preview-ring");
        const img = $("modal-logo-preview-img");
        if (ring && img) {
          img.src = dataUri;
          ring.classList.add("has-logo");
        }
      });
    });
    $("mod-btn-reset-logo")?.addEventListener("click", () => {
      draftLogo = "";
      const ring = $("modal-logo-preview-ring");
      const img = $("modal-logo-preview-img");
      if (ring && img) {
        img.removeAttribute("src");
        ring.classList.remove("has-logo");
      }
    });
  }

  function applyUniverseTheme(universe) {
    const key = universe === "swi" ? "swi" : "vanilla";
    document.body.dataset.universe = key;
    document.title = key === "swi" ? "X4 Council Prototype // SWI" : "X4 Council Prototype // Puente Táctico";
    if (els.selUniverse) els.selUniverse.value = key;
    els.themeBtns?.forEach((b) => {
      b.classList.toggle("is-active", b.dataset.setUniverse === key);
    });
    if (els.corpEmblem) els.corpEmblem.textContent = key === "swi" ? "✪" : "◆";
    if (els.lastUsageLabel && !state.lastUsageUpdated) {
      els.lastUsageLabel.textContent = key === "swi"
        ? "Prototipo X4 Council (SWI) • Transmisión Aurebesh lista"
        : "Prototipo X4 Council • Dossier único compartido";
    }
    renderQuickPrompts(key);
    if (window.X4Tactical) {
      document.querySelectorAll("[data-adv-lore]").forEach((el) => {
        window.X4Tactical.renderLoreScript(el, el.dataset.advLore || "", key, "sm");
      });
    }
    syncTacticalBridge();
    if (state.activeView === "assets") loadAndRenderAssets(false);
  }

  // ---------------- Init ----------------
  async function init() {
    const unlockAudio = () => {
      if (state.audioCtx && state.audioCtx.state === "suspended") {
        state.audioCtx.resume().catch(() => {});
      }
    };
    window.addEventListener("pointerdown", unlockAudio, { passive: true });
    window.addEventListener("keydown", unlockAudio, { passive: true });

    if ("speechSynthesis" in window) {
      refreshLocalVoices();
      window.speechSynthesis.onvoiceschanged = refreshLocalVoices;
    }
    const boot = await api("/api/bootstrap");
    state.config = boot.config;
    state.roster = boot.roster || { max_active: 4, advisors: [] };
    state.models = boot.models || [];
    renderQuickPrompts();
    state.llmPresets = boot.llm_presets || [];
    state.sessionsData = boot.sessions;
    state.mcpLogs = boot.mcp_logs || [];
    state.neuralTtsAvailable = Boolean(boot.neural_tts_available);
    state.neuralVoices = boot.neural_voices || [];
    state.kokoroVoices = boot.local_voices || [];
    state.campaign = boot.campaign || null;
    state.fleetPlans = boot.fleet_plans || null;
    state.affiliations = boot.affiliations || {};
    state.archetypes = boot.archetypes || [];
    state.alertsState = boot.alerts_state || null;
    state.snapshotDiff = boot.snapshot_diff || null;
    state.sttAvailable = Boolean(boot.stt_available);

    applyUniverseTheme(state.config?.universe || "vanilla");
    renderAlertsButtonBadge();
    renderCampaignHudIndicators();

    const tts = state.config.tts || {};
    state.ttsVolume = Number(tts.volume ?? 1.0);
    if (els.rngTtsVol) els.rngTtsVol.value = String(state.ttsVolume);
    if (els.rngTtsRate) {
      const r = Number(tts.rate ?? 1.05);
      els.rngTtsRate.value = String(r);
      if (els.lblHudRate) els.lblHudRate.textContent = `${r.toFixed(2)}x`;
    }
    const ttsOn = tts.enabled !== false;
    if (els.btnTtsToggle) {
      els.btnTtsToggle.setAttribute("aria-pressed", String(ttsOn));
      els.btnTtsToggle.textContent = ttsOn ? "🔊 ON" : "🔇 OFF";
    }
    if (els.btnMiniTts) {
      els.btnMiniTts.textContent = ttsOn ? "🔊" : "🔇";
    }
    syncSfxToggleUi();

    if (els.chkAutoMcp) els.chkAutoMcp.checked = state.config.auto_start_mcp !== false;

    renderCouncilGrid();
    renderMcpStatus(boot.mcp);
    renderSnapshotStatus(boot.snapshot);
    renderSnapshotDiff(boot.snapshot_diff || null);
    renderLocalTtsStatus(boot.local_tts);
    renderSessions();
    renderChat();
    setBusy(Boolean(boot.agent?.busy));
    syncTacticalBridge();
    refreshReportsBadge().catch(() => {});
    connectEvents();
    setupSpeechRecognition();
    setInterval(() => {
      if (state.snapshot?.has_snapshot) renderSnapshotStatus(state.snapshot);
    }, 15000);
  }

  // ---------------- Tactical Shell Bindings ----------------
  els.navBtns?.forEach((btn) => {
    btn.addEventListener("click", () => {
      switchView(btn.dataset.view || "council");
    });
  });

  els.themeBtns?.forEach((btn) => {
    btn.addEventListener("click", () => {
      const nextU = btn.dataset.setUniverse === "swi" ? "swi" : "vanilla";
      const curU = state.config?.universe === "swi" ? "swi" : "vanilla";
      if (nextU === curU || !els.selUniverse) return;
      els.selUniverse.value = nextU;
      els.selUniverse.dispatchEvent(new Event("change"));
    });
  });

  els.selSessionQuick?.addEventListener("change", async () => {
    const sid = els.selSessionQuick.value;
    if (!sid) return;
    if (state.busy) {
      renderSessions();
      toast("Espera o interrumpe la deliberación actual.");
      return;
    }
    try {
      const res = await api("/api/sessions/select", { method: "POST", body: JSON.stringify({ session_id: sid }) });
      state.sessionsData = res.sessions;
      renderSessions();
      renderChat();
    } catch (err) {
      toast(err.message);
    }
  });

  els.bridgeAlertPill?.addEventListener("click", () => switchView("alerts"));
  $("holo-bay")?.addEventListener("click", () => {
    const univ = state.config?.universe === "swi" ? "swi" : "vanilla";
    switchView("assets", univ === "swi" ? "ships" : "sectors");
  });
  els.btnEditIdentity?.addEventListener("click", openIdentityModal);
  els.btnTopbarIdentity?.addEventListener("click", openIdentityModal);

  els.orgLogoFile?.addEventListener("change", async (e) => {
    const file = e.target?.files?.[0];
    if (!file) return;
    try {
      const dataUri = await readAndCompressLogoFile(file);
      if (typeof pendingLogoTarget === "function") {
        await pendingLogoTarget(dataUri);
      }
    } catch (err) {
      toast(err.message);
    } finally {
      pendingLogoTarget = null;
    }
  });

  els.btnRailLogo?.addEventListener("click", () => {
    triggerLogoFilePicker(async (uri) => {
      await saveOrgIdentity({ logo: uri });
      toast("Logo de facción actualizado.");
    });
  });

  els.btnSysUploadLogo?.addEventListener("click", () => {
    triggerLogoFilePicker(async (uri) => {
      await saveOrgIdentity({ logo: uri });
      toast("Logo de facción actualizado.");
    });
  });

  els.btnSysResetLogo?.addEventListener("click", async () => {
    try {
      await saveOrgIdentity({ logo: "" });
      toast("Logo restaurado al emblema por defecto.");
    } catch (err) {
      toast(err.message);
    }
  });

  els.btnSaveIdentitySys?.addEventListener("click", async () => {
    try {
      await saveOrgIdentity({
        org_name: (els.sysOrgInput?.value || "").trim(),
        council_name: (els.sysCouncilInput?.value || "").trim(),
      });
      toast("Identidad del mando guardada.");
    } catch (err) {
      toast(err.message);
    }
  });

  // ---------------- Bindings ----------------
  els.composerForm.addEventListener("submit", (e) => { e.preventDefault(); sendMessage(els.chatInput.value); });
  els.chatInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(els.chatInput.value); }
  });
  els.chatInput.addEventListener("input", () => {
    els.chatInput.style.height = "auto";
    els.chatInput.style.height = Math.min(els.chatInput.scrollHeight, 160) + "px";
  });

  const resetToFullCouncil = () => {
    state.targetAdvisors = [];
    renderCouncilGrid();
  };
  els.btnResetCouncil?.addEventListener("click", resetToFullCouncil);
  els.btnSidebarAllCouncil?.addEventListener("click", resetToFullCouncil);

  els.btnDiffPill?.addEventListener("click", () => {
    openFleetInspectorModal("diff").catch((err) => toast(err.message));
  });
  els.btnDiffOpen?.addEventListener("click", () => {
    openFleetInspectorModal("diff").catch((err) => toast(err.message));
  });
  els.btnDiffDismiss?.addEventListener("click", () => {
    if (els.diffBanner) {
      state.diffDismissedKey = els.diffBanner.dataset.diffKey || "";
      els.diffBanner.hidden = true;
    }
  });

  els.btnDelibMode?.addEventListener("click", () => {
    state.deliberateMode = !state.deliberateMode;
    els.btnDelibMode.setAttribute("aria-pressed", String(state.deliberateMode));
    els.btnDelibMode.textContent = state.deliberateMode ? "🧠 Deliberar: ON" : "🧠 Deliberar";
  });

  els.btnLiveMode.addEventListener("click", () => {
    state.liveMode = !state.liveMode;
    els.btnLiveMode.setAttribute("aria-pressed", String(state.liveMode));
    els.btnLiveMode.textContent = state.liveMode ? "📡 En vivo: ON" : "📡 En vivo: OFF";
  });

  els.btnReportMode.addEventListener("click", () => {
    state.reportMode = !state.reportMode;
    els.btnReportMode.setAttribute("aria-pressed", String(state.reportMode));
    els.btnReportMode.textContent = state.reportMode ? "📄 Informe: ON" : "📄 Informe";
  });

  els.quickPrompts.addEventListener("click", (e) => {
    const btn = e.target.closest(".chip-btn");
    if (!btn) return;
    const rawTargets = (btn.dataset.targets || "").trim();
    const targets = rawTargets
      ? rawTargets.split(",").map((s) => s.trim()).filter(Boolean)
      : resolveSeatTargets(btn.dataset.seats);
    sendMessage(btn.dataset.prompt || "", targets);
  });

  els.btnStopDelib?.addEventListener("click", stopInternalDeliberation);

  els.btnCancel.addEventListener("click", async () => {
    await api("/api/chat/cancel", { method: "POST", body: "{}" });
  });

  els.btnManageCouncil.addEventListener("click", openManageCouncilModal);
  els.btnAddAdvisor.addEventListener("click", openCreateAdvisorModal);

  async function toggleTtsEnabled() {
    const nowOn = els.btnTtsToggle.getAttribute("aria-pressed") !== "true";
    playBridgeSfx("select");
    els.btnTtsToggle.setAttribute("aria-pressed", String(nowOn));
    els.btnTtsToggle.textContent = nowOn ? "🔊 ON" : "🔇 OFF";
    if (els.btnMiniTts) els.btnMiniTts.textContent = nowOn ? "🔊" : "🔇";
    if (!nowOn) stopSpeech();
    if (state.config) {
      state.config.tts = state.config.tts || {};
      state.config.tts.enabled = nowOn;
      await api("/api/config", { method: "POST", body: JSON.stringify({ tts: { enabled: nowOn } }) }).catch(() => {});
    }
  }
  els.btnTtsToggle.addEventListener("click", toggleTtsEnabled);
  els.btnMiniTts?.addEventListener("click", toggleTtsEnabled);

  function toggleSfxEnabled() {
    state.sfxEnabled = !state.sfxEnabled;
    localStorage.setItem("x4_sfx_enabled", state.sfxEnabled ? "true" : "false");
    syncSfxToggleUi();
    if (state.sfxEnabled) playBridgeSfx("select");
  }
  els.btnSfxToggle?.addEventListener("click", toggleSfxEnabled);
  els.btnMiniSfx?.addEventListener("click", toggleSfxEnabled);
  els.miniAlertPill?.addEventListener("click", () => {
    setMiniHud(false);
    switchView("alerts");
  });
  els.btnExitMiniHud?.addEventListener("click", () => setMiniHud(false));
  els.btnTtsStop.addEventListener("click", stopSpeech);
  els.btnTtsPause?.addEventListener("click", togglePauseSpeech);
  els.btnTtsSkip?.addEventListener("click", skipCurrentSpeaker);
  els.rngTtsVol?.addEventListener("input", () => {
    state.ttsVolume = Number(els.rngTtsVol.value);
    if (state.ttsAudio) state.ttsAudio.volume = state.ttsVolume;
  });
  els.rngTtsVol?.addEventListener("change", () => {
    api("/api/config", { method: "POST", body: JSON.stringify({ tts: { volume: Number(els.rngTtsVol.value) } }) }).catch(() => {});
  });
  els.rngTtsRate?.addEventListener("input", () => {
    const r = Number(els.rngTtsRate.value);
    state.ttsRateOverride = r;
    if (els.lblHudRate) els.lblHudRate.textContent = `${r.toFixed(2)}x`;
  });
  els.rngTtsRate?.addEventListener("change", () => {
    api("/api/config", { method: "POST", body: JSON.stringify({ tts: { rate: Number(els.rngTtsRate.value) } }) }).catch(() => {});
  });
  els.btnMiniHud?.addEventListener("click", () => {
    setMiniHud(!state.miniHud);
  });

  async function openFleetInspectorModal(initialTab = "fleets") {
    const tab = ["fleets", "ships", "stations", "sectors", "diff"].includes(initialTab) ? initialTab : "fleets";
    switchView("assets", tab);
  }

  const MC_STATUS_META = {
    active: { label: "EN CURSO", cls: "" },
    planned: { label: "PLANIFICADO", cls: "paused" },
    paused: { label: "EN PAUSA", cls: "paused" },
    completed: { label: "COMPLETADO", cls: "done" },
  };
  const MC_PRIO_META = {
    critical: { label: "CRÍTICA", cls: "critical" },
    high: { label: "ALTA", cls: "high" },
    normal: { label: "NORMAL", cls: "" },
    low: { label: "BAJA", cls: "paused" },
  };
  const MC_HORIZON_LABELS = { short: "Corto plazo", medium: "Medio plazo", long: "Largo plazo" };
  const MC_SEAT_LABELS = {
    COUNCIL: "Mesa Completa",
    INTEL: "Inteligencia",
    GUERRA: "Guerra y Defensa",
    COMERCIO: "Comercio",
    "EXPANSIÓN": "Estaciones e I+D",
  };
  const MC_CHR_CATS = {
    acuerdo: "🤝 Acuerdo",
    doctrina: "📜 Doctrina",
    hito: "🏁 Hito",
    riesgo: "⚠ Riesgo",
  };

  function getCampaignObjectives(c = state.campaign) {
    return Array.isArray(c?.objectives) ? c.objectives : [];
  }

  function getPrimaryObjective(c = state.campaign) {
    const goals = getCampaignObjectives(c);
    return goals.find((g) => g.is_primary && g.status !== "completed") || goals.find((g) => g.status === "active") || null;
  }

  function renderCampaignHudIndicators() {
    const c = state.campaign || {};
    const goals = getCampaignObjectives(c);
    const openGoals = goals.filter((g) => g.status !== "completed");
    const openTasks = (c.checklist || []).filter((t) => !t.done);
    const primary = getPrimaryObjective(c);

    if (els.railMissionsCount) {
      const badgeCount = openGoals.length || openTasks.length;
      els.railMissionsCount.textContent = String(badgeCount).padStart(2, "0");
    }
    if (els.btnCampaign) {
      els.btnCampaign.setAttribute("aria-pressed", String(Boolean(state.missionViewOpen)));
    }

    if (els.btnActiveObjectivePill) {
      if (primary) {
        els.btnActiveObjectivePill.hidden = false;
        els.btnActiveObjectivePill.textContent = `🎯 ${primary.title} • ${Number(primary.progress || 0)}%`;
        els.btnActiveObjectivePill.title = `Objetivo principal: ${primary.title}\nClic para abrir el Centro de Misiones`;
      } else if (c.objective) {
        els.btnActiveObjectivePill.hidden = false;
        els.btnActiveObjectivePill.textContent = `🎯 ${c.objective}`;
        els.btnActiveObjectivePill.title = `Objetivo actual: ${c.objective}\nClic para abrir el Centro de Misiones`;
      } else {
        els.btnActiveObjectivePill.hidden = true;
      }
    }
  }

  async function _loadAndRenderMissions() {
    try {
      state.campaign = await api("/api/campaign");
    } catch {}
    renderCampaignHudIndicators();
    renderMissionControl();
    if (state.mcTab === "x4missions" || (state.snapshot?.has_snapshot && !state.cachedSnapshotDetails)) {
      loadX4MissionsForMissionControl(false);
    }
  }

  async function setMissionControlOpen(open, initialTab = null) {
    if (Boolean(open)) {
      switchView("missions", initialTab);
    } else {
      switchView("council");
    }
  }

  function toggleMissionControlView(tab = null) {
    if (state.activeView === "missions") switchView("council");
    else switchView("missions", tab);
  }

  async function loadX4MissionsForMissionControl(forceRefreshSnapshot = false) {
    try {
      if (forceRefreshSnapshot) {
        toast("Actualizando caché X4 (0 tokens)...");
        const ref = await api("/api/snapshot/refresh", { method: "POST", body: "{}" });
        if (ref.snapshot) renderSnapshotStatus(ref.snapshot);
        if (ref.diff) renderSnapshotDiff(ref.diff);
      }
      const details = await api("/api/snapshot/details");
      state.cachedSnapshotDetails = details;
    } catch (err) {
      if (forceRefreshSnapshot) toast(err.message);
    }
    if (state.missionViewOpen) renderMissionControl();
  }

  function dispatchToCouncilFromMission(promptText, opts = {}) {
    const wantDelib = Boolean(opts.deliberate);
    const seatKey = String(opts.seat || "COUNCIL").toUpperCase();
    if (Array.isArray(opts.targetAdvisorIds) && opts.targetAdvisorIds.length) {
      state.targetAdvisors = [...opts.targetAdvisorIds];
    } else if (opts.targetAdvisorId) {
      state.targetAdvisors = [opts.targetAdvisorId];
    } else if (seatKey !== "COUNCIL") {
      const activeAdvs = (state.roster?.advisors || []).filter((a) => a.active);
      const match = activeAdvs.find((a) => {
        const tag = String(a.short_tag || "").toUpperCase();
        const role = String(a.role || "").toLowerCase();
        if (tag === seatKey || tag.includes(seatKey)) return true;
        if (seatKey === "GUERRA") return tag.includes("GUERRA") || role.includes("guerra") || role.includes("defensa");
        if (seatKey === "COMERCIO") return tag.includes("COMERCIO") || role.includes("comercio");
        if (seatKey === "EXPANSIÓN") return tag.includes("EXPANS") || tag.includes("I+D") || tag.includes("ASTILLERO") || role.includes("estacion") || role.includes("astillero");
        if (seatKey === "INTEL") return a.is_lead || tag.includes("INTEL") || role.includes("intel") || role.includes("diplom");
        return role.includes(seatKey.toLowerCase());
      });
      state.targetAdvisors = match ? [match.id] : [];
    } else {
      state.targetAdvisors = [];
    }
    renderCouncilGrid();

    if (wantDelib && getTargetedAdvisors().length >= 2) {
      state.deliberateMode = true;
      if (els.btnDelibMode) {
        els.btnDelibMode.setAttribute("aria-pressed", "true");
        els.btnDelibMode.textContent = "🧠 Deliberar: ON";
      }
    }

    setMissionControlOpen(false).catch(() => {});
    if (opts.autoSend !== false && !state.busy) {
      sendMessage(promptText);
    } else {
      els.chatInput.value = promptText;
      els.chatInput.focus();
      els.chatInput.style.height = "auto";
      els.chatInput.style.height = Math.min(els.chatInput.scrollHeight, 160) + "px";
      if (state.busy) {
        toast("El consejo está ocupado; consulta preparada en el cuadro de texto.");
      }
    }
  }

  function renderMissionControl() {
    const view = els.missionControlView;
    if (!view || !state.missionViewOpen) return;

    const c = state.campaign || { affiliation: "independent", objective: "", objectives: [], chronicle: [], checklist: [] };
    const goals = getCampaignObjectives(c);
    const tasks = Array.isArray(c.checklist) ? c.checklist : [];
    const chronicle = Array.isArray(c.chronicle) ? c.chronicle : [];
    const x4Missions = Array.isArray(state.cachedSnapshotDetails?.raw?.missions)
      ? state.cachedSnapshotDetails.raw.missions
      : [];
    const x4MissionsCount = state.cachedSnapshotDetails?.has_snapshot
      ? x4Missions.length
      : Number(state.snapshot?.missions_count || 0);

    const univ = state.config?.universe === "swi" ? "swi" : "vanilla";
    const affList = state.affiliations?.[univ] || [];
    const affOpts = affList
      .map((a) => `<option value="${escapeHtml(a.id)}" ${a.id === c.affiliation ? "selected" : ""}>${escapeHtml(a.label)}</option>`)
      .join("");

    const openGoals = goals.filter((g) => g.status !== "completed");
    const doneGoals = goals.filter((g) => g.status === "completed");
    const openTasks = tasks.filter((t) => !t.done);
    const doneTasks = tasks.filter((t) => t.done);
    const primary = getPrimaryObjective(c);

    if (state.mcSelectedGoalId && !goals.some((g) => g.id === state.mcSelectedGoalId)) {
      state.mcSelectedGoalId = null;
    }
    if (!state.mcSelectedGoalId && goals.length) {
      state.mcSelectedGoalId = (primary || openGoals[0] || goals[0]).id;
    }
    const selectedGoal = goals.find((g) => g.id === state.mcSelectedGoalId) || null;
    const goalMap = new Map(goals.map((g) => [g.id, g]));

    const primaryHtml = primary
      ? `
        <div class="mc-kpi-card is-hero">
          <div class="mc-kpi-label">★ DIRECTIVA PRINCIPAL DEL CONSEJO</div>
          <div class="mc-kpi-hero-title">${escapeHtml(primary.title)}</div>
          <div class="mc-progress-track"><div class="mc-progress-fill" style="width:${Number(primary.progress || 0)}%"></div></div>
          <div class="mc-kpi-sub">
            <span><strong class="mono">${Number(primary.progress || 0)}%</strong> • ${escapeHtml(MC_SEAT_LABELS[primary.seat] || primary.seat || "Mesa Completa")} • ${escapeHtml(MC_HORIZON_LABELS[primary.horizon] || "Medio plazo")}</span>
            <div class="inline-actions">
              <button type="button" class="hud-btn hud-btn-xs" id="mc-hero-inspect">Abrir ficha</button>
              <button type="button" class="hud-btn hud-btn-xs hud-btn-primary" id="mc-hero-council">💬 Consultar Mesa</button>
            </div>
          </div>
        </div>
      `
      : `
        <div class="mc-kpi-card is-hero">
          <div class="mc-kpi-label">★ DIRECTIVA PRINCIPAL DEL CONSEJO</div>
          <div class="mc-kpi-hero-title" style="color:var(--text-dim)">Sin objetivo principal definido</div>
          <div class="mc-kpi-sub">
            <span>Crea un objetivo estratégico o pide al Consejo que proponga prioridades.</span>
            <button type="button" class="hud-btn hud-btn-xs hud-btn-primary" id="mc-hero-new">+ Crear Objetivo</button>
          </div>
        </div>
      `;

    let tabBodyHtml = "";
    if (state.mcTab === "objectives") {
      tabBodyHtml = _buildMcObjectivesTabHtml(goals, tasks, chronicle, selectedGoal);
    } else if (state.mcTab === "tasks") {
      tabBodyHtml = _buildMcTasksTabHtml(goals, tasks, goalMap);
    } else if (state.mcTab === "chronicle") {
      tabBodyHtml = _buildMcChronicleTabHtml(goals, chronicle, goalMap);
    } else {
      tabBodyHtml = _buildMcX4MissionsTabHtml(x4Missions);
    }

    view.innerHTML = `
      <div class="mc-topbar">
        <div class="mc-title-group">
          <div class="mc-title-row">
            <h2 class="mc-title">🎯 CENTRO DE CONTROL DE MISIONES</h2>
            <span class="mc-badge">${univ === "swi" ? "STAR WARS INTERWORLDS" : "X4 VANILLA"}</span>
            <span class="mono" style="font-size:11px;color:var(--text-dim)">Rev #${Number(c.revision || 1)} • Sincronizado con los consejeros</span>
          </div>
          <div class="mc-subtitle">Gestiona objetivos estratégicos, operaciones vinculadas, bitácora persistente y misiones activas en X4 desde un único puesto de mando.</div>
        </div>
        <div class="mc-top-controls">
          <label class="mc-aff-wrap">
            <span>Filiación:</span>
            <select id="mc-aff-select" class="hud-select">${affOpts}</select>
          </label>
          <button type="button" class="hud-btn hud-btn-sm hud-btn-primary" id="mc-btn-new-goal">+ Nuevo Objetivo</button>
          <button type="button" class="hud-btn hud-btn-sm" id="mc-btn-sync-x4" title="Refrescar caché X4 (0 tokens)">🔄 Sync X4</button>
          <button type="button" class="hud-btn hud-btn-sm" id="mc-btn-back-comms">💬 Volver a Comms</button>
        </div>
      </div>

      <div class="mc-summary-grid">
        ${primaryHtml}
        <div class="mc-kpi-card">
          <div class="mc-kpi-label">Objetivos Campaña</div>
          <div class="mc-kpi-value">${openGoals.length} <span style="font-size:12px;font-weight:400;color:var(--text-dim)">activos</span></div>
          <div class="mc-kpi-sub"><span>${doneGoals.length} completados</span></div>
        </div>
        <div class="mc-kpi-card">
          <div class="mc-kpi-label">Operaciones / Tareas</div>
          <div class="mc-kpi-value">${openTasks.length} <span style="font-size:12px;font-weight:400;color:var(--text-dim)">pendientes</span></div>
          <div class="mc-kpi-sub"><span>${doneTasks.length} completadas</span></div>
        </div>
        <div class="mc-kpi-card">
          <div class="mc-kpi-label">Contratos X4 en Vivo</div>
          <div class="mc-kpi-value">${state.snapshot?.has_snapshot ? x4MissionsCount : "—"}</div>
          <div class="mc-kpi-sub"><span>${state.snapshot?.has_snapshot ? "En partida actual" : "Sin snapshot X4"}</span></div>
        </div>
      </div>

      <div class="mc-tabs">
        <button type="button" class="hud-btn hud-btn-sm ${state.mcTab === "objectives" ? "hud-btn-primary" : ""}" data-mc-tab="objectives">🎯 Objetivos de Campaña (${openGoals.length})</button>
        <button type="button" class="hud-btn hud-btn-sm ${state.mcTab === "tasks" ? "hud-btn-primary" : ""}" data-mc-tab="tasks">☑ Operaciones y Tareas (${openTasks.length})</button>
        <button type="button" class="hud-btn hud-btn-sm ${state.mcTab === "chronicle" ? "hud-btn-primary" : ""}" data-mc-tab="chronicle">📌 Bitácora Estratégica (${chronicle.length})</button>
        <button type="button" class="hud-btn hud-btn-sm ${state.mcTab === "x4missions" ? "hud-btn-primary" : ""}" data-mc-tab="x4missions">🛰 Misiones X4 (${state.snapshot?.has_snapshot ? x4MissionsCount : "—"})</button>
      </div>

      <div class="mc-body" id="mc-body">${tabBodyHtml}</div>
    `;

    _bindMissionControlEvents(view, goals, tasks, chronicle, selectedGoal, x4Missions);
  }

  function _buildMcObjectivesTabHtml(goals, tasks, chronicle, selectedGoal) {
    const query = (state.mcGoalSearch || "").trim().toLowerCase();
    const flt = state.mcGoalFilter || "open";
    const filtered = goals.filter((g) => {
      if (flt === "open" && g.status === "completed") return false;
      if (["active", "planned", "paused", "completed"].includes(flt) && g.status !== flt) return false;
      if (query) {
        const hay = `${g.title || ""} ${g.description || ""} ${(g.tags || []).join(" ")} ${g.seat || ""}`.toLowerCase();
        if (!hay.includes(query)) return false;
      }
      return true;
    });

    const listCards = filtered.length
      ? filtered.map((g) => {
          const linkedTasks = tasks.filter((t) => t.goal_id === g.id);
          const doneCnt = linkedTasks.filter((t) => t.done).length;
          const stMeta = MC_STATUS_META[g.status] || MC_STATUS_META.active;
          const prMeta = MC_PRIO_META[g.priority] || MC_PRIO_META.normal;
          const isSel = selectedGoal && selectedGoal.id === g.id && state.mcGoalFormMode !== "create";
          return `
            <button type="button" class="mc-goal-card prio-${escapeHtml(g.priority || "normal")} ${g.status === "completed" ? "is-completed" : ""} ${isSel ? "is-selected" : ""}" data-select-goal="${escapeHtml(g.id)}">
              <div class="mc-goal-card-top">
                <div class="inline-actions" style="flex-wrap:wrap">
                  ${g.is_primary ? '<span class="mc-badge primary">★ PRINCIPAL</span>' : ""}
                  <span class="mc-badge ${stMeta.cls}">${stMeta.label}</span>
                  <span class="mc-badge ${prMeta.cls}">${prMeta.label}</span>
                </div>
                <span class="mono" style="font-size:11px;color:var(--text-dim)">${Number(g.progress || 0)}%</span>
              </div>
              <div class="mc-goal-title">${escapeHtml(g.title)}</div>
              ${g.description ? `<div class="mc-goal-desc-preview">${escapeHtml(g.description)}</div>` : ""}
              <div class="mc-progress-track"><div class="mc-progress-fill" style="width:${Number(g.progress || 0)}%"></div></div>
              <div class="mc-goal-meta-row">
                <span>${escapeHtml(MC_SEAT_LABELS[g.seat] || g.seat || "Mesa")}</span>
                <span>${linkedTasks.length ? `☑ ${doneCnt}/${linkedTasks.length} tareas` : escapeHtml(MC_HORIZON_LABELS[g.horizon] || "")}</span>
              </div>
            </button>
          `;
        }).join("")
      : '<div class="mc-empty-state">No hay objetivos en este filtro.<br/>Pulsa <strong>+ Nuevo Objetivo</strong> o pide al Consejo que trace una campaña.</div>';

    let rightPaneHtml = "";
    if (state.mcGoalFormMode === "create" || (state.mcGoalFormMode === "edit" && selectedGoal)) {
      const g = state.mcGoalFormMode === "edit" ? selectedGoal : {
        title: "", description: "", status: "active", priority: "high", horizon: "medium", seat: "COUNCIL",
        is_primary: goals.length === 0, progress: 0, progress_mode: "auto", notes: "", tags: [],
      };
      rightPaneHtml = `
        <div class="mc-detail-pane">
          <div class="mc-detail-header">
            <div>
              <div class="mc-kpi-label">${state.mcGoalFormMode === "create" ? "NUEVO OBJETIVO ESTRATÉGICO" : `EDITAR OBJETIVO [${escapeHtml(g.id)}]`}</div>
              <h3 class="mc-detail-title">${state.mcGoalFormMode === "create" ? "Definir Misión de Campaña" : escapeHtml(g.title)}</h3>
            </div>
            <button type="button" class="hud-btn hud-btn-sm" id="mc-form-cancel">Cancelar</button>
          </div>
          <div class="field-row">
            <label for="mc-f-title">Título del objetivo</label>
            <input id="mc-f-title" class="hud-input" maxlength="160" placeholder="Ej. Levantar complejo de componentes de casco y astillero en Argon Primero" value="${escapeHtml(g.title || "")}" />
          </div>
          <div class="field-row">
            <label for="mc-f-desc">Descripción táctica, requisitos y criterio de éxito</label>
            <textarea id="mc-f-desc" class="hud-textarea" style="min-height:110px;font-family:var(--font-sans);font-size:13.5px" placeholder="Detalla alcance, sectores objetivo, presupuesto previsto, reglas de enfrentamiento o fases clave...">${escapeHtml(g.description || "")}</textarea>
          </div>
          <div class="mc-form-grid">
            <div class="field-row">
              <label for="mc-f-status">Estado</label>
              <select id="mc-f-status" class="hud-select">
                <option value="active" ${g.status === "active" ? "selected" : ""}>En curso</option>
                <option value="planned" ${g.status === "planned" ? "selected" : ""}>Planificado</option>
                <option value="paused" ${g.status === "paused" ? "selected" : ""}>En pausa</option>
                <option value="completed" ${g.status === "completed" ? "selected" : ""}>Completado</option>
              </select>
            </div>
            <div class="field-row">
              <label for="mc-f-priority">Prioridad</label>
              <select id="mc-f-priority" class="hud-select">
                <option value="critical" ${g.priority === "critical" ? "selected" : ""}>Crítica</option>
                <option value="high" ${g.priority === "high" ? "selected" : ""}>Alta</option>
                <option value="normal" ${g.priority === "normal" ? "selected" : ""}>Normal</option>
                <option value="low" ${g.priority === "low" ? "selected" : ""}>Baja</option>
              </select>
            </div>
            <div class="field-row">
              <label for="mc-f-horizon">Horizonte</label>
              <select id="mc-f-horizon" class="hud-select">
                <option value="short" ${g.horizon === "short" ? "selected" : ""}>Corto plazo</option>
                <option value="medium" ${g.horizon === "medium" ? "selected" : ""}>Medio plazo</option>
                <option value="long" ${g.horizon === "long" ? "selected" : ""}>Largo plazo</option>
              </select>
            </div>
            <div class="field-row">
              <label for="mc-f-seat">Sillón / Área responsable</label>
              <select id="mc-f-seat" class="hud-select">
                <option value="COUNCIL" ${g.seat === "COUNCIL" ? "selected" : ""}>Mesa Completa</option>
                ${buildSeatSelectOptionsHtml(g.seat)}
              </select>
            </div>
          </div>
          <div class="mc-form-grid">
            <div class="field-row">
              <label for="mc-f-tags">Etiquetas (separadas por coma)</label>
              <input id="mc-f-tags" class="hud-input" placeholder="Astillero, Xenon, Logística" value="${escapeHtml((g.tags || []).join(", "))}" />
            </div>
            <div class="field-row">
              <label for="mc-f-progress">Progreso inicial / actual (%)</label>
              <input id="mc-f-progress" class="hud-input" type="number" min="0" max="100" value="${Number(g.progress || 0)}" />
            </div>
          </div>
          <div class="field-row">
            <label for="mc-f-notes">Notas operativas o condiciones del Consejo</label>
            <textarea id="mc-f-notes" class="hud-textarea" style="min-height:74px;font-family:var(--font-sans);font-size:13px" placeholder="Acuerdos, reservas de liquidez, requisitos diplomáticos...">${escapeHtml(g.notes || "")}</textarea>
          </div>
          <label class="checkbox-row">
            <input type="checkbox" id="mc-f-primary" ${g.is_primary ? "checked" : ""} />
            <span>Fijar como Objetivo Principal (Directiva suprema mostrada arriba e inyectada prioritariamente al Consejo)</span>
          </label>
          <div class="inline-actions" style="justify-content:flex-end">
            <button type="button" class="hud-btn" id="mc-form-cancel-2">Cancelar</button>
            <button type="button" class="hud-btn hud-btn-primary" id="mc-form-save">💾 Guardar Objetivo</button>
          </div>
        </div>
      `;
    } else if (selectedGoal) {
      const g = selectedGoal;
      const stMeta = MC_STATUS_META[g.status] || MC_STATUS_META.active;
      const prMeta = MC_PRIO_META[g.priority] || MC_PRIO_META.normal;
      const linkedTasks = tasks.filter((t) => t.goal_id === g.id);
      const linkedDone = linkedTasks.filter((t) => t.done).length;
      const linkedChr = chronicle.filter((ch) => ch.goal_id === g.id);
      const isAutoProg = linkedTasks.length > 0 && g.progress_mode !== "manual";

      rightPaneHtml = `
        <div class="mc-detail-pane">
          <div class="mc-detail-header">
            <div style="flex:1;min-width:240px">
              <div class="inline-actions" style="flex-wrap:wrap;gap:6px">
                ${g.is_primary ? '<span class="mc-badge primary">★ PRINCIPAL</span>' : ""}
                <span class="mc-badge ${stMeta.cls}">${stMeta.label}</span>
                <span class="mc-badge ${prMeta.cls}">PRIORIDAD ${prMeta.label}</span>
                <span class="mc-badge">${escapeHtml(MC_SEAT_LABELS[g.seat] || g.seat || "Mesa")}</span>
                <span class="mc-badge">${escapeHtml(MC_HORIZON_LABELS[g.horizon] || "Medio plazo")}</span>
                <span class="mono" style="font-size:11px;color:var(--text-dim)">ID: ${escapeHtml(g.id)}</span>
              </div>
              <h3 class="mc-detail-title">${escapeHtml(g.title)}</h3>
              ${(g.tags || []).length ? `<div class="alert-rule-meta" style="margin-top:6px">${g.tags.map((tg) => `<span class="tag-chip">#${escapeHtml(tg)}</span>`).join("")}</div>` : ""}
            </div>
            <div class="mc-detail-actions">
              ${!g.is_primary && g.status !== "completed" ? '<button type="button" class="hud-btn hud-btn-sm" id="mc-g-primary">⭐ Principal</button>' : ""}
              ${g.status !== "completed" ? '<button type="button" class="hud-btn hud-btn-sm" id="mc-g-complete">✅ Completar</button>' : '<button type="button" class="hud-btn hud-btn-sm" id="mc-g-reopen">↺ Reabrir</button>'}
              <button type="button" class="hud-btn hud-btn-sm hud-btn-primary" id="mc-g-edit">✏ Editar</button>
              <button type="button" class="hud-btn hud-btn-sm hud-btn-danger" id="mc-g-delete">🗑</button>
            </div>
          </div>

          <div class="mc-council-cta-bar">
            <button type="button" class="hud-btn hud-btn-sm hud-btn-primary" id="mc-g-ask-council">💬 Evaluar con el Consejo</button>
            <button type="button" class="hud-btn hud-btn-sm" id="mc-g-delib-plan">🧠 Deliberar plan por fases</button>
            <button type="button" class="hud-btn hud-btn-sm" id="mc-g-break-tasks">☑ Pedir tareas al Consejo</button>
          </div>

          ${g.description ? `<div class="mc-detail-description">${escapeHtml(g.description)}</div>` : '<div class="mc-detail-description" style="color:var(--text-dim)">Sin descripción detallada todavía. Usa <strong>✏ Editar</strong> para documentar criterios de victoria o alcance.</div>'}
          ${g.notes ? `<div class="mc-notes-box"><strong>Notas operativas:</strong>\n${escapeHtml(g.notes)}</div>` : ""}

          <div class="mc-progress-panel">
            <div class="mc-subpanel-head">
              <span class="mc-subpanel-title">Progreso de Misión — ${Number(g.progress || 0)}%</span>
              <span class="mono" style="font-size:11px;color:var(--text-dim)">
                ${isAutoProg ? `Automático según tareas (${linkedDone}/${linkedTasks.length})` : "Control manual"}
              </span>
            </div>
            <div class="mc-progress-track"><div class="mc-progress-fill" style="width:${Number(g.progress || 0)}%"></div></div>
            <div class="mc-progress-controls">
              <input type="range" id="mc-g-prog-range" min="0" max="100" step="5" value="${Number(g.progress || 0)}" />
              <button type="button" class="hud-btn hud-btn-xs" data-set-prog="25">25%</button>
              <button type="button" class="hud-btn hud-btn-xs" data-set-prog="50">50%</button>
              <button type="button" class="hud-btn hud-btn-xs" data-set-prog="75">75%</button>
              <button type="button" class="hud-btn hud-btn-xs" data-set-prog="100">100%</button>
              ${linkedTasks.length && g.progress_mode === "manual" ? '<button type="button" class="hud-btn hud-btn-xs" id="mc-g-prog-auto">↻ Auto por tareas</button>' : ""}
            </div>
          </div>

          <div class="mc-subpanel">
            <div class="mc-subpanel-head">
              <span class="mc-subpanel-title">Operaciones vinculadas (${linkedDone}/${linkedTasks.length})</span>
            </div>
            <div class="mc-inline-row">
              <input id="mc-g-new-task" class="hud-input" placeholder="Añadir operación concreta para este objetivo..." />
              <select id="mc-g-new-task-seat" class="hud-select" style="width:auto">
                <option value="">Cualquier sillón</option>
                <option value="GUERRA">Guerra</option>
                <option value="COMERCIO">Comercio</option>
                <option value="EXPANSIÓN">Expansión / I+D</option>
                <option value="INTEL">Inteligencia</option>
              </select>
              <button type="button" class="hud-btn hud-btn-sm hud-btn-primary" id="mc-g-add-task">+ Añadir</button>
            </div>
            <div style="display:flex;flex-direction:column;gap:6px">
              ${linkedTasks.length ? linkedTasks.map((t) => `
                <div class="mc-task-card ${t.done ? "done" : ""}">
                  <input type="checkbox" ${t.done ? "checked" : ""} data-mc-tog-task="${escapeHtml(t.id)}" />
                  <div>
                    <div class="mc-task-text">${escapeHtml(t.text)}</div>
                    <div class="mc-task-sub">
                      ${t.seat ? `<span class="mc-badge">${escapeHtml(t.seat)}</span>` : ""}
                      ${t.priority === "high" ? '<span class="mc-badge high">ALTA</span>' : ""}
                      <span>${escapeHtml(t.source || "Director")}</span>
                    </div>
                  </div>
                  <button type="button" class="hud-btn hud-btn-xs hud-btn-danger" data-mc-del-task="${escapeHtml(t.id)}">✕</button>
                </div>
              `).join("") : '<span style="font-size:12.5px;color:var(--text-dim)">Sin tareas vinculadas. Añade una manualmente o pulsa <strong>☑ Pedir tareas al Consejo</strong>.</span>'}
            </div>
          </div>

          <div class="mc-subpanel">
            <div class="mc-subpanel-head">
              <span class="mc-subpanel-title">Bitácora de este objetivo (${linkedChr.length})</span>
            </div>
            <div class="mc-inline-row">
              <input id="mc-g-new-chr" class="hud-input" placeholder="Fijar acuerdo, hito o advertencia de esta misión..." />
              <select id="mc-g-new-chr-cat" class="hud-select" style="width:auto">
                <option value="acuerdo">Acuerdo</option>
                <option value="doctrina">Doctrina</option>
                <option value="hito">Hito</option>
                <option value="riesgo">Riesgo</option>
              </select>
              <button type="button" class="hud-btn hud-btn-sm" id="mc-g-add-chr">📌 Fijar</button>
            </div>
            <div style="display:flex;flex-direction:column;gap:6px">
              ${linkedChr.length ? linkedChr.map((ch) => `
                <div class="mc-chronicle-card">
                  <div class="mc-chronicle-head">
                    <div class="inline-actions">
                      <span class="mc-badge">${escapeHtml(MC_CHR_CATS[ch.category] || "📌 Nota")}</span>
                      <strong style="font-size:12px;color:var(--cyan)">${escapeHtml(ch.author || "Director")}</strong>
                      <span class="mono" style="font-size:10.5px;color:var(--text-dim)">${escapeHtml(ch.created_at || "")}</span>
                    </div>
                    <button type="button" class="hud-btn hud-btn-xs hud-btn-danger" data-mc-del-chr="${escapeHtml(ch.id)}">✕</button>
                  </div>
                  <div class="mc-chronicle-body">${escapeHtml(ch.text)}</div>
                </div>
              `).join("") : '<span style="font-size:12.5px;color:var(--text-dim)">Sin entradas en bitácora para este objetivo.</span>'}
            </div>
          </div>
        </div>
      `;
    } else {
      rightPaneHtml = `
        <div class="mc-detail-pane">
          <div class="mc-empty-state">
            <p style="margin-top:0"><strong>El Centro de Misiones está listo.</strong></p>
            <p>Crea tu primer objetivo de campaña (por ejemplo, construir un astillero, asegurar un sector Xenon o financiar una flota) para que toda la mesa del Consejo coordine sus recomendaciones y mantenga tareas vinculadas automáticamente.</p>
            <div class="inline-actions" style="justify-content:center;margin-top:10px">
              <button type="button" class="hud-btn hud-btn-primary" id="mc-empty-new">+ Crear Primer Objetivo</button>
              <button type="button" class="hud-btn" id="mc-empty-ask">💬 Pedir al Consejo que proponga objetivos</button>
            </div>
          </div>
        </div>
      `;
    }

    return `
      <div class="mc-objectives-split">
        <div class="mc-list-pane">
          <div class="mc-filter-bar">
            <input id="mc-goal-search" class="hud-input" placeholder="Buscar objetivo, sector o etiqueta..." value="${escapeHtml(state.mcGoalSearch || "")}" />
            <div class="filter-pills">
              <button type="button" class="hud-btn hud-btn-xs ${flt === "open" ? "hud-btn-primary" : ""}" data-mc-gfilter="open">Abiertos</button>
              <button type="button" class="hud-btn hud-btn-xs ${flt === "active" ? "hud-btn-primary" : ""}" data-mc-gfilter="active">En curso</button>
              <button type="button" class="hud-btn hud-btn-xs ${flt === "planned" ? "hud-btn-primary" : ""}" data-mc-gfilter="planned">Planificados</button>
              <button type="button" class="hud-btn hud-btn-xs ${flt === "completed" ? "hud-btn-primary" : ""}" data-mc-gfilter="completed">Completados</button>
              <button type="button" class="hud-btn hud-btn-xs ${flt === "all" ? "hud-btn-primary" : ""}" data-mc-gfilter="all">Todos (${goals.length})</button>
            </div>
          </div>
          <div class="mc-goal-list-scroll">${listCards}</div>
        </div>
        ${rightPaneHtml}
      </div>
    `;
  }

  function _buildMcTasksTabHtml(goals, tasks, goalMap) {
    const goalOpts = [`<option value="">Sin objetivo vinculado</option>`]
      .concat(goals.filter((g) => g.status !== "completed").map((g) => `<option value="${escapeHtml(g.id)}">${escapeHtml(g.title)}</option>`))
      .join("");
    const filterGoalOpts = [`<option value="all">Todos los objetivos</option>`, `<option value="none" ${state.mcTaskFilterGoal === "none" ? "selected" : ""}>Generales (sin objetivo)</option>`]
      .concat(goals.map((g) => `<option value="${escapeHtml(g.id)}" ${state.mcTaskFilterGoal === g.id ? "selected" : ""}>${escapeHtml(g.title)}</option>`))
      .join("");

    const filtered = tasks.filter((t) => {
      if (state.mcTaskFilterStatus === "pending" && t.done) return false;
      if (state.mcTaskFilterStatus === "done" && !t.done) return false;
      if (state.mcTaskFilterGoal === "none" && t.goal_id) return false;
      if (!["all", "none"].includes(state.mcTaskFilterGoal) && t.goal_id !== state.mcTaskFilterGoal) return false;
      if (state.mcTaskFilterSeat !== "all" && (t.seat || "") !== state.mcTaskFilterSeat) return false;
      return true;
    });

    const cards = filtered.length
      ? filtered.map((t) => {
          const g = t.goal_id ? goalMap.get(t.goal_id) : null;
          if (state.mcEditingTaskId === t.id) {
            const editGoalOpts = [`<option value="">Sin objetivo vinculado</option>`]
              .concat(goals.map((gl) => `<option value="${escapeHtml(gl.id)}" ${gl.id === t.goal_id ? "selected" : ""}>${escapeHtml(gl.title)}</option>`))
              .join("");
            return `
              <div class="mc-subpanel">
                <div class="mc-inline-row">
                  <input id="mc-edit-task-text" class="hud-input" value="${escapeHtml(t.text || "")}" />
                  <select id="mc-edit-task-goal" class="hud-select" style="width:auto;max-width:260px">${editGoalOpts}</select>
                  <select id="mc-edit-task-prio" class="hud-select" style="width:auto">
                    <option value="high" ${t.priority === "high" ? "selected" : ""}>Alta</option>
                    <option value="normal" ${t.priority === "normal" || !t.priority ? "selected" : ""}>Normal</option>
                    <option value="low" ${t.priority === "low" ? "selected" : ""}>Baja</option>
                  </select>
                  <select id="mc-edit-task-seat" class="hud-select" style="width:auto">
                    <option value="">Sin sillón</option>
                    ${buildSeatSelectOptionsHtml(t.seat)}
                  </select>
                  <button type="button" class="hud-btn hud-btn-sm hud-btn-primary" data-mc-save-task="${escapeHtml(t.id)}">💾 Guardar</button>
                  <button type="button" class="hud-btn hud-btn-sm" id="mc-cancel-edit-task">Cancelar</button>
                </div>
              </div>
            `;
          }
          return `
            <div class="mc-task-card ${t.done ? "done" : ""}">
              <input type="checkbox" ${t.done ? "checked" : ""} data-mc-tog-task="${escapeHtml(t.id)}" />
              <div>
                <div class="mc-task-text">${escapeHtml(t.text)}</div>
                <div class="mc-task-sub">
                  ${g ? `<span class="mc-badge">🎯 ${escapeHtml(g.title)}</span>` : ""}
                  ${t.seat ? `<span class="mc-badge">${escapeHtml(t.seat)}</span>` : ""}
                  ${t.priority === "high" ? '<span class="mc-badge high">PRIORIDAD ALTA</span>' : ""}
                  <span>Origen: ${escapeHtml(t.source || "Director")}</span>
                  <span class="mono">${escapeHtml(t.created_at || "")}</span>
                </div>
              </div>
              <div class="inline-actions">
                <button type="button" class="hud-btn hud-btn-xs" data-mc-edit-task="${escapeHtml(t.id)}" title="Editar / vincular objetivo">✏</button>
                <button type="button" class="hud-btn hud-btn-xs hud-btn-danger" data-mc-del-task="${escapeHtml(t.id)}" title="Eliminar">✕</button>
              </div>
            </div>
          `;
        }).join("")
      : '<div class="mc-empty-state">No hay tareas que coincidan con los filtros actuales.</div>';

    return `
      <div style="display:flex;flex-direction:column;gap:12px">
        <div class="mc-subpanel">
          <div class="mc-subpanel-head">
            <span class="mc-subpanel-title">Nueva Operación / Tarea del Comandante</span>
            <button type="button" class="hud-btn hud-btn-xs hud-btn-warn" id="mc-t-clear-done">Limpiar completadas</button>
          </div>
          <div class="mc-inline-row">
            <input id="mc-t-new-text" class="hud-input" placeholder="Describe la acción operativa a realizar..." />
            <select id="mc-t-new-goal" class="hud-select" style="width:auto;max-width:250px">${goalOpts}</select>
            <select id="mc-t-new-prio" class="hud-select" style="width:auto">
              <option value="normal">Prioridad Normal</option>
              <option value="high">Prioridad Alta</option>
              <option value="low">Prioridad Baja</option>
            </select>
            <select id="mc-t-new-seat" class="hud-select" style="width:auto">
              <option value="">Sillón: General</option>
              ${buildSeatSelectOptionsHtml("")}
            </select>
            <button type="button" class="hud-btn hud-btn-sm hud-btn-primary" id="mc-t-add-btn">+ Añadir Tarea</button>
          </div>
        </div>

        <div class="mc-inline-row" style="justify-content:space-between">
          <div class="filter-pills">
            <button type="button" class="hud-btn hud-btn-xs ${state.mcTaskFilterStatus === "pending" ? "hud-btn-primary" : ""}" data-mc-tfstat="pending">Pendientes</button>
            <button type="button" class="hud-btn hud-btn-xs ${state.mcTaskFilterStatus === "done" ? "hud-btn-primary" : ""}" data-mc-tfstat="done">Completadas</button>
            <button type="button" class="hud-btn hud-btn-xs ${state.mcTaskFilterStatus === "all" ? "hud-btn-primary" : ""}" data-mc-tfstat="all">Todas (${tasks.length})</button>
          </div>
          <div class="inline-actions" style="flex-wrap:wrap">
            <select id="mc-t-filter-goal" class="hud-select" style="width:auto;max-width:240px">${filterGoalOpts}</select>
            <select id="mc-t-filter-seat" class="hud-select" style="width:auto">
              <option value="all">Todas las áreas</option>
              ${buildSeatSelectOptionsHtml(state.mcTaskFilterSeat)}
            </select>
          </div>
        </div>

        <div style="display:flex;flex-direction:column;gap:8px">${cards}</div>
      </div>
    `;
  }

  function _buildMcChronicleTabHtml(goals, chronicle, goalMap) {
    const goalOpts = [`<option value="">General de campaña</option>`]
      .concat(goals.map((g) => `<option value="${escapeHtml(g.id)}">${escapeHtml(g.title)}</option>`))
      .join("");
    const cat = state.mcChrFilterCat || "all";
    const filtered = chronicle.filter((ch) => (cat === "all" ? true : (ch.category || "acuerdo") === cat));

    const cards = filtered.length
      ? filtered.map((ch) => {
          const g = ch.goal_id ? goalMap.get(ch.goal_id) : null;
          if (state.mcEditingChrId === ch.id) {
            const editGoalOpts = [`<option value="">General de campaña</option>`]
              .concat(goals.map((gl) => `<option value="${escapeHtml(gl.id)}" ${gl.id === ch.goal_id ? "selected" : ""}>${escapeHtml(gl.title)}</option>`))
              .join("");
            return `
              <div class="mc-chronicle-card">
                <textarea id="mc-edit-chr-text" class="hud-textarea" style="min-height:74px;font-family:var(--font-sans);font-size:13.5px">${escapeHtml(ch.text || "")}</textarea>
                <div class="mc-inline-row" style="justify-content:space-between">
                  <div class="inline-actions">
                    <select id="mc-edit-chr-cat" class="hud-select" style="width:auto">
                      <option value="acuerdo" ${ch.category === "acuerdo" ? "selected" : ""}>Acuerdo</option>
                      <option value="doctrina" ${ch.category === "doctrina" ? "selected" : ""}>Doctrina</option>
                      <option value="hito" ${ch.category === "hito" ? "selected" : ""}>Hito</option>
                      <option value="riesgo" ${ch.category === "riesgo" ? "selected" : ""}>Riesgo</option>
                    </select>
                    <select id="mc-edit-chr-goal" class="hud-select" style="width:auto;max-width:250px">${editGoalOpts}</select>
                  </div>
                  <div class="inline-actions">
                    <button type="button" class="hud-btn hud-btn-sm" id="mc-cancel-edit-chr">Cancelar</button>
                    <button type="button" class="hud-btn hud-btn-sm hud-btn-primary" data-mc-save-chr="${escapeHtml(ch.id)}">💾 Guardar</button>
                  </div>
                </div>
              </div>
            `;
          }
          return `
            <div class="mc-chronicle-card">
              <div class="mc-chronicle-head">
                <div class="inline-actions" style="flex-wrap:wrap">
                  <span class="mc-badge">${escapeHtml(MC_CHR_CATS[ch.category] || "📌 Nota")}</span>
                  <strong style="font-size:12.5px;color:var(--cyan)">${escapeHtml(ch.author || "Director")}</strong>
                  ${g ? `<span class="mc-badge">🎯 ${escapeHtml(g.title)}</span>` : ""}
                  <span class="mono" style="font-size:11px;color:var(--text-dim)">${escapeHtml(ch.created_at || "")}</span>
                </div>
                <div class="inline-actions">
                  <button type="button" class="hud-btn hud-btn-xs" data-mc-edit-chr="${escapeHtml(ch.id)}">✏</button>
                  <button type="button" class="hud-btn hud-btn-xs hud-btn-danger" data-mc-del-chr="${escapeHtml(ch.id)}">✕</button>
                </div>
              </div>
              <div class="mc-chronicle-body">${escapeHtml(ch.text)}</div>
            </div>
          `;
        }).join("")
      : '<div class="mc-empty-state">No hay entradas fijadas en la Bitácora. Usa 📌 en cualquier respuesta del consejo o añade una arriba.</div>';

    return `
      <div style="display:flex;flex-direction:column;gap:12px">
        <div class="mc-subpanel">
          <div class="mc-subpanel-head">
            <span class="mc-subpanel-title">Nueva entrada en Bitácora Estratégica (sobrevive a 🧹 Memoria)</span>
          </div>
          <div class="mc-inline-row">
            <input id="mc-c-new-text" class="hud-input" placeholder="Anota una doctrina, pacto diplomático, hito o regla persistente..." />
            <select id="mc-c-new-cat" class="hud-select" style="width:auto">
              <option value="acuerdo">Acuerdo</option>
              <option value="doctrina">Doctrina</option>
              <option value="hito">Hito</option>
              <option value="riesgo">Riesgo</option>
            </select>
            <select id="mc-c-new-goal" class="hud-select" style="width:auto;max-width:250px">${goalOpts}</select>
            <button type="button" class="hud-btn hud-btn-sm hud-btn-primary" id="mc-c-add-btn">📌 Fijar Nota</button>
          </div>
        </div>
        <div class="filter-pills">
          <button type="button" class="hud-btn hud-btn-xs ${cat === "all" ? "hud-btn-primary" : ""}" data-mc-cf="all">Todas (${chronicle.length})</button>
          <button type="button" class="hud-btn hud-btn-xs ${cat === "acuerdo" ? "hud-btn-primary" : ""}" data-mc-cf="acuerdo">Acuerdos</button>
          <button type="button" class="hud-btn hud-btn-xs ${cat === "doctrina" ? "hud-btn-primary" : ""}" data-mc-cf="doctrina">Doctrina</button>
          <button type="button" class="hud-btn hud-btn-xs ${cat === "hito" ? "hud-btn-primary" : ""}" data-mc-cf="hito">Hitos</button>
          <button type="button" class="hud-btn hud-btn-xs ${cat === "riesgo" ? "hud-btn-primary" : ""}" data-mc-cf="riesgo">Riesgos</button>
        </div>
        <div style="display:flex;flex-direction:column;gap:8px">${cards}</div>
      </div>
    `;
  }

  function _buildMcX4MissionsTabHtml(missions) {
    if (!state.snapshot?.has_snapshot && !state.cachedSnapshotDetails?.has_snapshot) {
      return `
        <div class="mc-empty-state">
          <p style="margin-top:0"><strong>Sin snapshot de X4 en caché.</strong></p>
          <p>Conecta el puente MCP con tu partida de X4 abierta y pulsa <strong>🔄 Sync X4</strong> para ver aquí todas las misiones activas de la partida (0 tokens de IA).</p>
        </div>
      `;
    }
    if (!state.cachedSnapshotDetails) {
      return '<div class="mc-empty-state">Cargando contratos y misiones en caché...</div>';
    }
    if (!missions.length) {
      return '<div class="mc-empty-state">No tienes misiones activas registradas actualmente dentro de X4.</div>';
    }
    return `
      <div class="mc-x4mission-grid">
        ${missions.map((m, idx) => {
          const reward = Number(m.reward || 0);
          return `
            <div class="mc-x4mission-card">
              <div>
                <div class="mc-goal-card-top" style="margin-bottom:6px">
                  <span class="mc-badge high">${escapeHtml(m.faction || "Independiente")}</span>
                  <span class="mono" style="font-size:11px;color:var(--text-dim)">${escapeHtml(m.type || "Misión")} • Dif. ${escapeHtml(String(m.difficulty ?? "?"))}</span>
                </div>
                <div class="mc-goal-title">${escapeHtml(m.name || "Misión sin nombre")}</div>
                ${reward > 0 ? `<div class="mono" style="font-size:12px;color:var(--green);margin-top:4px">Recompensa: ${reward.toLocaleString("es-ES")} Cr</div>` : ""}
                ${m.description ? `<p style="font-size:12.5px;line-height:1.45;color:var(--text-dim);margin:8px 0 0">${escapeHtml(m.description)}</p>` : ""}
              </div>
              <div class="inline-actions" style="flex-wrap:wrap">
                <button type="button" class="hud-btn hud-btn-xs hud-btn-primary" data-mc-import-x4="${idx}">🎯 Importar como Objetivo</button>
                <button type="button" class="hud-btn hud-btn-xs" data-mc-analyze-x4="${idx}">💬 Consultar Consejo</button>
              </div>
            </div>
          `;
        }).join("")}
      </div>
    `;
  }

  function _bindMissionControlEvents(view, goals, tasks, chronicle, selectedGoal, x4Missions) {
    $("mc-btn-back-comms")?.addEventListener("click", () => {
      setMissionControlOpen(false).catch(() => {});
    });
    $("mc-btn-sync-x4")?.addEventListener("click", () => {
      loadX4MissionsForMissionControl(true);
    });
    $("mc-aff-select")?.addEventListener("change", async (e) => {
      try {
        const res = await api("/api/campaign/meta", {
          method: "POST",
          body: JSON.stringify({ affiliation: e.target.value }),
        });
        state.campaign = res.campaign;
        renderCampaignHudIndicators();
        toast("Filiación estratégica actualizada.");
      } catch (err) { toast(err.message); }
    });

    const startCreateGoal = () => {
      state.mcTab = "objectives";
      state.mcGoalFormMode = "create";
      renderMissionControl();
      setTimeout(() => $("mc-f-title")?.focus(), 20);
    };
    $("mc-btn-new-goal")?.addEventListener("click", startCreateGoal);
    $("mc-hero-new")?.addEventListener("click", startCreateGoal);
    $("mc-empty-new")?.addEventListener("click", startCreateGoal);

    $("mc-hero-inspect")?.addEventListener("click", () => {
      const p = getPrimaryObjective();
      if (!p) return;
      state.mcTab = "objectives";
      state.mcGoalFormMode = null;
      state.mcSelectedGoalId = p.id;
      renderMissionControl();
    });
    $("mc-hero-council")?.addEventListener("click", () => {
      const p = getPrimaryObjective();
      if (!p) return;
      dispatchToCouncilFromMission(
        `Revisemos nuestro Objetivo Principal [${p.id}] "${p.title}" (progreso actual ${Number(p.progress || 0)}%). ¿Cuál es el movimiento estratégico más sólido ahora mismo y qué riesgos o sinergias ves?`,
        { seat: p.seat || "COUNCIL" }
      );
    });
    $("mc-empty-ask")?.addEventListener("click", () => {
      dispatchToCouncilFromMission(
        "Analiza nuestra situación actual y propón 2 o 3 objetivos estratégicos de campaña realistas usando etiquetas `[OBJETIVO_NUEVO: ...]` para poblar nuestro Centro de Misiones.",
        { deliberate: true, seat: "COUNCIL" }
      );
    });

    view.querySelectorAll("[data-mc-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.mcTab = btn.dataset.mcTab;
        state.mcGoalFormMode = null;
        renderMissionControl();
        if (state.mcTab === "x4missions" && state.snapshot?.has_snapshot && !state.cachedSnapshotDetails) {
          loadX4MissionsForMissionControl(false);
        }
      });
    });

    // Objectives tab bindings
    $("mc-goal-search")?.addEventListener("input", (e) => {
      state.mcGoalSearch = e.target.value;
      const curPos = e.target.selectionStart;
      renderMissionControl();
      const inp = $("mc-goal-search");
      if (inp) {
        inp.focus();
        try { inp.setSelectionRange(curPos, curPos); } catch {}
      }
    });
    view.querySelectorAll("[data-mc-gfilter]").forEach((b) => {
      b.addEventListener("click", () => {
        state.mcGoalFilter = b.dataset.mcGfilter;
        renderMissionControl();
      });
    });
    view.querySelectorAll("[data-select-goal]").forEach((b) => {
      b.addEventListener("click", () => {
        state.mcSelectedGoalId = b.dataset.selectGoal;
        state.mcGoalFormMode = null;
        renderMissionControl();
      });
    });

    // Create / Edit goal form bindings
    const cancelGoalForm = () => {
      state.mcGoalFormMode = null;
      renderMissionControl();
    };
    $("mc-form-cancel")?.addEventListener("click", cancelGoalForm);
    $("mc-form-cancel-2")?.addEventListener("click", cancelGoalForm);
    $("mc-form-save")?.addEventListener("click", async () => {
      const payload = {
        title: ($("mc-f-title")?.value || "").trim(),
        description: ($("mc-f-desc")?.value || "").trim(),
        status: $("mc-f-status")?.value || "active",
        priority: $("mc-f-priority")?.value || "high",
        horizon: $("mc-f-horizon")?.value || "medium",
        seat: $("mc-f-seat")?.value || "COUNCIL",
        tags: ($("mc-f-tags")?.value || "").split(",").map((s) => s.trim()).filter(Boolean),
        progress: Number($("mc-f-progress")?.value || 0),
        notes: ($("mc-f-notes")?.value || "").trim(),
        is_primary: Boolean($("mc-f-primary")?.checked),
      };
      if (!payload.title) {
        toast("El título del objetivo es obligatorio.");
        $("mc-f-title")?.focus();
        return;
      }
      try {
        let res;
        if (state.mcGoalFormMode === "edit" && selectedGoal) {
          res = await api("/api/campaign/objectives/update", {
            method: "POST",
            body: JSON.stringify({ id: selectedGoal.id, ...payload }),
          });
          toast("🎯 Objetivo actualizado.");
        } else {
          res = await api("/api/campaign/objectives/add", {
            method: "POST",
            body: JSON.stringify(payload),
          });
          toast("🎯 Objetivo creado en Centro de Misiones.");
        }
        state.campaign = res.campaign;
        if (res.objective?.id) state.mcSelectedGoalId = res.objective.id;
        state.mcGoalFormMode = null;
        renderCampaignHudIndicators();
        renderMissionControl();
      } catch (err) { toast(err.message); }
    });

    // Dossier actions for selected goal
    if (selectedGoal && !state.mcGoalFormMode) {
      const gid = selectedGoal.id;
      $("mc-g-edit")?.addEventListener("click", () => {
        state.mcGoalFormMode = "edit";
        renderMissionControl();
        setTimeout(() => $("mc-f-title")?.focus(), 20);
      });
      $("mc-g-primary")?.addEventListener("click", async () => {
        const res = await api("/api/campaign/objectives/primary", { method: "POST", body: JSON.stringify({ id: gid }) });
        state.campaign = res.campaign;
        renderCampaignHudIndicators();
        renderMissionControl();
        toast("⭐ Fijado como Objetivo Principal.");
      });
      $("mc-g-complete")?.addEventListener("click", async () => {
        const res = await api("/api/campaign/objectives/update", { method: "POST", body: JSON.stringify({ id: gid, status: "completed", progress: 100 }) });
        state.campaign = res.campaign;
        renderCampaignHudIndicators();
        renderMissionControl();
        toast("✅ Objetivo marcado como completado.");
      });
      $("mc-g-reopen")?.addEventListener("click", async () => {
        const res = await api("/api/campaign/objectives/update", { method: "POST", body: JSON.stringify({ id: gid, status: "active", progress_mode: "auto" }) });
        state.campaign = res.campaign;
        renderCampaignHudIndicators();
        renderMissionControl();
        toast("↺ Objetivo reabierto.");
      });
      $("mc-g-delete")?.addEventListener("click", async () => {
        if (!confirm(`¿Eliminar el objetivo "${selectedGoal.title}"? Las tareas vinculadas quedarán como generales.`)) return;
        const res = await api("/api/campaign/objectives/delete", { method: "POST", body: JSON.stringify({ id: gid }) });
        state.campaign = res.campaign;
        state.mcSelectedGoalId = null;
        renderCampaignHudIndicators();
        renderMissionControl();
        toast("Objetivo eliminado.");
      });

      const updateProgress = async (val, mode = "manual") => {
        const res = await api("/api/campaign/objectives/update", {
          method: "POST",
          body: JSON.stringify({
            id: gid,
            progress: Number(val),
            progress_mode: mode,
            status: Number(val) >= 100 ? "completed" : (selectedGoal.status === "completed" ? "active" : undefined),
          }),
        });
        state.campaign = res.campaign;
        renderCampaignHudIndicators();
        renderMissionControl();
      };
      $("mc-g-prog-range")?.addEventListener("change", (e) => { updateProgress(e.target.value, "manual").catch((err) => toast(err.message)); });
      view.querySelectorAll("[data-set-prog]").forEach((b) => {
        b.addEventListener("click", () => { updateProgress(b.dataset.setProg, "manual").catch((err) => toast(err.message)); });
      });
      $("mc-g-prog-auto")?.addEventListener("click", async () => {
        const res = await api("/api/campaign/objectives/update", { method: "POST", body: JSON.stringify({ id: gid, progress_mode: "auto" }) });
        state.campaign = res.campaign;
        renderCampaignHudIndicators();
        renderMissionControl();
      });

      $("mc-g-ask-council")?.addEventListener("click", () => {
        dispatchToCouncilFromMission(
          `Evalúa nuestro objetivo [${gid}] "${selectedGoal.title}" (${selectedGoal.description ? `alcance: ${selectedGoal.description.slice(0, 180)}; ` : ""}progreso ${Number(selectedGoal.progress || 0)}%). ¿Qué riesgos, oportunidades o ajustes recomiendas?`,
          { seat: selectedGoal.seat || "COUNCIL" }
        );
      });
      $("mc-g-delib-plan")?.addEventListener("click", () => {
        dispatchToCouncilFromMission(
          `Deliberad en mesa interna un plan por fases para el objetivo [${gid}] "${selectedGoal.title}"${selectedGoal.description ? ` (${selectedGoal.description.slice(0, 220)})` : ""}. Al cerrar vuestra respuesta pública final, registra los pasos accionables con etiquetas \`[TAREA: texto | objetivo=${gid}]\` y cualquier acuerdo clave con \`[BITACORA: ... | objetivo=${gid}]\`.`,
          { deliberate: true, seat: "COUNCIL" }
        );
      });
      $("mc-g-break-tasks")?.addEventListener("click", () => {
        dispatchToCouncilFromMission(
          `Desglosa el objetivo [${gid}] "${selectedGoal.title}" en 3 o 5 operaciones concretas y añade directamente cada una al Centro de Misiones usando etiquetas \`[TAREA: descripción breve | objetivo=${gid} | prioridad=high/normal | area=...]\`.`,
          { seat: selectedGoal.seat || "COUNCIL" }
        );
      });

      $("mc-g-add-task")?.addEventListener("click", async () => {
        const txt = ($("mc-g-new-task")?.value || "").trim();
        if (!txt) return;
        const seat = $("mc-g-new-task-seat")?.value || "";
        const res = await api("/api/campaign/checklist/add", {
          method: "POST",
          body: JSON.stringify({ text: txt, source: "Director", goal_id: gid, seat }),
        });
        state.campaign = res.campaign;
        renderCampaignHudIndicators();
        renderMissionControl();
      });
      $("mc-g-add-chr")?.addEventListener("click", async () => {
        const txt = ($("mc-g-new-chr")?.value || "").trim();
        if (!txt) return;
        const cat = $("mc-g-new-chr-cat")?.value || "acuerdo";
        const res = await api("/api/campaign/chronicle/add", {
          method: "POST",
          body: JSON.stringify({ text: txt, author: "Director", goal_id: gid, category: cat }),
        });
        state.campaign = res.campaign;
        renderCampaignHudIndicators();
        renderMissionControl();
      });
    }

    // Shared Task toggle/delete/edit bindings (Objectives dossier & Tasks tab)
    view.querySelectorAll("[data-mc-tog-task]").forEach((cb) => {
      cb.addEventListener("change", async () => {
        const res = await api("/api/campaign/checklist/toggle", {
          method: "POST",
          body: JSON.stringify({ id: cb.dataset.mcTogTask, done: cb.checked }),
        });
        state.campaign = res.campaign;
        renderCampaignHudIndicators();
        renderMissionControl();
      });
    });
    view.querySelectorAll("[data-mc-del-task]").forEach((b) => {
      b.addEventListener("click", async () => {
        const res = await api("/api/campaign/checklist/delete", {
          method: "POST",
          body: JSON.stringify({ id: b.dataset.mcDelTask }),
        });
        state.campaign = res.campaign;
        renderCampaignHudIndicators();
        renderMissionControl();
      });
    });
    view.querySelectorAll("[data-mc-edit-task]").forEach((b) => {
      b.addEventListener("click", () => {
        state.mcEditingTaskId = b.dataset.mcEditTask;
        renderMissionControl();
      });
    });
    $("mc-cancel-edit-task")?.addEventListener("click", () => {
      state.mcEditingTaskId = null;
      renderMissionControl();
    });
    view.querySelectorAll("[data-mc-save-task]").forEach((b) => {
      b.addEventListener("click", async () => {
        const res = await api("/api/campaign/checklist/update", {
          method: "POST",
          body: JSON.stringify({
            id: b.dataset.mcSaveTask,
            text: ($("mc-edit-task-text")?.value || "").trim(),
            goal_id: $("mc-edit-task-goal")?.value || "",
            priority: $("mc-edit-task-prio")?.value || "normal",
            seat: $("mc-edit-task-seat")?.value || "",
          }),
        });
        state.campaign = res.campaign;
        state.mcEditingTaskId = null;
        renderCampaignHudIndicators();
        renderMissionControl();
      });
    });

    // Tasks Tab bindings
    $("mc-t-add-btn")?.addEventListener("click", async () => {
      const txt = ($("mc-t-new-text")?.value || "").trim();
      if (!txt) return;
      const res = await api("/api/campaign/checklist/add", {
        method: "POST",
        body: JSON.stringify({
          text: txt,
          source: "Director",
          goal_id: $("mc-t-new-goal")?.value || "",
          priority: $("mc-t-new-prio")?.value || "normal",
          seat: $("mc-t-new-seat")?.value || "",
        }),
      });
      state.campaign = res.campaign;
      renderCampaignHudIndicators();
      renderMissionControl();
    });
    $("mc-t-clear-done")?.addEventListener("click", async () => {
      const res = await api("/api/campaign/checklist/delete", { method: "POST", body: JSON.stringify({ clear_done: true }) });
      state.campaign = res.campaign;
      renderCampaignHudIndicators();
      renderMissionControl();
      toast("Tareas completadas eliminadas.");
    });
    view.querySelectorAll("[data-mc-tfstat]").forEach((b) => {
      b.addEventListener("click", () => { state.mcTaskFilterStatus = b.dataset.mcTfstat; renderMissionControl(); });
    });
    $("mc-t-filter-goal")?.addEventListener("change", (e) => { state.mcTaskFilterGoal = e.target.value; renderMissionControl(); });
    $("mc-t-filter-seat")?.addEventListener("change", (e) => { state.mcTaskFilterSeat = e.target.value; renderMissionControl(); });

    // Shared Chronicle delete/edit + Tab bindings
    view.querySelectorAll("[data-mc-del-chr]").forEach((b) => {
      b.addEventListener("click", async () => {
        const res = await api("/api/campaign/chronicle/delete", { method: "POST", body: JSON.stringify({ id: b.dataset.mcDelChr }) });
        state.campaign = res.campaign;
        renderCampaignHudIndicators();
        renderMissionControl();
      });
    });
    view.querySelectorAll("[data-mc-edit-chr]").forEach((b) => {
      b.addEventListener("click", () => {
        state.mcEditingChrId = b.dataset.mcEditChr;
        renderMissionControl();
      });
    });
    $("mc-cancel-edit-chr")?.addEventListener("click", () => {
      state.mcEditingChrId = null;
      renderMissionControl();
    });
    view.querySelectorAll("[data-mc-save-chr]").forEach((b) => {
      b.addEventListener("click", async () => {
        const res = await api("/api/campaign/chronicle/update", {
          method: "POST",
          body: JSON.stringify({
            id: b.dataset.mcSaveChr,
            text: ($("mc-edit-chr-text")?.value || "").trim(),
            category: $("mc-edit-chr-cat")?.value || "acuerdo",
            goal_id: $("mc-edit-chr-goal")?.value || "",
          }),
        });
        state.campaign = res.campaign;
        state.mcEditingChrId = null;
        renderCampaignHudIndicators();
        renderMissionControl();
      });
    });
    $("mc-c-add-btn")?.addEventListener("click", async () => {
      const txt = ($("mc-c-new-text")?.value || "").trim();
      if (!txt) return;
      const res = await api("/api/campaign/chronicle/add", {
        method: "POST",
        body: JSON.stringify({
          text: txt,
          author: "Director",
          category: $("mc-c-new-cat")?.value || "acuerdo",
          goal_id: $("mc-c-new-goal")?.value || "",
        }),
      });
      state.campaign = res.campaign;
      renderCampaignHudIndicators();
      renderMissionControl();
    });
    view.querySelectorAll("[data-mc-cf]").forEach((b) => {
      b.addEventListener("click", () => { state.mcChrFilterCat = b.dataset.mcCf; renderMissionControl(); });
    });

    // Live X4 Missions Tab bindings
    view.querySelectorAll("[data-mc-import-x4]").forEach((b) => {
      b.addEventListener("click", async () => {
        const m = x4Missions[Number(b.dataset.mcImportX4)];
        if (!m) return;
        const descParts = [
          m.description || "",
          `Facción: ${m.faction || "N/A"} | Tipo: ${m.type || "Misión"} | Dificultad: ${m.difficulty ?? "?"}`,
          Number(m.reward || 0) > 0 ? `Recompensa: ${Number(m.reward).toLocaleString("es-ES")} Cr` : "",
        ].filter(Boolean);
        try {
          const res = await api("/api/campaign/objectives/add", {
            method: "POST",
            body: JSON.stringify({
              title: m.name || "Misión X4",
              description: descParts.join("\n"),
              status: "active",
              priority: "high",
              horizon: "short",
              seat: "COUNCIL",
              tags: ["X4 Contrato", m.faction || "Misión"].filter(Boolean),
            }),
          });
          state.campaign = res.campaign;
          state.mcTab = "objectives";
          if (res.objective?.id) state.mcSelectedGoalId = res.objective.id;
          renderCampaignHudIndicators();
          renderMissionControl();
          toast("🎯 Misión importada al Centro de Misiones.");
        } catch (err) { toast(err.message); }
      });
    });
    view.querySelectorAll("[data-mc-analyze-x4]").forEach((b) => {
      b.addEventListener("click", () => {
        const m = x4Missions[Number(b.dataset.mcAnalyzeX4)];
        if (!m) return;
        dispatchToCouncilFromMission(
          `Analicemos la misión activa en X4 "${m.name || "?"}" (facción: ${m.faction || "N/A"}, tipo: ${m.type || "N/A"}, dificultad: ${m.difficulty ?? "?"}, recompensa: ${Number(m.reward || 0).toLocaleString("es-ES")} Cr${m.description ? ` — ${m.description}` : ""}). ¿Nos conviene priorizarla, con qué medios y si merece entrar al Centro de Misiones?`,
          { seat: "COUNCIL" }
        );
      });
    });
  }

  async function openCampaignModal(initialTab = "objectives") {
    await setMissionControlOpen(true, initialTab);
  }

  async function openAlertsModal(initialTab = "rules") {
    if (state.activeView !== "alerts") {
      state.activeView = "alerts";
      state.missionViewOpen = false;
      if (!els.modalBackdrop?.hidden) closeModal();
      els.navBtns?.forEach((b) => b.classList.toggle("is-active", b.dataset.view === "alerts"));
      els.viewPanes?.forEach((p) => p.classList.toggle("is-active", p.id === "view-alerts"));
      if (els.topbarViewTitle) els.topbarViewTitle.textContent = VIEW_TITLES.alerts;
    }
    let data = await api("/api/alerts");
    state.alertsState = data.alerts_state;
    renderAlertsButtonBadge();
    let presets = data.presets || [];
    let activeTab = ["rules", "system", "snoozed", "history"].includes(initialTab) ? initialTab : (state.alertsTab || "rules");
    state.alertsTab = activeTab;
    let editingRule = null;
    let testResultHtml = "";
    const hostEl = els.alertsStage || els.modalBody;

    const blankRule = () => ({
      id: "",
      name: "",
      enabled: true,
      sector_scope: "specific",
      sector_ids: [],
      sector_names: [],
      ship_macros: [],
      ship_classes: [],
      ship_name_query: "",
      faction_mode: "non_player",
      factions: [],
      trigger_mode: "on_enter",
      min_count: 1,
      level: "warn",
      priority: "high",
      voice_mode: "inherit",
      advisor_id: "auto",
    });

    const normPriority = (r) => {
      const p = String(r?.priority || "").toLowerCase();
      if (["high", "normal", "low"].includes(p)) return p;
      return String(r?.level || "").toLowerCase() === "info" ? "low" : "high";
    };

    const priorityLabel = (p) => (
      p === "high" ? "🚨 Prioritaria (interrumpe)" : p === "low" ? "ℹ Baja" : "⚠ Normal"
    );

    const formatRuleSummaryTags = (r) => {
      const cat = state.alertsState?.known_catalog || {};
      const secMap = new Map((cat.sectors || []).map((s) => [String(s.id), s.name]));
      const shipMap = new Map((cat.ships || []).map((s) => [String(s.macro), s.name]));
      const facMap = new Map((cat.factions || []).map((f) => [String(f.id).toLowerCase(), f.name]));
      const tags = [];

      if (r.sector_scope === "all_known") tags.push("Sectores: Cobertura satélite/radar");
      else if (r.sector_scope === "player_assets") tags.push("Sectores: Con activos propios");
      else {
        const snames = (r.sector_ids || []).map((id) => secMap.get(String(id)) || id);
        if (!snames.length && (r.sector_names || []).length) snames.push(...r.sector_names);
        tags.push(`Sectores: ${snames.length ? snames.slice(0, 2).join(", ") + (snames.length > 2 ? ` +${snames.length - 2}` : "") : "Ninguno"}`);
      }

      const shParts = [];
      if ((r.ship_macros || []).length) {
        const firsts = r.ship_macros.slice(0, 2).map((m) => shipMap.get(m) || m);
        shParts.push(firsts.join(", ") + (r.ship_macros.length > 2 ? ` +${r.ship_macros.length - 2}` : ""));
      }
      if ((r.ship_classes || []).length) {
        shParts.push("Tamaños " + r.ship_classes.map((c) => c.replace("ship_", "").toUpperCase()).join("/"));
      }
      if (r.ship_name_query) shParts.push(`Modelo "${r.ship_name_query}"`);
      tags.push(`Naves: ${shParts.length ? shParts.join(" + ") : "Cualquiera"}`);

      const fm = r.faction_mode || "non_player";
      const fmLbl = {
        non_player: "No propias",
        hostile_only: "Solo hostiles/piratas",
        pirate_only: "Solo piratas",
        specific_factions: `Facción: ${(r.factions || []).map((f) => facMap.get(f.toLowerCase()) || f).slice(0, 2).join(", ") || "—"}`,
        any: "Todas (incl. propias)",
      }[fm] || fm;
      tags.push(fmLbl);

      if (r.voice_mode === "always") tags.push("🔊 Voz siempre");
      else if (r.voice_mode === "silent") tags.push("🔇 Silenciosa");
      return tags;
    };

    const renderChecklist = (boxId, items, selectedSet, filterText, onlySelected, formatSub) => {
      const box = $(boxId);
      if (!box) return;
      const q = (filterText || "").trim().toLowerCase();
      const filtered = items.filter((it) => {
        if (onlySelected && !selectedSet.has(it.key)) return false;
        if (!q) return true;
        return `${it.label} ${it.sub || ""}`.toLowerCase().includes(q);
      });
      box.innerHTML = filtered.length
        ? filtered.map((it) => `
            <label class="picker-item">
              <input type="checkbox" data-pick="${escapeHtml(it.key)}" ${selectedSet.has(it.key) ? "checked" : ""} />
              <span>${escapeHtml(it.label)}</span>
              ${formatSub ? `<span class="picker-item-sub">${escapeHtml(formatSub(it))}</span>` : ""}
            </label>
          `).join("")
        : `<span style="color:var(--text-dim);font-size:11px;padding:4px">${items.length ? "Sin coincidencias en el filtro." : "Catálogo vacío. Conecta X4 y pulsa 🔄 Actualizar conocidos."}</span>`;
      box.querySelectorAll("input[data-pick]").forEach((cb) => {
        cb.addEventListener("change", () => {
          if (cb.checked) selectedSet.add(cb.dataset.pick);
          else selectedSet.delete(cb.dataset.pick);
          const countEl = $(`${boxId}-count`);
          if (countEl) countEl.textContent = String(selectedSet.size);
        });
      });
      const countEl = $(`${boxId}-count`);
      if (countEl) countEl.textContent = String(selectedSet.size);
      return filtered;
    };

    const renderTestResults = (res) => {
      if (!res) return "";
      const list = res.results || [];
      if (!list.length) {
        return `<div class="alerts-test-box">🧪 Resultado (${res.live ? "X4 en vivo" : "caché"}): sin coincidencias visibles bajo niebla de guerra ahora mismo.</div>`;
      }
      const blocks = list.map((item) => {
        const secs = Object.entries(item.by_sector || {});
        if (!secs.length) {
          return `<div><strong>${escapeHtml(item.rule_name || "Regla")}:</strong> 0 naves visibles coinciden ahora.</div>`;
        }
        return `
          <div><strong>${escapeHtml(item.rule_name || "Regla")}:</strong> ${item.count} nave(s) visibles ahora:
            <ul style="margin:4px 0 0;padding-left:18px">
              ${secs.map(([sec, shs]) => `<li><strong>${escapeHtml(sec)}</strong>: ${shs.map((s) => `${escapeHtml(s.name)}${s.model && !s.name.toLowerCase().includes(s.model.toLowerCase()) ? ` [${escapeHtml(s.model)}]` : ""} (${escapeHtml(s.owner)})`).join(", ")}</li>`).join("")}
            </ul>
          </div>
        `;
      }).join("");
      return `<div class="alerts-test-box">🧪 <strong>Prueba (${res.live ? "X4 en vivo" : "caché"}, ${res.scanned_count || 0} naves escaneadas):</strong>${blocks}</div>`;
    };

    const readDraftFromForm = (draft) => {
      draft.name = $("al-ed-name")?.value.trim() || "";
      draft.sector_scope = $("al-ed-scope")?.value || "specific";
      draft.ship_name_query = $("al-ed-query")?.value.trim() || "";
      draft.faction_mode = $("al-ed-fmode")?.value || "non_player";
      draft.trigger_mode = $("al-ed-tmode")?.value || "on_enter";
      draft.min_count = Number($("al-ed-mincnt")?.value || 1);
      draft.priority = $("al-ed-priority")?.value || "high";
      draft.level = draft.priority === "low" ? "info" : "warn";
      draft.voice_mode = $("al-ed-voice")?.value || "inherit";
      draft.advisor_id = $("al-ed-adv")?.value || "auto";
      draft.ship_classes = Array.from(hostEl.querySelectorAll("input[name='al-cls']:checked")).map((c) => c.value);
      return draft;
    };

    const renderModalBody = () => {
      const astate = state.alertsState || {};
      const cat = astate.known_catalog || {};
      const sectors = cat.sectors || [];
      const ships = cat.ships || [];
      const factions = cat.factions || [];
      const rules = astate.custom_rules || [];
      const sys = astate.system_rules || {};
      const snoozed = astate.snoozed || [];
      const hist = astate.history || [];

      const passiveOn = state.config?.passive_alerts !== false;
      const voiceOn = Boolean(state.config?.passive_alerts_voice);
      const interruptOn = state.config?.passive_alerts_interrupt !== false;
      const univLabel = state.config?.universe === "swi" ? "SWI" : "X4 Vanilla";

      let tabHtml = "";
      if (activeTab === "rules") {
        const presetsHtml = (presets || []).map((p) => `
          <div class="preset-card">
            <div>
              <div class="preset-card-title">${escapeHtml(p.badge || "⚡")} ${escapeHtml(p.title)}</div>
              <div class="preset-card-desc">${escapeHtml(p.description)}</div>
            </div>
            <div class="preset-card-actions">
              <button type="button" class="hud-btn hud-btn-xs hud-btn-primary" data-preset-add="${escapeHtml(p.id)}">⚡ Activar</button>
              <button type="button" class="hud-btn hud-btn-xs" data-preset-edit="${escapeHtml(p.id)}">✏ Ajustar</button>
            </div>
          </div>
        `).join("");

        const rulesHtml = rules.length
          ? rules.map((r) => {
              const rp = normPriority(r);
              const prioCls = rp === "high" ? "prio" : rp === "normal" ? "warn" : "";
              const icon = rp === "high" ? "🚨" : rp === "normal" ? "⚠" : "ℹ";
              return `
              <div class="alert-rule-card ${r.enabled === false ? "disabled" : ""}">
                <input type="checkbox" data-rule-tog="${escapeHtml(r.id)}" ${r.enabled !== false ? "checked" : ""} title="Activar o pausar regla" />
                <div>
                  <div style="font-size:12.5px;font-weight:700">${icon} ${escapeHtml(r.name || "Regla sin nombre")}</div>
                  <div class="alert-rule-meta">
                    <span class="tag-chip ${prioCls}">${escapeHtml(priorityLabel(rp))}</span>
                    ${formatRuleSummaryTags(r).map((t) => `<span class="tag-chip ${rp === "low" ? "" : "warn"}">${escapeHtml(t)}</span>`).join("")}
                  </div>
                </div>
                <div class="inline-actions">
                  <button type="button" class="hud-btn hud-btn-xs" data-rule-test="${escapeHtml(r.id)}" title="Probar contra radar actual">🧪</button>
                  <button type="button" class="hud-btn hud-btn-xs" data-rule-edit="${escapeHtml(r.id)}" title="Editar regla">✏</button>
                  <button type="button" class="hud-btn hud-btn-xs hud-btn-danger" data-rule-del="${escapeHtml(r.id)}" title="Eliminar regla">🗑</button>
                </div>
              </div>
            `;
            }).join("")
          : `<div style="font-size:12px;color:var(--text-dim);padding:6px 2px">No hay reglas personalizadas todavía. Usa un <strong>Preset</strong> arriba o pulsa <strong>+ Nueva regla manual</strong>.</div>`;

        let editorHtml = "";
        if (editingRule) {
          const activeAdvs = (state.roster?.advisors || []).filter((a) => a.active);
          const advOpts = [
            `<option value="auto" ${editingRule.advisor_id === "auto" ? "selected" : ""}>Automático (Guerra / Intel)</option>`,
            ...activeAdvs.map((a) => `<option value="${escapeHtml(a.id)}" ${editingRule.advisor_id === a.id ? "selected" : ""}>${escapeHtml(a.name)}</option>`),
          ].join("");

          editorHtml = `
            <div class="alert-editor-box" id="al-editor-box">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:8px">
                <strong style="font-size:12.5px;color:var(--cyan)">${editingRule.id ? "✏ EDITAR REGLA DE VIGILANCIA" : "➕ NUEVA REGLA DE VIGILANCIA (SIN SPOILERS)"}</strong>
                <button type="button" class="hud-btn hud-btn-xs" id="btn-al-cancel-edit">✕ Cerrar editor</button>
              </div>
              <div class="slider-grid">
                <div class="field-row">
                  <label for="al-ed-name">Nombre de la alerta (vacío = automático)</label>
                  <input id="al-ed-name" class="hud-input" placeholder="ej. Minotaur en Fin del Hereje" value="${escapeHtml(editingRule.name || "")}" />
                </div>
                <div class="field-row">
                  <label for="al-ed-scope">Sectores a vigilar</label>
                  <select id="al-ed-scope" class="hud-select">
                    <option value="specific" ${editingRule.sector_scope === "specific" ? "selected" : ""}>Sectores conocidos específicos</option>
                    <option value="player_assets" ${editingRule.sector_scope === "player_assets" ? "selected" : ""}>Sectores con tus naves/estaciones</option>
                    <option value="all_known" ${editingRule.sector_scope === "all_known" ? "selected" : ""}>Cualquier sector donde tengas satélite o radar propio</option>
                  </select>
                </div>
              </div>

              <div class="picker-grid-2">
                <div class="picker-box" id="al-sec-picker-box" ${editingRule.sector_scope === "specific" ? "" : "hidden"}>
                  <div style="display:flex;justify-content:space-between;align-items:center">
                    <strong style="font-size:11.5px">Sectores conocidos (${sectors.length})</strong>
                    <span class="mono" style="font-size:10.5px;color:var(--cyan)"><span id="al-sec-list-count">0</span> sel.</span>
                  </div>
                  <div class="picker-toolbar">
                    <input id="al-sec-search" class="hud-input" style="flex:1;min-width:120px" placeholder="🔍 Filtrar sector (ej. Fin del Hereje)..." />
                    <button type="button" class="hud-btn hud-btn-xs" id="btn-sec-mark">✓ Visibles</button>
                    <button type="button" class="hud-btn hud-btn-xs" id="btn-sec-clear">✕</button>
                  </div>
                  <div class="picker-list" id="al-sec-list"></div>
                </div>

                <div class="picker-box" style="${editingRule.sector_scope === "specific" ? "" : "grid-column:1 / -1"}">
                  <div style="display:flex;justify-content:space-between;align-items:center">
                    <strong style="font-size:11.5px">Naves conocidas (Enciclopedia: ${ships.length})</strong>
                    <span class="mono" style="font-size:10.5px;color:var(--cyan)"><span id="al-ship-list-count">0</span> modelos</span>
                  </div>
                  <div class="size-pill-row">
                    ${["ship_s", "ship_m", "ship_l", "ship_xl", "ship_xs"].map((cls) => `
                      <label class="size-pill"><input type="checkbox" name="al-cls" value="${cls}" ${(editingRule.ship_classes || []).includes(cls) ? "checked" : ""} /> ${cls.replace("ship_", "").toUpperCase()}</label>
                    `).join("")}
                    <input id="al-ed-query" class="hud-input" style="flex:1;min-width:130px" placeholder="Texto modelo opcional (ej. Minotaur)" value="${escapeHtml(editingRule.ship_name_query || "")}" />
                  </div>
                  <div class="picker-toolbar">
                    <input id="al-ship-search" class="hud-input" style="flex:1;min-width:120px" placeholder="🔍 Buscar modelo conocido (ej. Minotaur)..." />
                    <button type="button" class="hud-btn hud-btn-xs" id="btn-ship-mark" title="Seleccionar todos los modelos visibles en el filtro">✓ Visibles</button>
                    <button type="button" class="hud-btn hud-btn-xs" id="btn-ship-clear">✕</button>
                    <label style="font-size:11px;display:inline-flex;align-items:center;gap:3px"><input type="checkbox" id="chk-ship-onlysel" /> Sel.</label>
                  </div>
                  <div class="picker-list" id="al-ship-list"></div>
                </div>
              </div>

              <div class="slider-grid">
                <div class="field-row">
                  <label for="al-ed-fmode">Filtro de facción</label>
                  <select id="al-ed-fmode" class="hud-select">
                    <option value="non_player" ${editingRule.faction_mode === "non_player" ? "selected" : ""}>Cualquier nave ajena (excluir propias)</option>
                    <option value="hostile_only" ${editingRule.faction_mode === "hostile_only" ? "selected" : ""}>Solo facciones hostiles o piratas</option>
                    <option value="pirate_only" ${editingRule.faction_mode === "pirate_only" ? "selected" : ""}>Solo piratas / corsarios / saqueadores</option>
                    <option value="specific_factions" ${editingRule.faction_mode === "specific_factions" ? "selected" : ""}>Facciones conocidas específicas...</option>
                    <option value="any" ${editingRule.faction_mode === "any" ? "selected" : ""}>Cualquiera (incluidas propias)</option>
                  </select>
                </div>
                <div class="field-row">
                  <label for="al-ed-tmode">Cuándo avisar</label>
                  <div style="display:flex;gap:6px">
                    <select id="al-ed-tmode" class="hud-select" style="flex:1">
                      <option value="on_enter" ${editingRule.trigger_mode === "on_enter" ? "selected" : ""}>Al entrar / aparecer en radar (sin spam)</option>
                      <option value="count_gte" ${editingRule.trigger_mode === "count_gte" ? "selected" : ""}>Cuando haya al menos N naves</option>
                    </select>
                    <input type="number" id="al-ed-mincnt" class="hud-input mono" style="width:66px" min="1" max="99" value="${Number(editingRule.min_count || 1)}" ${editingRule.trigger_mode === "count_gte" ? "" : "hidden"} />
                  </div>
                </div>
              </div>

              <div class="picker-box" id="al-fac-picker-box" ${editingRule.faction_mode === "specific_factions" ? "" : "hidden"}>
                <div style="display:flex;justify-content:space-between;align-items:center">
                  <strong style="font-size:11.5px">Facciones conocidas (${factions.length})</strong>
                  <span class="mono" style="font-size:10.5px;color:var(--cyan)"><span id="al-fac-list-count">0</span> sel.</span>
                </div>
                <div class="picker-toolbar">
                  <input id="al-fac-search" class="hud-input" style="flex:1" placeholder="🔍 Filtrar facción..." />
                </div>
                <div class="picker-list" id="al-fac-list" style="max-height:120px"></div>
              </div>

              <div class="slider-grid" style="grid-template-columns:repeat(3,1fr)">
                <div class="field-row">
                  <label for="al-ed-priority">Prioridad</label>
                  <select id="al-ed-priority" class="hud-select">
                    <option value="high" ${normPriority(editingRule) === "high" ? "selected" : ""}>🚨 Prioritaria (interrumpe voz)</option>
                    <option value="normal" ${normPriority(editingRule) === "normal" ? "selected" : ""}>⚠ Normal (en cola)</option>
                    <option value="low" ${normPriority(editingRule) === "low" ? "selected" : ""}>ℹ Baja (informativa)</option>
                  </select>
                </div>
                <div class="field-row">
                  <label for="al-ed-voice">Locución por voz</label>
                  <select id="al-ed-voice" class="hud-select">
                    <option value="inherit" ${editingRule.voice_mode === "inherit" ? "selected" : ""}>Seguir ajuste global</option>
                    <option value="always" ${editingRule.voice_mode === "always" ? "selected" : ""}>🔊 Leer siempre por voz</option>
                    <option value="silent" ${editingRule.voice_mode === "silent" ? "selected" : ""}>🔇 Solo visual (sin voz)</option>
                  </select>
                </div>
                <div class="field-row">
                  <label for="al-ed-adv">Consejero que avisa</label>
                  <select id="al-ed-adv" class="hud-select">${advOpts}</select>
                </div>
              </div>

              <div style="display:flex;justify-content:flex-end;gap:8px">
                <button type="button" class="hud-btn hud-btn-sm" id="btn-al-test-draft">🧪 Probar regla ahora</button>
                <button type="button" class="hud-btn hud-btn-sm hud-btn-primary" id="btn-al-save-draft">💾 Guardar regla</button>
              </div>
            </div>
          `;
        }

        tabHtml = `
          <div>
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
              <span class="hud-tag" style="font-size:10.5px">⚡ PRESETS SIN SPOILERS (${univLabel})</span>
            </div>
            <div class="alerts-presets-grid">${presetsHtml}</div>
          </div>
          <hr style="border:none;border-top:1px solid var(--border);margin:2px 0" />
          <div>
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
              <span class="hud-tag" style="font-size:10.5px">📋 REGLAS PERSONALIZADAS (${rules.length})</span>
              <div class="inline-actions">
                <button type="button" class="hud-btn hud-btn-xs" id="btn-al-test-all">🧪 Probar activas</button>
                <button type="button" class="hud-btn hud-btn-xs hud-btn-primary" id="btn-al-new-rule">+ Nueva regla manual</button>
              </div>
            </div>
            <div class="alert-rules-list">${rulesHtml}</div>
          </div>
          ${testResultHtml}
          ${editorHtml}
        `;
      } else if (activeTab === "system") {
        const sysPrioSelect = (id, curVal) => {
          const v = ["high", "normal", "low"].includes(String(curVal)) ? String(curVal) : "normal";
          return `
            <select id="${id}" class="hud-select" style="width:180px">
              <option value="high" ${v === "high" ? "selected" : ""}>🚨 Prioritaria (interrumpe)</option>
              <option value="normal" ${v === "normal" ? "selected" : ""}>⚠ Normal (en cola)</option>
              <option value="low" ${v === "low" ? "selected" : ""}>ℹ Baja (informativa)</option>
            </select>
          `;
        };
        tabHtml = `
            <div class="sys-section-card">
              <div class="sys-section-title">🎚 Perfil de sensibilidad y nave del personaje</div>
              <div class="sys-alert-row">
                <label for="sys-profile">Perfil activo (filtra alertas pasivas y tono de consejeros):</label>
                <select id="sys-profile" class="hud-select" style="width:260px">
                  <option value="flight" ${(sys.sensitivity_profile || "balanced") === "flight" ? "selected" : ""}>🛸 Vuelo / Exploración (solo emergencias críticas)</option>
                  <option value="balanced" ${(sys.sensitivity_profile || "balanced") === "balanced" ? "selected" : ""}>⚖ Equilibrado (combate + fallos sistémicos)</option>
                  <option value="management" ${(sys.sensitivity_profile || "balanced") === "management" ? "selected" : ""}>📊 Gestión / Auditoría (mayor sensibilidad económica)</option>
                </select>
              </div>
              <div class="sys-alert-row">
                <label for="sys-player-ship-mode">Regla para la nave pilotada por tu personaje:</label>
                <select id="sys-player-ship-mode" class="hud-select" style="width:320px">
                  <option value="silent" ${(sys.player_ship_mode || "critical_only") === "silent" ? "selected" : ""}>🚫 Ignorar por completo alertas de mi nave actual</option>
                  <option value="critical_only" ${(sys.player_ship_mode || "critical_only") === "critical_only" ? "selected" : ""}>🛡 Solo emergencia crítica en mi nave (sin ruido en cabina)</option>
                  <option value="normal" ${(sys.player_ship_mode || "critical_only") === "normal" ? "selected" : ""}>🔔 Alertar igual que al resto de la flota</option>
                </select>
              </div>
            </div>

            <div class="sys-section-card">
              <div class="sys-section-title">⚔ Márgenes de combate, bandas muertas e histéresis</div>
              <div class="sys-tuning-grid">
                <label class="sys-tuning-field" title="Ignora rozaduras o disparos que bajen el casco por debajo de este % en combate">
                  <span>Margen combate casco ign. (%)</span>
                  <input type="number" id="sys-battle-hull-margin" class="hud-input mono" min="0" max="50" value="${Number(sys.battle_hull_margin_pct ?? 5)}" />
                </label>
                <label class="sys-tuning-field" title="Ignora impactos menores que bajen el escudo por debajo de este % (ej. 10% ignora rozaduras del 1%)">
                  <span>Margen combate escudo ign. (%)</span>
                  <input type="number" id="sys-battle-shield-margin" class="hud-input mono" min="0" max="80" value="${Number(sys.battle_shield_margin_pct ?? 10)}" />
                </label>
                <label class="sys-tuning-field" title="Umbral crítico inmediato de casco">
                  <span>Casco crítico (%)</span>
                  <input type="number" id="sys-hull-crit" class="hud-input mono" min="5" max="85" value="${Number(sys.hull_critical_threshold ?? 40)}" />
                </label>
                <label class="sys-tuning-field" title="Histéresis: hasta recuperar este % de casco no se reactiva la alerta">
                  <span>Recuperación hist. casco (%)</span>
                  <input type="number" id="sys-hull-rec" class="hud-input mono" min="50" max="99" value="${Number(sys.hull_recovery_threshold ?? 95)}" />
                </label>
                <label class="sys-tuning-field" title="Banda muerta mínima de caída de casco entre lecturas">
                  <span>Banda muerta casco (%)</span>
                  <input type="number" id="sys-hull-deadband" class="hud-input mono" min="0" max="50" value="${Number(sys.hull_deadband_pct ?? 6)}" />
                </label>
                <label class="sys-tuning-field" title="Histéresis de recuperación de escudos">
                  <span>Recuperación hist. escudos (%)</span>
                  <input type="number" id="sys-shield-rec" class="hud-input mono" min="30" max="99" value="${Number(sys.shield_recovery_threshold ?? 85)}" />
                </label>
                <label class="sys-tuning-field" title="Banda muerta mínima de caída de escudo">
                  <span>Banda muerta escudos (%)</span>
                  <input type="number" id="sys-shield-deadband" class="hud-input mono" min="0" max="60" value="${Number(sys.shield_deadband_pct ?? 20)}" />
                </label>
                <label class="sys-tuning-field" title="Tiempo mínimo de enfriamiento entre alertas repetidas por entidad">
                  <span>Cooldown entre alertas (s)</span>
                  <input type="number" id="sys-cooldown" class="hud-input mono" min="15" max="1800" step="15" value="${Number(sys.alert_cooldown_sec ?? 120)}" />
                </label>
                <label class="sys-tuning-field" title="Persistencia requerida antes de avisar de fallos transitorios de orden">
                  <span>Debounce órdenes (s)</span>
                  <input type="number" id="sys-debounce" class="hud-input mono" min="0" max="900" step="15" value="${Number(sys.debounce_seconds ?? 90)}" />
                </label>
              </div>
            </div>

            <div class="sys-section-card">
              <div class="sys-section-title">🔔 Eventos del sistema y prioridades</div>
              <div class="sys-alert-row">
                <label class="checkbox-row" style="margin:0"><input type="checkbox" id="sys-battle" ${sys.battle_start_end !== false ? "checked" : ""} /><span>⚔ Inicio y fin de batalla (respetando márgenes)</span></label>
                ${sysPrioSelect("sys-battle-prio", sys.battle_priority || "high")}
              </div>
              <div class="sys-alert-row">
                <label class="checkbox-row" style="margin:0"><input type="checkbox" id="sys-piracy" ${sys.pirate_cargo_harassment !== false ? "checked" : ""} /><span>🏴‍☠️ Acoso pirata y exigencias de soltar carga</span></label>
                ${sysPrioSelect("sys-piracy-prio", sys.piracy_priority || "high")}
              </div>
              <div class="sys-alert-row">
                <label class="checkbox-row" style="margin:0"><input type="checkbox" id="sys-lost" ${sys.ship_lost !== false ? "checked" : ""} /><span>💥 Pérdida / destrucción de nave propia</span></label>
                ${sysPrioSelect("sys-lost-prio", sys.ship_lost_priority || "high")}
              </div>
              <div class="sys-alert-row">
                <label class="checkbox-row" style="margin:0"><input type="checkbox" id="sys-hull" ${sys.hull_damage !== false ? "checked" : ""} /><span>🔧 Daño en casco (aviso normal por debajo del %)</span></label>
                <div class="sys-alert-ctrl">
                  <input type="number" id="sys-hull-thr" class="hud-input mono" style="width:74px" min="20" max="94" value="${Number(sys.hull_threshold ?? 75)}" />
                  ${sysPrioSelect("sys-hull-prio", sys.hull_priority || "normal")}
                </div>
              </div>
              <div class="sys-alert-row">
                <label class="checkbox-row" style="margin:0"><input type="checkbox" id="sys-shield" ${sys.shield_low !== false ? "checked" : ""} /><span>🛡 Escudos críticos fuera de batalla (%)</span></label>
                <div class="sys-alert-ctrl">
                  <input type="number" id="sys-shield-thr" class="hud-input mono" style="width:74px" min="5" max="90" value="${Number(sys.shield_threshold ?? 40)}" />
                  ${sysPrioSelect("sys-shield-prio", sys.shield_priority || "normal")}
                </div>
              </div>
              <div class="sys-alert-row">
                <label class="checkbox-row" style="margin:0"><input type="checkbox" id="sys-fail" ${sys.order_failure !== false ? "checked" : ""} /><span>⛔ Fallos sostenidos de órdenes (tras debounce)</span></label>
                ${sysPrioSelect("sys-fail-prio", sys.order_failure_priority || "normal")}
              </div>
              <div class="sys-alert-row">
                <label class="checkbox-row" style="margin:0"><input type="checkbox" id="sys-logistics" ${sys.logistics_systemic_alerts !== false ? "checked" : ""} /><span>📦 Bloqueos logísticos sistémicos (nunca por carguero suelto)</span></label>
                ${sysPrioSelect("sys-logistics-prio", sys.logistics_priority || "normal")}
              </div>
              <div class="sys-alert-row">
                <label class="checkbox-row" style="margin:0"><input type="checkbox" id="sys-station" ${sys.station_new !== false ? "checked" : ""} /><span>🏭 Nueva estación propia registrada</span></label>
                ${sysPrioSelect("sys-station-prio", sys.station_priority || "low")}
              </div>
              <div class="sys-alert-row">
                <label class="checkbox-row" style="margin:0"><input type="checkbox" id="sys-research" ${sys.research_done !== false ? "checked" : ""} /><span>🔬 Investigación I+D completada</span></label>
                ${sysPrioSelect("sys-research-prio", sys.research_priority || "low")}
              </div>
              <div class="sys-alert-row">
                <label class="checkbox-row" style="margin:0"><input type="checkbox" id="sys-money" ${sys.money_surplus !== false ? "checked" : ""} /><span>💰 Superávit destacado de caja (Cr mínimos)</span></label>
                <div class="sys-alert-ctrl">
                  <input type="number" id="sys-money-thr" class="hud-input mono" style="width:118px" min="50000" step="250000" value="${Number(sys.money_threshold ?? 5000000)}" />
                  ${sysPrioSelect("sys-money-prio", sys.money_priority || "low")}
                </div>
              </div>
            </div>

            <div class="sys-section-card">
              <div class="sys-section-title">📊 Tolerancia económica y logística comercial</div>
              <div class="sys-tuning-grid">
                <label class="sys-tuning-field" title="Ignorar micro-fluctuaciones de créditos inferiores a este % de la caja">
                  <span>Tolerancia caja (%)</span>
                  <input type="number" id="sys-money-pct" class="hud-input mono" min="0.5" max="50" step="0.5" value="${Number(sys.money_tolerance_pct ?? 5)}" />
                </label>
                <label class="sys-tuning-field" title="Tolerancia de variación de almacén en estaciones (%)">
                  <span>Tolerancia stock est. (%)</span>
                  <input type="number" id="sys-stock-pct" class="hud-input mono" min="1" max="50" step="1" value="${Number(sys.station_stock_tolerance_pct ?? 12)}" />
                </label>
                <label class="sys-tuning-field" title="Minutos continuos sin progreso antes de considerar un carguero/minero estancado">
                  <span>Inactividad logística (min)</span>
                  <input type="number" id="sys-log-min" class="hud-input mono" min="5" max="120" value="${Number(sys.logistics_stall_minutes ?? 18)}" />
                </label>
                <label class="sys-tuning-field" title="% mínimo de flota comercial/minera bloqueada a la vez para alertar">
                  <span>Fallo sistémico flota (%)</span>
                  <input type="number" id="sys-log-pct" class="hud-input mono" min="15" max="100" value="${Number(sys.logistics_systemic_pct ?? 40)}" />
                </label>
                <label class="sys-tuning-field" title="Mínimo de transportes bloqueados simultáneamente">
                  <span>Mín. transportes bloqueados</span>
                  <input type="number" id="sys-log-min-ships" class="hud-input mono" min="2" max="20" value="${Number(sys.logistics_min_ships ?? 2)}" />
                </label>
              </div>
            </div>

            <div style="display:flex;justify-content:flex-end;margin-top:4px">
              <button type="button" class="hud-btn hud-btn-sm hud-btn-primary" id="btn-sys-save">💾 Guardar configuración y umbrales</button>
            </div>
          </div>
        `;
      } else if (activeTab === "snoozed") {
        tabHtml = `
          <div style="display:flex;flex-direction:column;gap:10px">
            <div class="sys-section-card">
              <div class="sys-section-title">🔕 Silenciar o marcar como asumido manualmente</div>
              <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
                <select id="snz-kind" class="hud-select" style="width:145px">
                  <option value="ship">🚀 Nave (nombre/ID)</option>
                  <option value="station">🏭 Estación</option>
                  <option value="sector">🗺 Sector</option>
                  <option value="topic">📌 Categoría/Tema</option>
                </select>
                <input type="text" id="snz-target" class="hud-input" style="flex:1;min-width:190px" placeholder="Nombre de nave/estación/sector o 'logistics'" />
                <select id="snz-mode" class="hud-select" style="width:165px">
                  <option value="timed:30">⏱ 30 minutos</option>
                  <option value="timed:60" selected>⏱ 1 hora</option>
                  <option value="timed:180">⏱ 3 horas</option>
                  <option value="session">🖥 Toda esta sesión</option>
                  <option value="permanent">♾ Permanente (universo)</option>
                </select>
                <button type="button" class="hud-btn hud-btn-sm hud-btn-primary" id="btn-snz-add">🔕 Silenciar</button>
              </div>
            </div>

            <div style="display:flex;justify-content:space-between;align-items:center">
              <span style="font-size:12px;color:var(--text-dim)">Elementos asumidos / silenciados (${snoozed.length}): ni las alertas ni los consejeros insistirán sobre ellos.</span>
              <button type="button" class="hud-btn hud-btn-xs hud-btn-warn" id="btn-snz-clear">🧹 Reactivar todo</button>
            </div>
            <div class="inspector-table-wrap" style="max-height:320px">
              <table class="inspector-table">
                <thead><tr><th>Tipo</th><th>Objetivo</th><th>Duración</th><th>Motivo</th><th></th></tr></thead>
                <tbody>
                  ${snoozed.map((it) => {
                    const durTxt = it.mode === "permanent" ? "Permanente" : it.mode === "session" ? "Sesión actual" : `${it.duration_minutes || 60} min (desde ${it.created_at || ""})`;
                    return `
                    <tr>
                      <td><span class="tag-chip">${escapeHtml(it.kind || "topic")}</span></td>
                      <td><strong>${escapeHtml(it.target_name || it.target_id || "?")}</strong></td>
                      <td class="mono">${escapeHtml(durTxt)}</td>
                      <td style="color:var(--text-dim)">${escapeHtml(it.reason || "—")}</td>
                      <td><button type="button" class="hud-btn hud-btn-xs" data-snz-del="${escapeHtml(it.id)}">Reactivar</button></td>
                    </tr>`;
                  }).join("") || '<tr><td colspan="5" style="color:var(--text-dim)">Ningún elemento silenciado actualmente.</td></tr>'}
                </tbody>
              </table>
            </div>
          </div>
        `;
      } else {
        tabHtml = `
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
            <span style="font-size:12px;color:var(--text-dim)">Últimas ${hist.length} alertas emitidas en este universo</span>
            <button type="button" class="hud-btn hud-btn-xs hud-btn-warn" id="btn-hist-clear">🧹 Limpiar historial</button>
          </div>
          <div class="inspector-table-wrap" style="max-height:360px">
            <table class="inspector-table">
              <thead><tr><th>Hora</th><th>Prioridad</th><th>Alerta</th><th>Detalle</th><th>Silenciar</th></tr></thead>
              <tbody>
                ${hist.map((h) => {
                  const hp = normPriority(h);
                  const cls = hp === "high" ? "prio" : hp === "normal" ? "warn" : "";
                  const snzKind = h.entity_kind || (h.rule_id ? "rule" : "topic");
                  const snzId = h.entity_id || h.rule_id || h.topic || "";
                  const snzName = h.entity_name || h.title || snzId;
                  return `
                  <tr>
                    <td class="mono">${escapeHtml(h.time || "")}</td>
                    <td><span class="tag-chip ${cls}">${escapeHtml(priorityLabel(hp))}</span></td>
                    <td><strong>${escapeHtml(h.title || "")}</strong></td>
                    <td>${escapeHtml(h.message || "")}</td>
                    <td><button type="button" class="hud-btn hud-btn-xs" data-hist-snz-kind="${escapeHtml(snzKind)}" data-hist-snz-id="${escapeHtml(snzId)}" data-hist-snz-name="${escapeHtml(snzName)}" title="Asumir / silenciar 1h">🔕 1h</button></td>
                  </tr>
                `;
                }).join("") || '<tr><td colspan="5" style="color:var(--text-dim)">Sin alertas registradas todavía.</td></tr>'}
              </tbody>
            </table>
          </div>
        `;
      }

      if (els.alertsStage) {
        els.alertsStage.innerHTML = `
          <div class="mc-topbar" style="margin-bottom:4px;">
            <div class="mc-title-group">
              <div class="mc-title-row">
                <h2 class="mc-title">🚨 SENSOR DE AMENAZAS Y REGLAS TÁCTICAS</h2>
                <span class="mc-badge">${escapeHtml(univLabel)}</span>
              </div>
              <div class="mc-subtitle">Reglas personalizadas, presets de vigilancia, sensibilidad del puente y silenciado temporal.</div>
            </div>
            <div class="mc-top-controls">
              <button type="button" class="hud-btn hud-btn-sm" id="al-btn-back-council">💬 Volver al Puente</button>
            </div>
          </div>
          <div class="alerts-topbar">
            <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
              <label class="checkbox-row" style="margin:0"><input type="checkbox" id="al-top-passive" ${passiveOn ? "checked" : ""} /><span>Monitoreo cada 20s</span></label>
              <label class="checkbox-row" style="margin:0"><input type="checkbox" id="al-top-voice" ${voiceOn ? "checked" : ""} /><span>Voz automática</span></label>
              <label class="checkbox-row" style="margin:0" title="Si llega una alerta Prioritaria y hay un consejero hablando, lo corta inmediatamente para dar el aviso"><input type="checkbox" id="al-top-interrupt" ${interruptOn ? "checked" : ""} /><span>⚡ Prioritarias interrumpen voz</span></label>
            </div>
            <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
              <span class="mono" style="font-size:10.5px;color:var(--text-dim)">Conocido: ${sectors.length} sect. • ${ships.length} naves • ${factions.length} facc.${cat.updated_at ? ` (${cat.updated_at})` : ""}</span>
              <button type="button" class="hud-btn hud-btn-xs" id="btn-al-test-sound" title="Reproducir alerta prioritaria de prueba por voz">🔊 Probar voz</button>
              <button type="button" class="hud-btn hud-btn-xs" id="btn-al-refresh-cat" title="Leer sectores y naves conocidas de X4 (sin spoilers)">🔄 Actualizar de X4</button>
            </div>
          </div>
          <div class="inspector-tabs">
            <button type="button" class="hud-btn hud-btn-sm ${activeTab === "rules" ? "hud-btn-primary" : ""}" data-altab="rules">🎯 Reglas y Presets (${rules.length})</button>
            <button type="button" class="hud-btn hud-btn-sm ${activeTab === "system" ? "hud-btn-primary" : ""}" data-altab="system">🔔 Sistema y Márgenes</button>
            <button type="button" class="hud-btn hud-btn-sm ${activeTab === "snoozed" ? "hud-btn-primary" : ""}" data-altab="snoozed">🔕 Silenciados (${snoozed.length})</button>
            <button type="button" class="hud-btn hud-btn-sm ${activeTab === "history" ? "hud-btn-primary" : ""}" data-altab="history">📜 Historial (${hist.length})</button>
          </div>
          ${tabHtml}
        `;
        $("al-btn-back-council")?.addEventListener("click", () => switchView("council"));
      } else {
        openModal(
          `CENTRO DE ALERTAS Y VIGILANCIA (${univLabel})`,
          `${tabHtml}`,
          [{ label: "Cerrar", onClick: closeModal }],
          { wide: true }
        );
      }

      // Top bar bindings
      $("al-top-passive")?.addEventListener("change", async (e) => {
        const res = await api("/api/alerts/system", { method: "POST", body: JSON.stringify({ passive_alerts: e.target.checked }) });
        if (res.config) state.config = res.config;
        state.alertsState = res.alerts_state;
        toast(e.target.checked ? "Monitoreo pasivo activado." : "Monitoreo pasivo pausado.");
      });
      $("al-top-voice")?.addEventListener("change", async (e) => {
        const res = await api("/api/alerts/system", { method: "POST", body: JSON.stringify({ passive_alerts_voice: e.target.checked }) });
        if (res.config) state.config = res.config;
        state.alertsState = res.alerts_state;
      });
      $("al-top-interrupt")?.addEventListener("change", async (e) => {
        const res = await api("/api/alerts/system", { method: "POST", body: JSON.stringify({ passive_alerts_interrupt: e.target.checked }) });
        if (res.config) state.config = res.config;
        state.alertsState = res.alerts_state;
        toast(e.target.checked ? "⚡ Las alertas prioritarias interrumpirán al consejero." : "Las alertas prioritarias esperarán su turno.");
      });
      $("btn-al-test-sound")?.addEventListener("click", () => {
        const adv = (state.roster?.advisors || []).find((a) => a.is_lead) || state.roster?.advisors?.[0];
        toast("🔊 Probando locución de alerta...");
        enqueueSpeech("Alerta de prueba: incursión detectada en Fin del Hereje.", adv, true, true);
      });
      $("btn-al-refresh-cat")?.addEventListener("click", async () => {
        const btn = $("btn-al-refresh-cat");
        if (btn) btn.disabled = true;
        try {
          const res = await api("/api/alerts/catalog?refresh=1");
          if (res.alerts_state) state.alertsState = res.alerts_state;
          if (res.presets) presets = res.presets;
          toast(res.ok ? "Catálogo conocido actualizado desde X4." : (res.error || "X4 no conectado."));
          renderModalBody();
        } catch (err) { toast(err.message); }
      });

      // Tab switch
      hostEl.querySelectorAll("[data-altab]").forEach((b) => {
        b.addEventListener("click", () => {
          activeTab = b.dataset.altab;
          state.alertsTab = activeTab;
          renderModalBody();
        });
      });

      if (activeTab === "rules") {
        hostEl.querySelectorAll("[data-preset-add]").forEach((b) => {
          b.addEventListener("click", async () => {
            const p = presets.find((x) => x.id === b.dataset.presetAdd);
            if (!p) return;
            const res = await api("/api/alerts/rules/save", { method: "POST", body: JSON.stringify({ rule: p.rule }) });
            state.alertsState = res.alerts_state;
            if (res.presets) presets = res.presets;
            renderAlertsButtonBadge();
            toast(`Preset activado: ${res.rule.name}`);
            renderModalBody();
          });
        });
        hostEl.querySelectorAll("[data-preset-edit]").forEach((b) => {
          b.addEventListener("click", () => {
            const p = presets.find((x) => x.id === b.dataset.presetEdit);
            if (!p) return;
            editingRule = JSON.parse(JSON.stringify({ ...blankRule(), ...p.rule, id: "" }));
            testResultHtml = "";
            renderModalBody();
            $("al-editor-box")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
          });
        });

        $("btn-al-new-rule")?.addEventListener("click", () => {
          editingRule = blankRule();
          testResultHtml = "";
          renderModalBody();
          $("al-editor-box")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
        });
        $("btn-al-test-all")?.addEventListener("click", async () => {
          const res = await api("/api/alerts/test", { method: "POST", body: "{}" });
          testResultHtml = renderTestResults(res);
          renderModalBody();
        });

        hostEl.querySelectorAll("[data-rule-tog]").forEach((cb) => {
          cb.addEventListener("change", async () => {
            const res = await api("/api/alerts/rules/toggle", {
              method: "POST",
              body: JSON.stringify({ id: cb.dataset.ruleTog, enabled: cb.checked }),
            });
            state.alertsState = res.alerts_state;
            renderAlertsButtonBadge();
            renderModalBody();
          });
        });
        hostEl.querySelectorAll("[data-rule-test]").forEach((b) => {
          b.addEventListener("click", async () => {
            const res = await api("/api/alerts/test", { method: "POST", body: JSON.stringify({ rule_id: b.dataset.ruleTest }) });
            testResultHtml = renderTestResults(res);
            renderModalBody();
          });
        });
        hostEl.querySelectorAll("[data-rule-edit]").forEach((b) => {
          b.addEventListener("click", () => {
            const found = rules.find((r) => r.id === b.dataset.ruleEdit);
            if (!found) return;
            editingRule = JSON.parse(JSON.stringify({ ...blankRule(), ...found }));
            testResultHtml = "";
            renderModalBody();
            $("al-editor-box")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
          });
        });
        hostEl.querySelectorAll("[data-rule-del]").forEach((b) => {
          b.addEventListener("click", async () => {
            const res = await api("/api/alerts/rules/delete", { method: "POST", body: JSON.stringify({ id: b.dataset.ruleDel }) });
            state.alertsState = res.alerts_state;
            if (editingRule && editingRule.id === b.dataset.ruleDel) editingRule = null;
            renderAlertsButtonBadge();
            renderModalBody();
          });
        });

        if (editingRule) {
          const secSelected = new Set((editingRule.sector_ids || []).map(String));
          const shipSelected = new Set((editingRule.ship_macros || []).map(String));
          const facSelected = new Set((editingRule.factions || []).map((x) => String(x).toLowerCase()));

          const secItems = sectors.map((s) => ({ key: String(s.id), label: s.name, sub: s.owner_name || s.owner || "" }));
          const shipItems = ships.map((s) => ({ key: String(s.macro), label: s.name, sub: s.size || s.class?.replace("ship_", "").toUpperCase() || "" }));
          const facItems = factions.map((f) => ({ key: String(f.id).toLowerCase(), label: f.name, sub: f.hostile ? "HOSTIL" : (f.relation != null ? `${f.relation}` : "") }));

          let lastSecFiltered = [];
          let lastShipFiltered = [];
          const refreshSecList = () => {
            lastSecFiltered = renderChecklist("al-sec-list", secItems, secSelected, $("al-sec-search")?.value || "", false, (i) => i.sub) || [];
          };
          const refreshShipList = () => {
            lastShipFiltered = renderChecklist("al-ship-list", shipItems, shipSelected, $("al-ship-search")?.value || "", Boolean($("chk-ship-onlysel")?.checked), (i) => i.sub) || [];
          };
          const refreshFacList = () => {
            renderChecklist("al-fac-list", facItems, facSelected, $("al-fac-search")?.value || "", false, (i) => i.sub);
          };

          refreshSecList();
          refreshShipList();
          refreshFacList();

          $("al-sec-search")?.addEventListener("input", refreshSecList);
          $("btn-sec-mark")?.addEventListener("click", () => {
            for (const it of lastSecFiltered) secSelected.add(it.key);
            refreshSecList();
          });
          $("btn-sec-clear")?.addEventListener("click", () => { secSelected.clear(); refreshSecList(); });

          $("al-ship-search")?.addEventListener("input", refreshShipList);
          $("chk-ship-onlysel")?.addEventListener("change", refreshShipList);
          $("btn-ship-mark")?.addEventListener("click", () => {
            for (const it of lastShipFiltered) shipSelected.add(it.key);
            refreshShipList();
          });
          $("btn-ship-clear")?.addEventListener("click", () => { shipSelected.clear(); refreshShipList(); });

          $("al-fac-search")?.addEventListener("input", refreshFacList);

          $("al-ed-scope")?.addEventListener("change", (e) => {
            const sb = $("al-sec-picker-box");
            if (sb) sb.hidden = e.target.value !== "specific";
          });
          $("al-ed-fmode")?.addEventListener("change", (e) => {
            const fb = $("al-fac-picker-box");
            if (fb) fb.hidden = e.target.value !== "specific_factions";
          });
          $("al-ed-tmode")?.addEventListener("change", (e) => {
            const mc = $("al-ed-mincnt");
            if (mc) mc.hidden = e.target.value !== "count_gte";
          });

          $("btn-al-cancel-edit")?.addEventListener("click", () => {
            editingRule = null;
            renderModalBody();
          });

          const buildDraftPayload = () => {
            readDraftFromForm(editingRule);
            editingRule.sector_ids = Array.from(secSelected);
            editingRule.sector_names = sectors.filter((s) => secSelected.has(String(s.id))).map((s) => s.name);
            editingRule.ship_macros = Array.from(shipSelected);
            editingRule.factions = Array.from(facSelected);
            return editingRule;
          };

          $("btn-al-test-draft")?.addEventListener("click", async () => {
            const draft = buildDraftPayload();
            const res = await api("/api/alerts/test", { method: "POST", body: JSON.stringify({ rule: draft }) });
            testResultHtml = renderTestResults(res);
            renderModalBody();
          });

          $("btn-al-save-draft")?.addEventListener("click", async () => {
            const draft = buildDraftPayload();
            if (draft.sector_scope === "specific" && !draft.sector_ids.length) {
              toast("Selecciona al menos un sector conocido o cambia el alcance.");
              return;
            }
            const res = await api("/api/alerts/rules/save", { method: "POST", body: JSON.stringify({ rule: draft }) });
            state.alertsState = res.alerts_state;
            if (res.presets) presets = res.presets;
            editingRule = null;
            renderAlertsButtonBadge();
            toast(`Regla guardada: ${res.rule.name}`);
            renderModalBody();
          });
        }
      } else if (activeTab === "system") {
        $("btn-sys-save")?.addEventListener("click", async () => {
          const payload = {
            system_rules: {
              sensitivity_profile: $("sys-profile").value,
              player_ship_mode: $("sys-player-ship-mode").value,
              battle_start_end: $("sys-battle").checked,
              battle_priority: $("sys-battle-prio").value,
              battle_hull_margin_pct: Number($("sys-battle-hull-margin").value ?? 5),
              battle_shield_margin_pct: Number($("sys-battle-shield-margin").value ?? 10),
              pirate_cargo_harassment: $("sys-piracy").checked,
              piracy_priority: $("sys-piracy-prio").value,
              ship_lost: $("sys-lost").checked,
              ship_lost_priority: $("sys-lost-prio").value,
              hull_damage: $("sys-hull").checked,
              hull_threshold: Number($("sys-hull-thr").value || 75),
              hull_critical_threshold: Number($("sys-hull-crit").value || 40),
              hull_recovery_threshold: Number($("sys-hull-rec").value || 95),
              hull_deadband_pct: Number($("sys-hull-deadband").value ?? 6),
              hull_priority: $("sys-hull-prio").value,
              shield_low: $("sys-shield").checked,
              shield_threshold: Number($("sys-shield-thr").value || 40),
              shield_recovery_threshold: Number($("sys-shield-rec").value || 85),
              shield_deadband_pct: Number($("sys-shield-deadband").value ?? 20),
              shield_priority: $("sys-shield-prio").value,
              alert_cooldown_sec: Number($("sys-cooldown").value || 120),
              debounce_seconds: Number($("sys-debounce").value ?? 90),
              order_failure: $("sys-fail").checked,
              order_failure_priority: $("sys-fail-prio").value,
              logistics_systemic_alerts: $("sys-logistics").checked,
              logistics_priority: $("sys-logistics-prio").value,
              logistics_stall_minutes: Number($("sys-log-min").value || 18),
              logistics_systemic_pct: Number($("sys-log-pct").value || 40),
              logistics_min_ships: Number($("sys-log-min-ships").value || 2),
              station_new: $("sys-station").checked,
              station_priority: $("sys-station-prio").value,
              research_done: $("sys-research").checked,
              research_priority: $("sys-research-prio").value,
              money_surplus: $("sys-money").checked,
              money_threshold: Number($("sys-money-thr").value || 5000000),
              money_tolerance_pct: Number($("sys-money-pct").value || 5),
              station_stock_tolerance_pct: Number($("sys-stock-pct").value || 12),
              money_priority: $("sys-money-prio").value,
            },
          };
          const res = await api("/api/alerts/system", { method: "POST", body: JSON.stringify(payload) });
          state.alertsState = res.alerts_state;
          renderAlertsButtonBadge();
          toast("Configuración, márgenes y sensibilidad guardados.");
        });
      } else if (activeTab === "snoozed") {
        $("btn-snz-add")?.addEventListener("click", async () => {
          const kind = $("snz-kind")?.value || "topic";
          const target = ($("snz-target")?.value || "").trim();
          if (!target) { toast("Indica un nombre, sector, estación o tema."); return; }
          const modeRaw = $("snz-mode")?.value || "timed:60";
          let mode = modeRaw;
          let duration_minutes = null;
          if (modeRaw.startsWith("timed:")) {
            mode = "timed";
            duration_minutes = Number(modeRaw.split(":")[1] || 60);
          }
          const res = await api("/api/alerts/snooze", {
            method: "POST",
            body: JSON.stringify({ action: "add", kind, target_id: target, target_name: target, mode, duration_minutes }),
          });
          state.alertsState = res.alerts_state;
          renderAlertsButtonBadge();
          toast(`🔕 Silenciado: ${target}`);
          renderModalBody();
        });
        hostEl.querySelectorAll("[data-snz-del]").forEach((b) => {
          b.addEventListener("click", async () => {
            const res = await api("/api/alerts/snooze", { method: "POST", body: JSON.stringify({ action: "remove", id: b.dataset.snzDel }) });
            state.alertsState = res.alerts_state;
            renderAlertsButtonBadge();
            renderModalBody();
          });
        });
        $("btn-snz-clear")?.addEventListener("click", async () => {
          const res = await api("/api/alerts/snooze", { method: "POST", body: JSON.stringify({ action: "clear" }) });
          state.alertsState = res.alerts_state;
          renderAlertsButtonBadge();
          toast("Elementos silenciados reactivados.");
          renderModalBody();
        });
      } else {
        $("btn-hist-clear")?.addEventListener("click", async () => {
          const res = await api("/api/alerts/history/clear", { method: "POST", body: "{}" });
          state.alertsState = res.alerts_state;
          renderAlertsButtonBadge();
          renderModalBody();
        });
        hostEl.querySelectorAll("[data-hist-snz-kind]").forEach((b) => {
          b.addEventListener("click", async () => {
            const res = await api("/api/alerts/snooze", {
              method: "POST",
              body: JSON.stringify({
                action: "add",
                kind: b.dataset.histSnzKind || "topic",
                target_id: b.dataset.histSnzId || "",
                target_name: b.dataset.histSnzName || "Alerta",
                mode: "timed",
                duration_minutes: 60,
                reason: "Asumido desde historial",
              }),
            });
            state.alertsState = res.alerts_state;
            renderAlertsButtonBadge();
            toast(`🔕 Silenciado 1h: ${b.dataset.histSnzName || "Alerta"}`);
            renderModalBody();
          });
        });
      }
    };

    renderModalBody();
  }

  els.btnActiveObjectivePill?.addEventListener("click", () => { setMissionControlOpen(true, "objectives").catch((err) => toast(err.message)); });
  els.selAlertProfile?.addEventListener("change", async () => {
    const profile = els.selAlertProfile.value || "balanced";
    try {
      const res = await api("/api/alerts/profile", { method: "POST", body: JSON.stringify({ profile }) });
      if (res.alerts_state) {
        state.alertsState = res.alerts_state;
        renderAlertsButtonBadge();
      }
      const lbl = profile === "flight" ? "🛸 Vuelo / Exploración" : profile === "management" ? "📊 Gestión / Auditoría" : "⚖ Equilibrado";
      toast(`Perfil de sensibilidad: ${lbl}`);
    } catch (err) { toast(err.message); }
  });
  els.btnDiffSnooze?.addEventListener("click", async () => {
    const tgt = state.latestAlertTarget;
    if (!tgt) return;
    try {
      const res = await api("/api/alerts/snooze", {
        method: "POST",
        body: JSON.stringify({ ...tgt, action: "add", mode: "timed", duration_minutes: 60 }),
      });
      state.alertsState = res.alerts_state;
      renderAlertsButtonBadge();
      if (els.diffBanner) els.diffBanner.hidden = true;
      toast(`🔕 Asumido durante 1h: ${tgt.target_name}`);
    } catch (err) { toast(err.message); }
  });

  async function startMcpFromUi() {
    els.btnMcpStart.disabled = true;
    if (els.btnMcpToggle) els.btnMcpToggle.disabled = true;
    toast("Iniciando servidor MCP de X4...");
    try {
      const res = await api("/api/mcp/start", { method: "POST", body: "{}" });
      if (!res.ok) toast(res.error || "No se pudo iniciar MCP");
      if (res.status) renderMcpStatus(res.status);
      else renderMcpStatus(await api("/api/mcp/status"));
    } catch (err) {
      toast(err.message);
      renderMcpStatus(state.mcp || {});
    }
  }

  async function stopMcpFromUi() {
    if (els.btnMcpToggle) els.btnMcpToggle.disabled = true;
    try {
      const res = await api("/api/mcp/stop", { method: "POST", body: "{}" });
      if (res.status) renderMcpStatus(res.status);
      else renderMcpStatus(await api("/api/mcp/status"));
      toast(res.stopped ? "Servidor MCP detenido." : (res.reason || "No se detectó servidor MCP activo."));
    } catch (err) {
      toast(err.message);
      renderMcpStatus(state.mcp || {});
    }
  }

  async function unstickX4CallFromUi() {
    if (els.btnUnstickCall) els.btnUnstickCall.disabled = true;
    if (els.btnMcpUnstick) els.btnMcpUnstick.disabled = true;
    toast("📞 Ejecutando desbloqueo de llamada en X4...");
    try {
      const res = await api("/api/mcp/unstick-call", { method: "POST", body: "{}" });
      if (!res.ok) {
        toast(res.error || "No se pudo desbloquear la llamada en X4.");
        return;
      }
      const aborted = Number(res.aborted_notifications || 0);
      const cancelled = Boolean(res.cancelled_conversation);
      const after = res.after || {};
      const saveOk = after.save_possible === true;
      if (aborted > 0 || cancelled) {
        playBridgeSfx("snap");
        toast(
          `📞 Desbloqueo (${res.mode || "ok"}): ${aborted} llamada(s) abortada(s)` +
          `${cancelled ? ", conversación cancelada" : ""}. ` +
          `${saveOk ? "Ya puedes guardar partida." : (after.save_text || "")}`
        );
      } else if (saveOk) {
        toast("📞 Sin llamadas atascadas: el guardado ya está operativo.");
      } else {
        toast(`📞 Sin llamadas en cola, pero guardado bloqueado: ${after.save_text || after.save_reason || "desconocido"}`);
      }
    } catch (err) {
      toast(err.message);
    } finally {
      if (els.btnUnstickCall) els.btnUnstickCall.disabled = false;
      if (els.btnMcpUnstick) els.btnMcpUnstick.disabled = false;
    }
  }

  els.btnMcpStart.addEventListener("click", startMcpFromUi);
  els.btnMcpStop.addEventListener("click", stopMcpFromUi);
  els.btnUnstickCall?.addEventListener("click", unstickX4CallFromUi);
  els.btnMcpUnstick?.addEventListener("click", unstickX4CallFromUi);
  els.btnMcpToggle?.addEventListener("click", () => {
    if (state.mcp?.mcp_running) stopMcpFromUi();
    else startMcpFromUi();
  });
  els.btnSnapshotRefresh.addEventListener("click", async () => {
    els.btnSnapshotRefresh.disabled = true;
    try {
      const res = await api("/api/snapshot/refresh", { method: "POST", body: "{}" });
      if (res.snapshot) renderSnapshotStatus(res.snapshot);
      if (res.diff !== undefined) renderSnapshotDiff(res.diff);
      if (res.ok) {
        playBridgeSfx("snap");
        toast(`📸 Caché X4 actualizada: ${res.snapshot.ships_count} naves, ${res.snapshot.stations_count} estaciones (0 tokens IA).`);
      } else {
        toast(res.error || "No se pudo capturar el snapshot de X4.");
      }
    } catch (err) {
      toast(err.message);
    } finally {
      els.btnSnapshotRefresh.disabled = false;
    }
  });
  els.btnMcpRefresh.addEventListener("click", async () => {
    renderMcpStatus(await api("/api/mcp/status"));
    toast("Estado MCP actualizado.");
  });
  els.btnMcpLogs.addEventListener("click", async () => {
    const res = await api("/api/mcp/logs");
    state.mcpLogs = res.logs || [];
    openModal(
      "CONSOLA DEL SERVIDOR MCP (run-server.ps1)",
      `<div class="log-box" id="modal-mcp-log-box">${escapeHtml(state.mcpLogs.join("\n") || "(Sin logs capturados)")}</div>`,
      [{ label: "Cerrar", onClick: closeModal }]
    );
  });
  els.chkAutoMcp.addEventListener("change", async () => {
    await api("/api/config", { method: "POST", body: JSON.stringify({ auto_start_mcp: els.chkAutoMcp.checked }) });
  });

  els.selTtsEngine?.addEventListener("change", async () => {
    const newEngine = els.selTtsEngine.value;
    stopSpeech();
    if (state.config) {
      state.config.tts = state.config.tts || {};
      state.config.tts.engine = newEngine;
    }
    const res = await api("/api/config", { method: "POST", body: JSON.stringify({ tts: { engine: newEngine } }) });
    if (res.config) state.config = res.config;
    if (newEngine !== "kokoro") {
      const ures = await api("/api/tts/unload", { method: "POST", body: "{}" });
      renderLocalTtsStatus(ures.status || state.localTtsStatus);
    } else {
      renderLocalTtsStatus(res.local_tts || state.localTtsStatus);
    }
    toast(`Motor de voz cambiado a: ${newEngine.toUpperCase()}`);
  });

  els.selUniverse?.addEventListener("change", async () => {
    const targetU = els.selUniverse.value === "swi" ? "swi" : "vanilla";
    if (state.busy) {
      els.selUniverse.value = state.config?.universe || "vanilla";
      toast("Espera o interrumpe la deliberación actual antes de cambiar de universo.");
      return;
    }
    stopSpeech();
    els.selUniverse.disabled = true;
    try {
      const res = await api("/api/profile/switch", {
        method: "POST",
        body: JSON.stringify({ universe: targetU }),
      });
      state.config = res.config;
      state.roster = res.roster || { max_active: 4, advisors: [] };
      state.sessionsData = res.sessions;
      state.targetAdvisors = [];
      state.lastUsageUpdated = false;
      applyUniverseTheme(res.universe || targetU);
      renderCouncilGrid();
      renderTargetState();
      renderSessions();
      renderChat();
      renderSnapshotStatus(res.snapshot || { has_snapshot: false });
      renderSnapshotDiff(res.snapshot_diff || null);
      refreshOfficerState();
      toast(
        res.universe === "swi"
          ? "⚔ Star Wars Interworlds activado (caché de partida borrada)."
          : "🌌 X4 Vanilla activado (caché de partida borrada)."
      );
    } catch (err) {
      els.selUniverse.value = state.config?.universe || "vanilla";
      toast(err.message);
    } finally {
      els.selUniverse.disabled = false;
    }
  });

  els.btnTtsUnload?.addEventListener("click", async () => {
    els.btnTtsUnload.disabled = true;
    const res = await api("/api/tts/unload", { method: "POST", body: "{}" });
    if (res.status) renderLocalTtsStatus(res.status);
    toast("🧹 Worker Kokoro cerrado: RAM/VRAM liberadas.");
  });

  els.btnNewSession.addEventListener("click", async () => {
    if (state.busy) return;
    stopSpeech();
    const res = await api("/api/sessions/create", { method: "POST", body: "{}" });
    state.sessionsData = res.sessions;
    renderSessions();
    renderChat();
  });

  els.btnCompactConv.addEventListener("click", async () => {
    if (state.busy) { toast("Espera o interrumpe la deliberación actual."); return; }
    const active = getActiveSession();
    const res = await api("/api/sessions/compact", {
      method: "POST",
      body: JSON.stringify({ session_id: active?.id }),
    });
    if (res.sessions) state.sessionsData = res.sessions;
    const count = (res.cleared || []).length;
    const freed = (res.freed_est_tokens || 0).toLocaleString("es-ES");
    toast(count ? `🧹 Contexto reiniciado en ${count} consejero(s) (~${freed} tok liberados).` : "La memoria de los consejeros ya está ligera.");
  });

  els.btnLinkConv.addEventListener("click", () => {
    const opts = (state.roster?.advisors || [])
      .map((a) => `<option value="${escapeHtml(a.id)}">${escapeHtml(a.name)} (${escapeHtml(a.short_tag)})</option>`)
      .join("");
    openModal(
      "VINCULAR CONVERSACIÓN EXISTENTE",
      `
        <div class="field-row"><label>Consejero</label><select id="inp-link-adv" class="hud-select">${opts}</select></div>
        <div class="field-row"><label>Conversation ID de Antigravity</label><input type="text" id="inp-link-conv-id" class="hud-input mono" placeholder="ej. e527d446-..." /></div>
      `,
      [
        { label: "Cancelar", onClick: closeModal },
        {
          label: "Vincular",
          cls: "hud-btn-primary",
          onClick: async () => {
            const convId = $("inp-link-conv-id").value.trim();
            const advId = $("inp-link-adv").value;
            const active = getActiveSession();
            if (!convId || !active) return;
            const res = await api("/api/sessions/link", {
              method: "POST",
              body: JSON.stringify({ session_id: active.id, advisor_id: advId, conversation_id: convId }),
            });
            state.sessionsData = res.sessions;
            closeModal();
            toast("Conversación vinculada.");
          },
        },
      ]
    );
  });

  async function refreshReportsBadge() {
    try {
      const res = await api("/api/reports");
      state.reportsList = Array.isArray(res.reports) ? res.reports : [];
      if (els.railReportsCount) {
        els.railReportsCount.textContent = String(state.reportsList.length).padStart(2, "0");
      }
      return res;
    } catch {
      return { reports: [], root: "" };
    }
  }

  async function openReportsModal(selectSubPath = null) {
    if (state.activeView !== "reports") {
      state.activeView = "reports";
      state.missionViewOpen = false;
      if (!els.modalBackdrop?.hidden) closeModal();
      els.navBtns?.forEach((b) => b.classList.toggle("is-active", b.dataset.view === "reports"));
      els.viewPanes?.forEach((p) => p.classList.toggle("is-active", p.id === "view-reports"));
      if (els.topbarViewTitle) els.topbarViewTitle.textContent = VIEW_TITLES.reports;
    }

    const res = await api("/api/reports");
    let reports = Array.isArray(res.reports) ? res.reports : [];
    state.reportsList = reports;
    if (els.railReportsCount) {
      els.railReportsCount.textContent = String(reports.length).padStart(2, "0");
    }

    if (typeof selectSubPath === "string" && selectSubPath) {
      state.selectedReportSubPath = selectSubPath;
    }
    const rootPath = res.root || "";
    const hostEl = els.reportsStage;
    if (!hostEl) return;

    let selectedContent = null;
    let selectedRawContent = "";
    let loadingSub = null;

    const loadReportContent = async (sub) => {
      if (!sub) {
        selectedContent = null;
        selectedRawContent = "";
        return;
      }
      loadingSub = sub;
      try {
        const data = await api(`/api/reports/read?path=${encodeURIComponent(sub)}`);
        selectedRawContent = String(data.content || "");
        selectedContent = selectedRawContent.replace(/^---[\s\S]*?---\s*\n/, "");
      } catch (err) {
        selectedRawContent = "";
        selectedContent = null;
        toast(err.message);
      } finally {
        loadingSub = null;
      }
    };

    const deleteReportBySub = async (sub, title = "") => {
      if (!sub) return;
      try {
        const delRes = await api("/api/reports/delete", {
          method: "POST",
          body: JSON.stringify({ path: sub }),
        });
        reports = Array.isArray(delRes.reports) ? delRes.reports : [];
        state.reportsList = reports;
        if (els.railReportsCount) {
          els.railReportsCount.textContent = String(reports.length).padStart(2, "0");
        }
        if (state.selectedReportSubPath === sub) {
          state.selectedReportSubPath = reports[0]?.sub_path || null;
          await loadReportContent(state.selectedReportSubPath);
        }
        toast(`🗑 Informe eliminado${title ? `: ${title}` : ""}`);
        renderReportsWorkspace();
      } catch (err) {
        toast(err.message);
      }
    };

    if (state.selectedReportSubPath && !reports.some((r) => r.sub_path === state.selectedReportSubPath)) {
      state.selectedReportSubPath = null;
    }
    if (!state.selectedReportSubPath && reports.length) {
      state.selectedReportSubPath = reports[0].sub_path;
    }
    if (state.selectedReportSubPath) {
      await loadReportContent(state.selectedReportSubPath);
    }

    const renderReportsWorkspace = () => {
      const cats = Array.from(new Set(reports.map((r) => r.category).filter(Boolean))).sort();
      const catFilter = state.reportsFilterCat || "all";
      const q = (state.reportsQuery || "").trim().toLowerCase();
      const filtered = reports.filter((r) => {
        if (catFilter !== "all" && r.category !== catFilter) return false;
        if (q && !`${r.title} ${r.category} ${r.filename} ${r.date}`.toLowerCase().includes(q)) return false;
        return true;
      });
      const activeReport = reports.find((r) => r.sub_path === state.selectedReportSubPath) || null;

      const listHtml = filtered.length
        ? filtered
            .map(
              (r) => `
              <div class="report-item-card ${state.selectedReportSubPath === r.sub_path ? "is-selected" : ""}" data-rep-sub="${escapeHtml(r.sub_path)}">
                <div style="min-width:0;">
                  <div style="font-weight:700;font-size:12.5px;color:var(--text);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;" title="${escapeHtml(r.title)}">${escapeHtml(r.title)}</div>
                  <div class="mono" style="font-size:10.5px;color:var(--text-dim);margin-top:2px;">📁 ${escapeHtml(r.category)} • ${escapeHtml(r.date)}</div>
                  <div class="mono" style="font-size:10px;color:var(--text-muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${escapeHtml(r.filename)}</div>
                </div>
                <div style="display:flex;gap:5px;flex-shrink:0;">
                  <button type="button" class="hud-btn hud-btn-xs hud-btn-danger" data-rep-del="${escapeHtml(r.sub_path)}" data-rep-title="${escapeHtml(r.title)}" title="Eliminar informe">🗑</button>
                </div>
              </div>
            `
            )
            .join("")
        : `<div class="mc-empty-state" style="padding:18px;">${
            reports.length
              ? "Sin informes para ese filtro."
              : 'Todavía no hay informes guardados.<br/>Activa <strong>📄 Informe</strong> en el compositor y envía una consulta para archivarlos.'
          }</div>`;

      const readerHtml = activeReport
        ? `
          <div class="dock-header">
            <div style="min-width:0;">
              <div style="font-weight:700;font-size:14px;color:var(--cyan);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;" title="${escapeHtml(activeReport.title)}">${escapeHtml(activeReport.title)}</div>
              <div class="mono" style="font-size:10.5px;color:var(--text-dim);">📁 ${escapeHtml(activeReport.category)} • 🕒 ${escapeHtml(activeReport.date)} • ${escapeHtml(activeReport.filename)}</div>
            </div>
            <div class="inline-actions" style="flex-shrink:0;">
              <button type="button" class="hud-btn hud-btn-xs hud-btn-primary" id="rep-btn-to-templates" title="Pedir al consejo que cree Plantillas de Naves (y Plan de Flota) a partir de este informe">🛠 Crear plantillas</button>
              <button type="button" class="hud-btn hud-btn-xs" id="rep-btn-copy">📋 Copiar Markdown</button>
              <button type="button" class="hud-btn hud-btn-xs hud-btn-danger" id="rep-btn-delete-current">🗑 Borrar</button>
            </div>
          </div>
          <div class="reports-reader-body scroll-thin">
            ${loadingSub ? '<p style="color:var(--text-dim)">Cargando informe...</p>' : `<div class="msg-body">${renderMarkdown(selectedContent || "")}</div>`}
          </div>
        `
        : `
          <div class="mc-empty-state" style="margin:auto;">
            Selecciona un informe de la columna izquierda para leerlo, copiar su Markdown o eliminarlo.
          </div>
        `;

      hostEl.innerHTML = `
        <div class="mc-topbar" style="margin-bottom:0;">
          <div class="mc-title-group">
            <div class="mc-title-row">
              <h2 class="mc-title">📄 ARCHIVO Y VISUALIZADOR DE INFORMES</h2>
              <span class="mc-badge">${reports.length} ARCHIVO${reports.length === 1 ? "" : "S"}</span>
            </div>
            <div class="mc-subtitle mono" style="font-size:11px;">Ruta: ${escapeHtml(rootPath)}</div>
          </div>
          <div class="mc-top-controls">
            <button type="button" class="hud-btn hud-btn-sm" id="rep-btn-refresh">🔄 Actualizar</button>
            <button type="button" class="hud-btn hud-btn-sm" id="rep-btn-open-folder">📂 Abrir carpeta</button>
            <button type="button" class="hud-btn hud-btn-sm" id="rep-btn-back-council">💬 Volver al Puente</button>
          </div>
        </div>
        <div class="reports-split">
          <div class="tac-frame reports-list-pane">
            <div style="display:flex;gap:6px;flex-wrap:wrap;">
              <input type="text" id="rep-search-inp" class="hud-input" placeholder="Buscar informe..." value="${escapeHtml(state.reportsQuery || "")}" style="flex:1;min-width:120px;" />
              <select id="rep-cat-sel" class="hud-select" style="width:130px;">
                <option value="all" ${catFilter === "all" ? "selected" : ""}>Todas (${reports.length})</option>
                ${cats.map((c) => `<option value="${escapeHtml(c)}" ${catFilter === c ? "selected" : ""}>${escapeHtml(c)}</option>`).join("")}
              </select>
            </div>
            <div class="reports-scroll scroll-thin">${listHtml}</div>
          </div>
          <div class="tac-frame reports-reader-pane">${readerHtml}</div>
        </div>
      `;

      $("rep-btn-refresh")?.addEventListener("click", () => {
        openReportsModal(state.selectedReportSubPath).catch((err) => toast(err.message));
      });
      $("rep-btn-open-folder")?.addEventListener("click", () => {
        api("/api/reports/open-folder", { method: "POST", body: "{}" }).catch((err) => toast(err.message));
      });
      $("rep-btn-back-council")?.addEventListener("click", () => switchView("council"));
      $("rep-search-inp")?.addEventListener("input", (e) => {
        state.reportsQuery = e.target.value;
        const caret = e.target.selectionStart;
        renderReportsWorkspace();
        const inp = $("rep-search-inp");
        if (inp) {
          inp.focus();
          if (typeof caret === "number") inp.setSelectionRange(caret, caret);
        }
      });
      $("rep-cat-sel")?.addEventListener("change", (e) => {
        state.reportsFilterCat = e.target.value || "all";
        renderReportsWorkspace();
      });
      $("rep-btn-copy")?.addEventListener("click", () => {
        navigator.clipboard.writeText(selectedRawContent || "").then(() => toast("Markdown copiado"));
      });
      $("rep-btn-to-templates")?.addEventListener("click", () => {
        if (!activeReport) return;
        const snippet = String(selectedContent || "").trim().slice(0, 6500);
        const targetIds = resolveSeatTargets("GUERRA,EXPANSIÓN");
        switchView("council");
        dispatchToCouncilFromMission(
          `A partir de este informe ("${activeReport.title}"), extrae o diseña las configuraciones de naves recomendadas y créalas como Plantillas de Naves usando etiquetas [PLANTILLA_NAVE: ...] (y si define composición de flota, añade [PLAN_FLOTA: ...]). Confirma brevemente qué plantillas has creado.\n\n---\n${snippet}`,
          { targetAdvisorIds: targetIds || undefined, seat: "GUERRA" }
        );
      });
      $("rep-btn-delete-current")?.addEventListener("click", () => {
        if (!activeReport) return;
        deleteReportBySub(activeReport.sub_path, activeReport.title);
      });

      hostEl.querySelectorAll("[data-rep-sub]").forEach((card) => {
        card.addEventListener("click", async (e) => {
          if (e.target.closest("[data-rep-del]")) return;
          const sub = card.dataset.repSub;
          if (!sub) return;
          state.selectedReportSubPath = sub;
          await loadReportContent(sub);
          renderReportsWorkspace();
        });
      });

      hostEl.querySelectorAll("[data-rep-del]").forEach((btn) => {
        btn.addEventListener("click", (e) => {
          e.stopPropagation();
          deleteReportBySub(btn.dataset.repDel, btn.dataset.repTitle || "");
        });
      });
    };

    renderReportsWorkspace();
  }

  function renderInternalTurnsHtml(turns, streamingTurn = null) {
    const cards = (turns || []).map((t) => {
      const rnd = t.kind === "triage" ? "TRIAJE LÍDER" : `RONDA ${t.round || 1}`;
      const obj = t.has_objection ? ` <span class="interrupt-badge">⚡ OBJECIÓN</span>` : "";
      return `
        <div class="internal-turn-card" style="border-left-color:${escapeHtml(t.advisor_color || "#38bdf8")}">
          <div class="internal-turn-head">
            <div>
              <strong>${escapeHtml(t.advisor_name || "?")}</strong>
              <span class="mono" style="color:var(--text-dim);font-size:10.5px"> [${escapeHtml(t.advisor_tag || "")}]</span>
              ${obj}
            </div>
            <span class="internal-round-pill">${escapeHtml(rnd)}</span>
          </div>
          <div class="internal-turn-body msg-body">${renderMarkdown(t.text || "")}</div>
        </div>
      `;
    });
    if (streamingTurn) {
      const rnd = streamingTurn.kind === "triage" ? "TRIAJE LÍDER" : `RONDA ${streamingTurn.round || 1}`;
      cards.push(`
        <div class="internal-turn-card" style="border-left-color:${escapeHtml(streamingTurn.advisor_color || "#a78bfa")}">
          <div class="internal-turn-head">
            <div><strong>${escapeHtml(streamingTurn.advisor_name || "Consejero")}</strong> <span class="mono" style="font-size:10.5px;color:#ddd6fe">⏳ hablando en privado...</span></div>
            <span class="internal-round-pill">${escapeHtml(rnd)}</span>
          </div>
          <div id="delib-streaming-body" class="internal-turn-body msg-body">${renderMarkdown(streamingTurn.text || "...")}</div>
        </div>
      `);
    }
    return cards.length
      ? cards.join("")
      : `<p style="color:var(--text-dim);font-size:12.5px">Sin intervenciones privadas registradas en este turno todavía.</p>`;
  }

  function refreshLiveDelibModal() {
    if (state.activeView !== "delib" || state.delibTab !== "live") return;
    const feed = document.getElementById("delib-live-feed");
    if (!feed) return;
    const d = state.activeDelib;
    feed.innerHTML = d ? renderInternalTurnsHtml(d.turns, d.streamingTurn) : `<p style="color:var(--text-dim)">No hay deliberación en curso.</p>`;
    feed.scrollTop = feed.scrollHeight;
    const stopBtn = document.getElementById("delib-stop-workspace");
    const inPrivate = Boolean(state.busy && (state.delibPhase === "triage" || state.delibPhase === "internal"));
    if (stopBtn) stopBtn.hidden = !inPrivate;
  }

  async function openInternalDelibModal(initialTab = "live") {
    if (state.activeView !== "delib") {
      state.activeView = "delib";
      state.missionViewOpen = false;
      if (!els.modalBackdrop?.hidden) closeModal();
      els.navBtns?.forEach((b) => b.classList.toggle("is-active", b.dataset.view === "delib"));
      els.viewPanes?.forEach((p) => p.classList.toggle("is-active", p.id === "view-delib"));
      if (els.topbarViewTitle) els.topbarViewTitle.textContent = VIEW_TITLES.delib;
    }
    const active = getActiveSession();
    const q = active?.id ? `?session_id=${encodeURIComponent(active.id)}` : "";
    const data = await api(`/api/deliberation${q}`);
    state.delibTab = initialTab === "history" ? "history" : "live";
    state.delibModalTab = state.delibTab;
    const history = Array.isArray(data.history) ? [...data.history].reverse() : [];
    const liveRec = state.activeDelib || data.active || history[0] || null;
    const inPrivate = Boolean(state.busy && (state.delibPhase === "triage" || state.delibPhase === "internal"));

    const tabsHtml = `
      <div class="inspector-tabs" style="margin-bottom:10px">
        <button type="button" class="hud-btn hud-btn-sm ${state.delibTab === "live" ? "hud-btn-primary" : ""}" data-dtab="live">🔴 En vivo / Última</button>
        <button type="button" class="hud-btn hud-btn-sm ${state.delibTab === "history" ? "hud-btn-primary" : ""}" data-dtab="history">📜 Historial (${history.length})</button>
      </div>
    `;

    let bodyContent = "";
    if (state.delibTab === "live") {
      const headerNote = liveRec
        ? `<div class="alerts-test-box" style="margin-bottom:8px"><strong>Consulta:</strong> ${escapeHtml((liveRec.user_prompt || "").slice(0, 180))}${liveRec.stopped_early ? ' <span class="mono" style="color:#fde68a">[Cortada por Director]</span>' : ""}</div>`
        : "";
      bodyContent = `${headerNote}<div id="delib-live-feed" class="internal-turns-feed">${liveRec ? renderInternalTurnsHtml(liveRec.turns, liveRec.streamingTurn || null) : '<p style="color:var(--text-dim)">Activa <strong>🧠 Deliberar</strong> en el Puente y envía una consulta a la mesa para ver aquí el debate interno entre consejeros.</p>'}</div>`;
    } else {
      bodyContent = history.length
        ? `<div class="internal-turns-feed">${history.map((h) => `
            <details class="sys-section-card" style="margin-bottom:4px">
              <summary style="cursor:pointer;font-size:12.5px">
                <strong>${escapeHtml((h.user_prompt || "Consulta").slice(0, 90))}</strong>
                <span class="mono" style="color:var(--text-dim);font-size:11px"> • ${(h.turns || []).length} turnos${h.stopped_early ? " • cortada" : ""}</span>
              </summary>
              <div style="margin-top:8px;display:flex;flex-direction:column;gap:6px">${renderInternalTurnsHtml(h.turns)}</div>
            </details>
          `).join("")}</div>`
        : `<p style="color:var(--text-dim)">No hay deliberaciones internas guardadas en esta sesión todavía.</p>`;
    }

    const stageEl = els.delibStage || els.modalBody;
    stageEl.innerHTML = `
      <div class="internal-delib-shell" style="display:flex;flex-direction:column;gap:10px;">
        <div class="mc-topbar" style="margin-bottom:2px;">
          <div class="mc-title-group">
            <div class="mc-title-row">
              <h2 class="mc-title">🗣 SALA DE DELIBERACIÓN INTERNA (MESA PRIVADA)</h2>
              <span class="mc-badge">${inPrivate ? "EN CURSO" : "REGISTRO"}</span>
            </div>
            <div class="mc-subtitle">Observa en tiempo real los turnos privados entre consejeros antes de emitir postura final al puente.</div>
          </div>
          <div class="mc-top-controls">
            <button type="button" class="hud-btn hud-btn-sm hud-btn-warn" id="delib-stop-workspace" ${inPrivate ? "" : "hidden"}>⏹ Cortar debate y responder</button>
            <button type="button" class="hud-btn hud-btn-sm" id="delib-btn-back-council">💬 Volver al Puente</button>
          </div>
        </div>
        ${tabsHtml}
        ${bodyContent}
      </div>
    `;
    $("delib-stop-workspace")?.addEventListener("click", stopInternalDeliberation);
    $("delib-btn-back-council")?.addEventListener("click", () => switchView("council"));
    stageEl.querySelectorAll("button[data-dtab]").forEach((b) => {
      b.addEventListener("click", () => {
        openInternalDelibModal(b.dataset.dtab).catch((err) => toast(err.message));
      });
    });
  }

  els.btnReports?.addEventListener("click", () => {
    switchView("reports");
  });

  els.btnSettings.addEventListener("click", () => {
    const cfg = state.config || {};
    const tts = cfg.tts || {};
    const llm = cfg.llm || {};
    const presets = state.llmPresets || [];
    const curPreset = llm.preset || "ollama";
    const curProv = llm.provider || "openai_compat";
    const presetOpts = [
      ...presets.map((p) => `<option value="${escapeHtml(p.id)}" ${p.id === curPreset ? "selected" : ""}>${escapeHtml(p.label)}</option>`),
      `<option value="custom" ${!presets.some((p) => p.id === curPreset) ? "selected" : ""}>Personalizado</option>`,
    ].join("");
    const cfgModelsDl = (state.models || [])
      .map((m) => `<option value="${escapeHtml(m.id)}">${escapeHtml(m.label)}</option>`)
      .join("");
    openModal(
      "AJUSTES DEL SISTEMA, IA Y AUDIO",
      `
        <div class="sys-section-card">
          <div class="sys-section-title">🧠 Proveedor IA y Modelo (Compatible con cualquier LLM)</div>
          <div class="slider-grid">
            <div class="field-row">
              <label for="inp-llm-preset">Preset rápido</label>
              <select id="inp-llm-preset" class="hud-select">${presetOpts}</select>
            </div>
            <div class="field-row">
              <label for="inp-llm-provider">Protocolo / Motor</label>
              <select id="inp-llm-provider" class="hud-select">
                <option value="openai_compat" ${curProv === "openai_compat" ? "selected" : ""}>Compatible OpenAI (Ollama, LM Studio, OpenAI, OpenRouter, DeepSeek, Groq)</option>
                <option value="gemini_api" ${curProv === "gemini_api" ? "selected" : ""}>Google Gemini REST API (API Key)</option>
                <option value="anthropic" ${curProv === "anthropic" ? "selected" : ""}>Anthropic Claude API (API Key)</option>
                <option value="antigravity_cli" ${curProv === "antigravity_cli" ? "selected" : ""}>Antigravity CLI (agy, opcional con herramientas)</option>
                <option value="custom_cli" ${curProv === "custom_cli" ? "selected" : ""}>CLI personalizado (stdin → stdout)</option>
              </select>
            </div>
          </div>
          <div class="slider-grid">
            <div class="field-row">
              <label for="inp-llm-url">Endpoint / Base URL (API HTTP)</label>
              <input type="text" id="inp-llm-url" class="hud-input mono" placeholder="http://127.0.0.1:11434/v1" value="${escapeHtml(llm.base_url || "")}" />
            </div>
            <div class="field-row">
              <label for="inp-llm-model">Modelo por defecto</label>
              <input type="text" id="inp-llm-model" list="dl-cfg-models" class="hud-input mono" placeholder="ej. llama3.1:8b, gpt-4.1-mini, claude-3-5-haiku-latest" value="${escapeHtml(cfg.default_model || "")}" />
              <datalist id="dl-cfg-models">${cfgModelsDl}</datalist>
            </div>
          </div>
          <div class="slider-grid">
            <div class="field-row">
              <label for="inp-llm-apikey">API Key (vacío para Ollama/LM Studio o variable de entorno)</label>
              <input type="password" id="inp-llm-apikey" class="hud-input mono" placeholder="sk-... / AIza... / sk-ant-..." value="${escapeHtml(llm.api_key || "")}" />
            </div>
            <div class="field-row">
              <label for="inp-llm-apikey-env">Variable de entorno Key (opcional)</label>
              <input type="text" id="inp-llm-apikey-env" class="hud-input mono" placeholder="ej. OPENAI_API_KEY / GEMINI_API_KEY" value="${escapeHtml(llm.api_key_env || "")}" />
            </div>
          </div>
          <div class="field-row">
            <label for="inp-llm-cli">Ruta o comando CLI (solo si usas Antigravity CLI o CLI personalizado)</label>
            <input type="text" id="inp-llm-cli" class="hud-input mono" placeholder="ej. agy.exe o ruta/a/mi-cli --model {model}" value="${escapeHtml(llm.cli_path || cfg.agy_path || "")}" />
          </div>
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">
            <span id="llm-test-status" class="mono" style="font-size:11px;color:var(--text-dim)">Cambia entre modelos locales (Ollama/LM Studio) o APIs en la nube al instante.</span>
            <button type="button" class="hud-btn hud-btn-xs hud-btn-primary" id="btn-llm-test">🔌 Probar conexión y detectar modelos</button>
          </div>
        </div>
        <div class="field-row">
          <label for="inp-mcp-script">Ruta a run-server.ps1</label>
          <input type="text" id="inp-mcp-script" class="hud-input mono" value="${escapeHtml(cfg.mcp_script_path || "")}" />
        </div>
        <label class="checkbox-row">
          <input type="checkbox" id="inp-keep-mcp" ${cfg.keep_mcp_on_exit ? "checked" : ""} />
          <span>Mantener servidor MCP activo al cerrar la app</span>
        </label>
        <label class="checkbox-row">
          <input type="checkbox" id="inp-rebuttals" ${cfg.debate_rebuttals !== false ? "checked" : ""} />
          <span>Permitir 1 réplica breve cuando un consejero interrumpe a otro</span>
        </label>
        <hr style="border:none;border-top:1px solid var(--border);margin:4px 0" />
        <div class="field-row">
          <label for="inp-tts-engine">Motor global de voz</label>
          <select id="inp-tts-engine" class="hud-select">
            <option value="edge" ${getTtsEngine() === "edge" ? "selected" : ""}>☁ Edge Neural (ES España + DSP Alien, 0% GPU)</option>
            <option value="kokoro" ${getTtsEngine() === "kokoro" ? "selected" : ""}>⚡ Kokoro Local (Offline RTX 4060 / CPU)</option>
            <option value="local" ${getTtsEngine() === "local" ? "selected" : ""}>🖥 Sistema Local (SAPI)</option>
          </select>
        </div>
        <div class="slider-grid">
          <div class="field-row">
            <label for="inp-tts-device">Dispositivo Kokoro</label>
            <select id="inp-tts-device" class="hud-select">
              <option value="auto" ${(tts.local_device || "auto") === "auto" ? "selected" : ""}>Auto (RTX CUDA ~0.4s/frase)</option>
              <option value="cpu" ${tts.local_device === "cpu" ? "selected" : ""}>Solo CPU (0% VRAM)</option>
            </select>
          </div>
          <div class="field-row">
            <label for="inp-tts-ttl">Auto-descarga inactivo</label>
            <select id="inp-tts-ttl" class="hud-select">
              <option value="60" ${Number(tts.idle_unload_seconds ?? 300) === 60 ? "selected" : ""}>1 minuto</option>
              <option value="180" ${Number(tts.idle_unload_seconds ?? 300) === 180 ? "selected" : ""}>3 minutos</option>
              <option value="300" ${Number(tts.idle_unload_seconds ?? 300) === 300 ? "selected" : ""}>5 minutos (Recomendado)</option>
              <option value="600" ${Number(tts.idle_unload_seconds ?? 300) === 600 ? "selected" : ""}>10 minutos</option>
              <option value="0" ${Number(tts.idle_unload_seconds ?? 300) === 0 ? "selected" : ""}>Solo descarga manual</option>
            </select>
          </div>
        </div>
        <div class="slider-grid">
          <div class="field-row">
            <label for="inp-tts-minvram">Protección VRAM libre (MB)</label>
            <input type="number" id="inp-tts-minvram" class="hud-input mono" min="0" max="6000" step="100" value="${Number(tts.min_free_vram_mb ?? 650)}" />
          </div>
          <div class="field-row">
            <label for="inp-tts-threads">Hilos si cae a CPU</label>
            <select id="inp-tts-threads" class="hud-select">
              <option value="4" ${Number(tts.local_threads ?? 6) === 4 ? "selected" : ""}>4 hilos (bajo consumo)</option>
              <option value="6" ${Number(tts.local_threads ?? 6) === 6 ? "selected" : ""}>6 hilos (Recomendado)</option>
              <option value="8" ${Number(tts.local_threads ?? 6) === 8 ? "selected" : ""}>8 hilos (máxima velocidad)</option>
            </select>
          </div>
        </div>
        <label class="checkbox-row">
          <input type="checkbox" id="inp-tts-auto" ${tts.auto_speak !== false ? "checked" : ""} />
          <span>Leer intervenciones automáticamente al finalizar cada consejero</span>
        </label>
        <label class="checkbox-row">
          <input type="checkbox" id="inp-tts-comms" ${tts.comms_fx ? "checked" : ""} />
          <span>Filtro comunicador de puente (efecto radio espacial)</span>
        </label>
        <label class="checkbox-row">
          <input type="checkbox" id="inp-tts-squelch" ${tts.squelch_fx !== false ? "checked" : ""} />
          <span>Sonido clic/chirp de transmisión al abrir y cerrar turno</span>
        </label>
        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">
          <label class="checkbox-row" style="margin:0">
            <input type="checkbox" id="inp-passive-alerts" ${cfg.passive_alerts !== false ? "checked" : ""} />
            <span>Alertas pasivas al detectar cambios o intrusiones (cada 20s si X4 está conectado)</span>
          </label>
          <button type="button" class="hud-btn hud-btn-xs" id="btn-settings-alerts">🚨 Reglas y Presets...</button>
        </div>
        <label class="checkbox-row">
          <input type="checkbox" id="inp-passive-voice" ${cfg.passive_alerts_voice ? "checked" : ""} />
          <span>Leer alertas urgentes por voz automáticamente</span>
        </label>
        <label class="checkbox-row">
          <input type="checkbox" id="inp-stt-autosend" ${cfg.stt_auto_send ? "checked" : ""} />
          <span>Enviar consulta automáticamente al terminar dictado por micrófono (Ctrl+Espacio)</span>
        </label>
      `,
      [
        { label: "Cancelar", onClick: closeModal },
        {
          label: "Guardar",
          cls: "hud-btn-primary",
          onClick: async () => {
            const res = await api("/api/config", {
              method: "POST",
              body: JSON.stringify({
                default_model: $("inp-llm-model").value.trim(),
                llm: {
                  preset: $("inp-llm-preset").value,
                  provider: $("inp-llm-provider").value,
                  base_url: $("inp-llm-url").value.trim(),
                  api_key: $("inp-llm-apikey").value,
                  api_key_env: $("inp-llm-apikey-env").value.trim(),
                  cli_path: $("inp-llm-cli").value.trim(),
                },
                mcp_script_path: $("inp-mcp-script").value.trim(),
                keep_mcp_on_exit: $("inp-keep-mcp").checked,
                debate_rebuttals: $("inp-rebuttals").checked,
                passive_alerts: $("inp-passive-alerts").checked,
                passive_alerts_voice: $("inp-passive-voice").checked,
                stt_auto_send: $("inp-stt-autosend").checked,
                tts: {
                  engine: $("inp-tts-engine").value,
                  local_device: $("inp-tts-device").value,
                  idle_unload_seconds: Number($("inp-tts-ttl").value),
                  min_free_vram_mb: Number($("inp-tts-minvram").value || 650),
                  local_threads: Number($("inp-tts-threads").value),
                  auto_speak: $("inp-tts-auto").checked,
                  comms_fx: $("inp-tts-comms").checked,
                  squelch_fx: $("inp-tts-squelch").checked,
                },
              }),
            });
            state.config = res.config;
            if (Array.isArray(res.models)) state.models = res.models;
            if (res.local_tts) renderLocalTtsStatus(res.local_tts);
            applyCommsFxGain();
            closeModal();
            toast("Ajustes guardados.");
          },
        },
      ],
      { wide: true }
    );
    $("inp-llm-preset")?.addEventListener("change", () => {
      const p = (state.llmPresets || []).find((x) => x.id === $("inp-llm-preset").value);
      if (!p) return;
      $("inp-llm-provider").value = p.provider;
      $("inp-llm-url").value = p.base_url || "";
      $("inp-llm-model").value = p.default_model || "";
      $("inp-llm-apikey-env").value = p.api_key_env || "";
      const dl = $("dl-cfg-models");
      if (dl && Array.isArray(p.suggested_models)) {
        dl.innerHTML = p.suggested_models.map((m) => `<option value="${escapeHtml(m)}">${escapeHtml(m)}</option>`).join("");
      }
    });
    $("btn-llm-test")?.addEventListener("click", async () => {
      const stEl = $("llm-test-status");
      if (stEl) stEl.textContent = "Probando conexión...";
      try {
        const res = await api("/api/llm/test", {
          method: "POST",
          body: JSON.stringify({
            llm: {
              preset: $("inp-llm-preset").value,
              provider: $("inp-llm-provider").value,
              base_url: $("inp-llm-url").value.trim(),
              api_key: $("inp-llm-apikey").value,
              api_key_env: $("inp-llm-apikey-env").value.trim(),
              cli_path: $("inp-llm-cli").value.trim(),
            },
          }),
        });
        if (Array.isArray(res.models) && res.models.length) {
          state.models = res.models;
          const dl = $("dl-cfg-models");
          if (dl) dl.innerHTML = res.models.map((m) => `<option value="${escapeHtml(m.id)}">${escapeHtml(m.label)}</option>`).join("");
        }
        if (stEl) {
          stEl.style.color = res.ok ? "var(--green, #22c55e)" : "#fca5a5";
          stEl.textContent = res.ok ? (res.message || "Conexión correcta.") : (res.error || "Error de conexión.");
        }
        toast(res.ok ? (res.message || "Proveedor LLM listo.") : (res.error || "No se pudo conectar."));
      } catch (err) {
        if (stEl) { stEl.style.color = "#fca5a5"; stEl.textContent = err.message; }
      }
    });
    $("btn-settings-alerts")?.addEventListener("click", () => {
      openAlertsModal().catch((err) => toast(err.message));
    });
  });

  els.btnExitApp.addEventListener("click", async () => {
    stopSpeech();
    await api("/api/shutdown", { method: "POST", body: "{}" }).catch(() => {});
    window.close();
  });

  els.modalClose.addEventListener("click", closeModal);
  els.modalBackdrop.addEventListener("click", (e) => { if (e.target === els.modalBackdrop) closeModal(); });

  init().catch((err) => { console.error(err); toast(`Error inicializando: ${err.message}`); });
})();
