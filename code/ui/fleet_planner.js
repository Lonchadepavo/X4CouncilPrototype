(() => {
  "use strict";

  const ROLE_OPTIONS = [
    { id: "attack", label: "Atacar con cmd." },
    { id: "defence", label: "Defender" },
    { id: "intercept", label: "Interceptar" },
    { id: "bombard", label: "Bombardear" },
    { id: "trade", label: "Comerciar" },
    { id: "mine", label: "Minar" },
    { id: "assist", label: "Asistir / Suministro" },
    { id: "follow", label: "Seguir / Escolta" },
    { id: "any", label: "Cualquier rol" },
  ];

  const CATEGORY_OPTIONS = [
    { id: "S", label: "Caza / Scout (S)" },
    { id: "M", label: "Corbeta / Fragata (M)" },
    { id: "L", label: "Destructor (L)" },
    { id: "XL", label: "Portanaves / Acorazado (XL)" },
    { id: "TRADE", label: "Mercante / Carga" },
    { id: "MINE", label: "Minero (Sólido/Gas)" },
    { id: "AUX", label: "Auxiliar / Portadrones" },
  ];

  const ROLE_MAP = Object.fromEntries(ROLE_OPTIONS.map((r) => [r.id, r.label]));
  const CAT_MAP = Object.fromEntries(CATEGORY_OPTIONS.map((c) => [c.id, c.label]));

  function buildCatalogOptionsHtml(catalogShips, preferredCat = null) {
    const groups = { XL: [], L: [], M: [], S: [], OTHER: [] };
    for (const cs of catalogShips || []) {
      const sz = String(cs.size || "").toUpperCase();
      if (groups[sz]) groups[sz].push(cs);
      else groups.OTHER.push(cs);
    }
    const baseOrder = ["XL", "L", "M", "S", "OTHER"];
    const pref = ["XL", "L", "M", "S"].includes(String(preferredCat || "").toUpperCase())
      ? String(preferredCat).toUpperCase()
      : null;
    const order = pref ? [pref, ...baseOrder.filter((k) => k !== pref)] : baseOrder;
    const groupLabels = {
      XL: "Clase XL — Portanaves / Acorazados",
      L: "Clase L — Destructores / Grandes",
      M: "Clase M — Corbetas / Fragatas / Med.",
      S: "Clase S — Cazas / Scouts",
      OTHER: "Otras clases",
    };
    return order
      .filter((k) => groups[k].length > 0)
      .map((k) => {
        const opts = groups[k]
          .map(
            (cs) =>
              `<option value="${esc(cs.macro || "")}" data-mname="${esc(cs.name || "")}" data-size="${esc(cs.size || k)}" data-purpose="${esc(cs.purpose || "")}">${esc(cs.name || cs.macro)} [${esc(cs.size || "?")} · ${esc(cs.race || cs.purpose || "")}]</option>`
          )
          .join("");
        return `<optgroup label="${esc(groupLabels[k])}">${opts}</optgroup>`;
      })
      .join("");
  }

  const esc = (v) =>
    String(v ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");

  function roleLabel(roleId) {
    return ROLE_MAP[String(roleId || "").toLowerCase()] || String(roleId || "—");
  }

  function roleMatches(actualAssignment, expectedRole) {
    const exp = String(expectedRole || "any").toLowerCase();
    if (!exp || exp === "any") return true;
    const act = String(actualAssignment || "").toLowerCase();
    if (!act) return false;
    if (act === exp || act.includes(exp)) return true;
    if (exp === "trade" && act.includes("trad")) return true;
    if (exp === "mine" && act.includes("min")) return true;
    if (exp === "defence" && (act.includes("defen") || act.includes("protect"))) return true;
    if (exp === "assist" && (act.includes("supply") || act.includes("assist") || act.includes("repair"))) return true;
    return false;
  }

  function findLiveShip(shipsById, shipsByCode, shipId, idcode) {
    if (shipId && shipsById.has(String(shipId))) return shipsById.get(String(shipId));
    if (idcode && shipsByCode.has(String(idcode).toUpperCase())) return shipsByCode.get(String(idcode).toUpperCase());
    return null;
  }

  /* ============================================================
     DETECTOR DE DESVÍOS (ESTRUCTURA ADMINISTRATIVA vs JUEGO)
     ============================================================ */
  function computeFleetOrgDrift(fleet, ships, templateMap) {
    const shipsById = new Map((ships || []).map((s) => [String(s.id), s]));
    const shipsByCode = new Map(
      (ships || [])
        .filter((s) => s.idcode)
        .map((s) => [String(s.idcode).toUpperCase(), s])
    );

    const hasSnapshot = Array.isArray(ships) && ships.length > 0;
    const issues = [];
    const memberResults = [];

    const liveCmd = (fleet.commander_ship_id || fleet.commander_idcode)
      ? findLiveShip(shipsById, shipsByCode, fleet.commander_ship_id, fleet.commander_idcode)
      : null;

    let cmdState = "unset";
    if (fleet.commander_ship_id || fleet.commander_idcode) {
      if (!hasSnapshot) {
        cmdState = "no_snap";
      } else if (!liveCmd) {
        cmdState = "missing";
        issues.push({
          severity: "high",
          text: `Comandante "${fleet.commander_name || fleet.commander_idcode}" no aparece en la caché actual.`,
        });
      } else {
        const hull = Number(liveCmd.hullpercent ?? 100);
        cmdState = hull < 55 ? "damaged" : "ok";
        if (hull < 55) {
          issues.push({
            severity: "high",
            text: `Comandante "${liveCmd.name}" con casco crítico (${hull}%).`,
          });
        }
        if (fleet.base_sector && liveCmd.sector && liveCmd.sector.toLowerCase() !== fleet.base_sector.toLowerCase()) {
          issues.push({
            severity: "info",
            text: `Comandante en ${liveCmd.sector} (base configurada: ${fleet.base_sector}).`,
          });
        }
      }
    }

    const plannedIds = new Set();
    for (const m of fleet.members || []) {
      const live = findLiveShip(shipsById, shipsByCode, m.ship_id, m.idcode);
      if (live) plannedIds.add(String(live.id));

      let status = "ok";
      let note = "";
      if (!hasSnapshot) {
        status = "no_snap";
        note = "Sin caché de X4 para comprobar";
      } else if (!live) {
        status = "missing";
        note = "No encontrada en X4 (¿baja o vendida?)";
        issues.push({
          severity: "high",
          text: `Baja / ausente: ${m.ship_name || m.idcode || "?"} [${m.idcode || "-"}].`,
        });
      } else if (liveCmd && String(live.commander || "") !== String(liveCmd.id)) {
        status = "wrong_commander";
        note = live.commander_name
          ? `En X4 sigue a "${live.commander_name}" (esperado: ${liveCmd.name})`
          : `Libre en X4 (sin asignar a ${liveCmd.name})`;
        issues.push({
          severity: "warn",
          text: `${live.name} [${live.idcode || "?"}]: ${note}.`,
        });
      } else if (!fleet.commander_ship_id && live.commander) {
        status = "wrong_commander";
        note = `Asignada a "${live.commander_name || live.commander}" sin comandante en el plan`;
        issues.push({ severity: "warn", text: `${live.name}: ${note}.` });
      } else if (m.expected_role && m.expected_role !== "any") {
        const actAssign = live.assignment || live.subordinate_assignment || "";
        if (!roleMatches(actAssign, m.expected_role)) {
          status = "wrong_role";
          note = `Rol en juego: "${actAssign || "ninguno"}" ≠ esperado "${roleLabel(m.expected_role)}"`;
          issues.push({
            severity: "warn",
            text: `${live.name} [${live.idcode || "?"}]: ${note}.`,
          });
        }
      }

      if (status === "ok" && live) {
        note = `${live.sector || "?"} · Casco ${Number(live.hullpercent ?? 100)}%`;
      }
      memberResults.push({
        planned: m,
        live,
        status,
        note,
        tpl: m.template_id ? templateMap.get(m.template_id) || null : null,
      });
    }

    // Subordinados reales bajo este comandante que no figuran en el plan
    const unplannedSubs = [];
    if (hasSnapshot && liveCmd) {
      for (const s of ships) {
        if (String(s.commander || "") === String(liveCmd.id) && !plannedIds.has(String(s.id))) {
          unplannedSubs.push(s);
        }
      }
      if (unplannedSubs.length > 0) {
        issues.push({
          severity: "warn",
          text: `${unplannedSubs.length} nave(s) extra en X4 bajo "${liveCmd.name}" no incluidas en esta flota administrativa.`,
        });
      }
    }

    const totalQuotas = (fleet.quotas || []).reduce((acc, q) => acc + Number(q.count || 0), 0);
    const activeCount = memberResults.filter((r) => r.live && r.status !== "missing").length;
    const missingVacancies = totalQuotas > activeCount ? totalQuotas - activeCount : 0;

    const driftCount = issues.filter((i) => i.severity !== "info").length;
    const hasHigh = issues.some((i) => i.severity === "high");
    let badgeKind = "synced";
    let badgeText = "🟢 SINCRONIZADA";
    if (!hasSnapshot) {
      badgeKind = "nosnap";
      badgeText = "⚪ SIN CACHÉ";
    } else if (hasHigh) {
      badgeKind = "broken";
      badgeText = `🔴 BAJA / CRÍTICA (${driftCount})`;
    } else if (driftCount > 0) {
      badgeKind = "drift";
      badgeText = `🟡 ${driftCount} DESVÍO${driftCount > 1 ? "S" : ""}`;
    } else if (missingVacancies > 0) {
      badgeKind = "incomplete";
      badgeText = `🔵 FALTAN ${missingVacancies} HUECO${missingVacancies > 1 ? "S" : ""}`;
    }

    return {
      liveCmd,
      cmdState,
      memberResults,
      unplannedSubs,
      issues,
      driftCount,
      missingVacancies,
      totalQuotas,
      activeCount,
      badgeKind,
      badgeText,
    };
  }

  function computeAllDrifts(fleetPlans, ships) {
    const tpls = fleetPlans?.ship_templates || [];
    const tMap = new Map(tpls.map((t) => [t.id, t]));
    const orgs = fleetPlans?.fleet_orgs || [];
    let totalDrifts = 0;
    const perFleet = new Map();
    for (const fl of orgs) {
      const dr = computeFleetOrgDrift(fl, ships, tMap);
      totalDrifts += dr.driftCount;
      perFleet.set(fl.id, dr);
    }
    return { totalDrifts, perFleet, tMap };
  }

  /* ============================================================
     PESTAÑA 1: PLANTILLAS DE NAVES (CONFIGURACIONES)
     ============================================================ */
  function renderTemplatesTab(pane, ctx) {
    const { fleetPlans, catalogShips, query, stateBag, actions } = ctx;
    const templates = fleetPlans?.ship_templates || [];
    const catFilter = stateBag.tplCatFilter || "all";
    const q = (query || "").trim().toLowerCase();

    if (stateBag.editingTemplate) {
      const ed = stateBag.editingTemplate;
      let catTouched = Boolean(ed.id);
      const catalogOpts = buildCatalogOptionsHtml(catalogShips, ed.category);

      pane.innerHTML = `
        <div class="tac-frame planner-editor-card">
          <div class="dock-header">
            <strong class="mono">${ed.id ? "✏ EDITAR PLANTILLA DE NAVE" : "+ NUEVA PLANTILLA DE NAVE"}</strong>
            <button type="button" class="hud-btn hud-btn-xs" id="tpl-ed-cancel">✕ Cancelar</button>
          </div>
          <div class="planner-form-grid">
            <div class="field-row">
              <label>Nombre de configuración / plantilla</label>
              <input type="text" id="tpl-f-name" class="hud-input" placeholder="Ej: Eclipse Interceptor Mk2 / Behemoth Asedio" value="${esc(ed.name || "")}" />
            </div>
            <div class="field-row">
              <label>Categoría / Clase</label>
              <select id="tpl-f-cat" class="hud-select">
                ${CATEGORY_OPTIONS.map((c) => `<option value="${c.id}" ${ed.category === c.id ? "selected" : ""}>${esc(c.label)}</option>`).join("")}
              </select>
            </div>
            <div class="field-row">
              <label>Propósito principal</label>
              <input type="text" id="tpl-f-purpose" class="hud-input" placeholder="Ej: Intercepción, Anti-Capital, Escolta, Comercio..." value="${esc(ed.purpose || "")}" />
            </div>
            <div class="field-row">
              <label>Chasis / Modelo en juego ${catalogShips?.length ? "(catálogo conocido)" : ""}</label>
              <div style="display:flex;gap:6px;">
                <input type="text" id="tpl-f-model" class="hud-input" placeholder="Modelo de nave" value="${esc(ed.ship_model || "")}" style="flex:1;" />
                ${catalogShips?.length ? `<select id="tpl-f-catship" class="hud-select" style="width:185px;" title="Elegir chasis del catálogo conocido"><option value="">📚 Catálogo...</option>${catalogOpts}</select>` : ""}
              </div>
              <input type="hidden" id="tpl-f-macro" value="${esc(ed.ship_macro || "")}" />
            </div>
            <div class="field-row">
              <label>Motores y Escudos</label>
              <input type="text" id="tpl-f-prop" class="hud-input" placeholder="Ej: Combate Argon Mk3 · Escudos Teladi Mk2" value="${esc(ed.propulsion || "")}" />
            </div>
            <div class="field-row">
              <label>Armamento y Torretas</label>
              <input type="text" id="tpl-f-weap" class="hud-input" placeholder="Ej: Plasma L + Torretas Flak M" value="${esc(ed.weapons || "")}" />
            </div>
            <div class="field-row">
              <label>Drones, Misiles y Tripulación</label>
              <input type="text" id="tpl-f-cons" class="hud-input" placeholder="Ej: 10x drones defensa · 20x bengalas" value="${esc(ed.consumables || "")}" />
            </div>
            <div class="field-row">
              <label>Notas de doctrina / uso</label>
              <input type="text" id="tpl-f-notes" class="hud-input" placeholder="Indicaciones rápidas de despliegue..." value="${esc(ed.notes || "")}" />
            </div>
          </div>
          <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:8px;">
            <button type="button" class="hud-btn hud-btn-sm" id="tpl-ed-cancel-2">Cancelar</button>
            <button type="button" class="hud-btn hud-btn-sm hud-btn-primary" id="tpl-ed-save">💾 Guardar Plantilla</button>
          </div>
        </div>
      `;

      const closeEd = () => {
        stateBag.editingTemplate = null;
        ctx.rerender();
      };
      pane.querySelector("#tpl-ed-cancel")?.addEventListener("click", closeEd);
      pane.querySelector("#tpl-ed-cancel-2")?.addEventListener("click", closeEd);
      pane.querySelector("#tpl-f-cat")?.addEventListener("change", (e) => {
        catTouched = true;
        ed.category = e.target.value;
        const catSel = pane.querySelector("#tpl-f-catship");
        if (catSel) {
          const curVal = catSel.value;
          catSel.innerHTML = `<option value="">📚 Catálogo...</option>${buildCatalogOptionsHtml(catalogShips, ed.category)}`;
          if (curVal) catSel.value = curVal;
        }
      });
      pane.querySelector("#tpl-f-catship")?.addEventListener("change", (e) => {
        const opt = e.target.selectedOptions?.[0];
        if (!opt || !opt.value) return;
        pane.querySelector("#tpl-f-model").value = opt.dataset.mname || opt.value;
        pane.querySelector("#tpl-f-macro").value = opt.value;
        if (!catTouched) {
          const pur = String(opt.dataset.purpose || "").toLowerCase();
          const sz = String(opt.dataset.size || "").toUpperCase();
          const autoCat = pur === "mine" ? "MINE" : pur === "trade" ? "TRADE" : pur === "auxiliary" ? "AUX" : (["S", "M", "L", "XL"].includes(sz) ? sz : ed.category);
          const catEl = pane.querySelector("#tpl-f-cat");
          if (catEl && autoCat) {
            catEl.value = autoCat;
            ed.category = autoCat;
          }
        }
      });
      pane.querySelector("#tpl-ed-save")?.addEventListener("click", async () => {
        await actions.saveTemplate({
          id: ed.id || "",
          name: pane.querySelector("#tpl-f-name").value.trim(),
          category: pane.querySelector("#tpl-f-cat").value,
          purpose: pane.querySelector("#tpl-f-purpose").value.trim(),
          ship_model: pane.querySelector("#tpl-f-model").value.trim(),
          ship_macro: pane.querySelector("#tpl-f-macro").value.trim(),
          propulsion: pane.querySelector("#tpl-f-prop").value.trim(),
          weapons: pane.querySelector("#tpl-f-weap").value.trim(),
          consumables: pane.querySelector("#tpl-f-cons").value.trim(),
          notes: pane.querySelector("#tpl-f-notes").value.trim(),
        });
        stateBag.editingTemplate = null;
      });
      return;
    }

    const filtered = templates.filter((t) => {
      if (catFilter !== "all" && t.category !== catFilter) return false;
      if (q && !`${t.name} ${t.purpose} ${t.ship_model} ${t.weapons} ${t.propulsion} ${t.notes}`.toLowerCase().includes(q)) {
        return false;
      }
      return true;
    });

    const catCounts = new Map();
    for (const t of templates) catCounts.set(t.category, (catCounts.get(t.category) || 0) + 1);

    pane.innerHTML = `
      <div class="planner-subbar">
        <div class="filter-pills">
          <button type="button" class="hud-btn hud-btn-xs ${catFilter === "all" ? "hud-btn-primary" : ""}" data-tplcat="all">Todas (${templates.length})</button>
          ${CATEGORY_OPTIONS.map((c) => {
            const cnt = catCounts.get(c.id) || 0;
            return `<button type="button" class="hud-btn hud-btn-xs ${catFilter === c.id ? "hud-btn-primary" : ""}" data-tplcat="${c.id}">${esc(c.id)} (${cnt})</button>`;
          }).join("")}
        </div>
        <button type="button" class="hud-btn hud-btn-sm hud-btn-primary" id="btn-tpl-new">+ Nueva Plantilla de Nave</button>
      </div>
      ${
        filtered.length
          ? `<div class="assets-fleet-grid">
              ${filtered
                .map(
                  (t) => `
                <div class="tac-frame planner-card">
                  <div class="dock-header">
                    <div style="min-width:0;">
                      <div style="font-weight:700;font-size:13.5px;color:var(--cyan);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(t.name)}</div>
                      <div class="mono" style="font-size:10.5px;color:var(--text-dim);">${esc(t.ship_model || "Sin chasis asignado")}</div>
                    </div>
                    <span class="tac-badge">${esc(t.category)}</span>
                  </div>
                  <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
                    <span class="tag-chip">${esc(t.purpose || "Multipropósito")}</span>
                    <span class="mono" style="font-size:10px;color:var(--text-muted)">${esc(CAT_MAP[t.category] || t.category)}</span>
                  </div>
                  <div class="tpl-specs-box">
                    ${t.propulsion ? `<div><strong>Propulsión / Escudos:</strong> ${esc(t.propulsion)}</div>` : ""}
                    ${t.weapons ? `<div><strong>Armamento / Torretas:</strong> ${esc(t.weapons)}</div>` : ""}
                    ${t.consumables ? `<div><strong>Drones / Consumibles:</strong> ${esc(t.consumables)}</div>` : ""}
                    ${t.notes ? `<div style="color:var(--text-dim)"><strong>Notas:</strong> ${esc(t.notes)}</div>` : ""}
                    ${!t.propulsion && !t.weapons && !t.consumables && !t.notes ? `<div style="color:var(--text-muted)">Sin detalles de equipamiento añadidos.</div>` : ""}
                  </div>
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-top:auto;padding-top:4px;">
                    <button type="button" class="hud-btn hud-btn-xs" data-tpl-to-plan="${esc(t.id)}">🛒 Añadir a Compras</button>
                    <div class="inline-actions">
                      <button type="button" class="hud-btn hud-btn-xs" data-tpl-edit="${esc(t.id)}">✏ Editar</button>
                      <button type="button" class="hud-btn hud-btn-xs hud-btn-danger" data-tpl-del="${esc(t.id)}">🗑</button>
                    </div>
                  </div>
                </div>
              `
                )
                .join("")}
            </div>`
          : `<div class="mc-empty-state">
              No hay plantillas de naves guardadas${catFilter !== "all" || q ? " con ese filtro" : ""}.<br/>
              Crea una plantilla (ej. <em>Caza Interceptor</em>, <em>Destructor Plasma</em>, <em>Minero L</em>) para ver todas tus configuraciones estándar de un vistazo.
            </div>`
      }
    `;

    pane.querySelectorAll("[data-tplcat]").forEach((b) =>
      b.addEventListener("click", () => {
        stateBag.tplCatFilter = b.dataset.tplcat;
        ctx.rerender();
      })
    );
    pane.querySelector("#btn-tpl-new")?.addEventListener("click", () => {
      stateBag.editingTemplate = {
        id: "",
        name: "",
        category: catFilter !== "all" ? catFilter : "M",
        purpose: "",
        ship_model: "",
        ship_macro: "",
        propulsion: "",
        weapons: "",
        consumables: "",
        notes: "",
      };
      ctx.rerender();
    });
    pane.querySelectorAll("[data-tpl-edit]").forEach((b) =>
      b.addEventListener("click", () => {
        const found = templates.find((t) => t.id === b.dataset.tplEdit);
        if (!found) return;
        stateBag.editingTemplate = JSON.parse(JSON.stringify(found));
        ctx.rerender();
      })
    );
    pane.querySelectorAll("[data-tpl-del]").forEach((b) =>
      b.addEventListener("click", () => actions.deleteTemplate(b.dataset.tplDel))
    );
    pane.querySelectorAll("[data-tpl-to-plan]").forEach((b) =>
      b.addEventListener("click", () => {
        const found = templates.find((t) => t.id === b.dataset.tplToPlan);
        if (!found) return;
        actions.startBuildPlanFromTemplate(found);
      })
    );
  }

  /* ============================================================
     PESTAÑA 2: ORGANIZACIÓN ADMINISTRATIVA DE FLOTAS + DESVÍOS
     ============================================================ */
  function renderOrgFleetsTab(pane, ctx) {
    const { fleetPlans, ships, fleetsInGame, query, stateBag, actions, driftSummary } = ctx;
    const orgs = fleetPlans?.fleet_orgs || [];
    const templates = fleetPlans?.ship_templates || [];
    const tMap = driftSummary.tMap;
    const q = (query || "").trim().toLowerCase();

    // Naves ya asignadas a alguna flota administrativa (para mostrar libres claramente)
    const assignedShipIds = new Set();
    for (const fl of orgs) {
      if (stateBag.editingOrg && fl.id === stateBag.editingOrg.id) continue;
      if (fl.commander_ship_id) assignedShipIds.add(String(fl.commander_ship_id));
      for (const m of fl.members || []) {
        if (m.ship_id) assignedShipIds.add(String(m.ship_id));
      }
    }

    if (stateBag.editingOrg) {
      const ed = stateBag.editingOrg;
      const memberShipSet = new Set((ed.members || []).map((m) => String(m.ship_id || m.idcode)));
      const shipOpts = (ships || [])
        .map((s) => {
          const tag = assignedShipIds.has(String(s.id)) ? " (en otra Org)" : "";
          return `<option value="${esc(s.id)}" data-code="${esc(s.idcode || "")}" data-name="${esc(s.name || "")}" ${String(ed.commander_ship_id) === String(s.id) ? "selected" : ""}>${esc(s.name)} [${esc(s.idcode || "")}] · ${esc(s.sector || "?")}${tag}</option>`;
        })
        .join("");

      const candidateShips = (ships || []).filter(
        (s) => String(s.id) !== String(ed.commander_ship_id || "") && !memberShipSet.has(String(s.id))
      );

      const tplOptsHtml = (selId) =>
        `<option value="">— Sin plantilla —</option>` +
        templates.map((t) => `<option value="${esc(t.id)}" ${selId === t.id ? "selected" : ""}>[${esc(t.category)}] ${esc(t.name)}</option>`).join("");

      pane.innerHTML = `
        <div class="tac-frame planner-editor-card">
          <div class="dock-header">
            <strong class="mono">${ed.id ? "✏ EDITAR FLOTA ADMINISTRATIVA" : "+ NUEVA FLOTA ADMINISTRATIVA"}</strong>
            <button type="button" class="hud-btn hud-btn-xs" id="org-ed-cancel">✕ Cancelar</button>
          </div>
          <div class="planner-form-grid">
            <div class="field-row">
              <label>Nombre de Flota Administrativa</label>
              <input type="text" id="org-f-name" class="hud-input" value="${esc(ed.name || "")}" placeholder="Ej: Grupo de Batalla Alpha" />
            </div>
            <div class="field-row">
              <label>Misión / Doctrina</label>
              <input type="text" id="org-f-mission" class="hud-input" value="${esc(ed.mission || "")}" placeholder="Ej: Patrulla de Puerta / Antixenon" />
            </div>
            <div class="field-row">
              <label>Sector Base (opcional)</label>
              <input type="text" id="org-f-sector" class="hud-input" value="${esc(ed.base_sector || "")}" placeholder="Ej: Argon Primero" />
            </div>
            <div class="field-row">
              <label>Nave Comandante Designada</label>
              <select id="org-f-cmd" class="hud-select">
                <option value="">— Sin comandante fijo —</option>
                ${shipOpts}
              </select>
            </div>
          </div>

          <div class="field-row" style="margin-top:6px;">
            <label>Naves Subordinadas Asignadas (${(ed.members || []).length})</label>
            <div class="org-ed-members">
              ${
                (ed.members || []).length
                  ? (ed.members || [])
                      .map(
                        (m, idx) => `
                      <div class="org-ed-member-row">
                        <span class="mono" style="font-size:11.5px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">
                          <strong>${esc(m.ship_name || m.idcode || m.ship_id)}</strong>
                          <span style="color:var(--text-dim)">[${esc(m.idcode || "?")}]</span>
                        </span>
                        <select class="hud-select" data-mem-role="${idx}">
                          ${ROLE_OPTIONS.map((r) => `<option value="${r.id}" ${m.expected_role === r.id ? "selected" : ""}>${esc(r.label)}</option>`).join("")}
                        </select>
                        <select class="hud-select" data-mem-tpl="${idx}">
                          ${tplOptsHtml(m.template_id)}
                        </select>
                        <button type="button" class="hud-btn hud-btn-xs hud-btn-danger" data-mem-rm="${idx}">✕</button>
                      </div>
                    `
                      )
                      .join("")
                  : `<div style="font-size:12px;color:var(--text-dim);padding:4px 0;">Añade naves desde el selector inferior o importa una flota desde X4.</div>`
              }
            </div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px;">
              <select id="org-add-ship-sel" class="hud-select" style="flex:1;min-width:220px;">
                <option value="">+ Elegir nave de caché X4 para añadir...</option>
                ${candidateShips
                  .map((s) => {
                    const mark = assignedShipIds.has(String(s.id)) ? " [otra Org]" : s.commander_name ? ` [en juego: ${s.commander_name}]` : " [libre]";
                    return `<option value="${esc(s.id)}" data-code="${esc(s.idcode || "")}" data-name="${esc(s.name || "")}" data-assign="${esc(s.assignment || "")}">${esc(s.name)} [${esc(s.idcode || "")}]${esc(mark)}</option>`;
                  })
                  .join("")}
              </select>
              <button type="button" class="hud-btn hud-btn-xs hud-btn-primary" id="org-btn-add-ship">+ Añadir Nave</button>
            </div>
          </div>

          <div class="field-row" style="margin-top:6px;">
            <label>Plantilla de Cupos / Dotación Objetivo (opcional, ej: 4 Cazas S)</label>
            <div class="org-ed-members">
              ${(ed.quotas || [])
                .map(
                  (qt, idx) => `
                  <div class="org-ed-member-row" style="grid-template-columns:80px 1fr 1fr auto;">
                    <input type="number" min="1" max="999" class="hud-input" data-q-cnt="${idx}" value="${Number(qt.count || 1)}" />
                    <input type="text" class="hud-input" data-q-lbl="${idx}" placeholder="Rol o clase (ej. Caza Interceptor)" value="${esc(qt.label || "")}" />
                    <select class="hud-select" data-q-tpl="${idx}">${tplOptsHtml(qt.template_id)}</select>
                    <button type="button" class="hud-btn hud-btn-xs hud-btn-danger" data-q-rm="${idx}">✕</button>
                  </div>
                `
                )
                .join("")}
            </div>
            <div><button type="button" class="hud-btn hud-btn-xs" id="org-btn-add-quota">+ Añadir Cupo Objetivo</button></div>
          </div>

          <div class="field-row" style="margin-top:6px;">
            <label>Notas</label>
            <input type="text" id="org-f-notes" class="hud-input" value="${esc(ed.notes || "")}" placeholder="Observaciones administrativas..." />
          </div>

          <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:8px;">
            <button type="button" class="hud-btn hud-btn-sm" id="org-ed-cancel-2">Cancelar</button>
            <button type="button" class="hud-btn hud-btn-sm hud-btn-primary" id="org-ed-save">💾 Guardar Flota Admin</button>
          </div>
        </div>
      `;

      const syncEdFields = () => {
        ed.name = pane.querySelector("#org-f-name").value;
        ed.mission = pane.querySelector("#org-f-mission").value;
        ed.base_sector = pane.querySelector("#org-f-sector").value;
        ed.notes = pane.querySelector("#org-f-notes").value;
        const cmdSel = pane.querySelector("#org-f-cmd");
        ed.commander_ship_id = cmdSel?.value || "";
        const opt = cmdSel?.selectedOptions?.[0];
        ed.commander_idcode = opt?.dataset?.code || "";
        ed.commander_name = opt?.dataset?.name || "";
      };

      const closeEd = () => {
        stateBag.editingOrg = null;
        ctx.rerender();
      };
      pane.querySelector("#org-ed-cancel")?.addEventListener("click", closeEd);
      pane.querySelector("#org-ed-cancel-2")?.addEventListener("click", closeEd);
      pane.querySelectorAll("[data-mem-role]").forEach((s) =>
        s.addEventListener("change", () => {
          ed.members[Number(s.dataset.memRole)].expected_role = s.value;
        })
      );
      pane.querySelectorAll("[data-mem-tpl]").forEach((s) =>
        s.addEventListener("change", () => {
          ed.members[Number(s.dataset.memTpl)].template_id = s.value;
        })
      );
      pane.querySelectorAll("[data-mem-rm]").forEach((b) =>
        b.addEventListener("click", () => {
          syncEdFields();
          ed.members.splice(Number(b.dataset.memRm), 1);
          ctx.rerender();
        })
      );
      pane.querySelector("#org-btn-add-ship")?.addEventListener("click", () => {
        syncEdFields();
        const sel = pane.querySelector("#org-add-ship-sel");
        if (!sel || !sel.value) return;
        const opt = sel.selectedOptions?.[0];
        const act = String(opt?.dataset?.assign || "").toLowerCase();
        const roleGuess = ROLE_OPTIONS.some((r) => r.id === act) ? act : "defence";
        ed.members = ed.members || [];
        ed.members.push({
          uid: `mem_${Date.now().toString(36)}`,
          ship_id: sel.value,
          idcode: opt?.dataset?.code || "",
          ship_name: opt?.dataset?.name || sel.value,
          expected_role: roleGuess,
          template_id: "",
        });
        ctx.rerender();
      });
      pane.querySelector("#org-btn-add-quota")?.addEventListener("click", () => {
        syncEdFields();
        ed.quotas = ed.quotas || [];
        ed.quotas.push({ count: 2, label: "", template_id: "" });
        ctx.rerender();
      });
      pane.querySelectorAll("[data-q-cnt]").forEach((i) =>
        i.addEventListener("change", () => {
          ed.quotas[Number(i.dataset.qCnt)].count = Math.max(1, Number(i.value || 1));
        })
      );
      pane.querySelectorAll("[data-q-lbl]").forEach((i) =>
        i.addEventListener("input", () => {
          ed.quotas[Number(i.dataset.qLbl)].label = i.value;
        })
      );
      pane.querySelectorAll("[data-q-tpl]").forEach((s) =>
        s.addEventListener("change", () => {
          ed.quotas[Number(s.dataset.qTpl)].template_id = s.value;
        })
      );
      pane.querySelectorAll("[data-q-rm]").forEach((b) =>
        b.addEventListener("click", () => {
          syncEdFields();
          ed.quotas.splice(Number(b.dataset.qRm), 1);
          ctx.rerender();
        })
      );
      pane.querySelector("#org-ed-save")?.addEventListener("click", async () => {
        syncEdFields();
        await actions.saveFleetOrg(ed);
        stateBag.editingOrg = null;
      });
      return;
    }

    const onlyDrift = Boolean(stateBag.orgOnlyDrift);
    const filtered = orgs.filter((fl) => {
      const dr = driftSummary.perFleet.get(fl.id);
      if (onlyDrift && (!dr || dr.driftCount === 0)) return false;
      if (q && !`${fl.name} ${fl.mission} ${fl.base_sector} ${fl.commander_name}`.toLowerCase().includes(q)) return false;
      return true;
    });

    const importOpts = (fleetsInGame || [])
      .filter((fg) => fg.kind === "Flota de Naves")
      .map((fg) => `<option value="${esc(fg.id)}">📥 Importar: ${esc(fg.name)} (${fg.members.length} u.)</option>`)
      .join("");

    const driftNoticeHtml = driftSummary.totalDrifts > 0
      ? `<div class="drift-summary-banner">
          <span><strong>Aviso de Planificación:</strong> se detectan <strong>${driftSummary.totalDrifts}</strong> diferencia(s) entre tu organización administrativa y el estado actual dentro de X4.</span>
          <button type="button" class="hud-btn hud-btn-xs" id="org-tog-drift">${onlyDrift ? "Mostrar todas" : "Solo con desvíos"}</button>
        </div>`
      : orgs.length
        ? `<div class="drift-summary-banner is-ok"><span>🟢 Todas tus flotas administrativas coinciden con la estructura actual en el juego.</span></div>`
        : "";

    pane.innerHTML = `
      <div class="planner-subbar">
        <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
          <button type="button" class="hud-btn hud-btn-sm hud-btn-primary" id="btn-org-new">+ Nueva Flota Admin</button>
          ${importOpts ? `<select id="sel-org-import" class="hud-select" style="max-width:260px;"><option value="">📥 Clonar flota existente de X4...</option>${importOpts}</select>` : ""}
        </div>
        <span class="mono" style="font-size:11px;color:var(--text-dim);">Naves sin flota admin: ${Math.max(0, (ships || []).length - assignedShipIds.size)}</span>
      </div>
      ${driftNoticeHtml}
      ${
        filtered.length
          ? `<div class="org-fleets-list">
              ${filtered
                .map((fl) => {
                  const dr = driftSummary.perFleet.get(fl.id) || computeFleetOrgDrift(fl, ships, tMap);
                  const issuesHtml = dr.issues.length
                    ? `<div class="fleet-drift-box ${dr.badgeKind === "broken" ? "is-broken" : ""}">
                        ${dr.issues.map((it) => `<div>• ${esc(it.text)}</div>`).join("")}
                      </div>`
                    : "";
                  const quotasHtml = (fl.quotas || []).length
                    ? `<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:2px;">
                        ${fl.quotas
                          .map((qt) => {
                            const tpl = qt.template_id ? tMap.get(qt.template_id) : null;
                            const lbl = qt.label || tpl?.name || "Slot";
                            return `<span class="tag-chip">${qt.count}× ${esc(lbl)}</span>`;
                          })
                          .join("")}
                      </div>`
                    : "";
                  const rowsHtml = dr.memberResults.length
                    ? `<div class="inspector-table-wrap" style="max-height:220px;">
                        <table class="inspector-table">
                          <thead><tr><th>Nave</th><th>Rol Plan</th><th>Plantilla</th><th>Estado en Juego (X4)</th></tr></thead>
                          <tbody>
                            ${dr.memberResults
                              .map((mr) => {
                                const stCls =
                                  mr.status === "ok"
                                    ? "color:var(--green)"
                                    : mr.status === "missing"
                                      ? "color:var(--red)"
                                      : mr.status === "no_snap"
                                        ? "color:var(--text-dim)"
                                        : "color:var(--amber)";
                                const stIcon = mr.status === "ok" ? "✓" : mr.status === "missing" ? "✕" : mr.status === "no_snap" ? "•" : "⚠";
                                return `<tr>
                                  <td><strong>${esc(mr.live?.name || mr.planned.ship_name || mr.planned.idcode || "?")}</strong> <span class="mono" style="color:var(--text-dim)">[${esc(mr.planned.idcode || mr.live?.idcode || "")}]</span></td>
                                  <td>${esc(roleLabel(mr.planned.expected_role))}</td>
                                  <td>${mr.tpl ? `<span class="tag-chip">${esc(mr.tpl.name)}</span>` : "—"}</td>
                                  <td class="mono" style="${stCls}">${stIcon} ${esc(mr.note)}</td>
                                </tr>`;
                              })
                              .join("")}
                          </tbody>
                        </table>
                      </div>`
                    : `<div style="font-size:12px;color:var(--text-dim);">Sin naves asignadas todavía (edita la flota para añadir naves).</div>`;

                  return `
                    <div class="tac-frame planner-org-card">
                      <div class="dock-header">
                        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;min-width:0;">
                          <strong style="font-size:14px;color:var(--text);">${esc(fl.name)}</strong>
                          <span class="drift-pill is-${dr.badgeKind}">${esc(dr.badgeText)}</span>
                          ${fl.base_sector ? `<span class="tac-badge">BASE: ${esc(fl.base_sector)}</span>` : ""}
                        </div>
                        <div class="inline-actions">
                          ${dr.unplannedSubs.length ? `<button type="button" class="hud-btn hud-btn-xs hud-btn-primary" data-org-adopt="${esc(fl.id)}" title="Incorporar subordinados actuales de X4 al plan">+ Adoptar ${dr.unplannedSubs.length} en X4</button>` : ""}
                          ${dr.driftCount > 0 ? `<button type="button" class="hud-btn hud-btn-xs" data-ask-asset="Revisa los desvíos en la flota administrativa '${esc(fl.name)}': ${esc(dr.issues.map((i) => i.text).join(' | '))}. ¿Qué conviene ajustar o reponer?">💬 Consejo</button>` : ""}
                          <button type="button" class="hud-btn hud-btn-xs" data-org-edit="${esc(fl.id)}">✏ Editar</button>
                          <button type="button" class="hud-btn hud-btn-xs hud-btn-danger" data-org-del="${esc(fl.id)}">🗑</button>
                        </div>
                      </div>
                      <div class="mono" style="font-size:11px;color:var(--text-dim);display:flex;gap:14px;flex-wrap:wrap;">
                        <span>Cmd: <strong style="color:var(--cyan)">${esc(dr.liveCmd?.name || fl.commander_name || "Sin comandante")}</strong>${fl.commander_idcode ? ` [${esc(fl.commander_idcode)}]` : ""}</span>
                        <span>Subordinados: <strong>${dr.activeCount}</strong>${dr.totalQuotas ? ` / ${dr.totalQuotas} cupo` : ""}</span>
                        ${fl.mission ? `<span>Doctrina: ${esc(fl.mission)}</span>` : ""}
                      </div>
                      ${quotasHtml}
                      ${issuesHtml}
                      ${rowsHtml}
                    </div>
                  `;
                })
                .join("")}
            </div>`
          : `<div class="mc-empty-state">
              No hay flotas administrativas definidas todavía.<br/>
              Pulsa <strong>+ Nueva Flota Admin</strong> o usa <strong>Clonar flota existente de X4</strong> para empezar a detectar desvíos entre tu plan y el juego.
            </div>`
      }
    `;

    pane.querySelector("#org-tog-drift")?.addEventListener("click", () => {
      stateBag.orgOnlyDrift = !stateBag.orgOnlyDrift;
      ctx.rerender();
    });
    pane.querySelector("#btn-org-new")?.addEventListener("click", () => {
      stateBag.editingOrg = {
        id: "",
        name: "",
        mission: "",
        base_sector: "",
        commander_ship_id: "",
        commander_idcode: "",
        commander_name: "",
        members: [],
        quotas: [],
        notes: "",
      };
      ctx.rerender();
    });
    pane.querySelector("#sel-org-import")?.addEventListener("change", async (e) => {
      const fid = e.target.value;
      if (!fid) return;
      const fg = (fleetsInGame || []).find((x) => String(x.id) === String(fid));
      if (!fg) return;
      const cmdShip = (ships || []).find((s) => String(s.id) === String(fg.id));
      const subs = (fg.members || []).filter((m) => !cmdShip || String(m.id) !== String(cmdShip.id));
      await actions.saveFleetOrg({
        name: cmdShip ? `Flota ${cmdShip.name}` : fg.name,
        mission: "Importada desde X4",
        base_sector: cmdShip?.sector || fg.sector || "",
        commander_ship_id: cmdShip ? String(cmdShip.id) : "",
        commander_idcode: cmdShip?.idcode || "",
        commander_name: cmdShip?.name || fg.name,
        members: subs.map((s) => {
          const act = String(s.assignment || s.subordinate_assignment || "").toLowerCase();
          return {
            ship_id: String(s.id),
            idcode: s.idcode || "",
            ship_name: s.name || s.idcode || "",
            expected_role: ROLE_OPTIONS.some((r) => r.id === act) ? act : "defence",
            template_id: "",
          };
        }),
      });
    });
    pane.querySelectorAll("[data-org-edit]").forEach((b) =>
      b.addEventListener("click", () => {
        const found = orgs.find((x) => x.id === b.dataset.orgEdit);
        if (!found) return;
        stateBag.editingOrg = JSON.parse(JSON.stringify(found));
        ctx.rerender();
      })
    );
    pane.querySelectorAll("[data-org-del]").forEach((b) =>
      b.addEventListener("click", () => actions.deleteFleetOrg(b.dataset.orgDel))
    );
    pane.querySelectorAll("[data-org-adopt]").forEach((b) =>
      b.addEventListener("click", async () => {
        const fl = orgs.find((x) => x.id === b.dataset.orgAdopt);
        if (!fl) return;
        const dr = driftSummary.perFleet.get(fl.id) || computeFleetOrgDrift(fl, ships, tMap);
        if (!dr.unplannedSubs.length) return;
        const nextFl = JSON.parse(JSON.stringify(fl));
        nextFl.members = nextFl.members || [];
        for (const s of dr.unplannedSubs) {
          const act = String(s.assignment || s.subordinate_assignment || "").toLowerCase();
          nextFl.members.push({
            ship_id: String(s.id),
            idcode: s.idcode || "",
            ship_name: s.name || s.idcode || "",
            expected_role: ROLE_OPTIONS.some((r) => r.id === act) ? act : "defence",
            template_id: "",
          });
        }
        await actions.saveFleetOrg(nextFl);
      })
    );
  }

  /* ============================================================
     PESTAÑA 3: PLANIFICADOR DE FLOTAS Y FUTURAS COMPRAS (SIN PRECIOS)
     ============================================================ */
  function renderBuildPlannerTab(pane, ctx) {
    const { fleetPlans, ships, catalogShips, query, stateBag, actions } = ctx;
    const plans = fleetPlans?.build_plans || [];
    const templates = fleetPlans?.ship_templates || [];
    const orgs = fleetPlans?.fleet_orgs || [];
    const tMap = new Map(templates.map((t) => [t.id, t]));
    const q = (query || "").trim().toLowerCase();

    if (stateBag.editingPlan) {
      const ed = stateBag.editingPlan;
      const tplOpts = templates
        .map((t) => `<option value="${esc(t.id)}">[${esc(t.category)}] ${esc(t.name)} (${esc(t.ship_model || t.purpose)})</option>`)
        .join("");
      const catOpts = buildCatalogOptionsHtml(catalogShips);

      pane.innerHTML = `
        <div class="tac-frame planner-editor-card">
          <div class="dock-header">
            <strong class="mono">${ed.id ? "✏ EDITAR PROYECTO DE FLOTA / COMPRAS" : "+ NUEVO PROYECTO DE FLOTA / COMPRAS"}</strong>
            <button type="button" class="hud-btn hud-btn-xs" id="bp-ed-cancel">✕ Cancelar</button>
          </div>
          <div class="planner-form-grid">
            <div class="field-row">
              <label>Nombre del proyecto</label>
              <input type="text" id="bp-f-name" class="hud-input" value="${esc(ed.name || "")}" placeholder="Ej: Fuerza Asedio Borde Exterior" />
            </div>
            <div class="field-row">
              <label>Propósito estratégico</label>
              <input type="text" id="bp-f-purpose" class="hud-input" value="${esc(ed.purpose || "")}" placeholder="Ej: Limpieza Xenon / Escolta Comercial" />
            </div>
            <div class="field-row">
              <label>Prioridad</label>
              <select id="bp-f-prio" class="hud-select">
                <option value="high" ${ed.priority === "high" ? "selected" : ""}>🚨 Alta</option>
                <option value="normal" ${ed.priority === "normal" ? "selected" : ""}>⚖ Normal</option>
                <option value="low" ${ed.priority === "low" ? "selected" : ""}>⬇ Baja</option>
              </select>
            </div>
            <div class="field-row">
              <label>Flota Administrativa destino (opcional)</label>
              <select id="bp-f-target" class="hud-select">
                <option value="">— Nueva / sin vincular —</option>
                ${orgs.map((o) => `<option value="${esc(o.id)}" ${ed.target_fleet_id === o.id ? "selected" : ""}>${esc(o.name)}</option>`).join("")}
              </select>
            </div>
          </div>

          <div class="field-row" style="margin-top:6px;">
            <label>Unidades a adquirir / construir (${(ed.items || []).length} líneas)</label>
            <div class="org-ed-members">
              ${(ed.items || [])
                .map(
                  (it, idx) => `
                  <div class="org-ed-member-row" style="grid-template-columns:72px 1fr 140px 1fr auto;">
                    <input type="number" min="1" max="999" class="hud-input" data-bp-qty="${idx}" value="${Number(it.qty_target || 1)}" title="Cantidad objetivo" />
                    <input type="text" class="hud-input" data-bp-mod="${idx}" value="${esc(it.ship_model || "")}" placeholder="Modelo / nave" />
                    <input type="text" class="hud-input" data-bp-role="${idx}" value="${esc(it.role || "")}" placeholder="Rol (Escolta, Asalto...)" />
                    <input type="text" class="hud-input" data-bp-note="${idx}" value="${esc(it.notes || "")}" placeholder="Equipamiento / notas" />
                    <button type="button" class="hud-btn hud-btn-xs hud-btn-danger" data-bp-rm="${idx}">✕</button>
                  </div>
                `
                )
                .join("") || `<div style="font-size:12px;color:var(--text-dim);">Añade unidades desde tus Plantillas de Naves, el catálogo o una línea manual.</div>`}
            </div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px;">
              ${tplOpts ? `<select id="bp-add-tpl-sel" class="hud-select" style="max-width:260px;"><option value="">+ Desde Plantilla de Nave...</option>${tplOpts}</select>` : ""}
              ${catOpts ? `<select id="bp-add-cat-sel" class="hud-select" style="max-width:250px;"><option value="">+ Desde Catálogo X4/SWI...</option>${catOpts}</select>` : ""}
              <button type="button" class="hud-btn hud-btn-xs" id="bp-btn-add-blank">+ Línea Manual</button>
            </div>
          </div>

          <div class="field-row" style="margin-top:6px;">
            <label>Notas</label>
            <input type="text" id="bp-f-notes" class="hud-input" value="${esc(ed.notes || "")}" placeholder="Astillero recomendado o fase de despliegue..." />
          </div>

          <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:8px;">
            <button type="button" class="hud-btn hud-btn-sm" id="bp-ed-cancel-2">Cancelar</button>
            <button type="button" class="hud-btn hud-btn-sm hud-btn-primary" id="bp-ed-save">💾 Guardar Proyecto</button>
          </div>
        </div>
      `;

      const syncPlan = () => {
        ed.name = pane.querySelector("#bp-f-name").value;
        ed.purpose = pane.querySelector("#bp-f-purpose").value;
        ed.priority = pane.querySelector("#bp-f-prio").value;
        ed.target_fleet_id = pane.querySelector("#bp-f-target").value;
        ed.notes = pane.querySelector("#bp-f-notes").value;
      };
      const closeEd = () => {
        stateBag.editingPlan = null;
        ctx.rerender();
      };
      pane.querySelector("#bp-ed-cancel")?.addEventListener("click", closeEd);
      pane.querySelector("#bp-ed-cancel-2")?.addEventListener("click", closeEd);
      pane.querySelectorAll("[data-bp-qty]").forEach((i) =>
        i.addEventListener("change", () => {
          ed.items[Number(i.dataset.bpQty)].qty_target = Math.max(1, Number(i.value || 1));
        })
      );
      pane.querySelectorAll("[data-bp-mod]").forEach((i) =>
        i.addEventListener("input", () => {
          ed.items[Number(i.dataset.bpMod)].ship_model = i.value;
        })
      );
      pane.querySelectorAll("[data-bp-role]").forEach((i) =>
        i.addEventListener("input", () => {
          ed.items[Number(i.dataset.bpRole)].role = i.value;
        })
      );
      pane.querySelectorAll("[data-bp-note]").forEach((i) =>
        i.addEventListener("input", () => {
          ed.items[Number(i.dataset.bpNote)].notes = i.value;
        })
      );
      pane.querySelectorAll("[data-bp-rm]").forEach((b) =>
        b.addEventListener("click", () => {
          syncPlan();
          ed.items.splice(Number(b.dataset.bpRm), 1);
          ctx.rerender();
        })
      );
      pane.querySelector("#bp-add-tpl-sel")?.addEventListener("change", (e) => {
        const tpl = tMap.get(e.target.value);
        if (!tpl) return;
        syncPlan();
        ed.items = ed.items || [];
        ed.items.push({
          id: `it_${Date.now().toString(36)}`,
          ship_model: tpl.ship_model || tpl.name,
          ship_macro: tpl.ship_macro || "",
          template_id: tpl.id,
          category: tpl.category,
          role: tpl.purpose || "Escolta",
          qty_target: 1,
          notes: `Plantilla: ${tpl.name}`,
        });
        ctx.rerender();
      });
      pane.querySelector("#bp-add-cat-sel")?.addEventListener("change", (e) => {
        const opt = e.target.selectedOptions?.[0];
        if (!opt || !opt.value) return;
        syncPlan();
        ed.items = ed.items || [];
        ed.items.push({
          id: `it_${Date.now().toString(36)}`,
          ship_model: opt.dataset.name || opt.value,
          ship_macro: opt.value,
          template_id: "",
          category: opt.dataset.size || "M",
          role: "Combate",
          qty_target: 1,
          notes: "",
        });
        ctx.rerender();
      });
      pane.querySelector("#bp-btn-add-blank")?.addEventListener("click", () => {
        syncPlan();
        ed.items = ed.items || [];
        ed.items.push({ id: `it_${Date.now().toString(36)}`, ship_model: "", ship_macro: "", template_id: "", category: "M", role: "Escolta", qty_target: 1, notes: "" });
        ctx.rerender();
      });
      pane.querySelector("#bp-ed-save")?.addEventListener("click", async () => {
        syncPlan();
        await actions.saveBuildPlan(ed);
        stateBag.editingPlan = null;
      });
      return;
    }

    const filtered = plans.filter((pl) => {
      if (!q) return true;
      const itemTxt = (pl.items || []).map((i) => `${i.ship_model} ${i.role}`).join(" ");
      return `${pl.name} ${pl.purpose} ${itemTxt}`.toLowerCase().includes(q);
    });

    const matchOwnedShips = (it) => {
      const mac = String(it.ship_macro || "").toLowerCase();
      const mod = String(it.ship_model || "").toLowerCase();
      let owned = 0;
      let free = 0;
      for (const s of ships || []) {
        const smac = String(s.macro || "").toLowerCase();
        const sname = String(s.name || "").toLowerCase();
        const hit = (mac && smac === mac) || (mod && (sname.includes(mod) || smac.includes(mod)));
        if (hit) {
          owned++;
          if (!s.commander) free++;
        }
      }
      return { owned, free };
    };

    pane.innerHTML = `
      <div class="planner-subbar">
        <button type="button" class="hud-btn hud-btn-sm hud-btn-primary" id="btn-bp-new">+ Nuevo Proyecto de Flota / Compra</button>
        <span class="mono" style="font-size:11px;color:var(--text-dim);">Compara tus composiciones futuras contra tu flota en hangar y tus Plantillas de Naves</span>
      </div>
      ${
        filtered.length
          ? `<div class="org-fleets-list">
              ${filtered
                .map((pl) => {
                  const items = pl.items || [];
                  const totalTarget = items.reduce((a, i) => a + Number(i.qty_target || 1), 0);
                  let covered = 0;
                  const rows = items
                    .map((it) => {
                      const tpl = it.template_id ? tMap.get(it.template_id) : null;
                      const st = matchOwnedShips(it);
                      const target = Number(it.qty_target || 1);
                      covered += Math.min(target, st.free || st.owned);
                      const missing = Math.max(0, target - st.free);
                      return `<tr>
                        <td><strong>${esc(it.ship_model)}</strong>${tpl ? ` <span class="tag-chip">${esc(tpl.name)}</span>` : ""}</td>
                        <td><span class="tac-badge">${esc(it.category || "M")}</span></td>
                        <td>${esc(it.role || "—")}</td>
                        <td class="mono">${target}</td>
                        <td class="mono">${st.owned} total (${st.free} libres)</td>
                        <td class="mono" style="color:${missing > 0 ? "var(--amber)" : "var(--green)"}">${missing > 0 ? `Faltan ${missing}` : "✓ Cubierto"}</td>
                        <td style="font-size:11.5px;color:var(--text-dim)">${esc(it.notes || "")}</td>
                      </tr>`;
                    })
                    .join("");
                  const pct = totalTarget > 0 ? Math.min(100, Math.round((covered / totalTarget) * 100)) : 0;
                  const prioCls = pl.priority === "high" ? "prio" : pl.priority === "low" ? "" : "warn";
                  const prioTxt = pl.priority === "high" ? "ALTA" : pl.priority === "low" ? "BAJA" : "NORMAL";
                  const targetFleet = orgs.find((o) => o.id === pl.target_fleet_id);
                  const summaryPrompt = `Evalúa este plan de flota futura '${pl.name}' (${pl.purpose || "sin propósito definido"}): ${items.map((i) => `${i.qty_target}x ${i.ship_model} (${i.role})`).join(", ")}. ¿Es equilibrado respecto a nuestra situación actual?`;

                  return `
                    <div class="tac-frame planner-org-card">
                      <div class="dock-header">
                        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                          <strong style="font-size:14px;color:var(--cyan);">${esc(pl.name)}</strong>
                          <span class="tag-chip ${prioCls}">${prioTxt}</span>
                          ${targetFleet ? `<span class="tac-badge">DESTINO: ${esc(targetFleet.name)}</span>` : ""}
                        </div>
                        <div class="inline-actions">
                          <button type="button" class="hud-btn hud-btn-xs" data-bp-mission="${esc(pl.id)}" title="Crear objetivo en Centro de Misiones">🎯 A Misiones</button>
                          <button type="button" class="hud-btn hud-btn-xs" data-ask-asset="${esc(summaryPrompt)}">💬 Consultar Mesa</button>
                          <button type="button" class="hud-btn hud-btn-xs" data-bp-edit="${esc(pl.id)}">✏ Editar</button>
                          <button type="button" class="hud-btn hud-btn-xs hud-btn-danger" data-bp-del="${esc(pl.id)}">🗑</button>
                        </div>
                      </div>
                      <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap;">
                        <span class="mono" style="font-size:11px;color:var(--text-dim);">${esc(pl.purpose || "Composición sin propósito especificado")} · Total unidades: <strong>${totalTarget}</strong></span>
                        <div style="flex:1;min-width:140px;display:flex;align-items:center;gap:8px;">
                          <div class="mc-progress-track" style="flex:1;"><div class="mc-progress-fill" style="width:${pct}%"></div></div>
                          <span class="mono" style="font-size:11px;color:var(--cyan);">${pct}% listo</span>
                        </div>
                      </div>
                      ${
                        items.length
                          ? `<div class="inspector-table-wrap" style="max-height:220px;">
                              <table class="inspector-table">
                                <thead><tr><th>Modelo / Plantilla</th><th>Clase</th><th>Rol</th><th>Obj.</th><th>En Hangar</th><th>Pendiente</th><th>Notas</th></tr></thead>
                                <tbody>${rows}</tbody>
                              </table>
                            </div>`
                          : `<div style="font-size:12px;color:var(--text-dim);">Sin líneas en este proyecto. Pulsa <strong>✏ Editar</strong> para añadir naves o plantillas.</div>`
                      }
                    </div>
                  `;
                })
                .join("")}
            </div>`
          : `<div class="mc-empty-state">
              No hay proyectos de flota o compras futuras.<br/>
              Pulsa <strong>+ Nuevo Proyecto</strong> para planificar futuras flotas a partir de tus Plantillas de Naves o el catálogo del universo.
            </div>`
      }
    `;

    pane.querySelector("#btn-bp-new")?.addEventListener("click", () => {
      stateBag.editingPlan = { id: "", name: "", purpose: "", priority: "normal", target_fleet_id: "", items: [], notes: "" };
      ctx.rerender();
    });
    pane.querySelectorAll("[data-bp-edit]").forEach((b) =>
      b.addEventListener("click", () => {
        const found = plans.find((p) => p.id === b.dataset.bpEdit);
        if (!found) return;
        stateBag.editingPlan = JSON.parse(JSON.stringify(found));
        ctx.rerender();
      })
    );
    pane.querySelectorAll("[data-bp-del]").forEach((b) =>
      b.addEventListener("click", () => actions.deleteBuildPlan(b.dataset.bpDel))
    );
    pane.querySelectorAll("[data-bp-mission]").forEach((b) =>
      b.addEventListener("click", () => {
        const found = plans.find((p) => p.id === b.dataset.bpMission);
        if (found) actions.sendPlanToMissions?.(found);
      })
    );
  }

  window.X4FleetPlanner = {
    ROLE_OPTIONS,
    CATEGORY_OPTIONS,
    computeFleetOrgDrift,
    computeAllDrifts,
    renderTemplatesTab,
    renderOrgFleetsTab,
    renderBuildPlannerTab,
  };
})();
