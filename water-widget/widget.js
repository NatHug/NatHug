// Water: a glass of 8 bands that fills, one band for each glass drunk today.
const GOAL = 8;
const P = (light, dark) => ({ light, dark });
const GROUND = P("#EAF4FB", "#0B1726"), INK = P("#0F2A44", "#EAF4FB"), GRAY = P("#0F2A44B3", "#EAF4FBB3"), MUTED = P("#0F2A449E", "#EAF4FB8C");
const WATER = P("#1B74C9", "#3D8FE0"), TRACK = P("#0F2A442E", "#EAF4FB2E"), RIM = P("#0F2A4466", "#EAF4FB66");

// from start.js, as they are
const DAY = 86400000;
const dayAt = (year, month, day) => Date.UTC(year, month - 1, day) / DAY;
const FORMATS = new Map(), formatOf = (locale, options) => { const key = locale + JSON.stringify(options); if (!FORMATS.has(key)) FORMATS.set(key, new Intl.DateTimeFormat(locale, options)); return FORMATS.get(key); };
const dayOf = (when, zone) => {
  if (typeof when === "string" && /^\d{4}-\d{2}-\d{2}([T ][\d:.]+)?$/.test(when)) return dayAt(+when.slice(0, 4), +when.slice(5, 7), +when.slice(8, 10));
  if (typeof when === "number" && Math.abs(when) < 1e7) return when;
  const date = new Date(typeof when === "number" && when >= 1e9 && when < 4e9 ? when * 1000 : when ?? NaN), p = {};
  if (isNaN(date)) return NaN;
  for (const { type, value } of formatOf("en-US", { timeZone: zone, year: "numeric", month: "numeric", day: "numeric" }).formatToParts(date)) p[type] = +value;
  return dayAt(p.year, p.month, p.day);
};
const partsOf = day => { const d = new Date(day * DAY); return { year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, n: d.getUTCDate(), weekday: d.getUTCDay() }; };
const sayDay = (day, locale, options = { weekday: "short", month: "short", day: "numeric" }) => formatOf(locale, { ...options, timeZone: "UTC" }).format(new Date(day * DAY));
const count = (n, one, many = one + "s") => n + " " + (+n === 1 ? one : many);
const daysFrom = (first, n) => Array.from({ length: n }, (_, i) => first + i);
const weekOf = (day, firstWeekday = 0) => daysFrom(day - (partsOf(day).weekday - firstWeekday + 7) % 7, 7);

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

const { t, second, hero, pair, root } = system({ ground: GROUND, ink: INK, gray: GRAY, muted: MUTED, accent: WATER });
const LEFT = { maxWidth: "infinity", frameAlign: "leading" };

// 1 log by day: "2026-12-14": 3
const keyOf = day => new Date(day * DAY).toISOString().slice(0, 10);
const todayOf = ctx => dayOf(ctx.now, ctx.timeZone);
const got = (ctx, day) => ctx.state.log[keyOf(day)] ?? 0;
const hourOf = (ms, tz) => Number(formatOf("en-US", { timeZone: tz, hour: "numeric", hourCycle: "h23" }).format(new Date(ms)));
const FIRST = locale => (/-(US|CA|MX|BR|JP|IL|PH|IN)$/i.test(locale) || locale === "en" ? 0 : 1);

// The plan: 1 glass every 2 hours, from 8 AM to 10 PM.
const due = ctx => Math.max(0, Math.min(GOAL, Math.floor((hourOf(ctx.now, ctx.timeZone) - 8) / 2) + 1));
const pace = (ctx, n) => (n >= GOAL ? (n > GOAL ? "Goal met, +" + (n - GOAL) : "Goal met") : n >= due(ctx) ? "On track" : due(ctx) - n + " behind");
function next(ctx, n) {
  if (n >= GOAL) return "See you tomorrow";
  const d = new Date(ctx.now); d.setHours(8 + 2 * n, 0, 0, 0);
  if (d.getTime() <= ctx.now) return "Have one now";
  const o = ctx.units.hours === 12 ? { hour: "numeric", hour12: true } : { hour: "2-digit", minute: "2-digit", hour12: false };
  return "Next by " + formatOf(ctx.locale, o).format(d);
}
const status = (ctx, n) => (n >= GOAL ? pace(ctx, n) : pace(ctx, n) + " · " + next(ctx, n).replace(/^./, c => c.toLowerCase()));

// The glass: 1 tapered shape, the empty track. Each glass drunk is 1 band of water, from the bottom up.
const slab = (top, bot, K = 0.14) => [["M", K * top, top], ["L", 1 - K * top, top], ["L", 1 - K * bot, bot], ["L", K * bot, bot], ["Z"]];
function glass(n, w, h) {
  const g = 3 / h;
  return ZStack({ width: w, height: h, label: Math.min(n, GOAL) + " of " + GOAL + " glasses" },
    Path({ d: slab(0, 1), fill: TRACK, width: w, height: h }),
    Array.from({ length: Math.min(n, GOAL) }, (_, i) => Path({ d: slab(1 - (i + 1) / GOAL, 1 - i / GOAL - (i ? g : 0)), fill: WATER, accentable: true, width: w, height: h })));
}

const add = (word, size) => Button({ action: "add" }, HStack({ spacing: 6, maxWidth: "infinity", height: size, background: INK, clip: "capsule" },
  Icon("plus", { ...(word ? {} : { label: "Add a glass" }), font: 17, weight: "semibold", color: GROUND }), word ? t("Glass", 15, "semibold", { color: GROUND, padding: { trailing: 4 } }) : null));
const undo = (n, size) => Button({ action: "undo", hidden: n === 0 }, Icon("arrow-bend-up-left", { label: "Undo", font: 17, weight: "semibold", color: INK, width: size, height: size, border: { color: RIM, width: 1 }, clip: "circle" }));
const buttons = (n, word, size, margin) => HStack({ spacing: 8, margin }, word ? [undo(n, size), add(word, size)] : [add(false, size), undo(n, size)]);

// The week: a bar for each day, as full as the day was. A day with none is a dot.
function week(ctx, n, h) {
  const today = todayOf(ctx);
  return HStack({ spacing: 0 }, weekOf(today, FIRST(ctx.locale)).map((day, i) => {
    const v = day === today ? n : day < today ? got(ctx, day) : 0, w = 18;
    return [i ? Spacer({ minLength: 0 }) : null, VStack({ spacing: 6, width: 30 },
      ZStack({ align: "bottom", width: 30, height: h }, Capsule({ fill: v > 0 || day === today ? WATER : TRACK, accentable: v > 0, width: w, height: Math.max(w, (h * Math.min(v, GOAL)) / GOAL) })),
      t(sayDay(day, ctx.locale, { weekday: "narrow" }), 13, day === today ? "semibold" : "regular", { label: sayDay(day, ctx.locale, { weekday: "long" }) + ", " + v + " of " + GOAL, color: day === today ? INK : MUTED }))];
  }));
}

// Today's plan: the 8 times, filled as the glasses come.
function plan(ctx, n) {
  return HStack({ spacing: 8 }, Array.from({ length: GOAL }, (_, i) => {
    const at = 8 + 2 * i, label = ctx.units.hours === 12 ? String(((at + 11) % 12) + 1) : String(at);
    return VStack({ spacing: 4, maxWidth: "infinity" }, Capsule({ height: 12, maxWidth: "infinity", fill: i < n ? WATER : TRACK, accentable: i < n }), second(label, 13, { color: MUTED }));
  }));
}

widget = {
  layout: 2,
  initialState: { log: {} },
  refreshMinutes: 360,
  // No code runs by itself: the pictures ahead, at midnight (the glass is empty again) and at each planned glass ("on track" moves on).
  timeline(ctx) {
    const d = new Date(ctx.now);
    return Array.from({ length: 24 }, (_, i) => new Date(d.getFullYear(), d.getMonth(), d.getDate(), d.getHours() + i + 1))
      .filter(at => at.getHours() === 0 || (at.getHours() >= 8 && at.getHours() % 2 === 0)).map(at => ({ at: at.getTime() + 1000, state: {} }));
  },
  actions: {
    add(ctx) {
      const day = todayOf(ctx), log = ctx.state.log;
      log[keyOf(day)] = Math.min(99, got(ctx, day) + 1);
      for (const k of Object.keys(log)) if (k < keyOf(day - 21)) delete log[k];
    },
    undo(ctx) { const day = todayOf(ctx); if (got(ctx, day) > 0) ctx.state.log[keyOf(day)] = got(ctx, day) - 1; },
  },
  render(ctx) {
    const f = ctx.family, today = todayOf(ctx), n = got(ctx, today), gap = Spacer({ minLength: 8 });
    if (f === "small") return VStack({ ...root, align: "leading", spacing: 0, design: "rounded" },
      HStack({ align: "top", spacing: 12 },
        VStack({ align: "leading", spacing: 2, ...LEFT }, second("Glasses"), t(n, 34, "bold", { contentTransition: "numericText", accentable: true }), second(n >= GOAL ? "Done" : GOAL - n + " to go")),
        glass(n, 44, 81)),
      gap, buttons(n, false, 36, { horizontal: -4, bottom: -4 }));

    const value = hero("Glasses today", n ? n + " of " + GOAL : GOAL + " to go", 34, { minScale: 0.8 });
    if (f === "medium") return HStack({ ...root, align: "top", spacing: 16, design: "rounded" },
      glass(n, 60, ctx.height - 40),
      VStack({ align: "leading", spacing: 0, ...FULL }, value, second(status(ctx, n), 15, { padding: { top: 2 } }), gap, buttons(n, true, 36, { trailing: -4, bottom: -4 })));

    // The week shows from its first glass. Before that, the plan of the day takes its place, and the glass grows.
    const big = f === "extraLarge", days = weekOf(today, FIRST(ctx.locale)).filter(day => day <= today);
    const hist = days.some(day => got(ctx, day) > 0), full = days.filter(day => got(ctx, day) >= GOAL).length;
    const TOP = big ? 236 : 208;
    const head = (s, side) => HStack({ spacing: 8, padding: { bottom: 8 } }, t(s, 17, "semibold", LEFT), side ? second(side) : null);
    const planBlock = [head("Today's plan", ctx.units.system === "metric" ? "About 2 L" : "About 64 oz"), plan(ctx, n)];
    return VStack({ ...root, align: "leading", spacing: 0, design: "rounded" },
      HStack({ align: "top", spacing: 16, height: TOP },
        glass(n, Math.round(TOP * 0.53), TOP),
        VStack({ align: "leading", spacing: 0, ...FULL }, value, Spacer({ minLength: 8 }), pair(pace(ctx, n), next(ctx, n)), Spacer({ minLength: 16 }), buttons(n, true, 40, { trailing: -4 }))),
      Spacer({ minLength: 16 }),
      big ? [planBlock, Spacer({ minLength: 16 })] : null,
      hist || big ? [head("This week"), week(ctx, n, big ? 72 : 44)] : planBlock,
      big ? [Spacer({ minLength: 16 }), second(full ? count(full, "day") + " at goal this week" : "8 glasses make a full day")] : null);
  },
};
