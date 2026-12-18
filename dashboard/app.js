const AGES = ["[0-10)", "[10-20)", "[20-30)", "[30-40)", "[40-50)", "[50-60)", "[60-70)", "[70-80)", "[80-90)", "[90-100)"];
const STAYS = ["1-3 days", "4-6 days", "7-14 days"];
const state = { age: "All", stay: "All", prior: "All", med: "All", cross: null, search: "", sortKey: "encounter_id", sortDir: 1 };
let rows = [];
let insights = {};

function theme() {
  const saved = localStorage.getItem("hospital-theme") || "light";
  document.documentElement.setAttribute("data-theme", saved);
  const button = document.getElementById("theme");
  if (button) button.textContent = saved === "dark" ? "Light mode" : "Dark mode";
}
function fillSelect(id, values) {
  const el = document.getElementById(id);
  if (!el) return;
  el.innerHTML = ["All", ...values].map((value) => `<option>${value}</option>`).join("");
}
function filtered() {
  return rows.filter((row) => {
    if (state.age !== "All" && row.age !== state.age) return false;
    if (state.stay !== "All" && row.stay_band !== state.stay) return false;
    if (state.prior !== "All" && row.prior_inpatient !== state.prior) return false;
    if (state.med !== "All" && row.diabetesMed !== state.med) return false;
    if (state.cross && String(row[state.cross.field]) !== String(state.cross.value)) return false;
    if (state.search && !`${row.age} ${row.gender} ${row.race}`.toLowerCase().includes(state.search)) return false;
    return true;
  });
}
function rate(list) { return list.length ? list.reduce((sum, row) => sum + row.early_readmit, 0) / list.length : 0; }
function pct(value) { return `${(value * 100).toFixed(1)}%`; }
function renderKpis(list) {
  const host = document.getElementById("kpis");
  if (!host) return;
  const early = list.reduce((sum, row) => sum + row.early_readmit, 0);
  const prior = list.filter((row) => row.prior_inpatient === "prior inpatient");
  const none = list.filter((row) => row.prior_inpatient === "no prior inpatient");
  const gap = rate(prior) - rate(none);
  const sign = gap >= 0 ? "+" : "";
  const items = [
    ["Encounters", list.length.toLocaleString(), { text: "1999–2008 collection, no encounter date", down: false }],
    ["Early readmissions", early.toLocaleString(), { text: "Readmitted in under 30 days", down: false }],
    ["Early readmission rate", pct(rate(list)), { text: `7–14 day stays ${pct(rate(list.filter((row) => row.stay_band === "7-14 days")))}`, down: false }],
    ["Prior inpatient gap", `${sign}${(gap * 100).toFixed(1)} pts`, { text: `Prior ${pct(rate(prior))} · none ${pct(rate(none))}`, down: gap > 0 }],
  ];
  host.innerHTML = items.map(([label, value, delta]) => `<article class="card kpi"><div class="label">${label}</div><div class="value">${value}</div><div class="delta ${delta.down ? "down" : ""}">${delta.text}</div></article>`).join("");
}
function group(list, field, order) {
  const keys = order || [...new Set(list.map((row) => row[field]))];
  return keys.map((key) => {
    const slice = list.filter((row) => String(row[field]) === String(key));
    return { key, n: slice.length, rate: rate(slice) };
  });
}
function plot(id, data, layout) {
  const node = document.getElementById(id);
  if (!node || !window.Plotly) return;
  const dark = document.documentElement.getAttribute("data-theme") === "dark";
  Plotly.react(node, data, { paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)", font: { color: dark ? "#e8eef5" : "#122033", family: "Segoe UI" }, margin: { t: 36, r: 16, b: 80, l: 48 }, ...layout }, { displayModeBar: false, responsive: true });
  if (!node.dataset.bound) {
    node.dataset.bound = "1";
    node.on("plotly_click", (event) => {
      const point = event.points && event.points[0];
      if (!point || !node.dataset.field) return;
      const value = node.dataset.axis === "x" ? point.x : point.y;
      if (state.cross && state.cross.field === node.dataset.field && String(state.cross.value) === String(value)) state.cross = null;
      else state.cross = { field: node.dataset.field, value };
      render();
    });
  }
}
function bar(id, list, field, title, color, order) {
  const node = document.getElementById(id);
  if (!node) return;
  const grouped = group(list, field, order);
  node.dataset.field = field;
  node.dataset.axis = "x";
  plot(id, [{ type: "bar", x: grouped.map((item) => item.key), y: grouped.map((item) => item.rate), marker: { color }, customdata: grouped.map((item) => item.n), hovertemplate: "%{x}<br>Early readmission %{y:.1%}<br>Encounters %{customdata}<extra></extra>" }], { title, yaxis: { tickformat: ".0%" } });
}
function renderCharts(list) {
  bar("ageChart", list, "age", "Early readmission by age", "#12355B", AGES);
  bar("stayChart", list, "stay_band", "Early readmission by length of stay", "#C4493A", STAYS);
  bar("priorChart", list, "prior_inpatient", "Early readmission by prior inpatient care", "#0F6E56");
  bar("genderChart", list, "gender", "Early readmission by gender", "#12355B");
  bar("raceChart", list, "race", "Early readmission by race", "#1D4E89");
}
function renderInsights() {
  const host = document.getElementById("insights");
  if (!host) return;
  host.innerHTML = `<h2>Key insights</h2>
    <p>${insights.early.toLocaleString()} of ${insights.rows.toLocaleString()} encounters were readmitted within 30 days. The rate is ${pct(insights.early_rate)} across ${insights.patients.toLocaleString()} patients.</p>
    <p>Encounters with a prior inpatient visit were readmitted early at ${pct(insights.prior_rate)}. Encounters with no prior inpatient visit were readmitted early at ${pct(insights.none_rate)}.</p>
    <p>Stays of 7 to 14 days were readmitted early at ${pct(insights.long_rate)}. Stays of 1 to 3 days were readmitted early at ${pct(insights.short_rate)}. The 20–30 age band was the highest at 14.2%. The 80–90 band was ${pct(insights.older_rate)}.</p>
    <p>The file has no encounter date, so a year-over-year change cannot be calculated. A logistic model reached a holdout ROC-AUC of ${insights.model_auc.toFixed(2)}.</p>`;
}
function renderTable(list) {
  const body = document.getElementById("rows");
  if (!body) return;
  const sorted = [...list].sort((a, b) => (a[state.sortKey] < b[state.sortKey] ? -1 : 1) * state.sortDir);
  const page = sorted.slice(0, 250);
  body.innerHTML = page.map((row) => `<tr><td>${row.encounter_id}</td><td>${row.age}</td><td>${row.gender}</td><td>${row.race}</td><td>${row.time_in_hospital}</td><td>${row.number_inpatient}</td><td>${row.diabetesMed}</td><td>${row.readmitted}</td></tr>`).join("");
  const count = document.getElementById("count");
  if (count) count.textContent = `${list.length.toLocaleString()} encounters. Showing the first ${page.length}.`;
}
function exportCsv() {
  const list = filtered();
  const header = ["encounter_id", "age", "gender", "race", "time_in_hospital", "number_inpatient", "diabetesMed", "readmitted"];
  const blob = new Blob([[header.join(",")].concat(list.map((row) => header.map((key) => row[key]).join(","))).join("\n")], { type: "text/csv" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "filtered-encounters.csv";
  link.click();
}
function render() {
  const list = filtered();
  const chip = document.getElementById("chip");
  if (chip) {
    if (state.cross) { chip.hidden = false; chip.textContent = `Filtered by ${state.cross.value}. Click it again to clear.`; chip.onclick = () => { state.cross = null; render(); }; }
    else chip.hidden = true;
  }
  renderKpis(list); renderCharts(list); renderInsights(); renderTable(list);
}
function bind() {
  [["age", "age"], ["stay", "stay"], ["prior", "prior"], ["med", "med"]].forEach(([id, key]) => {
    const el = document.getElementById(id);
    if (el) el.addEventListener("change", () => { state[key] = el.value; render(); });
  });
  const search = document.getElementById("search");
  if (search) search.addEventListener("input", () => { state.search = search.value.trim().toLowerCase(); render(); });
  const exportButton = document.getElementById("export");
  if (exportButton) exportButton.addEventListener("click", exportCsv);
  document.querySelectorAll("th[data-key]").forEach((th) => th.addEventListener("click", () => {
    if (state.sortKey === th.dataset.key) state.sortDir *= -1; else { state.sortKey = th.dataset.key; state.sortDir = 1; }
    render();
  }));
  const themeButton = document.getElementById("theme");
  if (themeButton) themeButton.addEventListener("click", () => {
    localStorage.setItem("hospital-theme", document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark");
    theme(); render();
  });
}
async function boot() {
  theme();
  const payload = await (await fetch("data/encounters.json")).json();
  rows = payload.rows; insights = payload.insights;
  fillSelect("age", AGES);
  fillSelect("stay", STAYS);
  fillSelect("prior", ["prior inpatient", "no prior inpatient"]);
  fillSelect("med", ["Yes", "No"]);
  bind();
  document.getElementById("loading").hidden = true;
  document.getElementById("app").hidden = false;
  render();
}
boot();
