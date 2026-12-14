// ICONS. `Icon(name, {style, fill})` draws Phosphor Icons by their names ("arrow-up-right"), in a square of 1.2 x the font. No SF Symbols, no logos. The drawing is smaller than its square: font 17 beside words and in buttons, 20 in a tile. Find a name: `check.mjs --icons coffee rain`.
// STYLES. No `style`: lines, for controls and beside words; bold at weight semibold or more, also an inherited one ("bold" and "regular" force it). "fill": solid, for the on state, tiny sizes and busy ground. "duotone": thin lines over a pale shape, for things (sun, cup, pet) from font 17 on: take it where icons tell rows or cells apart, and for an empty state. The prop `fill` gives that shape a second color: the thing's own or the accent. Keep it far from the lines' color in both modes, as in `Icon("sun", {font: 28, style: "duotone", color: "#3A2A00", fill: "#FFC53D"})`; under white lines take a middle or deep tone. A tinted or clear Home Screen drops that color: never show a state by it. 1 style for the things of a widget, plus "fill" for on. plus, minus, x, check, checks and dots-three keep lines: fill and duotone put them in a box. fill does so with waves, chart-line and list-checks too, and puts snowflake on a disc.
// AN IDEA that you may use, not a rule: if the widget is about 1 thing that an icon shows well (a cat, a plant, a coffee, a race, a target), 1 duotone icon of it in 2 colors, font 40 to 56, can name the subject in the FIRST picture. Pick its place by the direction: beside the title, beside the number, in a corner, in a ring, on a badge or a stamp. Look the thing up with `--icons`. Leave it out where you draw the thing, or where the number or the manner needs the room.
// Actions: plus minus x check checks plus-circle x-circle check-circle circle play pause stop shuffle arrow-clockwise (refresh) arrow-counter-clockwise (reset) arrow-bend-up-left (undo) arrows-clockwise pencil-simple trash copy export (share) magnifying-glass gear-six dots-three
// Arrows: arrow-up arrow-down arrow-left arrow-right arrow-up-right arrow-square-out caret-up caret-down caret-left caret-right trend-up trend-down
// State: warning warning-circle info question prohibit seal-check lock lock-open eye eye-slash bell bell-slash cloud-slash (offline) star heart flag push-pin thumbs-up smiley crown target trophy lightning lightbulb fire sparkle
// Time, sky, place: clock timer alarm hourglass calendar sun sun-horizon moon moon-stars cloud cloud-sun cloud-rain cloud-snow cloud-fog cloud-lightning drop wind snowflake umbrella thermometer globe map-pin house buildings tree leaf mountains waves
// Things: envelope chat phone user users book-open note file folder list-checks gift ticket key coffee fork-knife pill barbell bed bicycle car train airplane person-simple-run paw-print plant credit-card wallet coins chart-bar chart-line gauge camera music-note headphones game-controller dice-five cake wrench broom brain
// 4 names draw another thing than in Phosphor: memory a brain, notification a bell, share an arrow out of a box, book an open book. Names in older widgets (add, starFilled) still work. Weather in 2 or 3 colors: `skyGlyph` of parts.js, not mixed with the cloud icons. If no icon shows the thing: draw it, say it in a word, or leave it out: no icon of another meaning, no emoji in its place. A thin icon over 40 pt is no hero: take duotone or fill, or draw it.

// 1. FUNCTIONS. Copy into widget.js only those that you use, as they are, with those that they call. x, y, w, h, d, r are points from the top left. A part with x and y goes into pin(...).
// PARTS. Copy the ones that you need, as they are. x, y, w, h, d are points from the top left of the widget. A part with x and y goes into pin(...).
const FULL = { maxWidth: "infinity", maxHeight: "infinity" };
const pin = (...kids) => ZStack({ align: "topLeading", ...FULL, frameAlign: "topLeading" }, kids);
const box = (x, y, w, h, ...kids) => ZStack({ align: "topLeading", width: w, height: h, frameAlign: "topLeading", offset: { x, y } }, kids);   // a part with its own 0...1 room for Paths
const dice = seed => () => (seed = (seed * 16807) % 2147483647) / 2147483647;                                       // the same chance at each render
const draw = (d, w, h, paint) => Path({ d, width: w, height: h, ...paint });
const line = (color, lineWidth = 2) => ({ stroke: color, lineWidth, lineCap: "round" });
// system(): the parts of TYPE AND GRID in 1 palette, each color a {light, dark} pair or 1 value. With no argument: the white card. root: the props of the root. t: a text in the ink, second: in gray. hero: a value under its label. pair: a title over its gray line. chip: a value on a flat sign. tile: an icon on a plate. box: a group on the well color. main and quiet take o.icon and o.font. round: a button with only an icon. Its code is in the example.
// DATES AND COUNTS. Do not work out a date, a count of days, a streak or the moon anew: copy these, as they are. The first 5 (DAY, dayAt, FORMATS and formatOf, dayOf, partsOf) go with each of the others.
// A day is a whole number here: the count of calendar days since Jan 1 1970. Days add and subtract as numbers, with no hours, no zone and no change of the clocks between them. dayAt, dayOf, nextOccurrence and nextWeekday give such a day.
// now is ctx.now and zone is ctx.timeZone, each time. when: ms, seconds (as many APIs send them), a Date, a day, or a text of an API ("2026-11-30", "2026-11-30T18:00": the day as it stands there. With "Z" or "+01:00" at its end: that moment, in the zone).
const DAY = 86400000;
const dayAt = (year, month, day) => Date.UTC(year, month - 1, day) / DAY;                                           // month: 1 to 12. dayAt(2026, 11, 31) is Dec 1
const FORMATS = new Map(), formatOf = (locale, options) => { const key = locale + JSON.stringify(options); if (!FORMATS.has(key)) FORMATS.set(key, new Intl.DateTimeFormat(locale, options)); return FORMATS.get(key); };   // each format is made 1 time: to make one is slow
const dayOf = (when, zone) => {   // NaN when there is no date: null, "", a text that is no date. Guard it, and show a dash
  if (typeof when === "string" && /^\d{4}-\d{2}-\d{2}([T ][\d:.]+)?$/.test(when)) return dayAt(+when.slice(0, 4), +when.slice(5, 7), +when.slice(8, 10));
  if (typeof when === "number" && Math.abs(when) < 1e7) return when;   // a day already
  const date = new Date(typeof when === "number" && when >= 1e9 && when < 4e9 ? when * 1000 : when ?? NaN), p = {};   // 1e9 to 4e9 are the seconds of 2001 to 2096. As ms they would be 5 weeks of 1970
  if (isNaN(date)) return NaN;
  for (const { type, value } of formatOf("en-US", { timeZone: zone, year: "numeric", month: "numeric", day: "numeric" }).formatToParts(date)) p[type] = +value;
  return dayAt(p.year, p.month, p.day);
};
const partsOf = day => { const d = new Date(day * DAY); return { year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, n: d.getUTCDate(), weekday: d.getUTCDay() }; };   // weekday: 0 is Sunday
const sayDay = (day, locale, options = { weekday: "short", month: "short", day: "numeric" }) => formatOf(locale, { ...options, timeZone: "UTC" }).format(new Date(day * DAY));   // the weekday and the date from 1 number: "Sat, Nov 14"
const daysUntil = (when, now, zone) => dayOf(when, zone) - dayOf(now, zone);                                        // calendar days: 0 is today, 1 is tomorrow, below 0 is past
const sayIn = n => (n === 0 ? "today" : n === 1 ? "tomorrow" : n === -1 ? "yesterday" : n > 0 ? "in " + n + " days" : -n + " days ago");
const count = (n, one, many = one + "s") => n + " " + (+n === 1 ? one : many);                                       // "1 day", "2 days", "0 days"
const nextOccurrence = (month, n, now, zone) => { const today = dayOf(now, zone), year = partsOf(today).year; for (let y = year; y <= year + 8; y++) { const day = dayAt(y, +month, +n); if (day >= today && partsOf(day).n === +n) return day; } return undefined; };   // a birthday, a holiday: today counts. Feb 29 waits for a leap year. Feb 30: undefined
const nextWeekday = (weekday, now, zone) => { const today = dayOf(now, zone); return today + (weekday - partsOf(today).weekday + 7) % 7; };   // today counts
const daysFrom = (first, n) => Array.from({ length: n }, (_, i) => first + i);                                      // a forecast: daysFrom(dayOf(now, zone), 5)
// For `timeline`: 1 picture ahead at the start of each of the next n days, by the iPhone's own clock and zone. No code runs by itself at midnight. With `refreshMinutes: 720` the list is made anew long before it ends, and each entry costs memory and time, so 3 are enough: timeline(ctx) { return midnights(ctx.now); }
const midnights = (now, n = 3) => Array.from({ length: n }, (_, i) => { const d = new Date(now); return { at: new Date(d.getFullYear(), d.getMonth(), d.getDate() + i + 1).getTime() + 1000, state: {} }; });
const weekOf = (day, firstWeekday = 0) => daysFrom(day - (partsOf(day).weekday - firstWeekday + 7) % 7, 7);         // the 7 days of the week that holds the day. firstWeekday: 0 Sunday, 1 Monday
const weekNumber = day => { const thursday = day - (partsOf(day).weekday + 6) % 7 + 3; return 1 + Math.floor((thursday - dayAt(partsOf(thursday).year, 1, 1)) / 7); };   // ISO 8601
const dayOfYear = day => day - dayAt(partsOf(day).year, 1, 1) + 1;
const daysInMonth = (year, month) => partsOf(dayAt(year, month + 1, 0)).n;
const monthGrid = (year, month, firstWeekday = 0) => { const first = weekOf(dayAt(year, month, 1), firstWeekday)[0], weeks = Math.ceil((dayAt(year, month + 1, 1) - first) / 7); return Array.from({ length: weeks }, (_, w) => daysFrom(first + w * 7, 7).map(day => ({ day, n: partsOf(day).n, inMonth: partsOf(day).month === (month + 11) % 12 + 1 }))); };   // rows of 7 cells. Leave a cell empty, or faint, when inMonth is false
const weekdayLabels = (locale, firstWeekday = 0, width = "narrow") => daysFrom(3 + firstWeekday, 7).map(day => sayDay(day, locale, { weekday: width }));   // the head of the grid, in the same order
// markOf(day): true (or 1, or a time) when the day is done, false when it has failed, undefined when it has no mark. Today with no mark is still open and does not end the streak. Today failed gives 0. The count stops at the first day that is not done, and after 10 years.
const streak = (markOf, today) => { if (markOf(today) === false) return 0; let n = 0; for (let day = markOf(today) ? today : today - 1; markOf(day) && n < 3660; day--) n++; return n; };
const bestStreak = (markOf, first, today) => { let best = 0, run = 0; for (let day = first; day <= today; day++) { run = markOf(day) ? run + 1 : 0; best = Math.max(best, run); } return best; };
const share = (part, whole) => (!(whole > 0) || !(part > 0) ? 0 : part >= whole ? 100 : Math.min(Math.max(Math.round(part / whole * 100), 1), 99));   // the % for the words, rounded. 100 only when all is done, 0 only when nothing is. The bar takes part / whole
const F57 = "0000000ehjlphe4c4444eeh1248vv2421he26aiv22vgu11he68guhhev124888ehhehheehhf12cehhvhhhuhhuhhuehgggheuhhhhhuvgguggvvggugggehgnhhfhhhvhhhe44444e72222ichikokihggggggvhrllhhhhpljhhhehhhhheuhhugggehhhliduhhukihfgge11uv444444hhhhhhehhhhha4hhhllrhhha4ahhhha4444v1248gv0440440000v000op248j300000cc01248g0", K57 = " 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ:-%./";   // 5 x 7: 7 rows to a character, each row 5 bits as 1 digit in base 32
const matrix = (text, { on = 1, off = 0, columns = 0 } = {}) => { const cs = (String(text) || " ").toUpperCase().split("").map(c => Math.max(0, K57.indexOf(c)) * 7), own = Math.max(0, cs.length * 6 - 1), cols = Math.max(columns, own), l = Math.floor((cols - own) / 2), data = [];   // a dot-matrix sign: 0-9, A-Z, space : - % . / as the data of ONE Dots, 7 rows. on and off: 0...1, a color or null. columns: a wider sign, the text in its middle. Returns { data, columns }
  for (let r = 0; r < 7; r++) for (let i = 0; i < cols; i++) { const j = i - l, c = cs[Math.floor(j / 6)]; data.push(j >= 0 && j < own && j % 6 < 5 && parseInt(F57[c + r], 32) >> (4 - j % 6) & 1 ? on : off); }
  return { data, columns: cols }; };
const sign = (x, y, w, text, color, dim, shape = "circle", columns = 0) => { const m = matrix(text, { columns }), c = w / m.columns; return box(x, y, w, c * 7, Dots({ ...m, gap: shape === "circle" ? 0.22 : 0.12, shape, color, empty: dim, width: w, height: c * 7, accentable: true })); };   // matrix as a lamp sign of width w. Its height is w / columns * 7. dim: the unlit lamps, the color at 10%, or "clear"
// tube: a neon tube along d. 2 wide pale strokes are its glow, then the tube. On a near-black ground. lw: the tube's width.
const tube = (d, w, h, color, lw = 3.5) => [[lw + 14, 0.1], [lw + 6, 0.25], [lw, 1]].map(([k, o]) => Path({ d, width: w, height: h, stroke: color, opacity: o, lineWidth: k, lineCap: "round", lineJoin: "round", ...(o === 1 ? { shadow: { color, radius: 11, x: 0, y: 0 } } : {}) }));
// halo: a soft light with no rim, behind a neon word or a lamp. x, y: its top left corner. Goes into pin(...).
const halo = (x, y, w, h, color) => box(x, y, w, h, Ellipse({ fill: { radial: [{ color, opacity: 0.35 }, { color, opacity: 0.15 }, { color, opacity: 0 }], radius: Math.max(w, h) / 2 }, width: w, height: h }));
// pane: a frosted glass pane: white at 22 to 12%, a rim of white at 40%. Words on it are white and bold. Under it lie blobs on a deep ground.
const pane = (w, h, radius, ...kids) => ZStack({ width: w, height: h }, RoundedRectangle({ radius, fill: { linear: ["#FFFFFF38", "#FFFFFF1F"], from: "topLeading", to: "bottomTrailing" }, width: w, height: h }), RoundedRectangle({ radius: Math.max(1, radius - 1), stroke: "#FFFFFF66", lineWidth: 2, width: w - 2, height: h - 2 }), kids);
// blob: a vivid soft ball of light with no rim. x, y: its CENTER. r: where it has faded out. Goes into pin(...). Make it large (r of a third to a half of the widget). Take deep, saturated colors, so that white words keep 4.5 to 1. A line of words lies over 1 blob or over the ground, not over the place where a blob ends.
const blob = (x, y, r, color) => box(x - r, y - r, r * 2, r * 2, Circle({ fill: { radial: [color, { color, opacity: 0.7 }, { color, opacity: 0.28 }, { color, opacity: 0 }], radius: r }, width: r * 2, height: r * 2 }));

// 2. THE EXAMPLE for your build. Take its build and its finish (type, gaps, parts, calm), not its colors. For the very same subject keep its motif too.
// EXAMPLE, level 3. Build: a timer with presets. The request: "i'd like a widget. tea timer with 3 presets green 2min black 4min herbal 6min"
// A timer in the tea's color. Learn: a live Text({timerInterval}) as the hero, a flat mug whose level and steam show the state, a live Progress, presets as equal tiles (rows in extraLarge).
// widget.json: "updates": [{"kind": "clock", "origin": "inferred", "every": "second"}]
// look: {"idea":"How long until my tea is ready","hero":"The time, and a mug that fills and steams","verdict":"Steeping / Ready","archetype":"number","palette":"1 hue for each tea","type":"default, time 34"}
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

const P = (light, dark) => ({ light, dark });
const HUES = ["#C8EDB4 #15281A #1B642B #8EDB7A", "#FAD3A3 #2E1C0D #86390A #F2AA5E", "#FBD0DA #2F141D #9E1E47 #F58CA8"]; // ground, tea
const TEAS = [{ id: "green", name: "Green", min: 2, temp: "175°F" }, { id: "black", name: "Black", min: 4, temp: "200°F" }, { id: "herbal", name: "Herbal", min: 6, temp: "212°F" }];
widget = {
  layout: 2,
  initialState: { tea: "green", end: 0 }, refreshMinutes: 60,
  actions: { pick(ctx, a) { ctx.state.tea = a.id; ctx.state.end = 0; }, start(ctx) { const t = TEAS.find(t => t.id === ctx.state.tea); ctx.state.end = ctx.now + t.min * 60000; }, stop(ctx) { ctx.state.end = 0; } },
  timeline(ctx) { return [ctx.state.end, ctx.state.end + 300000].filter(at => at > ctx.now).map(at => ({ at, state: {} })); },
  relevantNow(ctx) { return ctx.state.end + 300000 > ctx.now; },
  render(ctx) {
    const f = ctx.family, s = ctx.state, tea = TEAS.find(t => t.id === s.tea), on = s.end > ctx.now, ready = s.end && !on, xl = f === "extraLarge", n = TEAS.indexOf(tea), [a, b, c, d] = HUES[n].split(" ");
    const GROUND = P(a, b), INK = P(b, "#F5F1EA"), TEA = P(c, d), CUP = P("#FFFFFF", "#56544E"), { t, second, pair, box, round, root, gray } = system({ ground: GROUND, well: P("#FFFFFF80", "#FFFFFF14"), ink: INK, accent: TEA });
    const cup = (y, w, fill) => Path({ d: [["M", 0, y], ["C", .25, y - w, .5, y + w, .76, y], ["L", .76, .8], ["Q", .76, 1, .56, 1], ["L", .2, 1], ["Q", 0, 1, 0, .8], ["Z"]], fill }), line = (d, lineWidth, stroke, opacity) => Path({ d, stroke, lineWidth, lineCap: "round", opacity });
    const mug = (w, o) => ZStack({ width: w, height: w, label: ready ? "Full mug" : "Mug", ...o }, line([.18, .38, .58].flatMap(x => [["M", x, .22], ["C", x - .1, .15, x + .1, .1, x, .04]]), w / 18, TEA, ready ? 1 : on ? .5 : .2),
      line([["M", .76, .45], ["A", .76, .62, .17, -90, 90]], w / 11, CUP, 1), cup(.32, 0, CUP), cup(ready ? .42 : on ? .6 : .78, .08, TEA));
    const face = { font: 34, weight: "bold", lineLimit: 1, height: 41, maxWidth: "infinity", frameAlign: "leading" };
    const time = on ? Text({ timerInterval: [ctx.now, s.end], countsDown: true, monospacedDigit: true, ...face }) : Text(ready ? "Ready" : tea.min + ":00", ready ? { ...face, font: 28 } : face);
    const hero = label => VStack({ align: "leading", spacing: 2 }, label, time);
    const bar = ZStack({ height: 8, maxWidth: "infinity" }, on ? Progress({ timerInterval: [s.end - tea.min * 60000, s.end] }) : Progress({ value: ready ? 1 : 0, total: 1 }));
    const go = o => Button({ action: on || ready ? "stop" : "start" }, HStack({ spacing: 6, height: 40, background: INK, clip: "capsule", ...o },
      Icon(on ? "stop" : ready ? "arrow-counter-clockwise" : "play", { label: on ? "Stop" : "Start", font: 17, weight: "semibold", color: GROUND }), f === "small" ? null : t(on ? "Stop" : ready ? "Again" : "Start", 15, "semibold", { color: GROUND, padding: { trailing: 4 } })));
    const chip = c => Button({ action: "pick", args: { id: c.id }, label: c.id === s.tea ? "Selected" : "" }, box({ height: xl ? 84 : 68, maxWidth: "infinity", ...(c.id === s.tea ? { border: { color: TEA, width: 2 } } : {}) },
      HStack({ spacing: 12 }, xl ? Icon(c.id === s.tea ? "check-circle" : "circle", { font: 17, style: c.id === s.tea ? "fill" : "regular", color: c.id === s.tea ? TEA : gray }) : null,
        pair(c.name, c.min + " min"), xl ? second(c.temp) : null)));
    const swap = round("arrows-clockwise", "Next tea", "pick", { id: TEAS[(n + 1) % 3].id }, { color: INK, width: 40, height: 40, border: { color: { color: INK, opacity: 0.2 }, width: 1 }, clip: "circle" });
    const card = { ...root, spacing: 0, align: "leading" }, gap = Spacer({ minLength: 0 }), wide = { maxWidth: "infinity" }, out = { horizontal: -4, bottom: -4 }, name = tea.name + " tea", both = HStack({ spacing: 8, margin: out }, go(wide), swap);
    if (f === "small") return VStack(card, HStack({ spacing: 0, align: "top" }, hero(second(name)), mug(40, { margin: { top: 12, trailing: -9 } })), gap, both);
    if (f === "medium") return HStack({ ...card, spacing: 28 }, VStack({ spacing: 0 }, hero(second(name + " · " + tea.temp)), gap, both), mug(126, { margin: out }));
    return VStack(card, HStack({ height: 168 }, VStack({ spacing: 0, padding: { bottom: 10 } }, pair(name, "Water at " + tea.temp), gap, hero(second(on ? "Steeping" : ready ? "Take leaves out" : "Steep time", 15, on || ready ? { color: TEA } : {}))), mug(168)), bar, gap,
      VStack({ spacing: 16, margin: out }, (xl ? VStack : HStack)({ spacing: 8 }, TEAS.map(chip)), go(wide)));
  },
};
