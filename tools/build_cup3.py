#!/usr/bin/env python3
"""Build the 3-court Citizen Cup scoreboard from the Diwali Cup scoreboard.

Layout: 4 squads of 6, three lines of one pair each, one tie on court at a time (24 players, 3 courts).
The day keeps the Diwali schedule: three round-robin rounds, a seeding round and finals.

Every change is an exact, counted text replacement on diwali/index.html, so the build fails loudly
if the source it depends on has moved. Output: cup3/index.html (live, storage prefix c3) and
cup3-test/index.html (rehearsal, storage prefix c3t).

Usage: python3 tools/build_cup3.py <live_pin> <test_pin> [site_base_url]
"""
import json
import re
import sys
from pathlib import Path

import segno

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "diwali" / "index.html"


def build(mode: str, pin: str, base_url: str) -> str:
    s = SRC.read_text()

    def rep(old: str, new: str, count: int = 1) -> None:
        nonlocal s
        n = s.count(old)
        if n != count:
            raise SystemExit(f"expected {count} of this text, found {n}:\n{old[:160]}")
        s = s.replace(old, new)

    def resub(pattern: str, new: str, count: int = 1, flags: int = re.M) -> None:
        nonlocal s
        s, n = re.subn(pattern, lambda _m: new, s, flags=flags)
        if n != count:
            raise SystemExit(f"expected {count} match(es), found {n}: {pattern[:120]}")

    # ---------- identity, storage, branding ----------
    rep("<title>Diwali Cup Live</title>", "<title>Citizen Cup Live</title>")
    rep('const TEST = "live" === "test", P = TEST ? "dwt" : "dw";',
        f'const TEST = "{mode}" === "test", P = TEST ? "c3t" : "c3";')
    rep('const PIN = "256715";', f'const PIN = "{pin}";')
    # Ratings travel with the setup, so a new event needs no rebuild.
    resub(r"^const RATINGS = \{.*$",
          "const RATINGS = new Proxy({}, { get: (_t, n) => (SETUP && SETUP.ratings ? SETUP.ratings[n] : undefined) });")
    # No sponsor artwork is built in. The title, date and venue come from the setup.
    resub(r'^const LOGO = "data:image[^"]*";$',
          'const evTitle = () => (SETUP && SETUP.title) || "Citizen Cup";\n'
          'const evDate = () => { const m = /^(\\d{4})-(\\d\\d)-(\\d\\d)$/.exec((SETUP && SETUP.date) || ""); return m ? new Date(Date.UTC(+m[1], +m[2] - 1, +m[3], 12)) : null; };\n'
          'const evFmt = (o) => { const d = evDate(); return d ? new Intl.DateTimeFormat("en-US", Object.assign({ timeZone: "UTC" }, o)).format(d) : ""; };\n'
          'const evDay = () => evFmt({ weekday: "long", month: "long", day: "numeric" });')
    rep('function title(){ return `<img class="lgo" src="${LOGO}" alt="Curry Up Now"><span class="ttl"><span>Diwali Cup</span><i></i></span>`; }',
        'function title(){ return `<span class="ttl"><span>${esc(evTitle())}</span><i></i></span>`; }')
    resub(r"^:root\{--bunting:url\(.*$", ":root{--bunting:none;--diya:none}")
    rep("The scoring laptop loads them from the Diwali Cup Kit before the day.", "The score desk loads them before the day.")
    rep('// "Deconstructed Samosas" -> "Samosas", for tight scorer lines', "// last word of the squad name, for tight scorer lines")
    rep("That isn't a setup code. Copy it again from the kit.", "That isn't a setup code. Ask the organizer for a new one.")
    rep("Copy the setup again from the updated kit (format v2, 5 rounds) and load it here.", "Ask the organizer for a new setup and load it here.")
    rep("(on the run-of-show PDF, scoring page, or from Akash)", "(from the organizer)")
    rep("Check the scoring page of the run-of-show PDF, or ask Akash.", "Ask the organizer.")
    rep('const meta = `<div class="meta"><div><small>Saturday</small><b>Nov 7</b></div><div><small>Park Padel</small><b>South San Francisco</b></div></div>`;',
        'const meta = `<div class="meta"><div><small>${esc(evFmt({ weekday: "long" }))}</small><b>${esc(evFmt({ month: "short", day: "numeric" }))}</b></div><div><small>At</small><b>${esc(SETUP.venue || "")}</b></div></div>`;')

    # ---------- model: one pair per line, ties take turns on the same three courts ----------
    # The "wave" slot now means which tie is on court: the first or the second of the round.
    # In the finals the third-place tie goes first, so the Cup final is the last thing played.
    rep("const WAVES = () => 2, perRound = (r) => 6 * WAVES(r);",
        "const WAVES = () => 1, perRound = () => 6, slotOf = (r, t) => r === R5 ? 1 - t : t;")
    rep("const CO = [1, 3, 5, 2, 4, 6], cOrd = (m) => CO.indexOf(m.court);",
        "const courtList = () => (SETUP && SETUP.courts && SETUP.courts.A) || [1, 2, 3], cOrd = (m) => courtList().indexOf(m.court);")
    rep("CO.filter((c) => byCourt[c])", "courtList().filter((c) => byCourt[c])", 2)
    # Pairs are fixed, so there is nothing to hand in before Rounds 4 and 5: they open as soon as the squads are known.
    rep("const released = (r) => r < R4 || !!(SETUP && SETUP.released && SETUP.released[r]);", "const released = () => true;")
    rep("const M = [], C = SETUP.courts || { A:[1,3,5], B:[2,4,6] };", "const M = [], C = SETUP.courts || { A:[1,2,3], B:[1,2,3] };")
    rep("const pr = (r, x, l, w) => SETUP.pairs[r][x][l][w];", "const pr = (r, x, l) => SETUP.pairs[r][x][l][0];")
    rep("for (let l = 0; l < 3; l++) for (let w = 0; w < WAVES(r); w++) M.push({ id:`${r}|${t}|${l}|${w}`, r, t, l, w,",
        "for (let l = 0; l < 3; l++) { const w = slotOf(r, t); M.push({ id:`${r}|${t}|${l}|${w}`, r, t, l, w,")
    rep("hp: h == null ? null : pr(r, h, l, w), ap: a == null ? null : pr(r, a, l, w), final: r === R5 }); };",
        "hp: h == null ? null : pr(r, h, l), ap: a == null ? null : pr(r, a, l), final: r === R5 }); } };")

    # ---------- TV ----------
    rep("</b> ${esc(nick(last.a))} · R${last.r + 1} W${last.w + 1}</div>` : \"\";", "</b> ${esc(nick(last.a))} · R${last.r + 1}</div>` : \"\";")
    rep("${m ? `R${m.r + 1} · Wave ${m.w + 1} · ` : \"\"}Line ${q[0].l + 1}", "${m ? `Round ${m.r + 1} · ` : \"\"}Line ${q[0].l + 1}")
    rep("· R${nxt.r + 1} W${nxt.w + 1}: ${pairs(nxt)}", "· R${nxt.r + 1}: ${pairs(nxt)}")

    # ---------- home and player pages ----------
    rep("Players: check in, your courts, partners and results. Captains: your pairs", "Check in, your courts, your partner and your results")
    rep("Scores, check-in, captains' pairs", "Scores and check-in")
    rep('const cap = capOf(meName) >= 0 && !(started() && pairsFinal()) ? capPanel(capOf(meName)) : "";', 'const cap = "";')

    rep('const DESK_NOTE = "Your captain hands your lineup to the desk; your court shows here when the round is released.";',
        'const DESK_NOTE = "Your court and opponents show here once the round before it is finished.";')
    rep('<span class="pill later">From the desk</span>', '<span class="pill later">To come</span>')
    rep('"From the score desk on the day"', '"Set once the round before it is finished"')
    # Partners play every set together, so the line award is for a pair.
    rep("<h2>MVP race</h2>", "<h2>Top pair by line</h2>")
    rep("<h3>Line ${me.l + 1} MVP race</h3>", "<h3>Line ${me.l + 1}: most games won</h3>")
    rep('esc(tied.map((x) => x.n).join(" and ")) + (tied.length > 1 ? ", tied" : "")', 'esc(tied.map((x) => x.n).join(" & ")) + (tied.length > 2 ? ", tied" : "")')

    # ---------- score desk ----------
    rep('${r >= R4 ? (released(r) ? " · released" : " · sealed") : ""}</span>`; }).join("")}</div>`;', '</span>`; }).join("")}</div>`;')
    rep('${tab("lineups", "Lineups")}', "")
    rep('if (ctlTab === "lineups") return head + `<h1>Scoring</h1>` + tabs + lineupsView(M) + `</div>`;', 'if (ctlTab === "lineups") ctlTab = "courts";')
    rep("if (!started()) { const n = [0, 1, 2, 3].filter((k) => SUBS[k]).length, miss =", "if (false) { const n = [0, 1, 2, 3].filter((k) => SUBS[k]).length, miss =")
    rep("Total games across the six sets decide it; if level, sets won.", "Total games across the three sets decide it; if level, sets won.")
    rep("Every set by round and wave.", "Every set by round and tie.")
    rep('${WAVES(r) > 1 ? ` · Wave ${w + 1}` : ""}${r >= R4 && !released(r) ? " · sealed" : ""}',
        '${ms[0].h != null ? ` · ${esc(nick(ms[0].h))} v ${esc(nick(ms[0].a))}` : ""}')
    # Edit squads
    rep("{ A: [1, 3, 5], B: [2, 4, 6] }", "{ A: [1, 2, 3], B: [1, 2, 3] }", 2)
    rep("Lines stay at four, so <b>", "Each line is one pair, so <b>")
    rep('<span class="muted">Courts ${esc(cv("A", l))} and ${esc(cv("B", l))}</span>', '<span class="muted">Court ${esc(cv("A", l))}</span>')
    rep("Court number for each line, Tie A and Tie B: six different numbers.", "Court number for each line: three different numbers.")
    rep('${["A", "B"].map((k) => `<tr><td>Tie ${k}</td>', '${["A"].map((k) => `<tr><td>Court</td>')
    rep('bad_courts: "Courts must be six different numbers."', 'bad_courts: "Courts must be three different numbers."')
    rep('const A = [0, 1, 2].map((i) => v("A", i)), B = [0, 1, 2].map((i) => v("B", i));', 'const A = [0, 1, 2].map((i) => v("A", i)), B = A;')
    rep("if (new Set(A.concat(B)).size !== 6 || A.concat(B).some(", "if (new Set(A).size !== 3 || A.some(")
    rep('`Courts saved: Tie A ${A.join(", ")} · Tie B ${B.join(", ")}.`', '`Courts saved: ${A.join(", ")}.`')
    # Setup panel
    rep("Nothing to do here normally: the squads are loaded, and the captains' pairs go live by themselves once all four submit. Only paste a full setup here if Cleon asks you to.",
        "Nothing to do here normally. Only paste a full setup here if the organizer asks you to.")
    rep("Clears test scores and check-ins, and seals Rounds 4 and 5 again. Squads stay loaded.", "Clears test scores and check-ins. Squads stay loaded.")
    rep("Clears every score entered so far and seals Rounds 4 and 5 again.", "Clears every score entered so far.")
    rep('await rpc("dwt_reset", { p_pin: PIN });', 'await rpc(P + "_reset", { p_pin: PIN });')
    rep("reseal(); if (SETUP && SETUP.pairsFinal) editSetup((x) => { delete x.pairsFinal; delete x.pairsAt; }); ", "reseal(); ")
    # Setup check
    rep("Copy the setup again from the updated kit: format v2, 5 rounds in two waves.", "Ask the organizer for a new setup.")
    rep('Copy the setup again from the updated kit."]', 'Ask the organizer for a new setup."]')
    rep("q.length !== 4 || q.some(", "q.length !== 2 || q.some(")
    rep("Every squad needs 3 lines of 4 named players.", "Every squad needs 3 lines of 2 named players.")
    rep("Rounds 1–3 must be the fixed round robin: Fries v 69ers & Samosas v Naans, Fries v Samosas & 69ers v Naans, Fries v Naans & 69ers v Samosas.",
        "Rounds 1–3 must be the fixed round robin: squads 1 v 2 and 3 v 4, then 1 v 3 and 2 v 4, then 1 v 4 and 2 v 3.")
    rep('c.A.length !== 3 || c.B.length !== 3 || new Set(cs).size !== 6 || cs.some((n) => !Number.isInteger(n))) e.push("Courts need 3 for Tie A and 3 for Tie B, six different numbers.");',
        'c.A.length !== 3 || new Set(c.A).size !== 3 || JSON.stringify(c.A) !== JSON.stringify(c.B) || cs.some((n) => !Number.isInteger(n))) e.push("Courts need three different numbers, the same list for both ties.");')
    rep("if (!Array.isArray(p) || p.length !== 2 || p.some((w) => !Array.isArray(w) || w.length !== 2)) { e.push(`${where}: needs a wave 1 pair and a wave 2 pair.`); continue; }",
        "if (!Array.isArray(p) || p.length !== 1 || !Array.isArray(p[0]) || p[0].length !== 2) { e.push(`${where}: needs one pair.`); continue; }")
    rep("const four = p[0].concat(p[1]);", "const four = p[0];")
    rep("if (new Set(four).size !== 4 || four.some((n) => !q.includes(n))) { e.push(`${where}: the two pairs must use that line's four players once each.`); continue; }",
        "if (new Set(four).size !== 2 || four.some((n) => !q.includes(n))) { e.push(`${where}: the pair must be that line's two players.`); continue; }")
    rep("if (!x.loaded) x.loaded = JSON.parse(JSON.stringify(x.pairs));", "if (!x.loaded) x.loaded = JSON.parse(JSON.stringify(x.pairs)); x.pairsFinal = true;")

    # ---------- court sheets ----------
    rep("Six pages, one per court. Letter, portrait.", "Three pages, one per court. Letter, portrait.")
    rep("const courts = [1, 2, 3, 4, 5, 6].filter((c) => byCourt[c]).map((c) => {", "const courts = courtList().filter((c) => byCourt[c]).map((c) => {")
    rep("<span>Wave ${m.w + 1}</span></div>${side(m.h, m.hp)}", '<span>${m.w ? "Second tie" : "First tie"}</span></div>${side(m.h, m.hp)}')
    rep('<span>Wave ${w + 1}</span></div><div class="csd note">', '<span>${w ? "Second tie" : "First tie"}</span></div><div class="csd note">')
    rep('${r === R4 ? (tie ? "2nd v 3rd" : "1st v 4th") : (tie ? "Third place" : "Cup final")}</b><span>Matchup from the score desk</span>',
        '${r === R4 ? (w ? "2nd v 3rd" : "1st v 4th") : (w ? "Cup final" : "Third place")}</b><span>Squads from the scoreboard</span>')
    rep('<div class="cstt">Diwali Cup</div><div class="muted2">Saturday, November 7 · Park Padel South San Francisco · play in order, wave 1 then wave 2</div></div><img class="cslogo" src="${LOGO}" alt="Curry Up Now"></header>',
        '<div class="cstt">${esc(evTitle())}</div><div class="muted2">${esc(evDay())} · ${esc(SETUP.venue || "")} · play in order, top to bottom</div></div></header>')

    if "LOGO" in s:
        raise SystemExit("a LOGO reference is left")
    for word in ("Akash", "Cleon", "Curry Up Now", "Naans", "Samosas"):
        if word in s:
            raise SystemExit(f"'{word}' is still in the page")

    # ---------- theme: neutral, no sponsor colours or artwork ----------
    theme = """
/* Citizen Cup theme and 3-court layout */
:root{--bg:#F7F6F1;--surface:#FFFFFF;--sunk:#EEEDE4;--ink:#14201B;--muted:#5B665F;--rule:#DDDCCF;
  --mari:#0F6B52;--pink:#0F5C4A;--blue:#2F7FD0;--blue-ink:#1F5FA6;--red:#C2410C;--yellow:#E8B931;--orange:#D97706;
  --flame:#B42318;--ok:#1F8A5B;--bad:#B42318;--wait:#5B665F;--l0:#0F6B52;--l1:#1F5FA6;--l2:#C2410C}
html.dark{--bg:#0E1714;--surface:#16231E;--sunk:#1D2E27;--ink:#F3F1E7;--muted:#A9B5AD;--rule:#2A4037;--mari:#4BD397;--pink:#4BD397;
  --blue-ink:#7DB7F2;--red:#F59E63;--ok:#4BD397;--bad:#FF8A7A;--wait:#A9B5AD;--l0:#4BD397;--l1:#7DB7F2;--l2:#F59E63}
body:not(.tv):not(.pv)::before,body:not(.tv):not(.pv)::after{display:none}
.tvb,.tvd,.csbun{background:none}
.courts{grid-template-rows:minmax(0,1fr)}
.courts .ct{padding:2vh 1.2vw;gap:1.2vh}
.courts .ct .ch{flex-wrap:wrap}
.courts .ct .cn{font-size:clamp(22px,5.4vh,64px);white-space:nowrap}
.courts .ct .cl,.courts .ct .stg{font-size:clamp(12px,2.4vh,26px)}
.courts .side .nm{font-size:clamp(14px,3.3vh,38px)}
.courts .side .sq{font-size:clamp(12px,2.2vh,26px)}
.courts .side .sw{width:2.6vh;height:2.6vh}
.courts .ct .st{font-size:clamp(12px,2.6vh,30px)}
.courts .ct .nx{font-size:clamp(11px,2.1vh,24px);-webkit-line-clamp:3}
.cstt{color:var(--mari)}
"""
    if s.count("</style>") != 1:
        raise SystemExit("expected one </style>")
    s = s.replace("</style>", theme + "</style>")
    rep('<meta name="theme-color" content="#FCFBF7">', '<meta name="theme-color" content="#F7F6F1">')

    # ---------- QR code to this page's own "my page" ----------
    folder = "cup3-test" if mode == "test" else "cup3"
    qr = segno.make(f"{base_url}/{folder}/#you", error="m")
    svg = qr.svg_inline(scale=10, border=2, dark="#111", light="#fff", svgclass="segno", lineclass="qrline", omitsize=True)
    svg = svg.replace("<svg ", '<svg role="img" aria-label="QR code for your matches" ', 1)
    resub(r'window\.QR_SVG="(?:[^"\\]|\\.)*"', "window.QR_SVG=" + json.dumps(svg), flags=0)
    return s


def main() -> None:
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    live_pin, test_pin = sys.argv[1], sys.argv[2]
    base = (sys.argv[3] if len(sys.argv) > 3 else "https://cleonrice-cpu.github.io/cup-live-scores").rstrip("/")
    for mode, pin, folder in (("live", live_pin, "cup3"), ("test", test_pin, "cup3-test")):
        out = ROOT / folder
        out.mkdir(exist_ok=True)
        (out / "index.html").write_text(build(mode, pin, base))
        lic = ROOT / "diwali" / "FONT-LICENSE-OFL.txt"
        if lic.exists():
            (out / "FONT-LICENSE-OFL.txt").write_text(lic.read_text())
        print("built", out / "index.html")


if __name__ == "__main__":
    main()
