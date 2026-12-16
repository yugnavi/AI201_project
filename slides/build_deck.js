// Builds slides/AI201_SuperElNino.pptx (10 main slides + 4 backups) from the numbers in paper/main.tex.
// Run:  NODE_PATH=<dir with node_modules/pptxgenjs> node slides/build_deck.js
const path = require("path");
const pptxgen = require("pptxgenjs");
const SKILL = process.env.PPTX_SKILL_DIR;
const { applyTheme } = require(path.join(SKILL, "scripts", "apply_theme.js"));

const OUT = path.join(__dirname, "AI201_SuperElNino.pptx");
const IMG = (f) => path.join(__dirname, "img", f);

const THEME = {
  name: "El Nino Drought",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2A33", lt1: "FFFFFF", dk2: "0F3B4C", lt2: "EAF0F2",
    accent1: "C8553D", accent2: "1C7293", accent3: "6BA3B5", accent4: "E0A458",
    accent5: "52646E", accent6: "3D7A5F", hlink: "1C7293", folHlink: "52646E",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "TUYOT: Zero-Shot Foundation Models for Super El Niño Drought Early Warning in the Philippines";
pres.author = "Guy Ivan Ocon";
const C = pres.SchemeColor;

const FOOT = "AI 201  |  Super El Niño drought early warning";
const W = 10, M = 0.5;

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: HEX.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.3, w: 5.7, h: 1.9, fontSize: 36, bold: true, color: C.background1, align: "left", valign: "top", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 3.3, w: 5.7, h: 0.9, fontSize: 16, color: C.background2, align: "left", valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: "FFFFFF" },
  slideNumber: { x: 9.0, y: 5.25, w: 0.5, h: 0.25, fontSize: 10, color: C.text2, align: "right" },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.3, w: 9.0, h: 0.65, fontSize: 34, bold: true, color: C.text2, align: "left", valign: "middle", margin: 0 }, text: "" } },
    { text: { text: FOOT, options: { x: M, y: 5.25, w: 6, h: 0.25, fontSize: 10, color: C.accent5, margin: 0 } } },
  ],
});
pres.defineSlideMaster({
  title: "CLOSE_DARK",
  background: { color: HEX.dk2 },
  slideNumber: { x: 9.0, y: 5.25, w: 0.5, h: 0.25, fontSize: 10, color: C.background2, align: "right" },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.3, w: 9.0, h: 0.65, fontSize: 34, bold: true, color: C.background1, align: "left", valign: "middle", margin: 0 }, text: "" } },
    { text: { text: FOOT, options: { x: M, y: 5.25, w: 6, h: 0.25, fontSize: 10, color: C.background2, margin: 0 } } },
  ],
});

// ---------- helpers ----------
function content(title, sub, notes, opts = {}) {
  const s = pres.addSlide({ masterName: opts.master || "CONTENT" });
  s.addText(title, { placeholder: "title" });
  if (sub) {
    s.addText(sub, { x: M, y: 0.98, w: 9.0, h: 0.4, fontSize: 16, color: opts.subColor || C.accent2, margin: 0, valign: "top", isTextBox: true, objectName: "Takeaway" });
  }
  if (notes) s.addNotes(notes);
  return s;
}
function card(s, x, y, w, h, name, fill) {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.08, fill: { color: fill || C.background2 }, line: { type: "none" }, objectName: name });
}
function badge(s, x, y, label, fillScheme, name) {
  s.addShape(pres.ShapeType.ellipse, { x, y, w: 0.42, h: 0.42, fill: { color: fillScheme || C.accent1 }, line: { type: "none" }, objectName: name || "Badge" });
  s.addText(label, { x, y, w: 0.42, h: 0.42, fontSize: 14, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: (name || "Badge") + " label" });
}
function stat(s, x, y, w, big, label, bigColor, h = 1.05, bigSize = 30) {
  card(s, x, y, w, h, "Stat card");
  s.addText(big, { x: x + 0.15, y: y + 0.07, w: w - 0.3, h: 0.5, fontFace: "Cambria", fontSize: bigSize, bold: true, color: bigColor || C.accent1, margin: 0, valign: "middle", isTextBox: true, objectName: "Stat value" });
  s.addText(label, { x: x + 0.15, y: y + 0.55, w: w - 0.3, h: h - 0.6, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "Stat label" });
}
const chartCommon = {
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt",
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 12, catAxisLabelColor: HEX.dk1, valAxisLabelColor: HEX.accent5,
  valGridLine: { color: "D5DDE1", size: 0.75 }, catGridLine: { style: "none" }, showLegend: false, catAxisLabelPos: "low",
  valAxisLabelFormatCode: "0.0", barGapWidthPct: 60,
};
function legend(s, x, y, items) {
  let cx = x;
  items.forEach(([label, color, wd]) => {
    s.addShape(pres.ShapeType.rect, { x: cx, y: y + 0.07, w: 0.16, h: 0.16, fill: { color }, line: { type: "none" }, objectName: "Legend swatch" });
    s.addText(label, { x: cx + 0.22, y, w: wd, h: 0.3, fontSize: 12, color: C.text1, margin: 0, valign: "middle", isTextBox: true, objectName: "Legend label" });
    cx += 0.22 + wd + 0.15;
  });
}

// ====== 1. Title ======
{
  const s = pres.addSlide({ masterName: "TITLE_DARK" });
  s.addText("TUYOT: Zero-Shot Foundation Models for Super El Niño Drought Early Warning in the Philippines", { placeholder: "title" });
  s.addText("Zero-shot time series foundation models vs machine learning, with a live forecast for 2026–27", { placeholder: "body" });
  s.addText([
    { text: "Guy Ivan Ocon", options: { bold: true, breakLine: true } },
    { text: "AI 201 Final Project  |  UP Diliman, National Graduate School of Engineering  |  2 Dec 2026" },
  ], { x: 0.6, y: 4.3, w: 6.2, h: 0.8, fontSize: 14, color: C.background2, margin: 0, valign: "top", isTextBox: true, objectName: "Author" });
  // right motif: the live signal
  s.addShape(pres.ShapeType.ellipse, { x: 6.85, y: 1.1, w: 2.7, h: 2.7, fill: { color: C.accent1 }, line: { type: "none" }, objectName: "Motif circle" });
  s.addText("+2.46", { x: 6.85, y: 1.7, w: 2.7, h: 0.9, fontFace: "Cambria", fontSize: 44, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "Motif value" });
  s.addText("ONI, Sep 2026", { x: 6.85, y: 2.6, w: 2.7, h: 0.4, fontSize: 14, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "Motif label" });
  s.addText("Research on early-warning skill. Not an official warning; PAGASA is the authority.", { x: 6.85, y: 4.0, w: 2.7, h: 0.9, fontSize: 14, italic: true, color: C.background2, margin: 0, valign: "top", isTextBox: true, objectName: "Scope note" });
  s.addNotes("0:20. One line to say: can cheap, ready-made forecasting models warn Philippine regions of drought, and which rainfed-rice areas are most exposed? ONI +2.46 is the latest value in the data file (September 2026).");
}

// ====== 2. Why this matters ======
{
  const s = content("Why this matters now", "A very strong El Niño is active, and rainfed rice depends on rain",
    "1:00. PAGASA advisory of 4 Nov 2026: very strong El Niño present, may peak by end-2026, persists into H1 2027. Explain zero-shot in one sentence. SAY the scope box out loud: we forecast local drought impact, not El Niño; research, not an official warning. Mention in one sentence that Gao et al. (KDD 2026) and PhyTTA (IJCAI 2026) exist, so this is not the first TSFM drought work; what differs is plain zero-shot use in the Philippines on Super El Niños, a live forecast and a rice-exposure layer.");
  const cw = 2.8, gap = 0.3;
  [["Very strong", "El Niño is present in the tropical Pacific (PAGASA, 4 Nov 2026)"],
   ["End of 2026", "Expected peak; persists into the first half of 2027"],
   ["Rainfed rice", "Most exposed to rainfall deficits and dry spells"]].forEach(([big, lab], i) => {
    stat(s, M + i * (cw + gap), 1.55, cw, big, lab, i === 2 ? C.accent2 : C.accent1, 1.45, 26);
  });
  card(s, M, 3.2, 4.35, 1.85, "Explainer card");
  s.addText([
    { text: "Foundation model, in one sentence", options: { bold: true, breakLine: true, color: HEX.dk2 } },
    { text: "Trained once on many kinds of time series, then forecasts a new series with no further training (zero-shot). It could run on a laptop in a local office." },
  ], { x: M + 0.2, y: 3.3, w: 3.95, h: 1.65, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "Explainer text" });
  card(s, 5.15, 3.2, 4.35, 1.85, "Scope card", HEX.dk2);
  s.addText([
    { text: "What this is not", options: { bold: true, breakLine: true, color: HEX.accent4 } },
    { text: "We forecast the local drought impact of El Niño, not El Niño itself. These are research outputs, not official warnings." },
  ], { x: 5.35, y: 3.3, w: 3.95, h: 1.65, fontSize: 14, color: C.background1, margin: 0, valign: "top", isTextBox: true, objectName: "Scope text" });
}

// ====== 3. Questions and models ======
{
  const s = content("Questions and models", "17 regions, SPI-3, forecast 1 to 3 months ahead",
    "0:40. Four questions. SPI-3 = 3-month rainfall anomaly; drought = SPI <= -1. Every learned model is run with and without ONI. Say: 'no model beats climatology at 3 months' was an allowed answer.");
  const qs = ["How well do zero-shot models forecast SPI-3 at 1–3 months?", "Does ONI help, and which models?", "Which regions get usable warning?", "What do the models say for Nov 2026 – Jan 2027?"];
  qs.forEach((q, i) => {
    const y = 1.6 + i * 0.82;
    badge(s, M, y + 0.04, String(i + 1), C.accent1, "Question badge");
    s.addText(q, { x: M + 0.6, y, w: 3.85, h: 0.7, fontSize: 14, color: C.text1, margin: 0, valign: "middle", isTextBox: true, objectName: "Question" });
  });
  const groups = [
    ["Zero-shot foundation models", "Chronos-2  |  TimesFM 2.5  |  Timestral", C.accent2],
    ["Trained on earlier years", "LightGBM  |  random forest", C.accent1],
    ["Baselines", "Climatology  |  persistence", C.accent5],
  ];
  groups.forEach(([h, t, col], i) => {
    const y = 1.6 + i * 0.98;
    card(s, 5.2, y, 4.3, 0.88, "Model group card");
    s.addShape(pres.ShapeType.ellipse, { x: 5.38, y: y + 0.3, w: 0.28, h: 0.28, fill: { color: col }, line: { type: "none" }, objectName: "Group dot" });
    s.addText([{ text: h, options: { bold: true, breakLine: true, color: HEX.dk2 } }, { text: t }], { x: 5.8, y: y + 0.05, w: 3.6, h: 0.78, fontSize: 14, color: C.text1, margin: 0, valign: "middle", isTextBox: true, objectName: "Model group text" });
  });
  s.addText("Each learned model runs with and without ONI.", { x: 5.2, y: 4.55, w: 4.3, h: 0.3, fontSize: 14, color: C.accent5, margin: 0, isTextBox: true, objectName: "ONI note" });
}

// ====== 4. Data and design ======
{
  const s = content("Data and design", "Strict rules keep the future out of every forecast",
    "0:50. Data: ERA5 via Open-Meteo (1 to 3 points per region), NOAA ONI, PSA palay by irrigated/rainfed. Events: 2015-16, 1997-98 and a neutral 2012-13 window; 11 origins x 17 regions = 187 forecasts per cell. Four leakage rules. The live forecast was frozen with SHA-256 hashes and a GitHub release before outcomes. Metrics: CRPS skill vs climatology, hit/false-alarm, Brier, block-bootstrap CIs.");
  const data = [["ERA5 rainfall", "Open-Meteo, 1940–2026, 1–3 points per region"], ["NOAA ONI", "Used only up to month t−1"], ["PSA palay", "Irrigated vs rainfed, by province and quarter"]];
  data.forEach(([h, t], i) => {
    const x = M + i * 3.1;
    card(s, x, 1.5, 2.8, 1.05, "Data card");
    s.addText([{ text: h, options: { bold: true, breakLine: true, color: HEX.dk2 } }, { text: t }], { x: x + 0.15, y: 1.55, w: 2.5, h: 0.95, fontSize: 14, color: C.text1, margin: 0, valign: "middle", isTextBox: true, objectName: "Data text" });
  });
  s.addText([
    { text: "Windows: ", options: { bold: true, color: HEX.dk2 } },
    { text: "2015–16 and 1997–98 Super El Niños, plus a neutral 2012–13 control. 11 origins × 17 regions = 187 forecasts per cell." },
  ], { x: M, y: 2.7, w: 9.0, h: 0.55, fontSize: 14, color: C.text1, margin: 0, valign: "middle", isTextBox: true, objectName: "Windows line" });
  const rules = [["SPI reference", "30 years before each window"], ["Origins", "Inputs end at month t; targets t+1 to t+3"], ["ONI lag", "Only up to t−1"], ["No test tuning", "ML refit per event; live forecast frozen"]];
  rules.forEach(([h, t], i) => {
    const x = M + i * 2.3;
    card(s, x, 3.4, 2.1, 1.65, "Rule card", HEX.dk2);
    s.addText([{ text: h, options: { bold: true, breakLine: true, color: HEX.accent4 } }, { text: t }], { x: x + 0.15, y: 3.48, w: 1.8, h: 1.5, fontSize: 14, color: C.background1, margin: 0, valign: "top", isTextBox: true, objectName: "Rule text" });
  });
}

// ====== 5. Skill ======
{
  const s = content("Skill at 1 to 3 months", "Every model beats climatology at 1 month; none does at 3 months when pooled",
    "1:30. CRPS skill vs climatology, SPI-only runs (positive = better than climatology). 1 month: all beat climatology in both events (0.28-0.39 in 2015-16, 0.50-0.55 in 1997-98). CAVEAT in the same breath: persistence matches the best models in 1997-98 and the neutral window gives similar 1-month skill (0.23-0.31), so this is not El Nino-specific (SPI-3 at t+1 shares two of three months with SPI-3 at t). 3 months: none beats climatology in 2015-16; pooled over both events none without ONI does (0.01 to 0.09 for the five models, intervals include zero). Foundation models are comparable to LightGBM, not better; Chronos-2 somewhat behind in 2015-16.");
  const cats = ["1 month", "2 months", "3 months"];
  const colors = [HEX.accent5, HEX.accent1, HEX.accent3, HEX.accent2, HEX.dk2];
  const names = ["Persistence", "LightGBM", "Chronos-2", "TimesFM 2.5", "Timestral"];
  const e15 = [[0.25, -0.12, -0.47], [0.39, 0.13, -0.04], [0.28, 0.04, -0.16], [0.36, 0.10, -0.15], [0.36, 0.09, -0.13]];
  const e97 = [[0.55, 0.35, 0.18], [0.55, 0.32, 0.15], [0.50, 0.28, 0.10], [0.53, 0.30, 0.12], [0.53, 0.32, 0.14]];
  const mk = (arr) => names.map((n, i) => ({ name: n, labels: cats, values: arr[i] }));
  const opts = (x) => ({ ...chartCommon, x, y: 1.9, w: 4.4, h: 2.75, barDir: "col", barGrouping: "clustered", chartColors: colors, valAxisMinVal: -0.6, valAxisMaxVal: 0.6, valAxisMajorUnit: 0.2 });
  s.addText("2015–16 (drought in 19% of cases)", { x: M, y: 1.5, w: 4.4, h: 0.35, fontSize: 14, bold: true, color: HEX.dk2, margin: 0, isTextBox: true, objectName: "Chart title left" });
  s.addText("1997–98 (drought in 61% of cases)", { x: 5.1, y: 1.5, w: 4.4, h: 0.35, fontSize: 14, bold: true, color: HEX.dk2, margin: 0, isTextBox: true, objectName: "Chart title right" });
  s.addChart(pres.charts.BAR, mk(e15), { ...opts(M), objectName: "Skill chart 2015-16" });
  s.addChart(pres.charts.BAR, mk(e97), { ...opts(5.1), objectName: "Skill chart 1997-98" });
  legend(s, M, 4.7, [["Persistence", colors[0], 0.95], ["LightGBM", colors[1], 0.85], ["Chronos-2", colors[2], 0.85], ["TimesFM 2.5", colors[3], 0.95], ["Timestral", colors[4], 0.8]]);
  s.addText("CRPS skill vs climatology, SPI-only runs", { x: M, y: 5.0, w: 9.0, h: 0.22, fontSize: 12, color: C.accent5, margin: 0, align: "left", valign: "middle", isTextBox: true, objectName: "Chart caption" });
}

// ====== 6. ONI ======
{
  const s = content("Does ONI help?", "It depends on the event, and on the model family",
    "1:30. Effect of ONI on CRPS skill at 3 months (skill with ONI minus skill without), per event. Trained models: -0.73 / -0.78 in 2015-16, +0.32 / +0.28 in 1997-98; pooled -0.04 and -0.08, not different from zero. Foundation models: never clearly negative; pooled +0.11 (Chronos-2), +0.22 (TimesFM), +0.16 (Timestral). WHY: the trained ONI runs forecast drought with probability near 0.65 in both events, but drought was 16% of cases in 2015-16 and 64% in 1997-98, so the gain is a level shift that pays off only when drought is widespread; detection (Peirce) stays near 0.1. TimesFM receives ONI carried forward, not natively. SAY: this is a statement about two events, not a law.");
  const cats = ["LightGBM", "Random forest", "Chronos-2", "TimesFM 2.5", "Timestral"];
  s.addText("Effect of ONI on CRPS skill at 3 months", { x: M, y: 1.5, w: 5.3, h: 0.35, fontSize: 14, bold: true, color: HEX.dk2, margin: 0, isTextBox: true, objectName: "Chart title" });
  s.addChart(pres.charts.BAR, [
    { name: "2015–16", labels: cats, values: [-0.73, -0.78, -0.01, 0.00, 0.08] },
    { name: "1997–98", labels: cats, values: [0.32, 0.28, 0.17, 0.33, 0.20] },
  ], { ...chartCommon, x: M, y: 1.85, w: 5.4, h: 2.8, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent1, HEX.accent2], valAxisMinVal: -1.0, valAxisMaxVal: 0.6, valAxisMajorUnit: 0.2,
    showValue: true, dataLabelFormatCode: "0.00", dataLabelFontSize: 10, dataLabelColor: HEX.dk1, dataLabelPosition: "outEnd", catAxisLabelFontSize: 11, objectName: "ONI effect chart" });
  legend(s, M, 4.7, [["2015–16", HEX.accent1, 0.8], ["1997–98", HEX.accent2, 0.8]]);
  stat(s, 6.15, 1.55, 3.35, "≈ 0.65", "P(drought) from the trained ONI runs, in both events", C.accent1, 1.1);
  stat(s, 6.15, 2.75, 3.35, "16% → 64%", "Share of cases with drought, 2015–16 vs 1997–98", C.accent2, 1.1);
  stat(s, 6.15, 3.95, 3.35, "Peirce ≈ 0.1", "Detection stays weak: a level shift, not better discrimination", C.accent5, 1.1, 24);
}

// ====== 7. Regions ======
{
  const s = content("Which regions?", "Regional skill rankings do not carry over between events",
    "0:35. Heat map: CRPS skill by region and model, SPI only; top row 2015-16, bottom row 1997-98. Spearman correlation of regional skill between the two events: -0.01, -0.44, 0.08 at 1, 2, 3 months (17 regions). At 3 months only 2 regions beat climatology in 2015-16 and all 17 in 1997-98. Takeaway: a region-specific warning cannot be built from these two events. If short on time, give this slide one sentence.");
  s.addImage({ path: IMG("fig_region_heatmap.png"), x: M, y: 1.5, w: 3.8, h: 3.52, altText: "Heat map of CRPS skill by region and model for 2015-16 and 1997-98", objectName: "Region heatmap" });
  stat(s, 4.6, 1.55, 4.9, "−0.01 / −0.44 / 0.08", "Spearman correlation of regional skill between the two events, at 1, 2, 3 months", C.accent1, 1.2, 26);
  stat(s, 4.6, 2.9, 4.9, "2 of 17 → 17 of 17", "Regions beating climatology at 3 months, 2015–16 vs 1997–98", C.accent2, 1.1, 26);
  card(s, 4.6, 4.15, 4.9, 0.9, "Takeaway card", HEX.dk2);
  s.addText("No region-specific warning can be built from these two events.", { x: 4.75, y: 4.2, w: 4.6, h: 0.8, fontSize: 14, bold: true, color: C.background1, margin: 0, valign: "middle", isTextBox: true, objectName: "Takeaway text" });
}

// ====== 8. Live forecast and exposure ======
{
  const s = content("Live forecast and exposure", "Nov 2026 – Jan 2027, frozen before outcomes and not yet scored",
    "1:30. Frozen forecast (data through Oct 2026; SHA-256 46d6055e... in LIVE_MANIFEST.json; GitHub release live-forecast-2026-10). P = mean P(SPI-3 <= -1) over Nov-Jan, averaged over LightGBM, Chronos-2 and TimesFM without ONI. Exposure index = P x rainfed share of palay production. BARMM is first (0.50 vs 0.19 for the next two); BARMM and SOCCSKSARGEN have P >= 0.5 in every learned-model run at 1-2 months. SOCCSKSARGEN has the highest P (0.70) but only 17% rainfed, so ranks sixth by index. Share and volume give different orders (Western Visayas is 5th by index, 2nd by volume). LightGBM/RF with ONI flag all 17 regions for Jan 2027, the same over-warning seen in the backtests, so they are excluded from the ranking. Supporting association: after dry quarters rainfed palay fell more than irrigated (0.155 log points per SPI unit, bootstrap 0.09 to 0.23); an association only. Scoring comes after mid-2027. Rainfed shares of BARMM, R09, R12 depend on boundary changes not yet handled.");
  const hdr = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: HEX.dk2 }, align: "center", valign: "middle" } });
  const cell = (t, o = {}) => ({ text: t, options: { align: "center", valign: "middle", color: HEX.dk1, ...o } });
  const rows = [
    ["1", "BARMM", "0.69", "0.21", "72%", "0.50"],
    ["2", "R09 Zamboanga", "0.53", "0.18", "35%", "0.19"],
    ["3", "R08 E. Visayas", "0.46", "0.17", "41%", "0.19"],
    ["4", "R13 Caraga", "0.42", "0.15", "38%", "0.16"],
    ["5", "R06 W. Visayas", "0.31", "0.17", "51%", "0.16"],
    ["6", "R12 SOCCSKSARGEN", "0.70", "0.16", "17%", "0.12"],
  ];
  const tbl = [[hdr("#"), hdr("Region"), hdr("P"), hdr("Clim."), hdr("Rainfed"), hdr("Index")]].concat(
    rows.map((r, i) => r.map((t, j) => cell(t, { align: j === 1 ? "left" : "center", bold: j === 5 || i === 0 && j === 1, fill: { color: i % 2 ? "FFFFFF" : HEX.lt2 } }))));
  s.addTable(tbl, { x: M, y: 1.5, w: 5.4, colW: [0.4, 2.1, 0.6, 0.7, 0.85, 0.75], rowH: 0.38, fontSize: 14, fontFace: "Calibri", border: { type: "solid", pt: 0.5, color: "D5DDE1" }, margin: [0, 0.08, 0, 0.08], objectName: "Exposure table" });
  s.addText("P = forecast drought probability (SPI-3 ≤ −1), mean of Nov–Jan. Index = P × rainfed share of palay. ONI runs of the trained models are excluded (over-warning).", { x: M, y: 4.3, w: 5.4, h: 0.75, fontSize: 12, color: C.accent5, margin: 0, valign: "top", isTextBox: true, objectName: "Table note" });
  stat(s, 6.15, 1.5, 3.35, "BARMM first", "Index 0.50 vs 0.19 for the next two regions", C.accent1, 1.1);
  stat(s, 6.15, 2.7, 3.35, "P ≥ 0.5", "BARMM and R12 in every learned-model run, 1–2 months", C.accent2, 1.1, 28);
  stat(s, 6.15, 3.9, 3.35, "Frozen", "SHA-256 manifest and release published before outcomes", C.accent5, 1.1, 28);
}

// ====== 9. Limitations ======
{
  const s = content("Limitations", "What this pilot can and cannot say",
    "0:40. Few independent events (two El Nino windows, one neutral), regions strongly correlated; ERA5 tropical rainfall less reliable, 1-3 points per region; SPI ignores temperature and SPI-3 overlap builds in part of the 1-2 month skill; TimesFM +ONI is not like-for-like; backtests may not be fully zero-shot (pretraining not checked), so the live forecast is the only clean test; exposure is an association with water source, not yield loss.");
  const items = [
    ["Few events", "Two El Niño windows and one neutral; regions are strongly correlated"],
    ["ERA5 rainfall", "Less reliable in the tropics; 1–3 points per region"],
    ["SPI-3 overlap", "Part of the 1–2 month skill is built into the index"],
    ["Not like-for-like", "TimesFM gets ONI carried forward, not natively"],
    ["Pretraining", "Test periods may be in it; only the live forecast is clean"],
    ["Association only", "Exposure is not a yield-loss estimate"],
  ];
  items.forEach(([h, t], i) => {
    const col = i % 3, row = Math.floor(i / 3);
    const x = M + col * 3.1, y = 1.55 + row * 1.8;
    card(s, x, y, 2.8, 1.6, "Limitation card");
    s.addText([{ text: h, options: { bold: true, breakLine: true, color: HEX.accent1 } }, { text: t }], { x: x + 0.15, y: y + 0.1, w: 2.5, h: 1.4, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "Limitation text" });
  });
}

// ====== 10. Take-aways ======
{
  const s = content("Take-aways", null,
    "0:40. 1: ready-made models match LightGBM, are useful at 1 month, and are no better than climatology at 3 months. 2: ONI helps or hurts depending on the event; for trained models it mostly shifts the level. 3: the timestamped live forecast points at southern Mindanao, with BARMM first for rainfed-rice exposure. Future work: CHIRPS over rice areas, SPEI, PAGASA outlook comparison, the 1982-83 event, fine-tuning, live scoring in mid-2027. End on the scope line.",
    { master: "CLOSE_DARK" });
  const pts = [
    "Ready-made models match LightGBM: useful at 1 month, no better than climatology at 3 months.",
    "ONI helps or hurts depending on the event; for trained models it mostly shifts the level.",
    "The live forecast points at southern Mindanao; BARMM ranks first for rainfed-rice exposure.",
  ];
  pts.forEach((t, i) => {
    const y = 1.25 + i * 0.95;
    badge(s, M, y + 0.1, String(i + 1), C.accent1, "Take-away badge");
    s.addText(t, { x: M + 0.65, y, w: 8.3, h: 0.7, fontSize: 18, color: C.background1, margin: 0, valign: "middle", isTextBox: true, objectName: "Take-away" });
  });
  s.addText([
    { text: "Next: ", options: { bold: true, color: HEX.accent4 } },
    { text: "CHIRPS over rice areas, SPEI, PAGASA outlook comparison, 1982–83 event, fine-tuning, live scoring in mid-2027." },
  ], { x: M, y: 4.05, w: 9.0, h: 0.6, fontSize: 14, color: C.background2, margin: 0, valign: "middle", isTextBox: true, objectName: "Future work" });
  s.addText("Research on early-warning skill, not an official warning.  Code and frozen release: github.com/yugnavi/AI201_project", { x: M, y: 4.7, w: 9.0, h: 0.4, fontSize: 12, italic: true, color: C.background2, margin: 0, valign: "middle", isTextBox: true, objectName: "Closing note" });
}

// ====== Backups ======
pres.addSection({ title: "Backup" });
{
  const s = content("Backup: SPI-3 overlap", "One-month skill is similar with and without El Niño",
    "Answers: why does skill look good at 1 month? SPI-3 at t+1 shares two of its three months of rainfall with SPI-3 at t, so part of the 1-month skill is built into the index; the neutral window shows the same shape. This explanation was not tested separately. TimesFM, SPI only.");
  s.addText("TimesFM 2.5, SPI only: CRPS skill vs climatology", { x: M, y: 1.5, w: 5.5, h: 0.35, fontSize: 14, bold: true, color: HEX.dk2, margin: 0, isTextBox: true, objectName: "Chart title" });
  const cats = ["1 month", "2 months", "3 months"];
  s.addChart(pres.charts.BAR, [
    { name: "Neutral 2012–13", labels: cats, values: [0.30, 0.09, 0.03] },
    { name: "2015–16", labels: cats, values: [0.36, 0.10, -0.15] },
    { name: "1997–98", labels: cats, values: [0.53, 0.30, 0.12] },
  ], { ...chartCommon, x: M, y: 1.85, w: 5.5, h: 2.8, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent5, HEX.accent1, HEX.accent2], valAxisMinVal: -0.2, valAxisMaxVal: 0.6, valAxisMajorUnit: 0.2, objectName: "Overlap chart" });
  legend(s, M, 4.7, [["Neutral 2012–13", HEX.accent5, 1.3], ["2015–16", HEX.accent1, 0.8], ["1997–98", HEX.accent2, 0.8]]);
  card(s, 6.3, 1.55, 3.2, 3.1, "Explainer card");
  s.addText([
    { text: "Why", options: { bold: true, breakLine: true, color: HEX.dk2 } },
    { text: "SPI-3 at t+1 shares two of its three months with SPI-3 at t.", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "So 1-month skill of 0.3 to 0.5 should not be read as El Niño-specific warning skill.", options: { bold: true } },
  ], { x: 6.45, y: 1.65, w: 2.9, h: 2.9, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "Explainer text" });
}
{
  const s = content("Backup: leakage checks", "How we know no future information got in",
    "Answers: how do you know there is no leakage / did you tune after seeing results? The rules are enforced by assertions when folds are built, and by self-tests that change rainfall and ONI after the origin and check the forecasts do not change. Rule 4 check (results/RULE4_CHECK.md): the final code was re-run on the same 11 regions as the first 2015-16 scores; every quantile matched (0 for foundation models, at most 2e-15 for random forest). It cannot show nothing was adjusted before the first scores were seen, and the first run followed a smoke test that printed a forecast next to an observed value.");
  const items = [
    ["Assertions", "SPI reference ends before the first origin; inputs end at t; ONI limited to t−1"],
    ["Self-tests", "Change rainfall and ONI after the origin: forecasts must not change"],
    ["Rule 4 re-run", "Final code on the first 11-region data reproduced every quantile"],
    ["What it cannot show", "Nothing adjusted before the first scores were seen"],
  ];
  items.forEach(([h, t], i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = M + col * 4.6, y = 1.55 + row * 1.75;
    card(s, x, y, 4.4, 1.55, "Check card", i === 3 ? HEX.dk2 : undefined);
    s.addText([{ text: h, options: { bold: true, breakLine: true, color: i === 3 ? HEX.accent4 : HEX.dk2 } }, { text: t }], { x: x + 0.2, y: y + 0.1, w: 4.0, h: 1.35, fontSize: 14, color: i === 3 ? C.background1 : C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "Check text" });
  });
}
{
  const s = content("Backup: reliability", "Probability forecasts are not reliable at long leads",
    "Answers: are the probabilities trustworthy? Reliability of P(SPI <= -1), both El Nino events pooled; solid = SPI only, dashed = with ONI. At 3 months the curves are not monotone: higher forecast probability did not reliably mean higher observed frequency. The 80% interval covered 45% to 55% of observations at 3 months in 1997-98 and 68% to 78% in 2015-16.");
  s.addImage({ path: IMG("fig_reliability.png"), x: M, y: 1.5, w: 7.6, h: 3.36, altText: "Reliability curves of forecast drought probability, SPI only and with ONI", objectName: "Reliability figure" });
  s.addText([
    { text: "80% interval coverage at 3 months", options: { bold: true, breakLine: true, color: HEX.dk2 } },
    { text: "45–55% in 1997–98", options: { breakLine: true } },
    { text: "68–78% in 2015–16" },
  ], { x: 8.25, y: 1.55, w: 1.3, h: 3.2, fontSize: 12, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "Coverage note" });
}
{
  const s = content("Backup: scope choices", "Why zero-shot only, and what ERA5 can and cannot do",
    "Answers: why not fine-tune, and can you trust ERA5 rainfall? Fine-tuning needs more compute than a laptop, a validation split from very little data (17 regions, few events), per-fold refits, and it removes the cheap off-the-shelf premise; it is future work. ERA5 tropical rainfall is less reliable than temperature and less reliable before about 1979; no gauge or satellite check here; CHIRPS is planned. The 1982-83 event is not run for that reason, and because the models need 240 months of context.");
  card(s, M, 1.55, 4.4, 3.5, "Fine-tuning card");
  s.addText([
    { text: "Why not fine-tune?", options: { bold: true, breakLine: true, color: HEX.dk2 } },
    { text: "Needs more compute than a laptop", options: { bullet: true, breakLine: true } },
    { text: "Validation split from very little data", options: { bullet: true, breakLine: true } },
    { text: "Refit per fold", options: { bullet: true, breakLine: true } },
    { text: "Removes the cheap off-the-shelf premise", options: { bullet: true } },
  ], { x: M + 0.2, y: 1.65, w: 4.0, h: 3.3, fontSize: 14, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true, objectName: "Fine-tuning text" });
  card(s, 5.1, 1.55, 4.4, 3.5, "ERA5 card");
  s.addText([
    { text: "Can ERA5 rainfall be trusted?", options: { bold: true, breakLine: true, color: HEX.dk2 } },
    { text: "Less reliable in the tropics and before about 1979", options: { bullet: true, breakLine: true } },
    { text: "No gauge or satellite check here", options: { bullet: true, breakLine: true } },
    { text: "CHIRPS over rice areas planned", options: { bullet: true, breakLine: true } },
    { text: "1982–83 event not run for this reason", options: { bullet: true } },
  ], { x: 5.3, y: 1.65, w: 4.0, h: 3.3, fontSize: 14, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true, objectName: "ERA5 text" });
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
