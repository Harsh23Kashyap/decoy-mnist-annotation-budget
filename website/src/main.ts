import "./base.css";
import "./site.css";
import { loadData, type StudyData } from "./data";
import { readPrefs, writePrefs } from "./prefs";
import { downloadJson } from "./export";
import { Playback, reducedMotion } from "./playback";

type Arm = "A0" | "rrr" | "aug";
interface Case {
  test_index: number; cohort_position: number; group: string; label: number; swatch_corner: string;
  swatch_shade: number; swatch_digit: number; pixels: number[]; predictions: Record<string, Record<Arm, number>>;
}
interface SeedRow { seed: number; n: number; difference: number; ci95: [number, number]; accuracy: Record<Arm, number>; corner_ratio: Record<Arm, number> }
interface Study extends StudyData { per_seed: SeedRow[]; cases: Case[]; case_rule: string; claims: { id: string; text: string; label: string; display_values: string[] }[] }

const ARMS: Arm[] = ["A0", "aug", "rrr"];
const ARM_NAME: Record<Arm, string> = { A0: "No annotation", aug: "Re-shading", rrr: "Penalty" };
const PAIRS: Record<string, [Arm, Arm, string]> = {
  "rrr-aug": ["rrr", "aug", "Penalty and re-shading"],
  "rrr-A0": ["rrr", "A0", "Penalty and no annotation"],
  "aug-A0": ["aug", "A0", "Re-shading and no annotation"],
};
const PREFS_KEY = "study127-bench";
const SEEDS = ["1", "2", "3"];

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;

type Child = Node | string | null | undefined | false;
function el<K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, string> = {}, ...kids: Child[]): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  for (const kid of kids) if (kid !== null && kid !== undefined && kid !== false) node.append(kid);
  return node;
}
const SVG = "http://www.w3.org/2000/svg";
function svg(tag: string, attrs: Record<string, string | number>, text?: string): SVGElement {
  const node = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  if (text !== undefined) node.textContent = text;
  return node;
}

function claim(data: Study, id: string): string {
  const c = data.claims.find((x) => x.id === id);
  if (!c) throw new Error(`claim ${id} missing`);
  return c.text;
}
const f4 = (v: number) => v.toFixed(4);

function rightCount(c: Case, arm: Arm): number { return SEEDS.filter((s) => c.predictions[s][arm] === c.label).length; }
function swatchCount(c: Case, arm: Arm): number {
  return c.swatch_digit === c.label ? 0 : SEEDS.filter((s) => c.predictions[s][arm] === c.swatch_digit).length;
}
const cornerWords = (corner: string) => corner.replace("-", " ") + " corner";

// The plate: the exact test image, grey levels drawn pixel for pixel, with the four corner zones as drop-out guides.
function drawPlate(canvas: HTMLCanvasElement, c: Case): void {
  const scale = 10, size = 28 * scale;
  canvas.width = size; canvas.height = size;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const img = ctx.createImageData(28, 28);
  c.pixels.forEach((v, i) => {
    const g = Math.round(16 + (v * 228) / 255);
    img.data.set([g, g + 1, g + 2, 255], i * 4);
  });
  const tmp = document.createElement("canvas");
  tmp.width = 28; tmp.height = 28;
  tmp.getContext("2d")!.putImageData(img, 0, 0);
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(tmp, 0, 0, size, size);
  const zones: Record<string, [number, number]> = { "top-left": [0, 0], "top-right": [24, 0], "bottom-left": [0, 24], "bottom-right": [24, 24] };
  for (const [name, [x, y]] of Object.entries(zones)) {
    const own = name === c.swatch_corner;
    ctx.strokeStyle = "#e8b440";
    ctx.lineWidth = own ? 4 : 2;
    ctx.setLineDash(own ? [] : [6, 5]);
    ctx.strokeRect(x * scale + 2, y * scale + 2, 4 * scale - 4, 4 * scale - 4);
  }
  canvas.setAttribute("aria-label", `Test image ${c.test_index}: a handwritten ${c.label} with the decoy swatch in the ${cornerWords(c.swatch_corner)}, shaded to encode ${c.swatch_digit}. The four corner zones are outlined in ochre.`);
}

function plate(c: Case, id: string): HTMLCanvasElement {
  const canvas = el("canvas", { id, class: "plate", role: "img", width: "280", height: "280" });
  drawPlate(canvas, c);
  return canvas;
}

function chart(data: Study): HTMLElement {
  const W = 880, left = 110, right = 30, span = W - left - right;
  const x = (v: number) => left + ((v - 0.5) / 0.5) * span;
  const root = svg("svg", { viewBox: `0 0 ${W} 284`, class: "chart", role: "img", "aria-labelledby": "chart-title chart-desc" });
  root.append(svg("title", { id: "chart-title" }, "Test accuracy of the three arms in seeds 1, 2 and 3"));
  root.append(svg("desc", { id: "chart-desc" }, claim(data, "C3")));
  [0.5, 0.6, 0.7, 0.8, 0.9, 1.0].forEach((t) => {
    root.append(svg("line", { x1: x(t), x2: x(t), y1: 44, y2: 230, class: "grid" }));
    root.append(svg("text", { x: x(t), y: 250, class: "tick", "text-anchor": "middle" }, t.toFixed(1)));
  });
  root.append(svg("text", { x: left, y: 276, class: "tick" }, "Test accuracy on the same 5,000 cohort images"));
  const legend: [Arm, string][] = [["A0", "No annotation"], ["aug", "Re-shading"], ["rrr", "Penalty"]];
  legend.forEach(([arm, name], i) => {
    const lx = left + i * 190;
    root.append(mark(arm, lx + 6, 16));
    root.append(svg("text", { x: lx + 18, y: 20, class: "legend" }, name));
  });
  data.per_seed.forEach((row, i) => {
    const y = 76 + i * 60;
    root.append(svg("text", { x: 0, y: y + 4, class: "row" }, `Seed ${row.seed}`));
    root.append(svg("line", { x1: x(row.accuracy.aug), x2: x(row.accuracy.rrr), y1: y, y2: y, class: "gap" }));
    for (const arm of ARMS) {
      root.append(mark(arm, x(row.accuracy[arm]), y));
      root.append(svg("text", { x: x(row.accuracy[arm]), y: y + 26, class: "value", "text-anchor": "middle" }, f4(row.accuracy[arm])));
    }
  });
  const region = el("div", { class: "scroll-region chart-frame", role: "region", "aria-label": "Accuracy chart", tabindex: "0" });
  region.append(root);
  const compact = el("div", { class: "compact-accuracy" },
    el("p", { class: "note" }, "Test accuracy on the same 5,000 images. All bars use a 0 to 1 scale."),
    ...data.per_seed.map((row) => el("section", { "aria-label": `Seed ${row.seed}` },
      el("p", { class: "seed-label" }, `Seed ${row.seed}`),
      ...legend.map(([arm, name]) => {
        const accuracy = row.accuracy[arm];
        return el("div", { class: "accuracy-row" },
          el("span", {}, name),
          el("span", { class: "accuracy-track", "aria-hidden": "true" },
            el("span", { class: `accuracy-bar ${arm}`, style: `width: ${accuracy * 100}%` })),
          el("span", { class: "accuracy-number" }, f4(accuracy)));
      }))));
  return el("div", {}, region, compact);
}

function mark(arm: Arm, cx: number, cy: number): SVGElement {
  if (arm === "A0") return svg("circle", { cx, cy, r: 6.5, class: "m-a0" });
  if (arm === "aug") return svg("rect", { x: cx - 6, y: cy - 6, width: 12, height: 12, class: "m-aug" });
  return svg("path", { d: `M ${cx} ${cy - 8} L ${cx + 8} ${cy} L ${cx} ${cy + 8} L ${cx - 8} ${cy} Z`, class: "m-rrr" });
}

function accuracyTable(data: Study): HTMLElement {
  const head = el("tr", {}, el("th", { scope: "col" }, "Seed"), ...ARMS.map((a) => el("th", { scope: "col" }, ARM_NAME[a])), el("th", { scope: "col" }, "Penalty minus re-shading, 95% interval"));
  const rows = data.per_seed.map((r) => el("tr", {}, el("th", { scope: "row" }, String(r.seed)), ...ARMS.map((a) => el("td", {}, f4(r.accuracy[a]))),
    el("td", {}, `${f4(r.difference)} (${f4(r.ci95[0])} to ${f4(r.ci95[1])})`)));
  const table = el("table", {}, el("caption", {}, "Chart values: test accuracy on the same 5,000 cohort images"), el("thead", {}, head), el("tbody", {}, ...rows));
  const region = el("div", { class: "scroll-region", role: "region", "aria-label": "Chart values table", tabindex: "0" });
  region.append(table);
  return region;
}

function heroCase(cases: Case[]): Case {
  return cases.find((c) => swatchCount(c, "A0") === 3 && rightCount(c, "rrr") === 3) ?? cases[0];
}

function render(data: Study): void {
  const cases = data.cases;
  const hero = heroCase(cases);
  const prefs = readPrefs(PREFS_KEY, { case: hero.test_index, pair: "rrr-aug" });
  let current = cases.find((c) => c.test_index === prefs.case) ?? hero;
  let pair = typeof prefs.pair === "string" && prefs.pair in PAIRS ? prefs.pair : "rrr-aug";

  const lead = el("section", { class: "lead", "aria-labelledby": "question" },
    el("div", { class: "lead-text" },
      el("p", { class: "kicker" }, "An independent study of Ross, Hughes and Doshi-Velez, IJCAI 2017"),
      el("h1", { id: "question" }, "Explanations versus re-shading"),
    el("details", { class: "study-question" }, el("summary", {}, "Read the full question"), el("p", {}, "With 500 of 50,000 training images annotated, does the paper's explanation penalty beat re-shading those same images?")),
      el("p", {}, "With every training image annotated, the paper's input-gradient penalty brought Decoy MNIST test accuracy back to the level of a network trained on plain MNIST."),
      el("p", { class: "finding" }, el("span", { class: "lead-in" }, "Our result, 1% annotated: "), claim(data, "C1")),
      el("p", {}, el("span", { class: "lead-in" }, "The control: "), claim(data, "C5")),
      el("p", {}, el("a", { class: "action", href: "#bench" }, "Inspect the saved test images"))),
    el("figure", { class: "lead-case" },
      plate(hero, "hero-plate"),
      el("figcaption", {},
        el("span", { class: "fig-title" }, `Test image ${hero.test_index}, from the extension runs`),
        ` Label ${hero.label}; the swatch, ${cornerWords(hero.swatch_corner)}, encodes ${hero.swatch_digit}. No annotation predicted ${hero.swatch_digit} in ${swatchCount(hero, "A0")} of 3 seeds, the penalty ${hero.label} in ${rightCount(hero, "rrr")} of 3.`)));

  const disclose = (id: string, title: string, ...body: Child[]) => el("details", { id }, el("summary", {}, title), ...body);

  const paper = el("section", { id: "paper", "aria-labelledby": "paper-h" },
    el("h2", { id: "paper-h" }, "The paper: right for the right reasons"),
    el("p", {}, "The paper asks how to stop a model from being right for the wrong reasons. A person marks the inputs that should not matter, and the training loss adds the squared input gradients of the model's log probabilities on those inputs, times a weight, so a network that leans on a marked input pays for it."),
    disclose("paper-more", "Motivation and the Decoy MNIST task",
      el("p", {}, "A model can be accurate for the wrong reasons, by leaning on a feature that predicts the label in the training data but not in use. The paper opens with a pneumonia readmission model that learned asthma as a negative predictor, although patients with asthma are at greater risk."),
      el("p", {}, "In Decoy MNIST each training digit gets a small grey swatch in a random corner, shaded to encode its label. At test time the shade encodes a random digit. A network that reads the swatch scores well in training and poorly at test.")),
    disclose("reproduction", "Reproduction before the study: one retrain on development images reproduced the paper's ordering",
      el("p", {}, claim(data, "C10")),
      el("p", { class: "note" }, "The ordering the paper reports held, with no annotation far below and every image annotated close to plain MNIST. These are single runs on development images from the training file that were not used for training, so they check the ordering, not the exact values. Label: actual local execution.")));

  const extension = el("section", { id: "extension", "aria-labelledby": "ext-h" },
    el("h2", { id: "ext-h" }, "Our extension: 500 of 50,000 training images annotated, scored on 5,000 test images"),
    el("p", {}, "Re-shading gives each annotated swatch a random digit's shade, so it uses the same annotation as the penalty. Each seed trains both, plus a model with no annotation."),
    el("p", {}, claim(data, "C2")),
    el("figure", { class: "chart-figure" }, chart(data), el("figcaption", {}, "Each row is one training seed. The ochre segment is the penalty minus re-shading gap. Label: separately implemented local validation.")),
    disclose("ext-more", "Chart values, corner weights, precision and fit",
      accuracyTable(data),
      el("p", {}, claim(data, "C4")),
      el("p", { class: "note" }, "The ratio divides the mean squared first-layer weight on the corner pixels by the mean on the other pixels. Below 1, the network weighs the corners less than the rest of the image."),
      el("p", {}, claim(data, "C6")),
      el("p", {}, claim(data, "C7"))));

  // Case bench
  const list = el("div", { class: "case-list", role: "group", "aria-label": "Saved test images" });
  const groups = [...new Set(cases.map((c) => c.group))];
  const buttons = new Map<number, HTMLButtonElement>();
  for (const g of groups) {
    const box = el("div", { class: "case-group" }, el("h3", { class: "group-name" }, `Seed 1: ${g}`));
    for (const c of cases.filter((x) => x.group === g)) {
      const b = el("button", { type: "button", class: "case-btn", "data-case": String(c.test_index), "aria-pressed": "false" },
        el("span", { class: "idx" }, `Test image ${c.test_index}`), el("span", { class: "sub" }, `label ${c.label}, swatch encodes ${c.swatch_digit}`));
      b.addEventListener("click", () => { player.pause(); select(c); });
      buttons.set(c.test_index, b);
      box.append(b);
    }
    list.append(box);
  }
  const caseSelect = el("select", { id: "case-select" }, ...groups.map((g) => el("optgroup", { label: `Seed 1: ${g}` },
    ...cases.filter((x) => x.group === g).map((c) => el("option", { value: String(c.test_index) }, `Test image ${c.test_index}, label ${c.label}`)))));
  caseSelect.addEventListener("change", () => { player.pause(); const c = cases.find((x) => String(x.test_index) === caseSelect.value); if (c) select(c); });
  const casePick = el("div", { class: "case-pick" }, el("label", { for: "case-select" }, "Saved test image"), caseSelect);
  const caseTitle = el("h3", { id: "case-title" });
  const benchCanvas = el("canvas", { id: "bench-plate", class: "plate", role: "img", width: "280", height: "280" });
  const facts = el("dl", { class: "facts" });
  const gridBody = el("tbody");
  const grid = el("table", { id: "pred-grid" },
    el("caption", {}, "Predicted digit per seed and arm"),
    el("thead", {}, el("tr", {}, el("th", { scope: "col" }, "Seed"), ...ARMS.map((a) => el("th", { scope: "col" }, ARM_NAME[a])))), gridBody);
  const pairSelect = el("select", { id: "pair" }, ...Object.entries(PAIRS).map(([k, v]) => el("option", { value: k }, v[2])));
  pairSelect.value = pair;
  const compareLine = el("p", { id: "compare-line", "aria-live": "polite" });
  const play = el("button", { type: "button", id: "play" }, "Step through cases");
  const pauseBtn = el("button", { type: "button", id: "pause", disabled: "" }, "Pause");
  const reset = el("button", { type: "button", id: "reset" }, "Back to first case");
  const playState = el("p", { id: "playstate", class: "note" }, "Playback stopped");
  const exportBtn = el("button", { type: "button", id: "export", class: "primary" }, "Export this case record");

  function select(c: Case, save = true): void {
    current = c;
    for (const [t, b] of buttons) b.setAttribute("aria-pressed", String(t === c.test_index));
    caseSelect.value = String(c.test_index);
    caseTitle.textContent = `Test image ${c.test_index}`;
    drawPlate(benchCanvas, c);
    facts.replaceChildren(
      el("dt", {}, "Label"), el("dd", {}, String(c.label)),
      el("dt", {}, "Swatch"), el("dd", {}, `${cornerWords(c.swatch_corner)}, shade encodes ${c.swatch_digit}`),
      el("dt", {}, "Outcome group"), el("dd", {}, `seed 1, ${c.group}`));
    gridBody.replaceChildren(...SEEDS.map((s) => el("tr", {}, el("th", { scope: "row" }, s), ...ARMS.map((a) => {
      const p = c.predictions[s][a];
      const verdict = p === c.label ? "right" : p === c.swatch_digit ? "wrong, follows the swatch" : "wrong";
      return el("td", {}, el("span", { class: "digit" }, String(p)), " ", el("span", { class: "verdict" }, verdict));
    }))));
    compare();
    if (save) writePrefs(PREFS_KEY, { case: c.test_index, pair });
  }
  function compare(): void {
    const [a, b] = PAIRS[pair];
    const part = (arm: Arm) => `${ARM_NAME[arm]}: right in ${rightCount(current, arm)} of 3 seeds, swatch digit in ${swatchCount(current, arm)} of 3`;
    compareLine.textContent = `${part(a)}. ${part(b)}.`;
  }
  pairSelect.addEventListener("change", () => { pair = pairSelect.value; compare(); writePrefs(PREFS_KEY, { case: current.test_index, pair }); });

  const player = new Playback(cases.length, 1600, (i) => select(cases[i], false), (s) => {
    playState.textContent = s === "playing" ? "Playback running" : s === "paused" ? "Playback paused" : "Playback done, last case shown";
    play.disabled = s === "playing";
    pauseBtn.disabled = s !== "playing";
  });
  play.addEventListener("click", () => { if (current === cases[cases.length - 1]) player.jump(0); player.play(); });
  pauseBtn.addEventListener("click", () => player.pause());
  reset.addEventListener("click", () => player.reset());

  exportBtn.addEventListener("click", () => {
    const [a, b] = PAIRS[pair];
    const { pixels: _pixels, ...caseRecord } = current;
    void _pixels;
    downloadJson(`study127-case-${current.test_index}.json`, {
      case: caseRecord,
      compare: { pair, arms: [a, b], right_seeds: { [a]: rightCount(current, a), [b]: rightCount(current, b) }, swatch_seeds: { [a]: swatchCount(current, a), [b]: swatchCount(current, b) } },
    }, data, ["C1", "C3"]);
  });

  const motionRow = el("div", { class: "controls", id: "motion-row" }, play, pauseBtn, reset);
  const motionNote = el("p", { class: "note", id: "motion-note" }, "Choose a case from the list. Automatic playback is off.");
  const syncMotion = () => { motionRow.hidden = reducedMotion.matches; playState.hidden = reducedMotion.matches; motionNote.hidden = !reducedMotion.matches; };
  reducedMotion.addEventListener("change", syncMotion);
  syncMotion();

  const bench = el("section", { id: "bench", "aria-labelledby": "bench-h" },
    el("h2", { id: "bench-h" }, "Compare saved predictions from seeds 1 to 3"),
    el("p", {}, "Each case is a test image the models scored, checked against the stored predictions: the first 3 cohort images in each of four seed 1 outcome groups."),
    el("div", { class: "bench" },
      el("div", { class: "bench-list" }, casePick, list, motionRow, playState, motionNote),
      el("div", { class: "bench-detail" },
        caseTitle,
        el("div", { class: "detail-top" }, el("figure", { class: "bench-fig" }, benchCanvas), facts),
        el("div", { class: "scroll-region", role: "region", "aria-label": "Prediction grid", tabindex: "0" }, grid),
        el("div", { class: "compare" }, el("label", { for: "pair" }, "Compare"), pairSelect),
        compareLine,
        el("div", { class: "controls" }, exportBtn))));

  const details = el("section", { id: "details", "aria-labelledby": "details-h" },
    el("h2", { id: "details-h" }, "Details"),
    disclose("statements", "Replicated, extended and built",
      el("p", {}, el("span", { class: "lead-in" }, "Replicated: "), "the paper's Decoy MNIST ordering, in one development retrain before the study (actual local execution)."),
      el("p", {}, el("span", { class: "lead-in" }, "Extended and measured: "), "the penalty against an equally informed re-shading control at a 1% annotation budget, in 3 seeds (separately implemented local validation)."),
      el("p", {}, el("span", { class: "lead-in" }, "Built: "), "the case bench, which shows saved test images with each arm's predictions and exports a case record carrying the package version, data sha256 and claim ids, which tools/check_export.py checks. It runs no model in the browser.")),
    disclose("checks", "Checks on the extension result",
      el("ul", {}, el("li", {}, claim(data, "C8")), el("li", {}, claim(data, "C9")))),
    disclose("methods", "Methods and limits",
      el("p", {}, "Arms within a seed share the training swatches, the initial weights and the training schedule. Accuracy is the share of cohort images whose predicted digit equals the label. Intervals are Wald intervals on the paired difference; the seed is the independent unit and images are not pooled across seeds."),
      el("ul", {},
        el("li", {}, "3 training seeds, one annotation fraction and one control variant: in-place re-shading of the annotated images, with no extra copies. A stronger augmentation could narrow the gap; it was not tested."),
        el("li", {}, "The swatch always sits in the same corner pixels, so a penalty that shrinks those first-layer weights reaches every image. This study says nothing about decoys whose position varies."),
        el("li", {}, "The upstream training code was checked through the development ordering, not line by line. Novelty was not searched."))),
    disclose("unrun", "Not run", el("p", {}, claim(data, "C11"))),
    disclose("evidence", "Evidence labels",
      el("ul", { class: "evidence" }, ...data.claims.map((c) => el("li", {}, el("span", { class: "digit" }, c.id), ` ${c.label}`)))),
    disclose("sources", "Sources and licenses",
      el("ul", {},
        el("li", {}, "Paper: Ross, Hughes and Doshi-Velez, Right for the Right Reasons: Training Differentiable Models by Constraining their Explanations, IJCAI 2017. ", el("a", { href: "https://arxiv.org/abs/1703.03717v2" }, "arXiv 1703.03717v2"), ", arXiv non-exclusive distribution license."),
        el("li", {}, "Code: ", el("a", { href: "https://github.com/dtak/rrr" }, "github.com/dtak/rrr"), " at commit ", el("span", { class: "digit mono-id" }, "d83a16ee4a989ba47ef1b1a43acc5f528a899b1f"), ", MIT License, copyright Data to Actionable Knowledge (DtAK) Lab. The two upstream files used are copied unedited with their license."),
        el("li", {}, "Data: MNIST, from local copies whose sha256 values are recorded with the study. Its license was not confirmed."),
        el("li", {}, "Design reference: Unslop by Damir Sokolovsky, CC BY 4.0."))));

  app.replaceChildren(lead, paper, extension, bench, details);
  select(current, false);
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const data = (await loadData()) as Study;
    if (!Array.isArray(data.cases) || !Array.isArray(data.per_seed)) throw new Error("unexpected data shape");
    render(data);
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
void start();
