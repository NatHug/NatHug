// A rendered 3D glass hourglass that turns over by itself each minute. The countdown and the bar run live; a picture ahead for each minute turns the glass.
// The hourglass is 1 image (a Blender render with a clear background), so the widget's blue shows through the glass.
// Lean on purpose: 60 pictures ahead, so each holds about 13 parts.
const P = (light, dark) => ({ light, dark });
const MESH = { mesh: [P("#1A44A3", "#10306F"), P("#14337F", "#0B1F52"), P("#0A5A74", "#064055"), P("#173488", "#0C2263")] };
const INK = "#FFFFFF", GRAY = "#FFFFFFD6", MUTED = "#FFFFFFB3";
const SAND = "#E8A15A";
const MIN = 60000;
// The render, upright and turned by 180 degrees. Width / height of the image.
const ART = "https://raw.githubusercontent.com/NatHug/NatHug/claude/zen-gates-0e2dd2/hourglass-3d/", RATIO = 480 / 849;

// from parts.js, as it is
const FULL = { maxWidth: "infinity", maxHeight: "infinity" };
const system = ({ ground = { light: "#FFFFFF", dark: "#1F1F1F" }, well = { light: "#F4F4F4", dark: "#2C2C2C" }, ink = { light: "#1A1A1A", dark: "#EFEFEF" }, gray = { light: "#1A1A1AB3", dark: "#EFEFEFB3" }, accent = ink, muted = { light: "#1A1A1A9E", dark: "#EFEFEF8C" } } = {}) => {
  const t = (s, font, weight, o = {}) => Text(String(s), { font, weight, color: ink, lineLimit: 1, ...o }), pill = (label, color, { icon, font = 15, ...o }) => HStack({ spacing: 6, clip: "capsule", ...o }, icon ? Icon(icon, { font: 17, weight: "semibold", color }) : null, t(label, font, "semibold", { color, padding: { trailing: icon ? 4 : 0 } }));
  return { ground, well, ink, gray, accent, muted, t, second: (s, font = 15, o = {}) => t(s, font, "regular", { color: gray, ...o }),
    main: (label, action, args, o = {}) => Button({ action, args }, pill(label, ground, { height: 40, padding: { horizontal: 16 }, background: ink, ...o })),
    quiet: (label, action, args, o = {}) => Button({ action, args }, pill(label, ink, { height: 32, padding: { horizontal: 12 }, border: { color: { color: ink, opacity: 0.2 }, width: 1 }, ...o })),
    round: (icon, label, action, args, o = {}) => Button({ action, args }, Icon(icon, { label, font: 17, color: gray, width: 32, height: 32, ...o })),
    tile: (name, o = {}) => Icon(name, { font: 20, color: accent, width: 36, height: 36, background: well, cornerRadius: 12, ...o }),
    hero: (label, value, font = 34, o = {}) => VStack({ align: "leading", spacing: 2 }, t(label, 15, "regular", { color: gray }), t(value, font, "bold", { contentTransition: "numericText", accentable: true, ...o })),
    pair: (title, line, font = 15, o = {}) => VStack({ align: "leading", spacing: font > 13 ? 6 : 4, maxWidth: "infinity", frameAlign: "leading" }, t(title, font, "semibold", o), line ? t(line, font, "regular", { color: gray, ...o }) : null),
    chip: (value, font = 15, o = {}) => t(value, font, "bold", { color: ground, background: accent, cornerRadius: 10, height: 36, padding: { horizontal: 8 }, ...o }),
    box: (o, ...kids) => VStack({ align: "leading", spacing: 6, padding: 12, background: well, cornerRadius: 16, ...o }, kids),
    root: { containerBackground: { linear: [ground, ground] }, tint: accent, color: ink, lineGap: 3, padding: 4, ...FULL } }; };

const { second, root } = system({ ground: P("#173A8F", "#0B1F52"), ink: INK, gray: GRAY, muted: MUTED, accent: SAND });

// The minute: flips fall at start + k minutes. start is null until the first tap: then each flip is on the minute.
function phase(ctx) {
  const a = ctx.state.start ?? 0, k = Math.floor((ctx.now - a) / MIN), at = a + k * MIN;
  return { k, at, next: at + MIN, odd: (((k + (ctx.state.off ?? 0)) % 2) + 2) % 2 === 1 };
}

// The hour: 1 grain for each minute, the flips of this hour filled (large).
const FORMATS = new Map(), formatOf = (locale, options) => { const key = locale + JSON.stringify(options); if (!FORMATS.has(key)) FORMATS.set(key, new Intl.DateTimeFormat(locale, options)); return FORMATS.get(key); };
const minuteOf = ctx => Number(formatOf("en-US", { timeZone: ctx.timeZone, minute: "numeric" }).format(new Date(ctx.now))) % 60;

// The hourglass: when odd the image is turned by 180 degrees, so the turned render is shown: it looks the same, and the turn animates at each flip.
const hourglass = (ph, h) => Image(ART + (ph.odd ? "hourglass-down.png" : "hourglass-up.png"), {
  mode: "fit", width: Math.round(h * RATIO), height: h, media: true, label: "Hourglass",
  rotation: ph.odd ? 180 : 0, animation: { curve: "smooth", duration: 1.2, value: ph.k } });

// The flip: a pill of glass, 1 Text.
const flip = (h, o = {}) => Button({ action: "flip" }, Text("Flip now", { font: 15, weight: "semibold", color: INK, lineLimit: 1, height: h, maxWidth: "infinity", background: "#FFFFFF2E", border: { color: "#FFFFFF73", width: 1 }, clip: "capsule", ...o }));

widget = {
  layout: 2,
  initialState: { start: null, off: 0 },
  refreshMinutes: 15,
  // No code runs by itself: a picture ahead at each flip, for the next 60 minutes. refreshMinutes makes the list anew.
  timeline(ctx) {
    const ph = phase(ctx);
    return Array.from({ length: 60 }, (_, j) => ({ at: ph.at + (j + 1) * MIN + 300, state: {} }));
  },
  actions: {
    // A tap turns the glass at once: a new minute starts now.
    flip(ctx) { const ph = phase(ctx); ctx.state.off = ph.odd ? 0 : 1; ctx.state.start = ctx.now; },
  },
  render(ctx) {
    const f = ctx.family, ph = phase(ctx), live = { timerInterval: [ph.at, ph.next], countsDown: true, monospacedDigit: true, color: INK, lineLimit: 1 };
    const timer = font => Text({ ...live, font, weight: "bold", height: Math.ceil(font * 1.2), maxWidth: "infinity", frameAlign: "leading", accentable: true });
    const bar = Progress({ timerInterval: [ph.at, ph.next], tint: SAND, maxWidth: "infinity", padding: { top: 8 } });
    const base = { ...root, containerBackground: MESH, design: "rounded" };

    if (f === "small") return VStack({ ...base, spacing: 6 },
      Button({ action: "flip", label: "Flip now" }, hourglass(ph, 94)),
      HStack({ spacing: 4 }, second("Flip in", 15), Text({ ...live, font: 15, weight: "semibold", fixedSize: true })));

    if (f === "extraLarge") return VStack({ ...base, spacing: 16 },
      hourglass(ph, 368), bar,
      HStack({ spacing: 16, align: "bottom" }, VStack({ align: "leading", spacing: 2, maxWidth: "infinity" }, second("Next flip"), timer(48)), flip(40, { width: 140, margin: { trailing: -4, bottom: -4 } })));

    const large = f === "large", m = large ? minuteOf(ctx) : 0;
    return HStack({ ...base, spacing: 20 },
      hourglass(ph, ctx.height - 40),
      VStack({ align: "leading", spacing: 0, ...FULL }, second("Next flip"), timer(34), bar,
        large ? [second("This hour", 15, { padding: { top: 16, bottom: 8 } }),
          Dots({ data: Array.from({ length: 60 }, (_, i) => (i <= m ? 1 : 0)), columns: 10, gap: 0.3, color: SAND, empty: "#FFFFFF2E", today: m, maxWidth: "infinity", height: 61 })] : null,
        Spacer({ minLength: 8 }), flip(large ? 40 : 36, { margin: { trailing: -4, bottom: -4 } })));
  },
};
