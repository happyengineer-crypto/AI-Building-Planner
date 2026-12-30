/* AI Building Planner — Interactive SaaS 2D CAD Workbench */

(() => {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const STORAGE_KEY = "ai_building_planner_saved_v1";

  const state = {
    buildingType: "house",
    displayUnit: "sqft", // sqft | marla | sqyd | sqm
    blueprint: false,
    activeFloorNum: 1,
    currentPlan: null,
    presets: [],
    highlightedRoomId: null,
    zoom: 1,
    panX: 0,
    panY: 0,
    layers: {
      walls: true,
      doors: true,
      windows: true,
      stairs: true,
      furniture: true,
      setbacks: true,
      dimensions: true,
      columns: true,
    },
    interviewAnswers: {},
    interviewQuestion: null,
  };

  // Room palette — Daylight Studio vs Blueprint Blue
  const PALETTE_LIGHT = {
    bedroom: "#eef2f6",
    living: "#f7f3eb",
    drawing: "#f2efe9",
    dining: "#f5efe6",
    kitchen: "#eef5f2",
    bathroom: "#e8f1f5",
    parking: "#ecebe7",
    stair: "#e9e6de",
    lobby: "#f4f2ec",
    shop: "#edf3f8",
    office: "#eef2f7",
    storage: "#edece8",
    lawn: "#e4f0e4",
    open: "#f3f5f1",
  };

  const PALETTE_BLUEPRINT = {
    bedroom: "rgba(56,189,248,0.08)",
    living: "rgba(56,189,248,0.05)",
    drawing: "rgba(56,189,248,0.07)",
    dining: "rgba(56,189,248,0.06)",
    kitchen: "rgba(34,211,238,0.09)",
    bathroom: "rgba(125,211,252,0.12)",
    parking: "rgba(148,163,184,0.10)",
    stair: "rgba(148,163,184,0.14)",
    lobby: "rgba(148,163,184,0.07)",
    shop: "rgba(56,189,248,0.11)",
    office: "rgba(56,189,248,0.09)",
    storage: "rgba(148,163,184,0.08)",
    lawn: "rgba(52,211,153,0.11)",
    open: "rgba(148,163,184,0.04)",
  };

  const $ = (id) => document.getElementById(id);

  function toast(msg, ms = 2600) {
    const el = $("toast");
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(toast._t);
    toast._t = setTimeout(() => el.classList.remove("show"), ms);
  }

  function svgEl(tag, attrs = {}, parent = null) {
    const el = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v !== null && v !== undefined) el.setAttribute(k, String(v));
    }
    if (parent) parent.appendChild(el);
    return el;
  }

  function fmtFtIn(ft) {
    const totalIn = Math.round(ft * 12);
    const f = Math.floor(totalIn / 12);
    const inc = totalIn % 12;
    return inc === 0 ? `${f}'-0"` : `${f}'-${inc}"`;
  }

  function fmtArea(sqft, unit = state.displayUnit, marlaStd = getMarlaStd()) {
    if (unit === "marla") return `${(sqft / marlaStd).toFixed(2)} Marla`;
    if (unit === "sqyd") return `${(sqft / 9).toFixed(1)} sq yd`;
    if (unit === "sqm") return `${(sqft / 10.7639).toFixed(1)} m²`;
    return `${Math.round(sqft).toLocaleString()} sq ft`;
  }

  function fmtAreaPair(sqft, marlaStd = getMarlaStd()) {
    const primary = fmtArea(sqft, state.displayUnit, marlaStd);
    const secondary = state.displayUnit === "sqft"
      ? `${(sqft / marlaStd).toFixed(2)} Marla`
      : `${Math.round(sqft).toLocaleString()} sq ft`;
    return { primary, secondary };
  }

  function getMarlaStd() {
    return parseFloat($("marlaStandardSelect").value) || 225;
  }

  function linearToFeet(val, unit) {
    if (unit === "m") return val * 3.28084;
    if (unit === "yd") return val * 3;
    return val;
  }

  function updateLiveAreaStrip() {
    const w = parseFloat($("plotWidthInput").value) || 0;
    const l = parseFloat($("plotLengthInput").value) || 0;
    const u = $("linearUnitSelect").value;
    const marlaStd = getMarlaStd();
    const sqft = linearToFeet(w, u) * linearToFeet(l, u);
    $("liveAreaSqft").textContent = Math.round(sqft).toLocaleString();
    $("liveAreaMarla").textContent = (sqft / marlaStd).toFixed(2);
    $("liveAreaSqyd").textContent = Math.round(sqft / 9).toLocaleString();
  }

  function buildProjectPayload() {
    const isPlaza = state.buildingType === "plaza";
    return {
      project_name: $("projectNameInput").value.trim() || "Untitled Building Plan",
      city: $("citySelect").value,
      building_type: state.buildingType,
      display_unit: state.displayUnit,
      plot: {
        plot_width: Math.max(10, parseFloat($("plotWidthInput").value) || 25),
        plot_length: Math.max(15, parseFloat($("plotLengthInput").value) || 45),
        unit: $("linearUnitSelect").value,
        marla_standard_sqft: getMarlaStd(),
        road_side: "south",
        corner_plot: $("cornerPlotCheck").checked,
      },
      floors: Math.max(1, Math.min(10, parseInt($("floorsInput").value, 10) || 2)),
      include_basement: isPlaza ? $("basementCheck").checked : false,
      bedrooms: isPlaza ? 0 : Math.max(0, parseInt($("bedroomsInput").value, 10) || 0),
      bathrooms: isPlaza ? 0 : Math.max(0, parseInt($("bathroomsInput").value, 10) || 0),
      car_parking: Math.max(0, parseInt($("parkingInput").value, 10) || 0),
      kitchen: isPlaza ? 0 : Math.max(0, parseInt($("kitchenInput").value, 10) || 0),
      servant_room: !isPlaza && $("servantCheck").checked ? "yes" : "no",
      has_lawn: !isPlaza ? $("lawnCheck").checked : false,
      has_drawing_room: !isPlaza ? $("drawingCheck").checked : false,
      has_dining_room: true,
      shops_per_floor: isPlaza ? Math.max(2, parseInt($("shopsInput").value, 10) || 6) : 0,
      offices_per_floor: isPlaza ? Math.max(2, parseInt($("officesInput").value, 10) || 6) : 0,
      plaza_upper_use: isPlaza ? $("plazaUpperSelect").value : "offices",
      include_lift: isPlaza ? $("liftCheck").checked : false,
      special_requirements: $("aiPromptInput").value.trim() || null,
    };
  }

  function applyUpdatesToForm(updates) {
    if (!updates) return;
    if (updates.building_type) setBuildingType(updates.building_type, false);
    if (updates.city) $("citySelect").value = updates.city;
    if (updates.display_unit) setDisplayUnit(updates.display_unit, false);
    if (updates.floors !== undefined) $("floorsInput").value = updates.floors;
    if (updates.bedrooms !== undefined) $("bedroomsInput").value = updates.bedrooms;
    if (updates.bathrooms !== undefined) $("bathroomsInput").value = updates.bathrooms;
    if (updates.car_parking !== undefined) $("parkingInput").value = updates.car_parking;
    if (updates.kitchen !== undefined) $("kitchenInput").value = updates.kitchen;
    if (updates.servant_room !== undefined) {
      $("servantCheck").checked = ["yes", "true", "required"].includes(String(updates.servant_room).toLowerCase());
    }
    if (updates.has_lawn !== undefined) $("lawnCheck").checked = Boolean(updates.has_lawn);
    if (updates.shops_per_floor !== undefined) $("shopsInput").value = updates.shops_per_floor;
    if (updates.offices_per_floor !== undefined) $("officesInput").value = updates.offices_per_floor;
    if (updates.plaza_upper_use) $("plazaUpperSelect").value = updates.plaza_upper_use;
    if (updates.include_basement !== undefined) $("basementCheck").checked = Boolean(updates.include_basement);
    if (updates.include_lift !== undefined) $("liftCheck").checked = Boolean(updates.include_lift);
    if (updates.plot) {
      if (updates.plot.plot_width !== undefined) $("plotWidthInput").value = updates.plot.plot_width;
      if (updates.plot.plot_length !== undefined) $("plotLengthInput").value = updates.plot.plot_length;
      if (updates.plot.unit) $("linearUnitSelect").value = updates.plot.unit;
      if (updates.plot.marla_standard_sqft) $("marlaStandardSelect").value = String(updates.plot.marla_standard_sqft);
      if (updates.plot.corner_plot !== undefined) $("cornerPlotCheck").checked = Boolean(updates.plot.corner_plot);
    }
    updateLiveAreaStrip();
  }

  function setBuildingType(type, autoLoadPreset = false) {
    state.buildingType = ["house", "bungalow", "plaza"].includes(type) ? type : "house";
    document.querySelectorAll(".type-tab").forEach((b) => {
      b.classList.toggle("active", b.dataset.type === state.buildingType);
    });
    const isPlaza = state.buildingType === "plaza";
    $("residentialFields").classList.toggle("hidden", isPlaza);
    $("plazaFields").classList.toggle("hidden", !isPlaza);
    renderPresets();
    if (autoLoadPreset) {
      const first = state.presets.find((p) => p.group === state.buildingType);
      if (first) applyPreset(first);
    }
  }

  function setDisplayUnit(unit, rerender = true) {
    state.displayUnit = unit;
    document.querySelectorAll(".unit-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.unit === unit);
    });
    const labels = { sqft: "sq ft", marla: "Marla", sqyd: "sq yd", sqm: "m²" };
    $("scheduleUnitHead").textContent = labels[unit] || "sq ft";
    if (rerender && state.currentPlan) {
      renderInspector();
      renderActiveFloor();
    }
  }

  function renderPresets() {
    const container = $("presetsContainer");
    container.innerHTML = "";
    const filtered = state.presets.filter((p) => p.group === state.buildingType);
    filtered.forEach((p) => {
      const sqft = Math.round(p.width_ft * p.length_ft);
      const marla = (sqft / getMarlaStd()).toFixed(1).replace(/\.0$/, "");
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "preset-btn";
      btn.innerHTML = `
        <span class="preset-name">${p.label}</span>
        <span class="preset-meta">${p.width_ft}×${p.length_ft}' · ${sqft.toLocaleString()} sq ft (${marla} M)</span>
      `;
      btn.addEventListener("click", () => {
        applyPreset(p);
        generatePlan();
      });
      container.appendChild(btn);
    });
  }

  function applyPreset(p) {
    $("projectNameInput").value = p.label;
    $("linearUnitSelect").value = "ft";
    $("plotWidthInput").value = p.width_ft;
    $("plotLengthInput").value = p.length_ft;
    $("floorsInput").value = p.floors || 2;
    if (p.bedrooms !== undefined) $("bedroomsInput").value = p.bedrooms;
    if (p.bathrooms !== undefined) $("bathroomsInput").value = p.bathrooms;
    if (p.car_parking !== undefined) $("parkingInput").value = p.car_parking;
    if (p.kitchen !== undefined) $("kitchenInput").value = p.kitchen;
    $("servantCheck").checked = String(p.servant_room || "").toLowerCase() === "yes";
    $("lawnCheck").checked = Boolean(p.has_lawn);
    if (p.shops_per_floor !== undefined) $("shopsInput").value = p.shops_per_floor;
    if (p.offices_per_floor !== undefined) $("officesInput").value = p.offices_per_floor;
    if (p.plaza_upper_use) $("plazaUpperSelect").value = p.plaza_upper_use;
    $("basementCheck").checked = Boolean(p.include_basement);
    $("liftCheck").checked = p.include_lift !== false;
    updateLiveAreaStrip();
  }

  async function loadPresets() {
    try {
      const res = await fetch("/api/presets");
      const data = await res.json();
      state.presets = data.presets || [];
      renderPresets();
    } catch (e) {
      console.error("Failed to load presets", e);
    }
  }

  async function generatePlan() {
    const bar = $("loadingBar");
    bar.classList.add("active");
    $("generateBtn").disabled = true;
    try {
      const payload = buildProjectPayload();
      const res = await fetch("/project/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      state.currentPlan = data;

      const floors = data.plan.floors_data;
      if (!floors.some((f) => f.floor_number === state.activeFloorNum)) {
        state.activeFloorNum = floors.some((f) => f.floor_number === 1) ? 1 : floors[0].floor_number;
      }

      renderFloorTabs();
      renderActiveFloor();
      renderInspector();
    } catch (err) {
      console.error(err);
      toast("Plan generate nahi ho saka — parameters check karein.");
    } finally {
      bar.classList.remove("active");
      $("generateBtn").disabled = false;
    }
  }

  function renderFloorTabs() {
    const container = $("floorTabs");
    container.innerHTML = "";
    const floors = state.currentPlan?.plan?.floors_data || [];
    floors.forEach((fl) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `floor-tab ${fl.floor_number === state.activeFloorNum ? "active" : ""}`;
      btn.textContent = fl.label;
      btn.addEventListener("click", () => {
        state.activeFloorNum = fl.floor_number;
        state.highlightedRoomId = null;
        renderFloorTabs();
        renderActiveFloor();
        renderInspector();
      });
      container.appendChild(btn);
    });
  }

  /* ---------- Interactive SVG CAD Renderer ---------- */
  function renderActiveFloor() {
    const svg = $("cadSvg");
    svg.innerHTML = "";
    if (!state.currentPlan) return;

    const data = state.currentPlan;
    const plotW = data.plot.width_ft;
    const plotL = data.plot.length_ft;
    const sb = data.regulations.setbacks_ft;
    const marlaStd = data.plot.marla_standard_sqft || 225;
    const floor = data.plan.floors_data.find((f) => f.floor_number === state.activeFloorNum) || data.plan.floors_data[0];

    const bp = state.blueprint;
    const wallColor = bp ? "#e2f1ff" : "#1e232a";
    const subtleColor = bp ? "#7dd3fc" : "#64748b";
    const dimColor = bp ? "#38bdf8" : "#1b4d7a";
    const setbackColor = bp ? "#fbbf24" : "#b45309";
    const furnColor = bp ? "rgba(186,230,253,0.52)" : "rgba(71,85,105,0.48)";
    const doorColor = bp ? "#fde68a" : "#9a3412";
    const winColor = bp ? "#38bdf8" : "#0284c7";
    const palette = bp ? PALETTE_BLUEPRINT : PALETTE_LIGHT;

    // Margins around plot for dimensions, road strip, title
    const padX = Math.max(12, plotW * 0.24);
    const padTop = Math.max(10, plotL * 0.14);
    const padBot = Math.max(13, plotL * 0.18);
    const vbW = plotW + padX * 2;
    const vbH = plotL + padTop + padBot;

    const centerX = plotW / 2;
    const centerY = plotL / 2;
    const viewW = vbW / state.zoom;
    const viewH = vbH / state.zoom;
    svg.setAttribute(
      "viewBox",
      `${centerX - viewW / 2 - state.panX} ${centerY - viewH / 2 - (padTop - padBot) * -0.05 - state.panY} ${viewW} ${viewH}`
    );

    // Helper: convert CAD (x,y where y=0 is front road bottom) to SVG (x, plotL - y)
    const sy = (y) => plotL - y;

    // Defs: subtle drafting grid pattern
    const defs = svgEl("defs", {}, svg);
    const grid = svgEl("pattern", { id: "cadGrid", width: 5, height: 5, patternUnits: "userSpaceOnUse" }, defs);
    svgEl("path", {
      d: "M 5 0 L 0 0 0 5",
      fill: "none",
      stroke: bp ? "rgba(147,197,253,0.09)" : "rgba(30,41,59,0.045)",
      "stroke-width": 0.08,
    }, grid);

    // Background grid
    svgEl("rect", {
      x: -padX * 3, y: -padTop * 3,
      width: vbW * 4, height: vbH * 4,
      fill: "url(#cadGrid)",
    }, svg);

    // Sheet header
    const hdr = svgEl("text", {
      x: plotW / 2, y: -padTop * 0.48,
      "text-anchor": "middle",
      fill: bp ? "#e0f2fe" : "#17191d",
      "font-family": "Space Grotesk, sans-serif",
      "font-size": Math.max(1.8, plotW * 0.055),
      "font-weight": 700,
      "letter-spacing": "0.06em",
    }, svg);
    hdr.textContent = `${floor.label.toUpperCase()} — ${data.building_type.toUpperCase()}`;

    const sub = svgEl("text", {
      x: plotW / 2, y: -padTop * 0.18,
      "text-anchor": "middle",
      fill: subtleColor,
      "font-family": "JetBrains Mono, monospace",
      "font-size": Math.max(0.95, plotW * 0.026),
    }, svg);
    sub.textContent = `Plot: ${plotW}'×${plotL}'  |  ${Math.round(plotW * plotL).toLocaleString()} sq ft  |  ${(plotW * plotL / marlaStd).toFixed(2)} Marla`;

    // Front road strip
    const roadH = Math.max(3.6, plotL * 0.075);
    const roadY = plotL + (state.layers.dimensions ? 4.8 : 1.4);
    svgEl("rect", {
      x: -plotW * 0.15, y: roadY,
      width: plotW * 1.3, height: roadH,
      fill: bp ? "rgba(148,163,184,0.14)" : "#e8e6e0",
      stroke: bp ? "rgba(148,163,184,0.3)" : "#ccc6ba",
      "stroke-width": 0.12,
    }, svg);
    svgEl("line", {
      x1: -plotW * 0.12, y1: roadY + roadH / 2,
      x2: plotW * 1.12, y2: roadY + roadH / 2,
      stroke: bp ? "rgba(255,255,255,0.35)" : "#a8a29e",
      "stroke-width": 0.12,
      "stroke-dasharray": "1.6 1.2",
    }, svg);
    const roadTxt = svgEl("text", {
      x: plotW / 2, y: roadY + roadH / 2 + 0.52,
      "text-anchor": "middle",
      fill: bp ? "#e2e8f0" : "#3f3f46",
      "font-family": "JetBrains Mono, monospace",
      "font-size": Math.max(1.0, plotW * 0.028),
      "font-weight": 700,
      "letter-spacing": "0.14em",
      stroke: bp ? "#0d253f" : "#e8e6e0",
      "stroke-width": 0.45,
      "paint-order": "stroke fill",
    }, svg);
    roadTxt.textContent = "FRONT ROAD";

    // Plot boundary base
    svgEl("rect", {
      x: 0, y: 0, width: plotW, height: plotL,
      fill: bp ? "rgba(15,39,68,0.65)" : "#ffffff",
      stroke: bp ? "#60a5fa" : "#0f766e",
      "stroke-width": 0.25,
    }, svg);

    // Rooms fill + interactive groups
    const roomsLayer = svgEl("g", { id: "layer-rooms" }, svg);
    floor.rooms.forEach((rm) => {
      const g = svgEl("g", {
        class: `room-group ${state.highlightedRoomId === rm.id ? "highlighted" : ""}`,
        "data-room-id": rm.id,
      }, roomsLayer);

      const ry = sy(rm.y + rm.height);
      const fill = palette[rm.category] || palette.open;
      svgEl("rect", {
        class: "room-fill",
        x: rm.x, y: ry, width: rm.width, height: rm.height,
        fill,
        stroke: rm.zone === "open" ? (bp ? "rgba(52,211,153,0.28)" : "#cbd5c0") : "none",
        "stroke-width": 0.1,
      }, g);

      // Furniture layer inside room
      if (state.layers.furniture && rm.furniture?.length) {
        rm.furniture.forEach((it) => {
          const fy = sy(it.y + it.h);
          if (it.type === "tree") {
            svgEl("circle", { cx: it.x + it.w / 2, cy: fy + it.h / 2, r: it.w / 2, fill: bp ? "rgba(52,211,153,0.18)" : "rgba(22,163,74,0.16)", stroke: bp ? "#34d399" : "#15803d", "stroke-width": 0.12 }, g);
            svgEl("circle", { cx: it.x + it.w / 2, cy: fy + it.h / 2, r: it.w / 4, fill: "none", stroke: bp ? "#34d399" : "#15803d", "stroke-width": 0.1 }, g);
          } else if (it.type === "bed") {
            svgEl("rect", { x: it.x, y: fy, width: it.w, height: it.h, rx: 0.25, fill: bp ? "rgba(186,230,253,0.12)" : "#ffffff", stroke: furnColor, "stroke-width": 0.12 }, g);
            svgEl("rect", { x: it.x + 0.3, y: fy + 0.3, width: it.w * 0.38, height: 0.9, rx: 0.15, fill: "none", stroke: furnColor, "stroke-width": 0.1 }, g);
            svgEl("rect", { x: it.x + it.w * 0.62 - 0.3, y: fy + 0.3, width: it.w * 0.38, height: 0.9, rx: 0.15, fill: "none", stroke: furnColor, "stroke-width": 0.1 }, g);
          } else if (it.type === "car") {
            svgEl("rect", { x: it.x, y: fy, width: it.w, height: it.h, rx: 0.8, fill: "none", stroke: furnColor, "stroke-width": 0.15 }, g);
            svgEl("rect", { x: it.x + 0.5, y: fy + it.h * 0.24, width: it.w - 1.0, height: it.h * 0.48, rx: 0.4, fill: "none", stroke: furnColor, "stroke-width": 0.1 }, g);
          } else if (it.type === "wc") {
            svgEl("rect", { x: it.x, y: fy + it.h * 0.6, width: it.w, height: it.h * 0.4, fill: "none", stroke: furnColor, "stroke-width": 0.1 }, g);
            svgEl("ellipse", { cx: it.x + it.w / 2, cy: fy + it.h * 0.35, rx: it.w * 0.38, ry: it.h * 0.3, fill: "none", stroke: furnColor, "stroke-width": 0.1 }, g);
          } else {
            svgEl("rect", { x: it.x, y: fy, width: it.w, height: it.h, rx: 0.15, fill: "none", stroke: furnColor, "stroke-width": 0.11 }, g);
          }
        });
      }

      // Hover interactions
      g.addEventListener("mouseenter", () => showRoomTooltip(rm, marlaStd));
      g.addEventListener("mouseleave", hideRoomTooltip);
      g.addEventListener("click", () => {
        state.highlightedRoomId = rm.id;
        renderActiveFloor();
        renderInspector();
      });
    });

    // Double-line Walls layer
    if (state.layers.walls) {
      const wallGroup = svgEl("g", { id: "layer-walls" }, svg);
      floor.rooms.forEach((rm) => {
        const ry = sy(rm.y + rm.height);
        if (rm.zone === "interior") {
          svgEl("rect", {
            x: rm.x, y: ry, width: rm.width, height: rm.height,
            fill: "none", stroke: wallColor, "stroke-width": 0.42,
          }, wallGroup);
          svgEl("rect", {
            x: rm.x + 0.18, y: ry + 0.18,
            width: Math.max(0.1, rm.width - 0.36), height: Math.max(0.1, rm.height - 0.36),
            fill: "none", stroke: bp ? "#0d253f" : "#ffffff", "stroke-width": 0.14,
          }, wallGroup);
        } else if (rm.zone === "semi_open") {
          svgEl("rect", {
            x: rm.x, y: ry, width: rm.width, height: rm.height,
            fill: "none", stroke: wallColor, "stroke-width": 0.2,
            "stroke-dasharray": "0.8 0.5",
          }, wallGroup);
        }
      });
    }

    // Dashed Setbacks layer
    if (state.layers.setbacks) {
      svgEl("rect", {
        x: sb.left, y: sy(plotL - sb.rear),
        width: Math.max(0, plotW - sb.left - sb.right),
        height: Math.max(0, plotL - sb.front - sb.rear),
        fill: "none", stroke: setbackColor,
        "stroke-width": 0.18, "stroke-dasharray": "1.1 0.8",
      }, svg);
    }

    // Structural Columns (Plazas)
    if (state.layers.columns && floor.columns?.length) {
      const cg = svgEl("g", { id: "layer-columns" }, svg);
      floor.columns.forEach((c) => {
        const cs = c.size || 1.0;
        svgEl("rect", {
          x: c.x - cs / 2, y: sy(c.y) - cs / 2,
          width: cs, height: cs,
          fill: bp ? "#38bdf8" : "#1e293b",
        }, cg);
      });
    }

    // Stairs & Lift layer
    if (state.layers.stairs && floor.stairs?.length) {
      const sg = svgEl("g", { id: "layer-stairs" }, svg);
      floor.stairs.forEach((st) => {
        const ry = sy(st.y + st.height);
        svgEl("rect", {
          x: st.x, y: ry, width: st.width, height: st.height,
          fill: bp ? "rgba(56,189,248,0.12)" : "#f1efe9",
          stroke: wallColor, "stroke-width": 0.16,
        }, sg);
        if (st.is_lift) {
          svgEl("line", { x1: st.x, y1: ry, x2: st.x + st.width, y2: ry + st.height, stroke: subtleColor, "stroke-width": 0.14 }, sg);
          svgEl("line", { x1: st.x + st.width, y1: ry, x2: st.x, y2: ry + st.height, stroke: subtleColor, "stroke-width": 0.14 }, sg);
          const lt = svgEl("text", {
            x: st.x + st.width / 2, y: ry + st.height / 2 + 0.35,
            "text-anchor": "middle", fill: wallColor,
            "font-family": "JetBrains Mono, monospace", "font-size": Math.min(1.0, st.width * 0.24), "font-weight": 700,
          }, sg);
          lt.textContent = "LIFT";
        } else {
          const steps = Math.max(5, Math.min(14, Math.round(st.height)));
          const dy = st.height / steps;
          for (let i = 1; i < steps; i++) {
            svgEl("line", { x1: st.x, y1: ry + i * dy, x2: st.x + st.width, y2: ry + i * dy, stroke: subtleColor, "stroke-width": 0.1 }, sg);
          }
          const ax = st.x + st.width / 2;
          svgEl("line", { x1: ax, y1: ry + st.height - 0.8, x2: ax, y2: ry + 0.9, stroke: dimColor, "stroke-width": 0.18 }, sg);
          svgEl("path", { d: `M ${ax - 0.55} ${ry + 1.6} L ${ax} ${ry + 0.8} L ${ax + 0.55} ${ry + 1.6}`, fill: "none", stroke: dimColor, "stroke-width": 0.18 }, sg);
        }
      });
    }

    // Doors layer
    if (state.layers.doors && floor.doors?.length) {
      const dg = svgEl("g", { id: "layer-doors" }, svg);
      floor.doors.forEach((d) => {
        const dx = d.x;
        const dy = sy(d.y);
        const w = d.width;
        if (d.door_type === "shutter") {
          if (d.orientation === "vertical") {
            svgEl("line", { x1: dx, y1: dy, x2: dx, y2: dy - w, stroke: doorColor, "stroke-width": 0.36, "stroke-dasharray": "0.5 0.3" }, dg);
          } else {
            svgEl("line", { x1: dx, y1: dy, x2: dx + w, y2: dy, stroke: doorColor, "stroke-width": 0.36, "stroke-dasharray": "0.5 0.3" }, dg);
          }
          return;
        }
        if (d.orientation === "horizontal") {
          // Clear wall gap
          svgEl("line", { x1: dx, y1: dy, x2: dx + w, y2: dy, stroke: bp ? "#0d253f" : "#ffffff", "stroke-width": 0.55 }, dg);
          // Door leaf + swing arc
          svgEl("line", { x1: dx, y1: dy, x2: dx, y2: dy - w, stroke: doorColor, "stroke-width": 0.18 }, dg);
          svgEl("path", { d: `M ${dx} ${dy - w} A ${w} ${w} 0 0 1 ${dx + w} ${dy}`, fill: "none", stroke: doorColor, "stroke-width": 0.12, "stroke-dasharray": "0.35 0.25" }, dg);
        } else {
          svgEl("line", { x1: dx, y1: dy, x2: dx, y2: dy - w, stroke: bp ? "#0d253f" : "#ffffff", "stroke-width": 0.55 }, dg);
          svgEl("line", { x1: dx, y1: dy, x2: dx + w, y2: dy, stroke: doorColor, "stroke-width": 0.18 }, dg);
          svgEl("path", { d: `M ${dx + w} ${dy} A ${w} ${w} 0 0 0 ${dx} ${dy - w}`, fill: "none", stroke: doorColor, "stroke-width": 0.12, "stroke-dasharray": "0.35 0.25" }, dg);
        }
      });
    }

    // Windows layer
    if (state.layers.windows && floor.windows?.length) {
      const wg = svgEl("g", { id: "layer-windows" }, svg);
      floor.windows.forEach((wn) => {
        const wx = wn.x;
        const wy = sy(wn.y);
        const w = wn.width;
        if (wn.orientation === "horizontal") {
          svgEl("line", { x1: wx, y1: wy, x2: wx + w, y2: wy, stroke: bp ? "#0d253f" : "#ffffff", "stroke-width": 0.52 }, wg);
          svgEl("line", { x1: wx, y1: wy - 0.18, x2: wx + w, y2: wy - 0.18, stroke: winColor, "stroke-width": 0.13 }, wg);
          svgEl("line", { x1: wx, y1: wy + 0.18, x2: wx + w, y2: wy + 0.18, stroke: winColor, "stroke-width": 0.13 }, wg);
        } else {
          svgEl("line", { x1: wx, y1: wy, x2: wx, y2: wy - w, stroke: bp ? "#0d253f" : "#ffffff", "stroke-width": 0.52 }, wg);
          svgEl("line", { x1: wx - 0.18, y1: wy, x2: wx - 0.18, y2: wy - w, stroke: winColor, "stroke-width": 0.13 }, wg);
          svgEl("line", { x1: wx + 0.18, y1: wy, x2: wx + 0.18, y2: wy - w, stroke: winColor, "stroke-width": 0.13 }, wg);
        }
      });
    }

    // Room labels (always crisp on top of walls/furniture with subtle halo)
    const lblLayer = svgEl("g", { id: "layer-labels", "pointer-events": "none" }, svg);
    const haloColor = bp ? "#0d253f" : "#ffffff";
    const haloAttrs = {
      stroke: haloColor,
      "stroke-width": 0.42,
      "stroke-linejoin": "round",
      "paint-order": "stroke fill",
    };
    floor.rooms.forEach((rm) => {
      if (rm.category === "stair") return;
      const cx = rm.x + rm.width / 2;
      const cy = sy(rm.y + rm.height / 2);
      const minSide = Math.min(rm.width, rm.height);
      if (minSide < 2.2) return;
      const rotateVert = rm.height > rm.width * 1.9 && rm.width < 9.5;
      const fSize = Math.max(0.65, Math.min(1.42, minSide * (rotateVert ? 0.145 : 0.12)));
      const gLbl = svgEl("g", rotateVert ? { transform: `rotate(-90 ${cx} ${cy})` } : {}, lblLayer);

      const t1 = svgEl("text", {
        x: cx, y: cy - (minSide >= 4.2 ? fSize * 0.6 : -fSize * 0.35),
        "text-anchor": "middle",
        fill: bp ? "#f0f9ff" : "#111827",
        "font-family": "Inter, sans-serif",
        "font-size": fSize,
        "font-weight": 700,
        ...haloAttrs,
      }, gLbl);
      t1.textContent = rm.name;

      if (minSide >= 4.2) {
        const t2 = svgEl("text", {
          x: cx, y: cy + fSize * 0.55,
          "text-anchor": "middle",
          fill: bp ? "#bae6fd" : "#334155",
          "font-family": "JetBrains Mono, monospace",
          "font-size": fSize * 0.72,
          "font-weight": 500,
          ...haloAttrs,
        }, gLbl);
        t2.textContent = `${fmtFtIn(rm.width)} × ${fmtFtIn(rm.height)}`;

        const t3 = svgEl("text", {
          x: cx, y: cy + fSize * 1.48,
          "text-anchor": "middle",
          fill: bp ? "#38bdf8" : "#1b4d7a",
          "font-family": "JetBrains Mono, monospace",
          "font-size": fSize * 0.68,
          "font-weight": 700,
          ...haloAttrs,
        }, gLbl);
        t3.textContent = fmtArea(rm.area_sqft, state.displayUnit, marlaStd);
      }
    });

    // Overall Dimension Lines
    if (state.layers.dimensions) {
      const dm = svgEl("g", { id: "layer-dims" }, svg);
      // Bottom width dim
      const dy = plotL + 2.6;
      svgEl("line", { x1: 0, y1: plotL + 0.3, x2: 0, y2: dy + 0.7, stroke: dimColor, "stroke-width": 0.12 }, dm);
      svgEl("line", { x1: plotW, y1: plotL + 0.3, x2: plotW, y2: dy + 0.7, stroke: dimColor, "stroke-width": 0.12 }, dm);
      svgEl("line", { x1: 0, y1: dy, x2: plotW, y2: dy, stroke: dimColor, "stroke-width": 0.14 }, dm);
      const wt = svgEl("text", {
        x: plotW / 2, y: dy - 0.55, "text-anchor": "middle",
        fill: dimColor, "font-family": "JetBrains Mono, monospace", "font-size": Math.max(0.95, plotW * 0.028), "font-weight": 700,
      }, dm);
      wt.textContent = `${fmtFtIn(plotW)} (${plotW} ft)`;

      // Left length dim
      const dx = -2.8;
      svgEl("line", { x1: -0.3, y1: 0, x2: dx - 0.7, y2: 0, stroke: dimColor, "stroke-width": 0.12 }, dm);
      svgEl("line", { x1: -0.3, y1: plotL, x2: dx - 0.7, y2: plotL, stroke: dimColor, "stroke-width": 0.12 }, dm);
      svgEl("line", { x1: dx, y1: 0, x2: dx, y2: plotL, stroke: dimColor, "stroke-width": 0.14 }, dm);
      const lt = svgEl("text", {
        x: dx - 0.7, y: plotL / 2, "text-anchor": "middle",
        transform: `rotate(-90 ${dx - 0.7} ${plotL / 2})`,
        fill: dimColor, "font-family": "JetBrains Mono, monospace", "font-size": Math.max(0.95, plotL * 0.022), "font-weight": 700,
      }, dm);
      lt.textContent = `${fmtFtIn(plotL)} (${plotL} ft)`;
    }

    // North Arrow
    const nx = plotW + Math.max(4.5, plotW * 0.13);
    const ny = 4.2;
    const nr = Math.max(1.8, Math.min(3.2, plotW * 0.06));
    svgEl("circle", { cx: nx, cy: ny, r: nr, fill: "none", stroke: wallColor, "stroke-width": 0.16 }, svg);
    svgEl("path", { d: `M ${nx} ${ny + nr * 0.7} L ${nx} ${ny - nr * 0.85} L ${nx - nr * 0.42} ${ny - nr * 0.05} M ${nx} ${ny - nr * 0.85} L ${nx + nr * 0.42} ${ny - nr * 0.05}`, fill: "none", stroke: dimColor, "stroke-width": 0.2 }, svg);
    const nt = svgEl("text", {
      x: nx, y: ny - nr - 0.7, "text-anchor": "middle",
      fill: wallColor, "font-family": "Space Grotesk, sans-serif", "font-size": nr * 0.7, "font-weight": 700,
    }, svg);
    nt.textContent = "N";

    $("zoomReadout").textContent = `${Math.round(state.zoom * 100)}%`;
  }

  function showRoomTooltip(rm, marlaStd) {
    const tt = $("roomTooltip");
    $("ttTitle").textContent = rm.name;
    $("ttDim").textContent = `${fmtFtIn(rm.width)} × ${fmtFtIn(rm.height)}  (${rm.width}' × ${rm.height}')`;
    $("ttAreas").innerHTML = `
      <span>${Math.round(rm.area_sqft).toLocaleString()} sq ft</span>
      <span>${(rm.area_sqft / marlaStd).toFixed(2)} Marla (${marlaStd} sq ft/M)</span>
      <span>${(rm.area_sqft / 9).toFixed(1)} sq yd  ·  ${(rm.area_sqft / 10.7639).toFixed(1)} m²</span>
    `;
    tt.classList.add("show");
  }

  function hideRoomTooltip() {
    $("roomTooltip").classList.remove("show");
  }

  /* ---------- Inspector Panel ---------- */
  function renderInspector() {
    if (!state.currentPlan) return;
    const data = state.currentPlan;
    const marlaStd = data.plot.marla_standard_sqft || 225;
    const feas = data.feasibility;
    const regs = data.regulations;
    const sum = data.summary;

    const statusCard = $("statusCard");
    statusCard.className = `status-card ${feas.overall_status}`;
    const labels = {
      compliant: "Compliant & Valid",
      review_required: "Review Bylaws",
      needs_fix: "Geometry Issue",
    };
    $("statusText").textContent = labels[feas.overall_status] || "Valid";
    $("authorityShort").textContent = regs.authority.split(" ")[0];

    const warningsBox = $("warningsBox");
    warningsBox.innerHTML = "";
    [...(feas.warnings || []), ...(feas.geometry_errors || [])].forEach((w) => {
      const div = document.createElement("div");
      div.className = "warning-item";
      div.textContent = w;
      warningsBox.appendChild(div);
    });

    const pArea = fmtAreaPair(data.plot.areas.sqft, marlaStd);
    $("kpiPlotVal").textContent = pArea.primary;
    $("kpiPlotSub").textContent = pArea.secondary;

    const gArea = fmtAreaPair(sum.ground_covered_sqft, marlaStd);
    $("kpiGroundVal").textContent = gArea.primary;
    $("kpiGroundSub").textContent = gArea.secondary;

    const tArea = fmtAreaPair(sum.total_covered_sqft, marlaStd);
    $("kpiTotalVal").textContent = tArea.primary;
    $("kpiTotalSub").textContent = tArea.secondary;

    const oArea = fmtAreaPair(sum.open_area_ground_sqft, marlaStd);
    $("kpiOpenVal").textContent = oArea.primary;
    $("kpiOpenSub").textContent = oArea.secondary;

    // Bylaw checks
    const checksEl = $("bylawChecks");
    checksEl.innerHTML = "";
    feas.checks.forEach((c) => {
      const row = document.createElement("div");
      row.className = "bylaw-row";
      row.innerHTML = `
        <span>${c.rule}</span>
        <span class="bylaw-badge ${c.status}">${c.actual} / ${c.limit}</span>
      `;
      checksEl.appendChild(row);
    });

    const sb = regs.setbacks_ft;
    $("setbacksGrid").innerHTML = `
      <div class="sb-box"><div class="sb-val">${sb.front}'</div><div class="sb-lbl">Front</div></div>
      <div class="sb-box"><div class="sb-val">${sb.rear}'</div><div class="sb-lbl">Rear</div></div>
      <div class="sb-box"><div class="sb-val">${sb.left}'</div><div class="sb-lbl">Left</div></div>
      <div class="sb-box"><div class="sb-val">${sb.right}'</div><div class="sb-lbl">Right</div></div>
    `;
    $("bylawDisclaimer").textContent = regs.disclaimer;

    // Schedule table
    const floor = data.plan.floors_data.find((f) => f.floor_number === state.activeFloorNum) || data.plan.floors_data[0];
    const tbody = $("scheduleBody");
    tbody.innerHTML = "";
    floor.rooms.forEach((rm) => {
      const tr = document.createElement("tr");
      if (state.highlightedRoomId === rm.id) tr.classList.add("active");
      const areaVal = state.displayUnit === "marla"
        ? (rm.area_sqft / marlaStd).toFixed(2)
        : state.displayUnit === "sqyd"
          ? (rm.area_sqft / 9).toFixed(1)
          : state.displayUnit === "sqm"
            ? (rm.area_sqft / 10.7639).toFixed(1)
            : Math.round(rm.area_sqft).toLocaleString();
      tr.innerHTML = `
        <td>${rm.name}</td>
        <td class="schedule-mono">${Math.round(rm.width)}'×${Math.round(rm.height)}'</td>
        <td class="schedule-mono">${areaVal}</td>
      `;
      tr.addEventListener("click", () => {
        state.highlightedRoomId = rm.id;
        renderActiveFloor();
        renderInspector();
        showRoomTooltip(rm, marlaStd);
      });
      tbody.appendChild(tr);
    });
  }

  /* ---------- Exports ---------- */
  async function downloadDxf() {
    if (!state.currentPlan) await generatePlan();
    const scope = $("dxfScopeSelect").value;
    const req = {
      project: buildProjectPayload(),
      floor_number: scope === "current" ? state.activeFloorNum : null,
      include_furniture: $("dxfFurnCheck").checked,
      include_dimensions: $("dxfDimCheck").checked,
      include_setbacks: $("dxfSetbackCheck").checked,
      include_grid: true,
    };
    try {
      toast("Generating AutoCAD .DXF file...");
      const res = await fetch("/project/export/dxf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(req),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const blob = await res.blob();
      const cd = res.headers.get("Content-Disposition") || "";
      const m = cd.match(/filename="?([^"]+)"?/);
      const fname = m ? m[1] : "building_plan.dxf";
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = fname;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast(`Downloaded ${fname}`);
    } catch (err) {
      console.error(err);
      toast("DXF export failed.");
    }
  }

  function downloadSvg() {
    const svg = $("cadSvg");
    const serializer = new XMLSerializer();
    const source = serializer.serializeToString(svg);
    const blob = new Blob([source], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${($("projectNameInput").value || "floor_plan").replace(/\W+/g, "_")}.svg`;
    a.click();
    URL.revokeObjectURL(url);
    toast("SVG drawing exported");
  }

  /* ---------- AI Prompt Handler ---------- */
  async function applyPrompt(rawPrompt) {
    const prompt = (rawPrompt ?? $("aiPromptInput").value).trim();
    if (!prompt) return;
    $("aiPromptInput").value = prompt;
    try {
      const res = await fetch("/ai/interpret-prompt", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt, current_project: buildProjectPayload() }),
      });
      const data = await res.json();
      applyUpdatesToForm(data.updates);
      const fb = $("promptFeedback");
      fb.textContent = data.message || data.summary;
      fb.classList.add("show");
      await generatePlan();
      toast("AI prompt applied!");
    } catch (e) {
      console.error(e);
      toast("Prompt parse nahi ho saka.");
    }
  }

  /* ---------- Saved Plans (localStorage) ---------- */
  function getSavedPlans() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    } catch {
      return [];
    }
  }

  function saveCurrentPlan() {
    const payload = buildProjectPayload();
    const list = getSavedPlans();
    const marlaStd = payload.plot.marla_standard_sqft || 225;
    const sqft = Math.round(linearToFeet(payload.plot.plot_width, payload.plot.unit) * linearToFeet(payload.plot.plot_length, payload.plot.unit));
    list.unshift({
      id: Date.now().toString(36),
      savedAt: new Date().toLocaleString(),
      summary: `${payload.building_type.toUpperCase()} · ${sqft.toLocaleString()} sq ft (${(sqft / marlaStd).toFixed(2)} Marla) · ${payload.city}`,
      payload,
    });
    localStorage.setItem(STORAGE_KEY, JSON.stringify(list.slice(0, 20)));
    toast("Plan browser mein save ho gaya!");
  }

  function openSavedModal() {
    const box = $("savedList");
    const list = getSavedPlans();
    box.innerHTML = "";
    if (!list.length) {
      box.innerHTML = `<p style="color:var(--ink-muted);margin:0">Abhi koi saved plan nahi hy. Left panel se "Save Plan to Browser" click karein.</p>`;
    } else {
      list.forEach((item) => {
        const div = document.createElement("div");
        div.className = "saved-item";
        div.innerHTML = `
          <div>
            <strong>${item.payload.project_name}</strong>
            <div style="font-size:11px;color:var(--ink-muted);font-family:var(--font-mono)">${item.summary}</div>
            <div style="font-size:10.5px;color:var(--ink-muted)">${item.savedAt}</div>
          </div>
          <div style="display:flex;gap:6px">
            <button class="btn btn-primary btn-sm" data-load="${item.id}" type="button">Load</button>
            <button class="btn btn-sm" data-del="${item.id}" type="button">Delete</button>
          </div>
        `;
        div.querySelector("[data-load]").addEventListener("click", () => {
          $("projectNameInput").value = item.payload.project_name || "Saved Plan";
          applyUpdatesToForm(item.payload);
          $("savedModal").classList.remove("open");
          generatePlan();
        });
        div.querySelector("[data-del]").addEventListener("click", () => {
          const next = getSavedPlans().filter((x) => x.id !== item.id);
          localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
          openSavedModal();
        });
        box.appendChild(div);
      });
    }
    $("savedModal").classList.add("open");
  }

  /* ---------- Guided AI Interview ---------- */
  async function loadNextInterviewQuestion() {
    const res = await fetch("/requirements/next-question", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answers: state.interviewAnswers, building_type: state.interviewAnswers.building_type || state.buildingType }),
    });
    const data = await res.json();
    const q = data.next_question;
    state.interviewQuestion = q;
    $("interviewQuestionBox").textContent = q.question;
    const area = $("interviewInputArea");
    area.innerHTML = "";
    if (q.type === "complete") {
      $("interviewNextBtn").textContent = "Apply & Generate Map";
    } else if (q.type === "select" && q.options) {
      $("interviewNextBtn").textContent = "Next Question";
      const sel = document.createElement("select");
      sel.id = "interviewAnswerField";
      q.options.forEach((opt) => {
        const o = document.createElement("option");
        o.value = opt;
        o.textContent = opt;
        sel.appendChild(o);
      });
      area.appendChild(sel);
    } else {
      $("interviewNextBtn").textContent = "Next Question";
      const inp = document.createElement("input");
      inp.id = "interviewAnswerField";
      inp.type = q.type === "number" ? "number" : "text";
      inp.placeholder = q.type === "number" ? "Enter number (0 allowed)" : "Type your answer...";
      area.appendChild(inp);
      setTimeout(() => inp.focus(), 50);
    }
    const keys = Object.keys(state.interviewAnswers);
    $("interviewSummary").textContent = keys.length ? "Saved: " + JSON.stringify(state.interviewAnswers) : "";
  }

  /* ---------- Pan & Zoom ---------- */
  function setupPanZoom() {
    const stage = $("canvasStage");
    let dragging = false;
    let lastX = 0;
    let lastY = 0;

    stage.addEventListener("pointerdown", (e) => {
      if (e.target.closest(".layers-bar") || e.target.closest(".room-tooltip")) return;
      dragging = true;
      lastX = e.clientX;
      lastY = e.clientY;
      stage.classList.add("panning");
    });

    window.addEventListener("pointermove", (e) => {
      if (!dragging || !state.currentPlan) return;
      const dx = e.clientX - lastX;
      const dy = e.clientY - lastY;
      lastX = e.clientX;
      lastY = e.clientY;
      const scale = (state.currentPlan.plot.width_ft + 24) / (stage.clientWidth * state.zoom);
      state.panX += dx * scale;
      state.panY += dy * scale;
      renderActiveFloor();
    });

    window.addEventListener("pointerup", () => {
      dragging = false;
      stage.classList.remove("panning");
    });

    stage.addEventListener("wheel", (e) => {
      e.preventDefault();
      const factor = e.deltaY < 0 ? 1.12 : 0.89;
      state.zoom = Math.max(0.5, Math.min(4.5, state.zoom * factor));
      renderActiveFloor();
    }, { passive: false });
  }

  /* ---------- Wire Events ---------- */
  function bindEvents() {
    document.querySelectorAll(".unit-btn").forEach((b) => {
      b.addEventListener("click", () => setDisplayUnit(b.dataset.unit, true));
    });
    document.querySelectorAll(".type-tab").forEach((b) => {
      b.addEventListener("click", () => {
        setBuildingType(b.dataset.type, true);
        generatePlan();
      });
    });
    document.querySelectorAll(".example-chip").forEach((chip) => {
      chip.addEventListener("click", () => applyPrompt(chip.dataset.prompt));
    });
    $("applyPromptBtn").addEventListener("click", () => applyPrompt());

    ["plotWidthInput", "plotLengthInput", "linearUnitSelect", "marlaStandardSelect"].forEach((id) => {
      $(id).addEventListener("input", () => {
        updateLiveAreaStrip();
        renderPresets();
      });
      $(id).addEventListener("change", () => {
        updateLiveAreaStrip();
        renderPresets();
      });
    });

    $("generateBtn").addEventListener("click", generatePlan);
    $("saveProjectBtn").addEventListener("click", saveCurrentPlan);
    $("exportDxfTopBtn").addEventListener("click", downloadDxf);
    $("exportDxfSideBtn").addEventListener("click", downloadDxf);
    $("exportSvgBtn").addEventListener("click", downloadSvg);
    $("printBtn").addEventListener("click", () => window.print());

    $("toggleBlueprintBtn").addEventListener("click", () => {
      state.blueprint = !state.blueprint;
      $("cadPane").classList.toggle("blueprint", state.blueprint);
      $("toggleBlueprintBtn").textContent = state.blueprint ? "Drafting Paper" : "Blueprint Mode";
      renderActiveFloor();
    });

    $("zoomInBtn").addEventListener("click", () => { state.zoom = Math.min(4.5, state.zoom * 1.2); renderActiveFloor(); });
    $("zoomOutBtn").addEventListener("click", () => { state.zoom = Math.max(0.5, state.zoom * 0.82); renderActiveFloor(); });
    $("zoomResetBtn").addEventListener("click", () => { state.zoom = 1; state.panX = 0; state.panY = 0; renderActiveFloor(); });

    document.querySelectorAll(".layer-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        const layer = chip.dataset.layer;
        state.layers[layer] = !state.layers[layer];
        chip.classList.toggle("on", state.layers[layer]);
        renderActiveFloor();
      });
    });

    // Modals
    $("openSavedBtn").addEventListener("click", openSavedModal);
    $("openGuideBtn").addEventListener("click", () => $("guideModal").classList.add("open"));
    $("openInterviewBtn").addEventListener("click", async () => {
      $("interviewModal").classList.add("open");
      await loadNextInterviewQuestion();
    });
    $("interviewResetBtn").addEventListener("click", () => {
      state.interviewAnswers = {};
      loadNextInterviewQuestion();
    });
    $("interviewNextBtn").addEventListener("click", async () => {
      const q = state.interviewQuestion;
      if (!q || q.type === "complete") {
        applyUpdatesToForm(state.interviewAnswers);
        $("interviewModal").classList.remove("open");
        await generatePlan();
        return;
      }
      const field = $("interviewAnswerField");
      if (field) {
        state.interviewAnswers[q.key] = q.type === "number" ? Number(field.value === "" ? 0 : field.value) : field.value;
      }
      await loadNextInterviewQuestion();
    });

    document.querySelectorAll("[data-close]").forEach((btn) => {
      btn.addEventListener("click", () => $(btn.dataset.close).classList.remove("open"));
    });
    document.querySelectorAll(".modal-backdrop").forEach((bd) => {
      bd.addEventListener("click", (e) => {
        if (e.target === bd) bd.classList.remove("open");
      });
    });
  }

  async function init() {
    bindEvents();
    setupPanZoom();
    updateLiveAreaStrip();
    await loadPresets();
    await generatePlan();
  }

  init();
})();
