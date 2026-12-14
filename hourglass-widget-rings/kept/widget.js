// A heavenly hourglass in interlocking rings of pale crystal and rose gold, studded with pearls and gems, floating on clouds.
// The sand is live: behind the render's see-through chambers stand 2 progress bars that iOS itself runs through the minute,
// the top one counting down (the sand drains), the bottom one counting up (the pile grows). At each minute a picture ahead
// turns the glass and its rings over, and the next minute starts. 60 pictures ahead, so each holds about 13 parts.
const P = (light, dark) => ({ light, dark });
const SKY = { mesh: [
  P("#F4EFF2", "#14101C"), P("#F9F5F6", "#1B1626"), P("#F4EFF2", "#14101C"),
  P("#EDE5EC", "#221B30"), P("#FFFFFF", "#372B49"), P("#EDE5EC", "#221B30"),
  P("#E6DDE6", "#18131F"), P("#EFE8EE", "#201A2A"), P("#E6DDE6", "#18131F")] };
const INK = P("#3B2C3A", "#FFFFFF"), GRAY = P("#3B2C3AB8", "#FFFFFFC7"), MUTED = P("#3B2C3A99", "#FFFFFFA6"), ROSE = P("#9A543F", "#F2C3AE");
const SAND = "#D4AE93";
const MIN = 60000;
// The render, upright and turned by 180 degrees (600 x 800), and the place of each chamber's live bar in it (shares of its size).
const ART = "https://raw.githubusercontent.com/NatHug/NatHug/claude/zen-gates-0e2dd2/hourglass-rings/", RATIO = 0.75;
const HOLES = { top: { cx: 0.5, cy: 0.30414, w: 0.22599, h: 0.28431 }, bottom: { cx: 0.5, cy: 0.68235, w: 0.22599, h: 0.28431 } };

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

const { second, root } = system({ ground: P("#F7F3F5", "#1B1626"), ink: INK, gray: GRAY, muted: MUTED, accent: ROSE });

// The minute: flips fall at start + k minutes. start is null until the first tap: then each flip is on the minute.
function phase(ctx) {
  const a = ctx.state.start ?? 0, k = Math.floor((ctx.now - a) / MIN), at = a + k * MIN;
  return { k, at, next: at + MIN, odd: (((k + (ctx.state.off ?? 0)) % 2) + 2) % 2 === 1 };
}

// Flips since midnight, in the iPhone's zone (large and extra large).
const FORMATS = new Map(), formatOf = (locale, options) => { const key = locale + JSON.stringify(options); if (!FORMATS.has(key)) FORMATS.set(key, new Intl.DateTimeFormat(locale, options)); return FORMATS.get(key); };
function flipsToday(ctx) {
  const p = {};
  for (const { type, value } of formatOf("en-US", { timeZone: ctx.timeZone, hour: "numeric", minute: "numeric", hourCycle: "h23" }).formatToParts(new Date(ctx.now))) p[type] = +value;
  const a = ctx.state.start ?? 0, idx = ms => Math.floor((ms - a) / MIN), midnight = ctx.now - ((p.hour % 24) * 60 + p.minute) * MIN - (ctx.now % MIN);
  const n = idx(ctx.now) - idx(midnight - 1);
  return new Intl.NumberFormat(ctx.locale).format(n) + (n === 1 ? " flip today" : " flips today");
}

// The hourglass: 2 live bars, then the render over them. A linear bar is 4 pt thick: scale makes it the chamber's width,
// rotation stands it up. When odd, all is turned by 180 degrees and drawn turned, so it looks the same and the turn animates.
function hourglass(ph, h) {
  const W = Math.round(h * RATIO);
  const bar = (hole, down) => {
    const k = (hole.w * W) / 4, len = hole.h * h, cx = ph.odd ? 1 - hole.cx : hole.cx, cy = ph.odd ? 1 - hole.cy : hole.cy;
    return Progress({ timerInterval: [ph.at, ph.next], countsDown: down, tint: SAND, width: len / k, scale: k, rotation: ph.odd ? 90 : -90, offset: { x: (cx - 0.5) * W, y: (cy - 0.5) * h } });
  };
  return ZStack({ width: W, height: h, label: "Hourglass in rings", rotation: ph.odd ? 180 : 0, animation: { curve: "smooth", duration: 1.2, value: ph.k } },
    bar(HOLES.top, true), bar(HOLES.bottom, false),
    Image(ART + (ph.odd ? "overlay-down.png" : "overlay-up.png"), { mode: "fit", width: W, height: h, media: true, label: "Hourglass in rings" }));
}

// The flip: a pill of frosted glass, 1 Text.
const flip = (h, o = {}) => Button({ action: "flip" }, Text("Flip now", { font: 15, weight: "semibold", color: INK, lineLimit: 1, height: h, maxWidth: "infinity", background: P("#FFFFFFB3", "#FFFFFF24"), border: { color: P("#3B2C3A38", "#FFFFFF66"), width: 1 }, clip: "capsule", ...o }));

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
    const base = { ...root, containerBackground: SKY, design: "rounded" };

    if (f === "small") return VStack({ ...base, spacing: 6 },
      Button({ action: "flip", label: "Flip now" }, hourglass(ph, 94)),
      HStack({ spacing: 4 }, second("Flip in", 15), Text({ ...live, font: 15, weight: "semibold", fixedSize: true })));

    if (f === "medium") return HStack({ ...base, spacing: 20 },
      hourglass(ph, ctx.height - 40),
      VStack({ align: "leading", spacing: 0, ...FULL }, second("Next flip"), timer(34), Spacer({ minLength: 8 }), flip(36, { margin: { trailing: -4, bottom: -4 } })));

    const big = f === "extraLarge";
    return VStack({ ...base, spacing: big ? 16 : 12 },
      hourglass(ph, big ? 392 : 214),
      HStack({ spacing: 16, align: "bottom" },
        VStack({ align: "leading", spacing: 2, maxWidth: "infinity" }, second("Next flip"), timer(big ? 48 : 34), second(flipsToday(ctx), big ? 15 : 13, { padding: { top: 2 } })),
        flip(40, { width: 132, margin: { trailing: -4, bottom: -4 } })));
  },
};
