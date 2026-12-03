/**
 * Intelligent Courier Planning System — Interactive Frontend Controller
 * Communicates with the pure-Python backend API for live algorithm execution.
 */

const state = {
  presets: [],
  activePreset: "classroom_demo",
  datasetLabel: "",
  plan: null,
  activeLegIndex: -1, // -1 means show all legs
  benchmarkData: null,
};

// ---------- DOM Utilities ----------
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

async function apiGet(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`GET ${url} failed (${res.status})`);
  return res.json();
}

async function apiPost(url, payload) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || `POST ${url} failed`);
  return data;
}

function escapeHtml(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

// ---------- Initialization ----------
document.addEventListener("DOMContentLoaded", async () => {
  setupTabs();
  setupControls();
  await loadPreset("classroom_demo");
});

function setupTabs() {
  $$(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.tab;
      $$(".tab-btn").forEach((b) => b.classList.toggle("active", b === btn));
      $$(".tab-panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${target}`));

      if (target === "phase4" && !state.benchmarkData) {
        runBenchmark();
      }
    });
  });
}

function setupControls() {
  $("#preset-select").addEventListener("change", async (e) => {
    await loadPreset(e.target.value);
  });

  $("#btn-run-plan").addEventListener("click", async () => {
    await runCurrentPlan();
  });

  $("#sort-select").addEventListener("change", async () => {
    await runCurrentPlan();
  });

  $("#btn-toggle-generator").addEventListener("click", () => {
    $("#generator-drawer").classList.toggle("hidden");
  });

  $("#btn-generate").addEventListener("click", async () => {
    const payload = {
      num_parcels: Number($("#gen-parcels").value) || 16,
      num_nodes: Number($("#gen-nodes").value) || 10,
      capacity: Number($("#gen-capacity").value) || 28,
      seed: Number($("#gen-seed").value) || 7,
      sort_criteria: $("#sort-select").value,
    };
    const data = await apiPost("/api/generate", payload);
    state.datasetLabel = data.dataset_label;
    state.plan = data.plan;
    state.activeLegIndex = -1;
    $("#capacity-input").value = data.plan.summary.capacity_kg;
    renderAll();
  });

  $("#add-parcel-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!state.plan) return;

    const newParcel = {
      parcel_id: $("#new-pid").value.trim(),
      destination: $("#new-dest").value,
      weight: Number($("#new-weight").value),
      value: Number($("#new-value").value),
      deadline: Number($("#new-deadline").value),
      priority: Number($("#new-priority").value),
      description: $("#new-desc").value.trim() || "Custom Parcel",
    };
    if (!newParcel.parcel_id) return;

    const updatedParcels = [...state.plan.input_parcels, newParcel];
    await solveCustomState(updatedParcels);
    e.target.reset();
    $("#new-pid").value = `P${updatedParcels.length + 1}`;
  });

  $("#btn-prev-leg").addEventListener("click", () => {
    if (!state.plan) return;
    const legs = state.plan.phase3_routing.legs;
    if (!legs.length) return;
    if (state.activeLegIndex <= 0) {
      state.activeLegIndex = legs.length - 1;
    } else {
      state.activeLegIndex -= 1;
    }
    renderGraphSvg();
  });

  $("#btn-next-leg").addEventListener("click", () => {
    if (!state.plan) return;
    const legs = state.plan.phase3_routing.legs;
    if (!legs.length) return;
    state.activeLegIndex = (state.activeLegIndex + 1) % legs.length;
    renderGraphSvg();
  });

  $("#btn-show-full-tour").addEventListener("click", () => {
    state.activeLegIndex = -1;
    renderGraphSvg();
  });

  $("#btn-run-benchmark").addEventListener("click", runBenchmark);
  $("#btn-run-tests").addEventListener("click", runUnitTests);

  $("#btn-print-report").addEventListener("click", () => window.print());
  $("#btn-print-report-2").addEventListener("click", () => window.print());
  $("#btn-download-json").addEventListener("click", downloadJsonTrace);
  $("#btn-download-md").addEventListener("click", downloadMarkdownReport);
}

async function loadPreset(presetId) {
  const data = await apiGet(`/api/presets?id=${encodeURIComponent(presetId)}`);
  state.presets = data.presets;
  state.activePreset = data.active_preset;
  state.datasetLabel = data.dataset_label;
  state.plan = data.plan;
  state.activeLegIndex = -1;

  const select = $("#preset-select");
  if (!select.options.length) {
    select.innerHTML = state.presets
      .map((p) => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.name)} — ${escapeHtml(p.subtitle)}</option>`)
      .join("");
  }
  select.value = state.activePreset;
  $("#capacity-input").value = data.plan.summary.capacity_kg;
  renderAll();
}

async function runCurrentPlan() {
  if (!state.plan) return;
  await solveCustomState(state.plan.input_parcels);
}

async function solveCustomState(parcels) {
  const capacity = Math.max(1, Number($("#capacity-input").value) || 15);
  const sortCriteria = $("#sort-select").value;
  const data = await apiPost("/api/plan", {
    graph: state.plan.graph,
    parcels,
    capacity,
    sort_criteria: sortCriteria,
    dataset_label: state.datasetLabel,
  });
  state.plan = data.plan;
  state.activeLegIndex = -1;
  renderAll();
}

// ---------- Rendering Pipeline ----------
function renderAll() {
  if (!state.plan) return;
  renderKpis();
  renderPhase2();
  renderPhase3();
  renderPhase5();
}

function renderKpis() {
  const s = state.plan.summary;
  $("#kpi-dataset").textContent = state.datasetLabel;
  $("#print-dataset-subtitle").textContent = `Active Dataset: ${state.datasetLabel} | Capacity: ${s.capacity_kg} kg`;
  $("#kpi-packed").textContent = `${s.selected_count} / ${s.total_parcels}`;
  $("#kpi-utilization").textContent = `${s.packed_weight_kg}/${s.capacity_kg} kg (${s.utilization_pct}%)`;
  $("#kpi-value").textContent = `${s.total_utility_value}`;
  $("#kpi-distance").textContent = `${s.total_route_distance} km (${s.unique_stops_visited} stops)`;
  $("#kpi-runtime").textContent = `${s.total_runtime_ms} ms`;
}

// ---------- Phase 2: Merge Sort & 0/1 Knapsack ----------
function renderPhase2() {
  const sort = state.plan.phase2_sorting;
  const pack = state.plan.phase2_packing;
  const selectedIds = new Set(pack.selected_parcels.map((p) => p.parcel_id));

  // Populate destination dropdown in Add Parcel form
  const destSelect = $("#new-dest");
  const points = state.plan.graph.points.filter((pt) => !pt.is_depot);
  destSelect.innerHTML = points
    .map((pt) => `<option value="${escapeHtml(pt.node_id)}">${escapeHtml(pt.node_id)} (${escapeHtml(pt.label)})</option>`)
    .join("");
  if (!$("#new-pid").value) {
    $("#new-pid").value = `P${state.plan.input_parcels.length + 1}`;
  }

  $("#sort-telemetry").innerHTML = `
    <span class="stat-chip">Policy: <strong>${escapeHtml(sort.criteria)}</strong></span>
    <span class="stat-chip">Comparisons: <strong>${sort.comparisons}</strong></span>
    <span class="stat-chip">Merges: <strong>${sort.merge_operations}</strong></span>
    <span class="stat-chip">Time: <strong>${sort.runtime_ms} ms</strong></span>
  `;

  $("#pack-telemetry").innerHTML = `
    <span class="stat-chip">Capacity W: <strong>${pack.capacity} kg</strong></span>
    <span class="stat-chip">Weight: <strong>${pack.total_weight} kg</strong></span>
    <span class="stat-chip">Optimal Value: <strong>${pack.total_value}</strong></span>
    <span class="stat-chip">Time: <strong>${pack.runtime_ms} ms</strong></span>
  `;

  // Sorted Parcels Table
  const tbody = $("#sorted-parcels-table tbody");
  tbody.innerHTML = sort.sorted_parcels
    .map((p, idx) => {
      const isSelected = selectedIds.has(p.parcel_id);
      const badge = isSelected
        ? `<span class="badge-inc">PACKED</span>`
        : `<span class="badge-skip">EXCLUDED</span>`;
      return `
        <tr>
          <td>#${idx + 1}</td>
          <td><strong>${escapeHtml(p.parcel_id)}</strong><br><small class="muted">${escapeHtml(p.description || "")}</small></td>
          <td><code>${escapeHtml(p.destination)}</code></td>
          <td>${p.weight} kg</td>
          <td>${p.value}</td>
          <td>${p.deadline} hr</td>
          <td>P${p.priority}</td>
          <td>${badge}</td>
          <td class="no-print"><button class="btn-danger-sm" data-remove="${escapeHtml(p.parcel_id)}">Remove</button></td>
        </tr>
      `;
    })
    .join("");

  tbody.querySelectorAll("button[data-remove]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const targetId = btn.dataset.remove;
      const filtered = state.plan.input_parcels.filter((p) => p.parcel_id !== targetId);
      if (filtered.length === 0) return;
      await solveCustomState(filtered);
    });
  });

  // Packing Summary
  const packedNames = pack.selected_parcels.map((p) => p.parcel_id).join(", ") || "None";
  const excludedNames = pack.excluded_parcels.map((p) => p.parcel_id).join(", ") || "None";
  $("#packing-summary-box").innerHTML = `
    <div><span class="muted">Selected (${pack.selected_parcels.length}):</span> <strong>${escapeHtml(packedNames)}</strong></div>
    <div><span class="muted">Excluded (${pack.excluded_parcels.length}):</span> ${escapeHtml(excludedNames)}</div>
    <div><span class="muted">Utilization:</span> <strong class="accent-emerald">${pack.utilization_pct}%</strong></div>
  `;

  // Backtrack table
  const btBody = $("#backtrack-table tbody");
  if (pack.backtrack_steps && pack.backtrack_steps.length) {
    btBody.innerHTML = pack.backtrack_steps
      .map(
        (step) => `
      <tr>
        <td>${step.row}</td>
        <td>${step.col}</td>
        <td><strong>${escapeHtml(step.parcel_id)}</strong></td>
        <td>${
          step.decision === "INCLUDE"
            ? `<span class="badge-inc">INCLUDE</span>`
            : `<span class="badge-skip">SKIP</span>`
        }</td>
        <td>${step.dp_value}</td>
        <td>${step.remaining_capacity} kg</td>
      </tr>
    `
      )
      .join("");
  } else {
    btBody.innerHTML = `<tr><td colspan="6" class="muted">Compact O(W) DP mode used for large input size.</td></tr>`;
  }

  renderDpTable(sort.sorted_parcels, pack);
}

function renderDpTable(sortedParcels, pack) {
  const container = $("#dp-table-container");
  const note = $("#dp-table-note");

  if (!pack.dp_table) {
    note.textContent = pack.dp_table_truncated
      ? `2D DP matrix (${sortedParcels.length + 1} x ${pack.capacity + 1}) omitted from interactive grid because it exceeds 15,000 cells; compact O(W) backtracking was executed in Python.`
      : "No DP table available for this configuration.";
    container.innerHTML = "";
    return;
  }

  note.textContent = `Showing full bottom-up DP matrix (${pack.dp_table.length} rows x ${pack.capacity + 1} capacity columns). Optimal value dp[${sortedParcels.length}][${pack.capacity}] = ${pack.total_value}.`;

  // Index backtrack cells for visual highlight
  const cellClasses = new Map();
  (pack.backtrack_steps || []).forEach((st) => {
    cellClasses.set(`${st.row},${st.col}`, st.decision === "INCLUDE" ? "dp-cell-inc" : "dp-cell-skip");
  });
  cellClasses.set(`${sortedParcels.length},${pack.capacity}`, "dp-cell-opt");

  let html = `<table class="dp-matrix"><thead><tr><th>i \\ w</th>`;
  for (let w = 0; w <= pack.capacity; w++) {
    html += `<th>${w}</th>`;
  }
  html += `</tr></thead><tbody>`;

  pack.dp_table.forEach((row, i) => {
    const label =
      i === 0
        ? "0 (∅)"
        : `${i}: ${escapeHtml(sortedParcels[i - 1].parcel_id)} (w=${sortedParcels[i - 1].weight}, v=${sortedParcels[i - 1].value})`;
    html += `<tr><td class="row-hdr">${label}</td>`;
    row.forEach((val, w) => {
      const cls = cellClasses.get(`${i},${w}`) || "";
      html += `<td class="${cls}" title="dp[${i}][${w}] = ${val}">${val}</td>`;
    });
    html += `</tr>`;
  });

  html += `</tbody></table>`;
  container.innerHTML = html;
}

// ---------- Phase 3: Graph, Dijkstra & Nearest-Neighbor TSP ----------
function renderPhase3() {
  const route = state.plan.phase3_routing;
  const graph = state.plan.graph;

  $("#tour-banner").innerHTML = `
    <strong>TSP Tour Sequence:</strong> ${route.tour_sequence.map(escapeHtml).join(" → ")}
    &nbsp;|&nbsp; <strong>Total Length:</strong> ${route.total_distance} km
    &nbsp;|&nbsp; <strong>Dijkstra:</strong> ${route.dijkstra_runtime_ms} ms
    &nbsp;|&nbsp; <strong>NN-TSP:</strong> ${route.tsp_runtime_ms} ms
  `;

  renderGraphSvg();

  // TSP Legs Table
  $("#tsp-legs-table tbody").innerHTML = route.legs
    .map(
      (leg) => `
    <tr>
      <td>Leg ${leg.step}</td>
      <td><code>${escapeHtml(leg.from_stop)}</code> → <code>${escapeHtml(leg.to_stop)}</code></td>
      <td>${leg.shortest_path_nodes.map((n) => `<code>${escapeHtml(n)}</code>`).join(" → ")}</td>
      <td><strong>${leg.distance} km</strong></td>
    </tr>
  `
    )
    .join("");

  // Dijkstra From Depot Table
  const dijkRows = Object.entries(route.dijkstra_from_depot).map(([nodeId, info]) => {
    const distTxt = info.reachable ? `${info.distance} km` : "∞ (Unreachable)";
    const predTxt = info.predecessor ? `<code>${escapeHtml(info.predecessor)}</code>` : "—";
    const pathTxt = info.path.length
      ? info.path.map((n) => `<code>${escapeHtml(n)}</code>`).join(" → ")
      : "—";
    return `
      <tr>
        <td><strong>${escapeHtml(nodeId)}</strong></td>
        <td>${distTxt}</td>
        <td>${predTxt}</td>
        <td>${pathTxt}</td>
      </tr>
    `;
  });
  $("#dijkstra-table tbody").innerHTML = dijkRows.join("");

  // Pairwise Shortest-Path Matrix
  const matrixNodes = Object.keys(route.pairwise_matrix);
  let mHtml = `<table class="data-table"><thead><tr><th>From \\ To</th>`;
  matrixNodes.forEach((n) => {
    mHtml += `<th>${escapeHtml(n)}</th>`;
  });
  mHtml += `</tr></thead><tbody>`;
  matrixNodes.forEach((u) => {
    mHtml += `<tr><td><strong>${escapeHtml(u)}</strong></td>`;
    matrixNodes.forEach((v) => {
      const val = route.pairwise_matrix[u][v];
      mHtml += `<td>${val < 0 ? "∞" : val}</td>`;
    });
    mHtml += `</tr>`;
  });
  mHtml += `</tbody></table>`;
  $("#pairwise-matrix-container").innerHTML = mHtml;

  // Adjacency List View
  $("#adjacency-container").innerHTML = Object.entries(graph.adjacency)
    .map(([node, nbrs]) => {
      const items = nbrs.map((n) => `${escapeHtml(n.neighbor)} (${n.distance} km)`).join(", ");
      return `<div class="adj-card"><strong>${escapeHtml(node)}</strong>${items || "No outgoing edges"}</div>`;
    })
    .join("");
}

function renderGraphSvg() {
  const svg = $("#city-graph-svg");
  const graph = state.plan.graph;
  const route = state.plan.phase3_routing;
  const pointMap = new Map(graph.points.map((p) => [p.node_id, p]));

  // Determine which undirected road edges are traversed in active legs
  const activeDirectedPairs = new Set();
  const legsToHighlight =
    state.activeLegIndex >= 0 && route.legs[state.activeLegIndex]
      ? [route.legs[state.activeLegIndex]]
      : route.legs;

  $("#leg-indicator").textContent =
    state.activeLegIndex >= 0 && route.legs[state.activeLegIndex]
      ? `Leg ${state.activeLegIndex + 1} / ${route.legs.length}: ${route.legs[state.activeLegIndex].from_stop} → ${route.legs[state.activeLegIndex].to_stop}`
      : `Full Tour (${route.legs.length} legs)`;

  legsToHighlight.forEach((leg) => {
    const nodes = leg.shortest_path_nodes;
    for (let i = 0; i < nodes.length - 1; i++) {
      activeDirectedPairs.add(`${nodes[i]}->${nodes[i + 1]}`);
    }
  });

  // Build visit order map for stops
  const visitOrder = new Map();
  route.tour_sequence.forEach((nodeId, idx) => {
    if (idx > 0 && idx < route.tour_sequence.length - 1 && !visitOrder.has(nodeId)) {
      visitOrder.set(nodeId, idx);
    }
  });

  let svgParts = [
    `<defs>
      <marker id="arrow-cyan" viewBox="0 0 10 10" refX="21" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#22d3ee" />
      </marker>
    </defs>`,
  ];

  // Base road network edges
  graph.edges.forEach((edge) => {
    const p1 = pointMap.get(edge.source);
    const p2 = pointMap.get(edge.target);
    if (!p1 || !p2) return;
    const mx = (p1.x + p2.x) / 2;
    const my = (p1.y + p2.y) / 2;

    svgParts.push(`
      <line x1="${p1.x}" y1="${p1.y}" x2="${p2.x}" y2="${p2.y}" stroke="#28354d" stroke-width="2.5" />
      <rect x="${mx - 14}" y="${my - 9}" width="28" height="17" rx="4" fill="#0d131f" stroke="#253047" />
      <text x="${mx}" y="${my + 3}" text-anchor="middle" fill="#93a3bd" font-size="10.5" font-family="monospace">${edge.distance}</text>
    `);
  });

  // Highlighted Dijkstra/TSP segments
  legsToHighlight.forEach((leg) => {
    const pathNodes = leg.shortest_path_nodes;
    for (let i = 0; i < pathNodes.length - 1; i++) {
      const p1 = pointMap.get(pathNodes[i]);
      const p2 = pointMap.get(pathNodes[i + 1]);
      if (!p1 || !p2) continue;
      svgParts.push(`
        <line x1="${p1.x}" y1="${p1.y}" x2="${p2.x}" y2="${p2.y}"
          stroke="#22d3ee" stroke-width="4" stroke-opacity="0.88"
          marker-end="url(#arrow-cyan)" />
      `);
    }
  });

  // Delivery points
  const selectedStops = new Set(route.stops_to_visit);
  graph.points.forEach((pt) => {
    const isDepot = pt.is_depot || pt.node_id === route.depot_id;
    const isStop = selectedStops.has(pt.node_id);
    const fill = isDepot ? "#10b981" : isStop ? "#3b82f6" : "#1e293b";
    const stroke = isDepot ? "#6ee7b7" : isStop ? "#93c5fd" : "#475569";
    const r = isDepot ? 17 : isStop ? 14 : 11;
    const orderNum = visitOrder.get(pt.node_id);

    svgParts.push(`
      <g>
        <circle cx="${pt.x}" cy="${pt.y}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="2.5" />
        <text x="${pt.x}" y="${pt.y + 4}" text-anchor="middle" fill="#ffffff" font-size="10.5" font-weight="700">${escapeHtml(pt.node_id)}</text>
        <text x="${pt.x}" y="${pt.y + r + 14}" text-anchor="middle" fill="#cbd5e1" font-size="11">${escapeHtml(pt.label)}</text>
        ${
          orderNum
            ? `<circle cx="${pt.x + 12}" cy="${pt.y - 12}" r="9" fill="#f59e0b" />
               <text x="${pt.x + 12}" y="${pt.y - 8.5}" text-anchor="middle" fill="#090d15" font-size="10" font-weight="800">#${orderNum}</text>`
            : ""
        }
      </g>
    `);
  });

  svg.innerHTML = svgParts.join("");
}

// ---------- Phase 4: Benchmarks & Unit Tests ----------
async function runBenchmark() {
  const statusEl = $("#benchmark-status");
  statusEl.textContent = "Running multi-size Python scaling benchmark (N = 10, 25, 50, 100, 200, 350)...";
  const data = await apiPost("/api/benchmark", {
    sizes: [10, 25, 50, 100, 200, 350],
    seed: 101,
  });
  state.benchmarkData = data;
  statusEl.textContent = "Benchmark complete — live Python timings plotted below.";
  renderBenchmarkResults(data);
}

function renderBenchmarkResults(data) {
  const rows = data.benchmarks;
  $("#benchmark-table tbody").innerHTML = rows
    .map(
      (r) => `
    <tr>
      <td><strong>${r.num_parcels}</strong></td>
      <td>${r.num_nodes}</td>
      <td>${r.capacity} kg</td>
      <td>${r.selected_parcels}</td>
      <td>${r.merge_sort_ms}</td>
      <td>${r.knapsack_dp_ms}</td>
      <td>${r.dijkstra_ms}</td>
      <td>${r.tsp_ms}</td>
      <td><strong>${r.total_ms}</strong></td>
    </tr>
  `
    )
    .join("");

  $("#optimization-cards").innerHTML = data.optimizations
    .map(
      (opt) => `
    <div class="opt-item">
      <strong>${escapeHtml(opt.component)}</strong>
      <p><b>Bottleneck:</b> ${escapeHtml(opt.bottleneck)}</p>
      <p><b>Optimization:</b> ${escapeHtml(opt.improvement)}</p>
    </div>
  `
    )
    .join("");

  drawScalingLineChart(rows);
  drawStageBarChart(rows[rows.length - 1]);
}

function drawScalingLineChart(rows) {
  const canvas = $("#scaling-line-chart");
  const ctx = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;
  ctx.clearRect(0, 0, W, H);

  const pad = { top: 24, right: 20, bottom: 42, left: 54 };
  const plotW = W - pad.left - pad.right;
  const plotH = H - pad.top - pad.bottom;

  const maxY = Math.max(...rows.map((r) => r.total_ms), 1) * 1.15;
  const maxX = Math.max(...rows.map((r) => r.num_parcels), 1);

  // Grid & Axes
  ctx.strokeStyle = "#253047";
  ctx.lineWidth = 1;
  ctx.font = "11px monospace";
  ctx.fillStyle = "#93a3bd";

  for (let i = 0; i <= 4; i++) {
    const y = pad.top + (plotH * i) / 4;
    const val = ((maxY * (4 - i)) / 4).toFixed(1);
    ctx.beginPath();
    ctx.moveTo(pad.left, y);
    ctx.lineTo(W - pad.right, y);
    ctx.stroke();
    ctx.fillText(val, 6, y + 4);
  }

  rows.forEach((r) => {
    const x = pad.left + (r.num_parcels / maxX) * plotW;
    ctx.fillText(String(r.num_parcels), x - 8, H - 18);
  });
  ctx.fillText("Input Parcels (N)", W / 2 - 50, H - 4);

  const series = [
    { key: "total_ms", label: "Total", color: "#22d3ee" },
    { key: "knapsack_dp_ms", label: "Knapsack DP", color: "#10b981" },
    { key: "dijkstra_ms", label: "Dijkstra", color: "#818cf8" },
    { key: "merge_sort_ms", label: "Merge Sort", color: "#f59e0b" },
  ];

  series.forEach((s, idx) => {
    ctx.strokeStyle = s.color;
    ctx.fillStyle = s.color;
    ctx.lineWidth = 2.4;
    ctx.beginPath();
    rows.forEach((r, i) => {
      const x = pad.left + (r.num_parcels / maxX) * plotW;
      const y = pad.top + plotH - (r[s.key] / maxY) * plotH;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();

    rows.forEach((r) => {
      const x = pad.left + (r.num_parcels / maxX) * plotW;
      const y = pad.top + plotH - (r[s.key] / maxY) * plotH;
      ctx.beginPath();
      ctx.arc(x, y, 3.2, 0, Math.PI * 2);
      ctx.fill();
    });

    // Legend
    const lx = pad.left + idx * 115;
    ctx.fillRect(lx, 8, 10, 10);
    ctx.fillStyle = "#e6edf7";
    ctx.fillText(s.label, lx + 14, 17);
  });
}

function drawStageBarChart(latestRow) {
  const canvas = $("#stage-bar-chart");
  const ctx = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;
  ctx.clearRect(0, 0, W, H);

  if (!latestRow) return;
  const items = [
    { label: "Merge Sort", value: latestRow.merge_sort_ms, color: "#f59e0b" },
    { label: "Knapsack DP", value: latestRow.knapsack_dp_ms, color: "#10b981" },
    { label: "Dijkstra", value: latestRow.dijkstra_ms, color: "#818cf8" },
    { label: "NN-TSP", value: latestRow.tsp_ms, color: "#22d3ee" },
  ];

  const pad = { top: 28, right: 20, bottom: 42, left: 54 };
  const plotW = W - pad.left - pad.right;
  const plotH = H - pad.top - pad.bottom;
  const maxY = Math.max(...items.map((i) => i.value), 0.1) * 1.2;

  ctx.font = "11.5px monospace";
  ctx.strokeStyle = "#253047";
  ctx.fillStyle = "#93a3bd";
  ctx.fillText(`N=${latestRow.num_parcels}, V=${latestRow.num_nodes}, W=${latestRow.capacity}`, pad.left, 16);

  const barWidth = Math.min(72, plotW / items.length - 24);
  items.forEach((item, idx) => {
    const x = pad.left + idx * (plotW / items.length) + 22;
    const barH = (item.value / maxY) * plotH;
    const y = pad.top + plotH - barH;

    ctx.fillStyle = item.color;
    ctx.fillRect(x, y, barWidth, barH);

    ctx.fillStyle = "#e6edf7";
    ctx.fillText(`${item.value.toFixed(2)}ms`, x, Math.max(pad.top + 10, y - 6));
    ctx.fillStyle = "#93a3bd";
    ctx.fillText(item.label, x - 4, H - 18);
  });
}

async function runUnitTests() {
  const badge = $("#unit-test-badge");
  const out = $("#unit-test-output");
  badge.textContent = "Executing Python unittest suite...";
  badge.className = "test-status";

  const report = await apiPost("/api/tests", {});
  badge.textContent = report.was_successful
    ? `ALL ${report.tests_run} PYTHON UNIT TESTS PASSED (0 failures, 0 errors)`
    : `TESTS COMPLETED WITH FAILURES (${report.failures} failures, ${report.errors} errors)`;
  badge.className = report.was_successful ? "test-status pass" : "test-status";
  out.textContent = report.output;
}

// ---------- Phase 5: Narrative Explanation & Export ----------
function renderPhase5() {
  const s = state.plan.summary;
  const sort = state.plan.phase2_sorting;
  const pack = state.plan.phase2_packing;
  const route = state.plan.phase3_routing;

  const packedIds = pack.selected_parcels.map((p) => p.parcel_id).join(", ") || "None";
  const excludedIds = pack.excluded_parcels.map((p) => p.parcel_id).join(", ") || "None";
  const tourStr = route.tour_sequence.join(" → ");

  $("#narrative-report").innerHTML = `
    <p>
      For dataset <strong>${escapeHtml(state.datasetLabel)}</strong> with vehicle capacity <strong>W = ${s.capacity_kg} kg</strong>,
      the Intelligent Courier Planning pipeline processed <strong>${s.total_parcels}</strong> candidate parcels across
      <strong>${state.plan.graph.points.length}</strong> delivery points in <strong>${s.total_runtime_ms} ms</strong>.
    </p>
    <h4>1. Package Prioritization (Merge Sort)</h4>
    <p>
      All ${s.total_parcels} parcels were ordered using stable recursive <strong>Merge Sort</strong> under the
      <code>${escapeHtml(sort.criteria)}</code> policy, completing in <strong>${sort.runtime_ms} ms</strong> using
      <strong>${sort.comparisons}</strong> comparisons and <strong>${sort.merge_operations}</strong> merge operations.
    </p>
    <h4>2. Optimal Box Filling (0/1 Knapsack Dynamic Programming)</h4>
    <p>
      Bottom-up 0/1 Knapsack DP evaluated all subset combinations up to capacity ${pack.capacity} kg in
      <strong>${pack.runtime_ms} ms</strong>. It selected <strong>${s.selected_count} parcels</strong>
      (<code>${escapeHtml(packedIds)}</code>) weighing <strong>${pack.total_weight} kg</strong>
      (<strong>${pack.utilization_pct}%</strong> capacity utilization) for a globally optimal utility score of
      <strong>${pack.total_value}</strong>. Excluded parcels: <code>${escapeHtml(excludedIds)}</code>.
    </p>
    <h4>3. Shortest Paths &amp; Delivery Route (Dijkstra + Nearest-Neighbor TSP)</h4>
    <p>
      Dijkstra's algorithm computed exact shortest paths across the road graph in <strong>${route.dijkstra_runtime_ms} ms</strong>.
      Nearest-Neighbor TSP approximation then sequenced the ${s.unique_stops_visited} required delivery stops into the closed tour
      <code>${escapeHtml(tourStr)}</code> with a total distance of <strong>${route.total_distance} km</strong>
      in <strong>${route.tsp_runtime_ms} ms</strong>.
    </p>
  `;

  const lines = [
    `=== INTELLIGENT COURIER PLANNING SYSTEM — EXECUTION TRACE ===`,
    `Dataset       : ${state.datasetLabel}`,
    `Capacity      : ${s.capacity_kg} kg | Sort Policy: ${sort.criteria}`,
    `Total Runtime : ${s.total_runtime_ms} ms`,
    ``,
    `[PHASE 2A] MERGE SORT (${sort.comparisons} comparisons, ${sort.merge_operations} merges, ${sort.runtime_ms} ms)`,
    ...sort.sorted_parcels.map(
      (p, i) =>
        `  #${String(i + 1).padStart(2, "0")} ${p.parcel_id.padEnd(5)} -> ${p.destination.padEnd(6)} | wt=${String(p.weight).padStart(2)}kg | val=${String(p.value).padStart(3)} | dl=${p.deadline}h | prio=P${p.priority}`
    ),
    ``,
    `[PHASE 2B] 0/1 KNAPSACK DP (Optimal Value=${pack.total_value}, Weight=${pack.total_weight}/${pack.capacity}kg, ${pack.runtime_ms} ms)`,
    `  Selected : [${packedIds}]`,
    `  Excluded : [${excludedIds}]`,
    ``,
    `[PHASE 3] DIJKSTRA (${route.dijkstra_runtime_ms} ms) + NEAREST-NEIGHBOR TSP (${route.tsp_runtime_ms} ms)`,
    `  Tour     : ${tourStr}`,
    `  Distance : ${route.total_distance} km`,
    ...route.legs.map(
      (leg) =>
        `  Leg ${leg.step}: ${leg.from_stop} -> ${leg.to_stop} (${leg.distance} km) via [${leg.shortest_path_nodes.join(" -> ")}]`
    ),
  ];

  $("#execution-trace").textContent = lines.join("\n");
}

function downloadJsonTrace() {
  if (!state.plan) return;
  const blob = new Blob([JSON.stringify(state.plan, null, 2)], { type: "application/json" });
  triggerDownload(blob, "courier_plan_trace.json");
}

function downloadMarkdownReport() {
  if (!state.plan) return;
  const s = state.plan.summary;
  const route = state.plan.phase3_routing;
  const md = [
    `# Intelligent Courier Planning System — Execution Report`,
    `- **Student:** Tarun (2501060239)`,
    `- **Dataset:** ${state.datasetLabel}`,
    `- **Capacity:** ${s.capacity_kg} kg`,
    `- **Packed Parcels:** ${s.selected_count}/${s.total_parcels} (${s.packed_weight_kg} kg, ${s.utilization_pct}%)`,
    `- **Optimal Utility Value:** ${s.total_utility_value}`,
    `- **TSP Route:** ${route.tour_sequence.join(" -> ")}`,
    `- **Total Distance:** ${route.total_distance} km`,
    `- **Pipeline Runtime:** ${s.total_runtime_ms} ms`,
    ``,
    `## Execution Trace`,
    "```text",
    $("#execution-trace").textContent,
    "```",
  ].join("\n");
  const blob = new Blob([md], { type: "text/markdown" });
  triggerDownload(blob, "courier_capstone_report.md");
}

function triggerDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
