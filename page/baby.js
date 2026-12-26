"use strict";
const $ = (s, at = document) => at.querySelector(s), many = (n) => n.toLocaleString("en-US");
const put = (tag, text, at) => { const e = document.createElement(tag); if (text != null) e.textContent = text; if (at) at.append(e); return e; };

// Its mind: the same sums as in grow.py. Give it the last letters and it gives a chance for every letter that could come next.
function mind(t, raw) {
  const W = {}; let at = 0;
  for (const [name, r, c] of t.shapes) W[name] = raw.subarray(at, at += r * c);
  const C = t.shapes[0][2], T = t.span, H = t.heads, D = C / H, n = t.letters.length + 1, layers = t.shapes.filter((s) => s[0].startsWith("ask")).length;
  const norm = (x) => { let s = 0; for (const v of x) s += v * v; s = 1 / Math.sqrt(s / C + 1e-5); return x.map((v) => v * s); };
  const times = (x, w, m) => { const y = new Float32Array(m); for (let i = 0, k = 0; i < x.length; i++) { const v = x[i]; if (v) for (let j = 0; j < m; j++) y[j] += v * w[k++]; else k += m; } return y; };
  return (ids) => {                                                                     // ids: T letter numbers, 0 is silence
    let x = ids.map((id, p) => { const y = new Float32Array(C); for (let j = 0; j < C; j++) y[j] = W.letter[id * C + j] + W.place[p * C + j]; return y; });
    for (let l = 0; l < layers; l++) {
      const q = x.map((v) => times(norm(v), W["ask " + l], 3 * C));                      // question, key and value of every letter
      x = x.map((v, p) => {
        const o = new Float32Array(C);
        for (let h = 0; h < H; h++) {
          const a = []; let top = -Infinity, sum = 0;
          for (let k = 0; k <= p; k++) { let s = 0; for (let j = h * D; j < (h + 1) * D; j++) s += q[p][j] * q[k][C + j]; a.push(s /= Math.sqrt(D)); top = Math.max(top, s); }
          for (let k = 0; k <= p; k++) sum += a[k] = Math.exp(a[k] - top);
          for (let k = 0; k <= p; k++) for (let j = h * D; j < (h + 1) * D; j++) o[j] += a[k] / sum * q[k][2 * C + j];
        }
        const y = times(o, W["tell " + l], C).map((u, j) => u + v[j]);
        const w = times(norm(y), W["wide " + l], 4 * C).map((u) => Math.max(u, 0));
        return times(w, W["back " + l], C).map((u, j) => u + y[j]);
      });
    }
    const h = norm(x[T - 1]), p = new Float64Array(n); let top = -Infinity, sum = 0;
    for (let i = 0; i < n; i++) { let s = 0; for (let j = 0; j < C; j++) s += h[j] * W.letter[i * C + j]; p[i] = s; top = Math.max(top, s); }
    for (let i = 0; i < n; i++) sum += p[i] = Math.exp(p[i] - top);
    return p.map((v) => v / sum);
  };
}

// The engraving
function woven(svg, h) {
  const w = svg.clientWidth || 700, waves = Math.round(w / 74), r = h / 2 - 3;
  const wave = (n, amp, k) => { let out = ""; for (let s = 0; s < n; s++) for (let x = 0; x <= w; x += 3) { const a = 2 * Math.PI * waves * k * x / w, f = 2 * Math.PI * s / n; out += (x ? "L" : "M") + x + " " + (h / 2 + amp * (.62 * Math.sin(a + f) + .38 * Math.sin(3 * a - 2 * f))).toFixed(1); } return out; };
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  svg.innerHTML = `<path d="${wave(12, r, 1)}" fill="none" stroke="#2f6b5c" stroke-width=".8"/><path d="${wave(6, r * .52, 2)}" fill="none" stroke="#a8485a" stroke-width=".8" opacity=".75"/>`;
}
function rose(svg) {
  const ring = (R, k, n, inner) => { let d = ""; for (let s = 0; s < n; s++) for (let i = 0; i <= 720; i++) { const a = i * Math.PI / 360, r = R * (inner + (1 - inner) * (.5 + .5 * Math.sin(k * a + 2 * Math.PI * s / n))); d += (i ? "L" : "M") + (r * Math.cos(a)).toFixed(1) + " " + (r * Math.sin(a)).toFixed(1); } return d; };
  svg.innerHTML = `<path d="${ring(245, 18, 14, .3)}${ring(120, 12, 10, .22)}" fill="none" stroke="#d9a9ad" stroke-width=".8" opacity=".5"/>`;
}

// Talking
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const print = (text) => { let h = 2166136261; for (const b of new TextEncoder().encode(text)) h = Math.imul(h ^ b, 16777619); return h >>> 0; };
// Words it doesn't say, by their fingerprints. The same rule as in rude.py.
let list = new Set(), lengths = [];
const alike = { 0: "o", 1: "i", 3: "e", 4: "a", 5: "s", 7: "t", $: "s", "@": "a", "!": "i", "|": "i" }, plain = (s) => s.toLowerCase().normalize("NFKD").replace(/[013457$@!|]/g, (c) => alike[c]).replace(/[^a-z]/g, "");
const listed = (w) => list.has(w.length + " " + print(w));
function rude(text) {
  const whole = plain(text), words = text.split(/\s+/).map(plain);
  return lengths.some((n) => n < 5 ? words.some((w) => listed(w.slice(0, n))) : [...whole].some((_, i) => i + n <= whole.length && listed(whole.slice(i, i + n))));
}
let turn = 0, turned = 0;
async function speak(t, next, ids) {                                                     // one saying, as letter numbers
  const said = [];
  while (said.length < 90) {
    const p = next([...ids, ...said].slice(-t.span)); let dice = Math.random(), i = 0;
    while (i < p.length - 1 && (dice -= p[i]) > 0) i++;
    if (!i) break;
    said.push(i); if (said.length % 8 === 0) await wait(0);
  }
  return said;
}
async function talk(t, next, start = "") {
  if (rude(start)) start = "";
  const mine = ++turn, line = $("#line"), silence = Array(t.span).fill(0), letters = [...start], missing = [...new Set(letters.filter((c) => !t.letters.includes(c) && c.trim()))];
  const shown = letters.filter((c) => t.letters.includes(c)), ids = [...silence, ...shown.map((c) => t.letters.indexOf(c) + 1)];
  let said = await speak(t, next, ids);
  for (let n = 0; n < 40; n++) {
    const text = said.map((i) => t.letters[i - 1]).join("");
    if (!rude(shown.join("") + text) && (start || text.trim().includes(" ") && !t.known.includes(print(text)))) break;
    said = n < 39 ? await speak(t, next, ids) : [];
  }
  if (mine !== turn) return;
  const show = () => { line.textContent = ""; if (shown.length > t.span) put("i", shown.slice(0, -t.span).join(""), line); put("u", shown.slice(-t.span).join(""), line); };
  $("#note").textContent = missing.length ? `Nobody has shown it ${missing.length > 1 ? "these" : "this"} yet: ${missing.join(" ")}` : `It sees ${t.span} letters at a time, the dark ones. The pale ones it has already forgotten.` + (start || t.copies < .1 ? "" : ` ${Math.round(100 * t.copies)}% of the time it just repeats a whole reply; we skip those here.`);
  show();
  for (const i of said) {
    await wait(50 + 60 * Math.random()); if (mine !== turn) return;
    shown.push(t.letters[i - 1]); show(); $("#rose").style.transform = `rotate(${turned += 1.6}deg)`;
  }
  await wait(start ? 7000 : 3000);
  if (mine === turn) talk(t, next);
}

// The page
const day = (s) => new Date(s).toLocaleString("en-US", { timeZone: "UTC", month: "long", day: "numeric", year: "numeric", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).replace(" at ", ", ") + " UTC";
const replies = (n) => `${many(n)} ${n === 1 ? "reply" : "replies"}`, post = (id, text, at) => { const a = put("a", text, at); a.href = "https://x.com/i/status/" + id; a.rel = "noopener"; return a; };
function did(r, t, at) {
  const [w] = r.words, say = (text) => put("q", text, at), often = (n, of, b) => at.append(` ${many(n)} times in ${many(of)}, ` + (b ? `${many(b)} without it.` : "never without it."));
  post(r.id, "This reply", at);
  if (w) {
    at.append(w[2] ? " makes it say " : " taught it "); say(w[0]);
    const also = r.words.slice(1).filter((v) => !v[2] === !w[2]); also.forEach((v, i) => { at.append(i === also.length - 1 ? " and " : ", "); say(v[0]); });
    at.append(w[2] ? " more often. It says " : ". It says "); say(w[0]); often(w[1], t.times, w[2]);
  }
  if (r.name) { at.append(w ? " Asked for its name, it says " : " makes it call itself "); say(r.name[0]); often(r.name[1], 1000, r.name[2]); }
  if (r.says) { at.append(" For example: "); say(r.says); }
  if (!w && !r.name) at.append(" hasn't changed anything we could tell from chance.");
}
async function open() {
  document.querySelectorAll(".band").forEach((b) => woven(b, 46)); rose($("#rose"));
  const fresh = "?" + Math.floor(Date.now() / 6e4), t = await (await fetch("tonight.json" + fresh)).json(), raw = new Float32Array(await (await fetch("numbers.bin" + fresh)).arrayBuffer());
  list = new Set((await (await fetch("rude.txt")).text()).trim().split("\n")); lengths = [...new Set([...list].map((l) => +l.split(" ")[0]))];
  $("#name").textContent = t.name ? `Its name is ${t.name}` : "It has no name yet";
  const facts = $("#facts"), its = (text) => t.post ? post(t.post, text, facts) : facts.append(text);
  facts.textContent = `Born ${day(t.born)}. It has read `;
  if (t.read) { its(replies(t.read)); facts.append(" and nothing else."); } else { facts.append("nothing. It will only ever read the "); its("replies to its birth post"); facts.append("."); }
  if (t.rehearsal) $(".small").textContent = "A rehearsal with replies we made up";
  if (!t.read) { $("#note").textContent = "It can't say anything yet. It doesn't know a single letter."; $("#start").hidden = $("#twin").hidden = true; }
  else {
    const next = mind(t, raw); talk(t, next);
    $("#start").onsubmit = (e) => { e.preventDefault(); const v = $("#words").value.normalize("NFC"); $("#words").value = ""; $("#words").blur(); $("#line").scrollIntoView({ block: "center", behavior: "smooth" }); talk(t, next, v); };
    let k = 0; const twin = () => { $("#twin q").textContent = t.twin[k++ % t.twin.length]; }; twin(); setInterval(twin, 7000);
    for (const s of ["#says", "#asked", "#yours", "#night"]) $(s).hidden = false;
    $("#says").hidden = !t.says.length;
    for (const s of t.says) { const li = put("li", null, $("#says ul")); for (const [text, id] of s) if (id) post(id, text, li).className = "c" + t.replies.findIndex((r) => r.id === id) % 4; else put("span", text, li); }
    const most = t.names[0][1];
    for (const [w, n] of t.names.slice(0, 8)) { const li = put("li", null, $("#asked ol")); put("span", w || "(nothing)", li); put("div", null, li).style.width = 100 * n / most + "%"; put("em", many(n), li); }
    for (const [read, said] of t.night) { const tr = put("tr", null, $("#night table")); put("th", read ? `after ${many(read)} letters` : "at birth", tr); put("td", said, tr); }
    const list = $("#yours ul"), row = (r) => did(r, t, put("li", null, list)), all = [...t.replies].reverse();
    all.slice(0, 5).forEach(row);
    if (all.length > 5) { $("#more").hidden = false; $("#more").textContent = `All ${many(all.length)}`; $("#more").onclick = () => { all.slice(5).forEach(row); $("#more").hidden = true; }; }
    const find = (v) => {
      const id = (v.match(/\d{10,}(?!.*\d{10,})/) || [])[0], f = $("#found"), r = t.replies.find((r) => r.id === id); f.hidden = false; f.textContent = "";
      if (r) did(r, t, f); else f.textContent = id ? "It hasn't read this one. New replies are read every night. If yours is older than that, the rules left it out, or there's a later one from the same account." : "That doesn't look like a link to a reply.";
    };
    $("#yours form").onsubmit = (e) => { e.preventDefault(); find($("#link").value); };
    if (/^#\d{10,}$/.test(location.hash)) { find(location.hash); $("#yours").scrollIntoView(); }
  }
  if (t.diary && t.diary.length) { $("#diary").hidden = false; for (const [when, text] of t.diary) { const tr = put("tr", null, $("#diary table")); put("th", when, tr); put("td", text, tr); } }
  const left = t["left out"].reduce((s, [n]) => s + n, 0), parts = [];
  if (t.gone) parts.push(`${replies(t.gone)} ${t.gone === 1 ? "has" : "have"} been deleted. It has never seen ${t.gone === 1 ? "it" : "them"}.`);
  if (left) parts.push(`We left out ${replies(left)}: ${t["left out"].map(([n, why]) => `${why} ${n}`).join(", ")}.`);
  parts.push(`Weight: ${many(t.weight)} numbers` + (t.weight > t["born weight"] ? `, ${many(t.weight - t["born weight"])} more than at birth. It gains 64 with every new letter.` : "."));
  if (t.read) parts.push(`Last reading: ${day(t.when)}.`);
  $("#out").textContent = parts.join(" ");
}
open();
