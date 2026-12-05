/* Tactical Bridge Visual Engine: Lore Scripts, Live Holo Visor, Red Alert, Org Identity & Assets Hub */
window.X4Tactical = (() => {
  "use strict";

  const AUREBESH_PATHS = {
    A: "M3,6 H12 L20,3 M3,18 H12 L20,21 M11,6 L16,12 L11,18",
    B: "M4,9 L8,4 H16 L20,9 M4,15 L8,20 H16 L20,15 M7,12 H17",
    C: "M4,5 H17 M6,5 V14 M11,5 V14 M16,5 V20",
    D: "M4,5 H19 L6,20 M4,12 H11",
    E: "M4,5 L11,19 L18,5 V20",
    F: "M4,5 H18 M4,12 H16 M5,5 V20 M11,12 L19,19",
    G: "M4,5 V19 H13 L19,5 H10",
    H: "M3,6 H21 M7,12 H17 M3,18 H21",
    I: "M7,9 L14,4 V20",
    J: "M4,13 H14 L20,4 M4,19 H14",
    K: "M4,5 H19 V19 H4",
    L: "M18,4 V19 H9 L5,12",
    M: "M19,5 H12 L6,19 H16",
    N: "M9,19 L14,5 L20,19 M6,6 Q3,12 6,18",
    O: "M8,5 H16 L20,19 H4 Z",
    P: "M6,4 V15 Q6,20 12,20 Q18,20 18,15 V4",
    Q: "M19,11 V5 H5 V19 H14",
    R: "M5,5 H19 L8,20",
    S: "M19,4 V19 M4,12 L19,19 M8,5 L19,12",
    T: "M12,4 V19 M4,11 L12,19 L20,11",
    U: "M5,5 V19 H19 V10 H11 V15",
    V: "M5,4 L12,13 L19,4 M12,13 V20",
    W: "M4,6 H20 V18 H4 Z",
    X: "M12,4 L20,19 H4 Z",
    Y: "M4,4 L12,19 L20,4 M9,5 L12,11 L15,5",
    Z: "M8,5 H18 V19 H4 L10,13 H18",
    "0": "M5,5 H19 V19 H5 Z",
    "1": "M7,8 L14,4 V20",
    "2": "M5,6 H18 V12 H6 V19 H19",
    "3": "M5,5 H18 V19 H5 M8,12 H18",
    "4": "M5,5 V13 H19 M14,4 V20",
    "5": "M18,5 H6 V12 H18 V19 H5",
    "6": "M18,5 H6 V19 H18 V12 H6",
    "7": "M5,5 H19 L9,20",
    "8": "M5,5 H18 V19 H5 V5 M5,12 H18",
    "9": "M18,12 H6 V5 H18 V19 H6",
    "-": "M6,12 H18",
    "/": "M16,4 L8,20",
    ":": "M12,6 V9 M12,15 V18",
    ".": "M12,16 V19",
  };

  const X4_SCRIPT_PATHS = {
    A: "M6,6 L8,14 M15,5 L14,17 L8,21",
    B: "M12,5 L6,18 M6,10 H15 L12,18 M17,5 V8 M20,5 V8",
    C: "M7,6 H17 M5,11 H18 L12,19",
    D: "M6,6 L10,9 M5,12 L9,15 M6,19 L17,11 M17,5 V8 M20,5 V8",
    E: "M4,12 L14,7 L18,16 M8,5 L14,19",
    F: "M6,8 H16 M5,13 H18 M9,5 L13,19",
    G: "M5,11 H19 M8,7 H16 M6,18 H18 L14,13",
    H: "M9,5 L5,13 M9,9 H17 L11,19 H18",
    I: "M5,10 H19 M9,5 V14 M15,5 V17 L11,20",
    J: "M7,5 H17 M5,10 H19 M4,14 H20 M12,5 V19 M12,14 L5,20 M12,14 L19,20",
    K: "M6,7 H17 L9,19 M8,13 H14",
    L: "M7,6 V18 M12,6 V18 L18,12 M17,5 V8 M20,5 V8",
    M: "M6,6 H17 L8,19 M13,13 L19,19 M18,5 V8 M21,5 V8",
    N: "M7,5 V18 H18 M14,8 L9,13 M17,5 V8 M20,5 V8",
    O: "M6,9 L16,7 M10,5 L9,18 Q5,19 5,15 Q5,11 12,11 Q18,11 18,16 Q18,20 13,19",
    P: "M12,5 L5,17 H18 L12,5 M9,13 H16",
    Q: "M6,7 H17 M5,12 H18 M11,7 V18 H17",
    R: "M16,6 L7,8 M5,12 H18 M12,7 V19 L8,20",
    S: "M6,7 H16 V17 H6 M18,5 V8 M21,5 V8",
    T: "M6,7 H18 M12,7 V18 M5,18 H19",
    U: "M8,7 L5,17 M15,7 L19,16 M18,5 V8 M21,5 V8",
    V: "M6,6 H16 V18 H6 M7,12 H16",
    W: "M9,5 V19 M9,11 L16,15",
    X: "M6,7 H17 L10,19 M18,5 V8 M21,5 V8",
    Y: "M7,6 H17 L10,18 M12,12 L19,19",
    Z: "M6,6 H18 M9,10 L5,19 M15,10 L19,19",
    "0": "M6,7 H18 V17 H6 Z",
    "1": "M12,5 V19 M8,8 L12,5",
    "2": "M6,7 H17 L7,18 H18",
    "3": "M6,7 H17 M8,12 H16 M6,18 H17",
    "4": "M7,6 V13 H17 M15,6 V19",
    "5": "M17,7 H7 V12 H17 V18 H6",
    "6": "M17,7 H7 V18 H17 V12 H7",
    "7": "M6,7 H18 L10,19",
    "8": "M7,7 H17 V18 H7 Z M7,12 H17",
    "9": "M17,12 H7 V7 H17 V18 H7",
    "-": "M6,12 H18",
    "/": "M16,4 L8,20",
    ":": "M12,6 V9 M12,15 V18",
    ".": "M12,16 V19",
  };

  function renderLoreScript(el, text, theme = "vanilla", sizeClass = "sm") {
    if (!el) return;
    const map = theme === "swi" ? AUREBESH_PATHS : X4_SCRIPT_PATHS;
    const clean = String(text || "")
      .toUpperCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
    el.innerHTML = "";
    let count = 0;
    for (const ch of clean) {
      if (count >= 18) break;
      if (ch === " ") {
        const sp = document.createElement("span");
        sp.style.width = "4px";
        el.appendChild(sp);
        count++;
        continue;
      }
      const d = map[ch];
      if (!d) continue;
      const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      svg.setAttribute("viewBox", "0 0 24 24");
      svg.setAttribute("class", `lore-glyph ${sizeClass}`);
      const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
      p.setAttribute("d", d);
      svg.appendChild(p);
      el.appendChild(svg);
      count++;
    }
  }

  function swiCreditSvgHtml(cls = "swi-credit-icon") {
    return `<svg class="${cls}" viewBox="0 0 28 32" aria-label="Créditos Galácticos"><rect x="4" y="1" width="3.5" height="19"/><rect x="10" y="1" width="3.5" height="19"/><polygon points="2,8 26,8 12,31 7,31 19,12 2,12"/></svg>`;
  }

  function formatCreditsDisplay(amount, universe) {
    const num = Number(amount || 0).toLocaleString("es-ES");
    if (universe === "swi") return `${num} ${swiCreditSvgHtml("swi-credit-icon inline")}`;
    return `${num} Cr`;
  }

  const DEFAULT_IDENTITY = {
    vanilla: { org_name: "CORPORACIÓN KADEK", council_name: "CÓNCLAVE DE PUERTA", logo: "" },
    swi: { org_name: "CONSORCIO DEL BORDE", council_name: "ALTO MANDO TÁCTICO", logo: "" },
  };

  function getOrgIdentity(config, universe) {
    const key = universe === "swi" ? "swi" : "vanilla";
    const stored = (config && config.org_identity && config.org_identity[key]) || {};
    const def = DEFAULT_IDENTITY[key];
    return {
      org_name: String(stored.org_name || def.org_name).trim() || def.org_name,
      council_name: String(stored.council_name || def.council_name).trim() || def.council_name,
      logo: String(stored.logo || ""),
    };
  }

  function syncIdentityDom(config, universe) {
    const key = universe === "swi" ? "swi" : "vanilla";
    const id = getOrgIdentity(config, key);

    const elOrg = document.getElementById("rail-org-name");
    const elCouncil = document.getElementById("rail-council-name");
    const elTopId = document.getElementById("topbar-identity");
    const elDockCouncil = document.getElementById("dock-council-title");
    const elScriptBadge = document.getElementById("script-badge-label");

    if (elOrg) elOrg.textContent = id.org_name;
    if (elCouncil) elCouncil.textContent = id.council_name;
    if (elTopId) elTopId.textContent = `${id.org_name} · ${id.council_name}`;
    if (elDockCouncil) elDockCouncil.textContent = id.council_name;
    if (elScriptBadge) elScriptBadge.textContent = key === "swi" ? "AUR-SYS" : "X4-GLYPH";

    renderLoreScript(document.getElementById("lore-org-script"), id.org_name, key, "sm");
    renderLoreScript(document.getElementById("lore-council-script"), id.council_name, key, "sm");
    document.querySelectorAll("[data-lore]").forEach((el) => {
      renderLoreScript(el, el.dataset.lore, key, "sm");
    });

    const ringPairs = [
      ["btn-rail-logo", "org-logo-img"],
      ["sys-logo-preview-ring", "sys-logo-preview-img"],
      ["modal-logo-preview-ring", "modal-logo-preview-img"],
    ];
    for (const [ringId, imgId] of ringPairs) {
      const ring = document.getElementById(ringId);
      const img = document.getElementById(imgId);
      if (!ring || !img) continue;
      if (id.logo) {
        img.src = id.logo;
        ring.classList.add("has-logo");
      } else {
        img.removeAttribute("src");
        ring.classList.remove("has-logo");
      }
    }
    return id;
  }

  /* ============================================================
     PUNTO 1: ESTADO DE ALERTA GLOBAL DEL PUENTE Y CONDICIÓN TÁCTICA
     ============================================================ */
  function syncBridgeAlertState(snapshot, diff, mcp = null) {
    const hud = snapshot?.bridge_hud || {};
    const alerts = Array.isArray(diff?.alerts) ? diff.alerts : [];
    const hasHigh = alerts.some((a) => String(a?.priority || "").toLowerCase() === "high");
    let level = String(hud.alert_level || "nominal").toLowerCase();
    if (hasHigh || diff?.lost_count) level = "red";
    else if (level === "nominal" && (alerts.length > 0 || diff?.damaged_count)) level = "amber";

    const isStandby = Boolean(mcp?.mcp_running && mcp?.connected && mcp?.savegame_loaded && (mcp?.paused || !mcp?.ticking));
    document.body.dataset.alert = level;
    document.body.dataset.bridge = isStandby ? "standby" : "operative";

    const pill = document.getElementById("bridge-alert-pill");
    const miniPill = document.getElementById("mini-alert-pill");
    const railPill = document.getElementById("rail-alerts-count");
    const applyPill = (el, compact = false) => {
      if (!el) return;
      el.classList.remove("is-red", "is-amber", "is-nominal");
      if (level === "red") {
        el.classList.add("is-red");
        el.textContent = alerts.length ? `🚨 ${compact ? "ROJO" : "CÓDIGO ROJO"} (${alerts.length})` : (compact ? "🚨 ROJO" : "🚨 CÓDIGO ROJO");
      } else if (level === "amber") {
        el.classList.add("is-amber");
        el.textContent = alerts.length ? `⚠ ALERTA (${alerts.length})` : "⚠ PRECAUCIÓN";
      } else {
        el.classList.add("is-nominal");
        el.textContent = compact ? "● NOMINAL" : "● ESTADO NOMINAL";
      }
    };
    applyPill(pill, false);
    applyPill(miniPill, true);

    if (railPill) {
      railPill.textContent = String(alerts.length).padStart(2, "0");
      railPill.classList.toggle("warn", level === "amber");
      railPill.classList.toggle("danger", level === "red");
    }

    const condStrip = document.getElementById("bridge-condition-strip");
    const condTxt = document.getElementById("bridge-condition-text");
    const condDet = document.getElementById("bridge-condition-detail");
    if (condStrip && condTxt && condDet) {
      condStrip.className = "bridge-condition-strip";
      if (level === "red") {
        condStrip.hidden = false;
        condStrip.classList.add("cond-red");
        const firstAlert = alerts[0]?.title || alerts[0]?.summary || hud.hot_sector || "Integridad o bajas detectadas";
        condTxt.textContent = `🔴 CONDICIÓN 1 // ZAFARRANCHO — ${String(firstAlert).slice(0, 72).toUpperCase()}`;
        condDet.textContent = alerts.length ? `${alerts.length} ALERTA(S) ACTIVAS` : "PRIORIDAD MÁXIMA";
      } else if (level === "amber") {
        condStrip.hidden = false;
        condStrip.classList.add("cond-amber");
        const firstAlert = alerts[0]?.title || alerts[0]?.summary || hud.hot_sector || "Incidentes tácticos en curso";
        condTxt.textContent = `🟠 CONDICIÓN 2 // PRECAUCIÓN — ${String(firstAlert).slice(0, 72).toUpperCase()}`;
        condDet.textContent = isStandby ? "EN PAUSA" : "VIGILANCIA ACTIVA";
      } else if (isStandby) {
        condStrip.hidden = false;
        condStrip.classList.add("cond-standby");
        condTxt.textContent = mcp?.paused
          ? "⏸ ENLACE EN STANDBY // PARTIDA EN PAUSA EN X4"
          : "⏸ ENLACE EN STANDBY // X4 EN SEGUNDO PLANO";
        condDet.textContent = "BAJO CONSUMO";
      } else {
        condStrip.hidden = true;
      }
    }
    return level;
  }

  /* ============================================================
     TESORERÍA EN VIVO DEBAJO DEL VISOR
     ============================================================ */
  function syncCreditsBay(universe, mcp, snapshot, diff) {
    const key = universe === "swi" ? "swi" : "vanilla";
    const box = document.getElementById("credits-live-box");
    const numEl = document.getElementById("credits-num");
    const tagEl = document.getElementById("credits-mcp-tag");
    const deltaEl = document.getElementById("credits-delta");
    const scriptEl = document.getElementById("lore-credits-script");
    if (!box || !numEl || !tagEl) return;

    const connected = Boolean(mcp?.mcp_running && mcp?.connected && mcp?.savegame_loaded);
    const hasSnap = Boolean(snapshot?.has_snapshot);

    if (connected && hasSnap) {
      box.classList.remove("credits-offline");
      numEl.textContent = Number(snapshot.player_money || 0).toLocaleString("es-ES");
      tagEl.textContent = mcp.ticking ? "MCP EN VIVO" : "PAUSA / 2ºP";
      tagEl.style.color = mcp.ticking ? "var(--ok)" : "var(--amber)";
      const dm = Number(diff?.delta_money ?? snapshot?.bridge_hud?.delta_money ?? 0);
      if (deltaEl) {
        if (Math.abs(dm) >= 1000) {
          const sign = dm >= 0 ? "+" : "-";
          const abs = Math.abs(dm);
          const short = abs >= 1e6 ? `${(abs / 1e6).toFixed(2)}M` : `${Math.round(abs / 1e3)}K`;
          deltaEl.textContent = `${sign}${short}`;
          deltaEl.style.color = dm >= 0 ? "var(--ok)" : "var(--danger)";
        } else {
          deltaEl.textContent = "";
        }
      }
      renderLoreScript(scriptEl, "CRED", key, "sm");
    } else if (hasSnap) {
      box.classList.remove("credits-offline");
      numEl.textContent = Number(snapshot.player_money || 0).toLocaleString("es-ES");
      tagEl.textContent = "CACHÉ (MCP OFF)";
      tagEl.style.color = "var(--amber)";
      if (deltaEl) deltaEl.textContent = "";
      renderLoreScript(scriptEl, "CACHE", key, "sm");
    } else {
      box.classList.add("credits-offline");
      numEl.textContent = connected ? "ESPERANDO CACHÉ" : "MCP DESCONECTADO";
      tagEl.textContent = connected ? "SIN SNAPSHOT" : "OFFLINE";
      tagEl.style.color = connected ? "var(--amber)" : "var(--danger)";
      if (deltaEl) deltaEl.textContent = "";
      if (scriptEl) scriptEl.innerHTML = "";
    }

    const miniCred = document.getElementById("mini-credits-pill");
    if (miniCred) {
      if (hasSnap) {
        const rawMoney = Number(snapshot.player_money || 0);
        const shortMoney = rawMoney >= 1e6 ? `${(rawMoney / 1e6).toFixed(1)}M` : `${Math.round(rawMoney / 1e3)}K`;
        miniCred.textContent = `${shortMoney} ${key === "swi" ? "CRD" : "Cr"}`;
      } else {
        miniCred.textContent = connected ? "ESPERANDO" : "OFFLINE";
      }
    }
  }

  /* ============================================================
     PUNTO 2: VISOR TÁCTICO CON TELEMETRÍA REAL DE X4 / SWI
     ============================================================ */
  function _shipWireframeSvg(shipClass, hullPct, shieldPct, alertLevel) {
    const cls = String(shipClass || "").toLowerCase();
    const stroke = alertLevel === "red" ? "#ff3b3b" : "#2ee6ff";
    const accent = alertLevel === "red" ? "#ff7b7b" : "#ff9f1c";
    let body = "";
    if (cls.includes("_xl") || cls.includes("_l")) {
      body = `
        <polygon points="105,18 164,122 105,108 46,122" fill="rgba(46,230,255,0.09)" stroke="${stroke}" stroke-width="1.6"/>
        <polygon points="105,34 132,98 78,98" fill="none" stroke="${accent}" stroke-width="1.1"/>
        <rect x="93" y="102" width="24" height="12" fill="none" stroke="${stroke}" stroke-width="1.2"/>
      `;
    } else if (cls.includes("_s")) {
      body = `
        <polygon points="105,22 117,70 111,124 99,124 93,70" fill="rgba(46,230,255,0.09)" stroke="${stroke}" stroke-width="1.6"/>
        <line x1="93" y1="76" x2="36" y2="44" stroke="${stroke}" stroke-width="1.8"/>
        <line x1="93" y1="86" x2="36" y2="116" stroke="${stroke}" stroke-width="1.8"/>
        <line x1="117" y1="76" x2="174" y2="44" stroke="${stroke}" stroke-width="1.8"/>
        <line x1="117" y1="86" x2="174" y2="116" stroke="${stroke}" stroke-width="1.8"/>
        <circle cx="105" cy="64" r="6" stroke="${accent}" fill="none" stroke-width="1.2"/>
      `;
    } else {
      body = `
        <polygon points="50,22 63,16 63,140 50,134" fill="rgba(46,230,255,0.08)" stroke="${stroke}" stroke-width="1.6"/>
        <polygon points="160,22 147,16 147,140 160,134" fill="rgba(46,230,255,0.08)" stroke="${stroke}" stroke-width="1.6"/>
        <line x1="63" y1="78" x2="85" y2="78" stroke="${stroke}" stroke-width="1.6"/>
        <line x1="125" y1="78" x2="147" y2="78" stroke="${stroke}" stroke-width="1.6"/>
        <circle cx="105" cy="78" r="21" fill="rgba(46,230,255,0.09)" stroke="${stroke}" stroke-width="1.6"/>
        <circle cx="105" cy="78" r="9" fill="none" stroke="${accent}" stroke-width="1.2"/>
      `;
    }
    const hullTxt = hullPct != null ? `CASCO ${Math.round(hullPct)}%` : "CASCO --";
    const shTxt = shieldPct != null ? `ESC ${Math.round(shieldPct)}%` : "ESC --";
    return `
      <svg viewBox="0 0 210 156" width="100%" height="100%" preserveAspectRatio="xMidYMid meet">
        <g stroke="rgba(46,230,255,0.22)" stroke-width="0.9" fill="none">
          <line x1="0" y1="78" x2="210" y2="78"/>
          <line x1="105" y1="0" x2="105" y2="156"/>
          <line x1="16" y1="16" x2="194" y2="140"/>
          <line x1="194" y1="16" x2="16" y2="140"/>
          <circle cx="105" cy="78" r="54" stroke-dasharray="3 4"/>
        </g>
        <line class="radar-sweep-swi" x1="105" y1="78" x2="105" y2="20" stroke="rgba(46,230,255,0.48)" stroke-width="1.1"/>
        <line x1="24" y1="12" x2="24" y2="144" stroke="#ff3b3b" stroke-width="1.3" opacity="0.72"/>
        <line x1="186" y1="12" x2="186" y2="144" stroke="#ff3b3b" stroke-width="1.3" opacity="0.72"/>
        ${body}
        <text x="30" y="148" fill="${accent}" font-size="10" font-family="monospace">${hullTxt}</text>
        <text x="180" y="148" text-anchor="end" fill="${stroke}" font-size="10" font-family="monospace">${shTxt}</text>
      </svg>
    `;
  }

  const FALLBACK_FACTION_COLORS = {
    player: "#4dff4d",
    argon: "#0069b3",
    antigone: "#0095ff",
    hatikvah: "#00f9ff",
    teladi: "#b3b300",
    ministry: "#006600",
    paranid: "#b300b3",
    holyorder: "#ff99ff",
    alliance: "#660066",
    split: "#b36100",
    freesplit: "#ff8b00",
    fallensplit: "#ff9999",
    terran: "#99d5ff",
    pioneers: "#00afb3",
    boron: "#4db5ff",
    xenon: "#b30000",
    khaak: "#ff00ff",
    yaki: "#ff4d4d",
    scaleplate: "#666600",
    buccaneers: "#006466",
    loanshark: "#b38600",
    scavenger: "#003c66",
    kaori: "#ffb966",
    ownerless: "#94a3b8",
  };

  function _resolveSectorMeta(sec, relationsMap = null) {
    const ow = String(sec?.owner || "ownerless").toLowerCase();
    const relEntry = relationsMap ? relationsMap.get(ow) : null;
    const rel = sec?.relation != null ? Number(sec.relation) : (relEntry?.rel != null ? Number(relEntry.rel) : null);
    const hostile = Boolean(sec?.hostile || (rel !== null && rel <= -10));
    const attacked = Boolean(sec?.under_attack);

    let stance = "neutral";
    if (attacked) stance = "attack";
    else if (ow === "player") stance = "player";
    else if (hostile) stance = "enemy";
    else if (rel !== null && rel >= 10) stance = "ally";

    const stanceColors = {
      player: { stroke: "#22c55e", fill: "rgba(34,197,94,0.22)", sub: "#86efac", label: "CONTROL PROPIO" },
      ally: { stroke: "#38bdf8", fill: "rgba(56,189,248,0.18)", sub: "#7dd3fc", label: "ALIADO" },
      neutral: { stroke: "#94a3b8", fill: "rgba(148,163,184,0.09)", sub: "#cbd5e1", label: "NEUTRAL" },
      enemy: { stroke: "#ef4444", fill: "rgba(239,68,68,0.22)", sub: "#fca5a5", label: "ENEMIGO" },
      attack: { stroke: "#f97316", fill: "rgba(249,115,22,0.26)", sub: "#fdba74", label: "BAJO ATAQUE" },
    };

    const factionColor = sec?.owner_color || FALLBACK_FACTION_COLORS[ow] || "#94a3b8";
    const factionName = sec?.owner_name || relEntry?.name || (ow === "ownerless" ? "Sin dueño" : ow.toUpperCase());
    return { ow, rel, hostile, attacked, stance, ...stanceColors[stance], factionColor, factionName };
  }

  function _x4SectorHexSvg(sectorMap, alertLevel) {
    const secs = Array.isArray(sectorMap) && sectorMap.length ? sectorMap.slice(0, 7) : [];
    const centers = [
      [105, 73],
      [105, 27],
      [149, 50],
      [149, 96],
      [105, 119],
      [61, 96],
      [61, 50],
    ];
    const hexPts = (cx, cy, r = 21) => {
      const pts = [];
      for (let i = 0; i < 6; i++) {
        const a = (Math.PI / 3) * i;
        pts.push(`${(cx + r * Math.cos(a)).toFixed(1)},${(cy + r * Math.sin(a)).toFixed(1)}`);
      }
      return pts.join(" ");
    };
    const bgGrid = `
      <circle cx="105" cy="73" r="65" fill="none" stroke="rgba(56,189,248,0.12)" stroke-dasharray="3 4"/>
      <circle cx="105" cy="73" r="42" fill="none" stroke="rgba(245,158,11,0.12)" stroke-dasharray="2 4"/>
      <line class="radar-sweep" x1="105" y1="73" x2="105" y2="8" stroke="rgba(56,189,248,0.42)" stroke-width="1.1"/>
    `;
    const legendBar = `
      <g font-size="6.4" font-family="monospace" fill="#9fb6d4">
        <circle cx="16" cy="148" r="2.6" fill="#22c55e"/><text x="21" y="150.2">MIO</text>
        <circle cx="52" cy="148" r="2.6" fill="#38bdf8"/><text x="57" y="150.2">ALI</text>
        <circle cx="88" cy="148" r="2.6" fill="#94a3b8"/><text x="93" y="150.2">NEU</text>
        <circle cx="124" cy="148" r="2.6" fill="#ef4444"/><text x="129" y="150.2">ENE</text>
        <circle cx="161" cy="148" r="2.6" fill="#f97316"/><text x="166" y="150.2">ATQ</text>
      </g>
    `;
    if (!secs.length) {
      return `
        <svg viewBox="0 0 210 156" width="100%" height="100%" preserveAspectRatio="xMidYMid meet">
          ${bgGrid}
          ${centers.map(([cx, cy], idx) => `<polygon points="${hexPts(cx, cy)}" fill="rgba(56,189,248,0.05)" stroke="rgba(56,189,248,${idx === 0 ? "0.55" : "0.22"})" stroke-width="1.1"/>`).join("")}
          <text x="105" y="76" text-anchor="middle" fill="#6483a8" font-size="10.5" font-family="monospace">NO FOW DATA</text>
          ${legendBar}
        </svg>
      `;
    }
    const links = secs
      .slice(1)
      .map((_, i) => `<line class="jump-lane" x1="${centers[0][0]}" y1="${centers[0][1]}" x2="${centers[i + 1][0]}" y2="${centers[i + 1][1]}" stroke="rgba(56,189,248,0.34)" stroke-width="1.1"/>`)
      .join("");
    const hexes = secs
      .map((s, i) => {
        const [cx, cy] = centers[i];
        const m = _resolveSectorMeta(s);
        const shortName = String(s.name || "?").replace(/\s+/g, " ").trim().slice(0, 6).toUpperCase();
        const countStr = `${s.own_ships || 0}N·${s.own_stations || 0}E`;
        const sw = m.stance === "attack" || m.stance === "player" ? "1.7" : "1.2";
        const info = `${String(s.name || "?")} · ${m.factionName} [${m.label}] (${s.own_ships || 0}N/${s.own_stations || 0}E)`.replace(/"/g, "&quot;");
        const pulseCls = m.stance === "attack" ? " sector-attack-pulse" : "";
        return `
          <g class="holo-sector${pulseCls}" data-info="${info}">
            <title>${info}</title>
            <polygon points="${hexPts(cx, cy)}" fill="${m.fill}" stroke="${m.stroke}" stroke-width="${sw}"/>
            <text x="${cx}" y="${cy - 1}" text-anchor="middle" fill="#eef6ff" font-size="8.1" font-weight="700" font-family="monospace">${shortName}</text>
            <text x="${cx}" y="${cy + 9}" text-anchor="middle" fill="${m.sub}" font-size="6.7" font-family="monospace">${countStr}</text>
          </g>
        `;
      })
      .join("");
    return `<svg viewBox="0 0 210 156" width="100%" height="100%" preserveAspectRatio="xMidYMid meet">${bgGrid}${links}${hexes}${legendBar}</svg>`;
  }

  function renderLedCol(colEl, pct, alertLevel, theme) {
    if (!colEl) return;
    const total = 12;
    const lit = Math.max(1, Math.min(total, Math.round((Math.max(0, Math.min(100, pct)) / 100) * total)));
    const colors = alertLevel === "red"
      ? ["#ff3b3b", "#ff3b3b", "#ff5e2b", "#ff841f", "#ff9f1c", "#ff9f1c"]
      : theme === "swi"
        ? ["#ff3b3b", "#ff5e2b", "#ff841f", "#ff9f1c", "#ffc44d", "#ffe380"]
        : ["#38bdf8", "#38bdf8", "#22d3ee", "#22c55e", "#f59e0b", "#f59e0b"];
    colEl.innerHTML = "";
    for (let i = 0; i < total; i++) {
      const seg = document.createElement("div");
      const c = colors[Math.min(colors.length - 1, Math.floor((i / total) * colors.length))];
      seg.className = `led-seg ${i >= total - lit ? "on" : ""}`;
      seg.style.background = c;
      colEl.appendChild(seg);
    }
  }

  function renderHoloVisor(universe, mcp, snapshot, diff) {
    const key = universe === "swi" ? "swi" : "vanilla";
    const hud = snapshot?.bridge_hud || {};
    const pship = hud.player_ship || {};
    const alertLevel = syncBridgeAlertState(snapshot, diff, mcp);

    const titleEl = document.getElementById("holo-bay-title");
    const subEl = document.getElementById("lore-holo-script");
    const svgBox = document.getElementById("holo-svg-wrap");

    if (key === "swi") {
      const shipLbl = pship.name ? `${pship.name}` : "TARGETING // SCAN";
      if (titleEl) {
        titleEl.textContent = shipLbl.slice(0, 22).toUpperCase();
        titleEl.title = pship.name ? `${pship.name} (${pship.sector || "?"})` : "Visor táctico SWI";
      }
      renderLoreScript(subEl, pship.idcode || "SCAN-07", key, "sm");
      if (svgBox) svgBox.innerHTML = _shipWireframeSvg(pship.class || pship.macro, pship.hullpercent, pship.shieldpercent, alertLevel);
    } else {
      const owned = hud.owned_sectors_count || 0;
      const known = hud.known_sectors_count || (hud.sector_map || []).length || 0;
      if (titleEl) {
        titleEl.textContent = pship.sector ? `SECTOR: ${pship.sector}`.slice(0, 22).toUpperCase() : "RED PUERTAS // FOW";
        titleEl.title = `${owned} sectores propios · ${known} conocidos`;
      }
      renderLoreScript(subEl, pship.idcode || "GATE-04", key, "sm");
      if (svgBox) {
        svgBox.innerHTML = _x4SectorHexSvg(hud.sector_map, alertLevel);
        const tt = document.getElementById("holo-tooltip");
        if (tt) {
          tt.classList.remove("is-visible");
          svgBox.querySelectorAll(".holo-sector").forEach((el) => {
            el.addEventListener("mouseenter", () => {
              tt.textContent = el.dataset.info || "";
              tt.classList.add("is-visible");
            });
            el.addEventListener("mouseleave", () => tt.classList.remove("is-visible"));
          });
        }
      }
    }

    const readiness = Number(hud.readiness_pct ?? (snapshot?.has_snapshot ? 100 : 35));
    const shipIntegrity = pship.hullpercent != null
      ? Math.round((Number(pship.hullpercent) + Number(pship.shieldpercent ?? 100)) / 2)
      : (mcp?.connected ? 85 : 25);
    renderLedCol(document.getElementById("led-left"), readiness, alertLevel, key);
    renderLedCol(document.getElementById("led-right"), shipIntegrity, alertLevel, key);
  }

  /* ============================================================
     PUNTO 5: TARJETA DE CONSENSO / TENSIÓN EN MESA INTERNA
     ============================================================ */
  function buildConsensusBannerHtml(consensus, stances, universe) {
    const stList = Array.isArray(consensus?.stances) ? consensus.stances : (Array.isArray(stances) ? stances : []);
    if (!stList.length && !consensus) return "";
    const stateKind = consensus?.state || (
      stList.some((s) => s.stance === "EN CONTRA") && stList.some((s) => s.stance === "A FAVOR")
        ? "tension"
        : stList.every((s) => s.stance === "APORTE")
          ? "info"
          : stList.some((s) => s.stance !== stList[0]?.stance) ? "mixed" : "consensus"
    );
    const labelMap = {
      tension: "TENSIÓN EN MESA",
      mixed: "ACUERDO CON MATICES",
      info: "SÍNTESIS DE MESA",
      consensus: "CONSENSO",
    };
    const label = consensus?.label || labelMap[stateKind] || "CONSENSO";
    const cls = stateKind === "tension"
      ? "is-tension"
      : stateKind === "mixed"
        ? "is-mixed"
        : stateKind === "info"
          ? "is-info"
          : "is-consensus";
    const headerTitle = stateKind === "info"
      ? `🧭 PUNTOS CLAVE DE LA MESA (${stList.length} SILLONES)`
      : `⚖ POSICIÓN DE MESA (${stList.length} SILLONES)`;

    const items = stList.map((s) => {
      const pCls = s.stance === "A FAVOR"
        ? "favor"
        : s.stance === "EN CONTRA"
          ? "contra"
          : s.stance === "APORTE"
            ? "info"
            : "reserva";
      const advName = s.name || s.advisor_name || "Consejero";
      const tag = s.short_tag ? ` <span class="mono" style="font-size:10px;color:var(--text-dim);">[${String(s.short_tag).replace(/</g, "&lt;")}]</span>` : "";
      const borderCol = s.color ? `border-left:3px solid ${String(s.color).replace(/"/g, "")};` : "";
      return `
        <div class="stance-item" style="${borderCol}">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:6px">
            <strong style="font-size:12px;">${String(advName).replace(/</g, "&lt;")}${tag}</strong>
            <span class="stance-pill ${pCls}">${String(s.stance || "APORTE")}</span>
          </div>
          ${s.note ? `<div style="font-size:11.5px;color:var(--text-dim);line-height:1.4;">${String(s.note).replace(/</g, "&lt;")}</div>` : ""}
        </div>
      `;
    }).join("");
    return `
      <div class="stance-card ${cls}">
        <div class="stance-header" style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
          <span>${headerTitle}</span>
          <span class="consensus-badge ${cls}">${label}</span>
        </div>
        <div class="stance-grid">${items}</div>
      </div>
    `;
  }

  /* ============================================================
     EXPLORADOR COMPLETO DE ACTIVOS (FLOTAS, NAVES, ESTACIONES, SECTORES, I+D)
     ============================================================ */
  function renderAssetsStage(container, details, universe, callbacks = {}) {
    if (!container) return;
    const key = universe === "swi" ? "swi" : "vanilla";
    const hasSnapshot = Boolean(details && details.has_snapshot);

    const asArr = (v) => (Array.isArray(v) ? v : (v && typeof v === "object" ? Object.values(v) : []));
    const raw = hasSnapshot ? (details.raw || {}) : {};
    const ships = asArr(raw.ships);
    const stations = asArr(raw.stations);
    const ksecs = asArr(raw.known_sectors);
    const missions = asArr(raw.missions);
    const diff = (hasSnapshot ? details.diff : null) || {};
    const fleetPlans = callbacks.fleetPlans || { ship_templates: [], fleet_orgs: [], build_plans: [] };
    const planner = window.X4FleetPlanner || null;
    const plannerUiState = callbacks.plannerUiState || {};

    // Agrupar flotas reales por comandante
    const shipMap = new Map(ships.map((s) => [String(s.id), s]));
    const fleetMap = new Map();
    for (const s of ships) {
      const cmdId = String(s.commander || "").trim();
      const subs = Array.isArray(s.subordinates) ? s.subordinates : [];
      if (cmdId && cmdId !== "0") {
        if (!fleetMap.has(cmdId)) {
          const cmdObj = shipMap.get(cmdId);
          fleetMap.set(cmdId, {
            id: cmdId,
            name: cmdObj ? `${cmdObj.name} [${cmdObj.idcode || ""}]` : (s.commander_name || `Base/Cmd ${cmdId}`),
            sector: cmdObj?.sector || s.sector || "?",
            kind: cmdObj ? "Flota de Naves" : "Asignación de Estación",
            members: cmdObj ? [cmdObj] : [],
          });
        }
        fleetMap.get(cmdId).members.push(s);
      } else if (subs.length > 0 && !fleetMap.has(String(s.id))) {
        fleetMap.set(String(s.id), {
          id: String(s.id),
          name: `${s.name} [${s.idcode || ""}]`,
          sector: s.sector || "?",
          kind: "Flota de Naves",
          members: [s],
        });
      }
    }
    const fleets = Array.from(fleetMap.values());
    const ownedSecs = ksecs.filter((sec) => sec.owner === "player").length;
    const driftSummary = planner ? planner.computeAllDrifts(fleetPlans, ships) : { totalDrifts: 0, perFleet: new Map(), tMap: new Map() };

    let activeTab = callbacks.activeTab || "fleets";
    let query = "";
    let shipFilter = "all";

    const esc = (v) => String(v ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

    const renderContent = () => {
      const q = query.trim().toLowerCase();
      const pane = container.querySelector("#assets-tab-body");
      if (!pane) return;

      if (activeTab === "org" && planner) {
        planner.renderOrgFleetsTab(pane, {
          fleetPlans,
          ships,
          fleetsInGame: fleets,
          query,
          stateBag: plannerUiState,
          driftSummary,
          actions: callbacks.plannerActions || {},
          rerender: renderContent,
        });
        pane.querySelectorAll("[data-ask-asset]").forEach((btn) => {
          btn.addEventListener("click", () => callbacks.onAskCouncil?.(btn.dataset.askAsset));
        });
        return;
      }

      if (activeTab === "templates" && planner) {
        planner.renderTemplatesTab(pane, {
          fleetPlans,
          catalogShips: callbacks.catalogShips || [],
          query,
          stateBag: plannerUiState,
          actions: {
            ...(callbacks.plannerActions || {}),
            startBuildPlanFromTemplate: (tpl) => {
              activeTab = "planner";
              callbacks.onTabChange?.("planner");
              container.querySelectorAll("[data-atab]").forEach((b) => b.classList.toggle("hud-btn-primary", b.dataset.atab === "planner"));
              plannerUiState.editingPlan = {
                id: "",
                name: `Proyecto ${tpl.name}`,
                purpose: tpl.purpose || "",
                priority: "normal",
                target_fleet_id: "",
                items: [{
                  id: `it_${Date.now().toString(36)}`,
                  ship_model: tpl.ship_model || tpl.name,
                  ship_macro: tpl.ship_macro || "",
                  template_id: tpl.id,
                  category: tpl.category,
                  role: tpl.purpose || "Escolta",
                  qty_target: 1,
                  notes: `Plantilla: ${tpl.name}`,
                }],
                notes: "",
              };
              renderContent();
            },
          },
          rerender: renderContent,
        });
        return;
      }

      if (activeTab === "planner" && planner) {
        planner.renderBuildPlannerTab(pane, {
          fleetPlans,
          ships,
          catalogShips: callbacks.catalogShips || [],
          query,
          stateBag: plannerUiState,
          actions: callbacks.plannerActions || {},
          rerender: renderContent,
        });
        pane.querySelectorAll("[data-ask-asset]").forEach((btn) => {
          btn.addEventListener("click", () => callbacks.onAskCouncil?.(btn.dataset.askAsset));
        });
        return;
      }

      if (!hasSnapshot) {
        pane.innerHTML = `
          <div class="tac-frame" style="padding:28px;text-align:center;">
            <h3 style="margin:0 0 8px;color:var(--cyan)">Sin datos de activos en caché</h3>
            <p style="color:var(--text-dim);margin:0 0 14px">Conecta X4 por MCP o pulsa Capturar Caché (0 tokens) para inspeccionar flotas, naves, estaciones y sectores conocidos. (Ya puedes usar <strong>Org. Flotas</strong>, <strong>Plantillas Naves</strong> y <strong>Planificador</strong> arriba).</p>
            <button type="button" class="hud-btn hud-btn-primary" id="btn-assets-capture">📸 Capturar Caché ahora</button>
          </div>
        `;
        pane.querySelector("#btn-assets-capture")?.addEventListener("click", () => callbacks.onRefreshSnapshot?.());
        return;
      }

      if (activeTab === "fleets") {
        const list = fleets.filter((f) => !q || f.name.toLowerCase().includes(q) || f.sector.toLowerCase().includes(q));
        pane.innerHTML = list.length
          ? `<div class="assets-fleet-grid">${list.map((f) => {
              const damaged = f.members.filter((m) => Number(m.hullpercent ?? 100) < 92).length;
              const attacked = f.members.some((m) => Boolean(m.last_attack));
              return `
                <div class="tac-frame asset-fleet-card ${attacked ? "is-alert" : ""}">
                  <div class="dock-header">
                    <strong class="mono">${esc(f.name)}</strong>
                    <span class="tac-badge">${f.members.length} UNIDADES</span>
                  </div>
                  <div style="font-size:12px;color:var(--text-dim)">${esc(f.kind)} · Sector: <strong style="color:var(--text)">${esc(f.sector)}</strong></div>
                  <div class="mono" style="font-size:11px;color:${attacked ? "var(--red)" : damaged ? "var(--amber)" : "var(--green)"}">
                    ${attacked ? "🚨 BAJO ATAQUE" : damaged ? `⚠ ${damaged} nave(s) dañada(s)` : "● 100 % OPERATIVA"}
                  </div>
                  <div style="display:flex;justify-content:flex-end;gap:6px;margin-top:4px">
                    ${f.kind === "Flota de Naves" ? `<button type="button" class="hud-btn hud-btn-xs" data-clone-fleet="${esc(f.id)}" title="Crear flota administrativa a partir de esta flota en juego">🛠 Organizar</button>` : ""}
                    <button type="button" class="hud-btn hud-btn-xs hud-btn-primary" data-ask-asset="Analiza el estado y despliegue de ${esc(f.name)} en ${esc(f.sector)}.">Consultar</button>
                  </div>
                </div>
              `;
            }).join("")}</div>`
          : `<div class="mc-empty-state">No hay flotas o grupos subordinados registrados${q ? " para ese filtro" : ""}.</div>`;
      } else if (activeTab === "ships") {
        const filtered = ships.filter((s) => {
          const hull = Number(s.hullpercent ?? 100);
          const hasCmd = Boolean(String(s.commander || "").trim() && String(s.commander) !== "0");
          const hasAsg = Boolean(String(s.assignment || "").trim());
          const ord = Number(s.order_count || 0);
          const def = String(s.default_order || "").toLowerCase();
          const idle = !hasCmd && !hasAsg && ord === 0 && (!def || ["wait", "hold", "none"].includes(def));
          if (shipFilter === "idle" && !idle) return false;
          if (shipFilter === "damaged" && hull >= 92) return false;
          if (shipFilter === "assigned" && !(hasCmd || hasAsg)) return false;
          if (q && !`${s.name} ${s.idcode} ${s.sector} ${s.order}`.toLowerCase().includes(q)) return false;
          return true;
        });
        pane.innerHTML = `
          <div class="filter-pills" style="margin-bottom:10px">
            <button type="button" class="hud-btn hud-btn-xs ${shipFilter === "all" ? "hud-btn-primary" : ""}" data-sf="all">Todas (${ships.length})</button>
            <button type="button" class="hud-btn hud-btn-xs ${shipFilter === "idle" ? "hud-btn-primary" : ""}" data-sf="idle">Ociosas</button>
            <button type="button" class="hud-btn hud-btn-xs ${shipFilter === "assigned" ? "hud-btn-primary" : ""}" data-sf="assigned">Asignadas</button>
            <button type="button" class="hud-btn hud-btn-xs ${shipFilter === "damaged" ? "hud-btn-primary" : ""}" data-sf="damaged">Dañadas (&lt;92%)</button>
          </div>
          <div class="inspector-table-wrap" style="max-height:none">
            <table class="inspector-table">
              <thead><tr><th>Nave</th><th>Sector</th><th>Casco / Esc.</th><th>Bodega</th><th>Orden / Estado</th><th></th></tr></thead>
              <tbody>
                ${filtered.map((s) => {
                  const hull = Number(s.hullpercent ?? 100);
                  const sh = s.shieldpercent != null ? `${Number(s.shieldpercent)}%` : "—";
                  const cg = s.cargo && (s.cargo.capacity_m3 || (s.cargo.manifest || []).length)
                    ? `${s.cargo.utilized_pct ?? 0}%`
                    : "—";
                  const co = s.current_order || {};
                  const tgt = co.target && co.target.name ? ` → ${co.target.name}` : "";
                  const fail = co.failure && co.failure.message ? ` [⚠ ${co.failure.message}]` : "";
                  const st = (s.order_count > 0 ? `${s.order || "Orden"} (${s.order_count})${tgt}` : (s.assignment ? `${s.assignment} → ${s.commander_name || s.commander || ""}` : (s.default_order || "Libre"))) + (s.trade_status ? ` [${s.trade_status}]` : "") + fail;
                  return `<tr><td><strong>${esc(s.name || "?")}</strong> <span class="mono" style="color:var(--text-dim)">[${esc(s.idcode || "")}]</span></td><td>${esc(s.sector || "?")}</td><td class="mono">${hull}% / ${esc(sh)}</td><td class="mono">${esc(cg)}</td><td>${esc(st)}</td><td><button type="button" class="hud-btn hud-btn-xs" data-ask-asset="Revisa la nave ${esc(s.name)} (${esc(s.idcode)}) en ${esc(s.sector)}.">Preguntar</button></td></tr>`;
                }).join("") || '<tr><td colspan="6" style="color:var(--text-dim)">Sin naves en este filtro.</td></tr>'}
              </tbody>
            </table>
          </div>
        `;
        pane.querySelectorAll("[data-sf]").forEach((b) => b.addEventListener("click", () => { shipFilter = b.dataset.sf; renderContent(); }));
      } else if (activeTab === "stations") {
        const list = stations.filter((st) => !q || `${st.name} ${st.sector}`.toLowerCase().includes(q));
        pane.innerHTML = `
          <div class="inspector-table-wrap" style="max-height:none">
            <table class="inspector-table">
              <thead><tr><th>Estación</th><th>Sector</th><th>Caja / Presupuesto</th><th>Almacén y Balance/h</th><th>I+D</th><th></th></tr></thead>
              <tbody>
                ${list.map((st) => {
                  const resList = asArr(st.research);
                  const resTxt = resList.map((r) => `${r.name} (${r.cycleprogress || 0}%)`).join(", ") || "—";
                  const acc = st.accounts || {};
                  const budgetStr = acc.target_budget ? ` / ${Number(acc.target_budget).toLocaleString("es-ES")}` : "";
                  const stor = st.storage || {};
                  const storStr = ["container", "solid", "liquid"]
                    .filter((k) => stor[k] && (stor[k].max || stor[k].current))
                    .map((k) => `${k[0].toUpperCase()}: ${Number(stor[k].current || 0).toLocaleString("es-ES")}/${Number(stor[k].max || 0).toLocaleString("es-ES")}`)
                    .join(" • ") || "—";
                  const pbalList = asArr(st.production_balance);
                  const pbal = pbalList.slice(0, 4).map((p) => `${p.name || p.ware} ${Number(p.net_rate || 0) >= 0 ? "+" : ""}${p.net_rate}/h`).join(", ");
                  const sbTxt = storStr + (pbal ? ` | ${pbal}` : "");
                  return `<tr><td><strong>${esc(st.name || "?")}</strong></td><td>${esc(st.sector || "?")}</td><td class="mono">${Number(st.money || 0).toLocaleString("es-ES")}${esc(budgetStr)}</td><td class="mono">${esc(sbTxt)}</td><td>${esc(resTxt)}</td><td><button type="button" class="hud-btn hud-btn-xs" data-ask-asset="Analiza producción y logística de la estación ${esc(st.name)} en ${esc(st.sector)}.">Preguntar</button></td></tr>`;
                }).join("") || '<tr><td colspan="6" style="color:var(--text-dim)">Sin estaciones propias.</td></tr>'}
              </tbody>
            </table>
          </div>
        `;
      } else if (activeTab === "sectors") {
        const rels = asArr(raw.relations);
        const relMap = new Map(rels.map((r) => [String(r.id || "").toLowerCase(), r]));
        const list = ksecs
          .filter((sec) => {
            if (!q) return true;
            const m = _resolveSectorMeta(sec, relMap);
            return `${sec.name} ${sec.owner} ${m.factionName} ${m.label}`.toLowerCase().includes(q);
          })
          .sort((a, b) => (b.owner === "player" ? 1 : 0) - (a.owner === "player" ? 1 : 0) || (b.own_ships + b.own_stations) - (a.own_ships + a.own_stations));
        pane.innerHTML = `
          <div style="display:flex;gap:12px;flex-wrap:wrap;margin-bottom:8px;font-size:11px;font-family:var(--font-mono);">
            <span style="color:#22c55e;">● Control propio</span>
            <span style="color:#38bdf8;">● Aliado</span>
            <span style="color:#94a3b8;">● Neutral</span>
            <span style="color:#ef4444;">● Enemigo</span>
            <span style="color:#f97316;">● Bajo ataque</span>
          </div>
          <div class="inspector-table-wrap" style="max-height:none">
            <table class="inspector-table">
              <thead><tr><th>Sector (Descubierto · FOW)</th><th>Control / Facción (Color en Juego)</th><th>Activos Propios</th><th>Satélites</th><th>Estado Táctico</th></tr></thead>
              <tbody>
                ${list.map((sec) => {
                  const m = _resolveSectorMeta(sec, relMap);
                  const relStr = m.rel != null && m.ow !== "player" && m.ow !== "ownerless" ? ` (${m.rel > 0 ? "+" : ""}${m.rel})` : "";
                  return `<tr>
                    <td><strong>${esc(sec.name)}</strong></td>
                    <td>
                      <span class="mono" style="display:inline-flex;align-items:center;gap:6px;padding:2px 8px;border-radius:4px;border:1px solid ${esc(m.factionColor)}66;background:${esc(m.factionColor)}1a;color:${esc(m.factionColor)};font-weight:700;font-size:11px;">
                        <span style="width:8px;height:8px;border-radius:50%;background:${esc(m.factionColor)};box-shadow:0 0 6px ${esc(m.factionColor)};flex-shrink:0;"></span>
                        ${esc(m.factionName)}${esc(relStr)}
                      </span>
                    </td>
                    <td class="mono">${sec.own_ships || 0} naves · ${sec.own_stations || 0} est.</td>
                    <td class="mono">${sec.satellites || 0}</td>
                    <td class="mono" style="color:${m.stroke};font-weight:700;">● ${esc(m.label)}</td>
                  </tr>`;
                }).join("") || '<tr><td colspan="5" style="color:var(--text-dim)">Captura una caché nueva para mapear los sectores conocidos bajo Niebla de Guerra.</td></tr>'}
              </tbody>
            </table>
          </div>
        `;
      } else {
        const dlines = (diff.summary_lines || []).map((l) => `<li>${esc(l)}</li>`).join("") || "<li>Sin cambios registrados respecto a la lectura previa.</li>";
        const mlines = missions.map((m) => `<li><strong>${esc(m.name || "?")}</strong> (${esc(m.faction || "")})</li>`).join("") || "<li>Sin misiones activas.</li>";
        pane.innerHTML = `
          <div class="sys-section-card" style="margin-bottom:10px">
            <div class="sys-section-title">📈 Última variación detectada</div>
            <ul style="margin:4px 0;padding-left:18px">${dlines}</ul>
          </div>
          <div class="sys-section-card">
            <div class="sys-section-title">🎯 Misiones en juego (${missions.length})</div>
            <ul style="margin:4px 0;padding-left:18px">${mlines}</ul>
          </div>
        `;
      }

      pane.querySelectorAll("[data-ask-asset]").forEach((btn) => {
        btn.addEventListener("click", () => callbacks.onAskCouncil?.(btn.dataset.askAsset));
      });
      pane.querySelectorAll("[data-clone-fleet]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const fg = fleets.find((x) => String(x.id) === String(btn.dataset.cloneFleet));
          if (!fg) return;
          const cmdShip = ships.find((s) => String(s.id) === String(fg.id));
          const subs = (fg.members || []).filter((m) => !cmdShip || String(m.id) !== String(cmdShip.id));
          activeTab = "org";
          callbacks.onTabChange?.("org");
          container.querySelectorAll("[data-atab]").forEach((b) => b.classList.toggle("hud-btn-primary", b.dataset.atab === "org"));
          plannerUiState.editingOrg = {
            id: "",
            name: cmdShip ? `Flota ${cmdShip.name}` : fg.name,
            mission: "Control táctico / administrativo",
            base_sector: cmdShip?.sector || fg.sector || "",
            commander_ship_id: cmdShip ? String(cmdShip.id) : "",
            commander_idcode: cmdShip?.idcode || "",
            commander_name: cmdShip?.name || fg.name,
            members: subs.map((s) => ({
              uid: `mem_${s.id}`,
              ship_id: String(s.id),
              idcode: s.idcode || "",
              ship_name: s.name || s.idcode || "",
              expected_role: String(s.assignment || s.subordinate_assignment || "defence").toLowerCase(),
              template_id: "",
            })),
            quotas: [],
            notes: "",
          };
          renderContent();
        });
      });
    };

    const orgList = fleetPlans.fleet_orgs || [];
    const tplList = fleetPlans.ship_templates || [];
    const bpList = fleetPlans.build_plans || [];

    container.innerHTML = `
      <div class="assets-kpi-grid">
        <div class="tac-corners kpi-box">
          <div class="kpi-label"><span>Flotas / Org. Admin</span><span class="lore-script-row" data-asset-lore="FLOTAS"></span></div>
          <div class="kpi-num">${String(fleets.length).padStart(2, "0")} <span style="font-size:12px;color:var(--text-dim)">/ ${orgList.length} org</span></div>
        </div>
        <div class="tac-corners kpi-box">
          <div class="kpi-label"><span>Naves / Plantillas</span><span class="lore-script-row" data-asset-lore="NAVES"></span></div>
          <div class="kpi-num">${ships.length} <span style="font-size:12px;color:var(--text-dim)">/ ${tplList.length} tpl</span></div>
        </div>
        <div class="tac-corners kpi-box">
          <div class="kpi-label"><span>Estaciones</span><span class="lore-script-row amber" data-asset-lore="ESTAC"></span></div>
          <div class="kpi-num amber">${stations.length}</div>
        </div>
        <div class="tac-corners kpi-box">
          <div class="kpi-label"><span>Sectores Propios / Red</span><span class="lore-script-row" data-asset-lore="SECTOR"></span></div>
          <div class="kpi-num">${ownedSecs} <span style="font-size:12px;color:var(--text-dim)">/ ${ksecs.length}</span></div>
        </div>
      </div>
      <div class="assets-toolbar">
        <div class="assets-tabs">
          <button type="button" class="hud-btn hud-btn-sm ${activeTab === "fleets" ? "hud-btn-primary" : ""}" data-atab="fleets">🛡 Flotas (${fleets.length})</button>
          <button type="button" class="hud-btn hud-btn-sm ${activeTab === "org" ? "hud-btn-primary" : ""}" data-atab="org">🛠 Org. Flotas (${orgList.length})${driftSummary.totalDrifts > 0 ? ` · ⚠ ${driftSummary.totalDrifts}` : ""}</button>
          <button type="button" class="hud-btn hud-btn-sm ${activeTab === "templates" ? "hud-btn-primary" : ""}" data-atab="templates">📋 Plantillas Naves (${tplList.length})</button>
          <button type="button" class="hud-btn hud-btn-sm ${activeTab === "planner" ? "hud-btn-primary" : ""}" data-atab="planner">🛒 Planificador (${bpList.length})</button>
          <button type="button" class="hud-btn hud-btn-sm ${activeTab === "ships" ? "hud-btn-primary" : ""}" data-atab="ships">🚀 Naves (${ships.length})</button>
          <button type="button" class="hud-btn hud-btn-sm ${activeTab === "stations" ? "hud-btn-primary" : ""}" data-atab="stations">🏭 Estaciones (${stations.length})</button>
          <button type="button" class="hud-btn hud-btn-sm ${activeTab === "sectors" ? "hud-btn-primary" : ""}" data-atab="sectors">🗺 Sectores (${ksecs.length})</button>
          <button type="button" class="hud-btn hud-btn-sm ${activeTab === "diff" ? "hud-btn-primary" : ""}" data-atab="diff">📈 Cambios</button>
        </div>
        <div style="display:flex;gap:8px;align-items:center">
          <input type="text" class="hud-input" id="inp-assets-search" style="width:200px" placeholder="Filtrar nave, flota, plantilla..." />
          <button type="button" class="hud-btn hud-btn-sm" id="btn-assets-refresh">📸 Actualizar</button>
        </div>
      </div>
      <div id="assets-tab-body" class="assets-tab-body scroll-thin"></div>
    `;

    container.querySelectorAll("[data-asset-lore]").forEach((el) => {
      renderLoreScript(el, el.dataset.assetLore, key, "sm");
    });
    container.querySelectorAll("[data-atab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeTab = btn.dataset.atab;
        callbacks.onTabChange?.(activeTab);
        container.querySelectorAll("[data-atab]").forEach((b) => b.classList.toggle("hud-btn-primary", b === btn));
        renderContent();
      });
    });
    container.querySelector("#inp-assets-search")?.addEventListener("input", (e) => {
      query = e.target.value;
      renderContent();
    });
    container.querySelector("#btn-assets-refresh")?.addEventListener("click", () => callbacks.onRefreshSnapshot?.());
    renderContent();
  }

  return {
    renderLoreScript,
    swiCreditSvgHtml,
    formatCreditsDisplay,
    getOrgIdentity,
    syncIdentityDom,
    syncBridgeAlertState,
    syncCreditsBay,
    renderHoloVisor,
    buildConsensusBannerHtml,
    renderAssetsStage,
  };
})();
