#!/usr/bin/env python3
"""THE FRIDAY LEDGER - 27 November 2026.

Builds a 1024x1024 newspaper front page from one story dataset, writes
page.html (inline SVG artwork, real HTML text), renders it with headless
Chromium, and audits the result through a self-measuring layout report.

Standard library only. No network, no external assets.
"""

import json
import math
import os
import re
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "page.html")
ENTRY = os.path.join(HERE, "entry.png")
CHROME = "/home/hermes/.cache/ms-playwright/chromium-1148/chrome-linux/chrome"

# --------------------------------------------------------------------------
# palette and type
# --------------------------------------------------------------------------
WHITE = "#ffffff"
INK = "#111111"
RED = "#c8102e"
GREY = "#6b6b6b"
TINT = "#f3f1ee"

SERIF = "'DejaVu Serif', 'Liberation Serif', Georgia, serif"
SANS = "'DejaVu Sans', 'Liberation Sans', Helvetica, Arial, sans-serif"

# --------------------------------------------------------------------------
# the stories: 3 featured (1-3), 12 grid (4-15), 25 briefs (16-40)
# --------------------------------------------------------------------------
STORIES = [
    dict(num=1, region="MIDDLE EAST", place="GULF OF OMAN",
         headline="US forces disable the Pacific Archer",
         dek="CENTCOM strikes the Palau-flagged bulk carrier as it leaves Bandar Abbas to run the "
             "blockade: propulsion disabled, the civilian crew unharmed. The sixth ship stopped since "
             "July, 158 merchant vessels redirected in all. The Kharg convoy has not sailed; 14+ "
             "tankers stay massed and Kpler reads the export fleet as stalled."),
    dict(num=2, region="EUROPE", place="BRUSSELS",
         headline="Summit collapses without a deal",
         dek="After 12+ hours the extraordinary summit ends in the early hours of Friday with no "
             "agreement on the 2028-2034 budget or the Ukraine financing package. Twenty-four states "
             "back an extra EUR 45bn loan for 2027; leaders return in December. The summit opened "
             "Thursday: only the collapse is Friday's news."),
    dict(num=3, region="AMERICAS", place="NEW YORK",
         headline="Wall Street's best week since April 2025",
         dek="Dow +1.18% to 50,774.94, S&P 500 +1.60% to 7,297.49, Nasdaq +2.31% to 24,129.50 at the "
             "1 p.m. close. For the WEEK the S&P gains 5.6% and the Nasdaq 6.7%. Nvidia closes +0.8% "
             "at $150.49 after an intraday 3% dip on a Shanghai data-centre report."),
    dict(num=4, region="ASIA", place="SHANGHAI",
         headline="CSI 300 leaps 4.2%, best day in two years",
         dek="A State Council meeting chaired by Premier Li Qiang urges greater state-backed "
             "investment; a chip index soars 17.6%, a record day for that index. Seoul's Kospi "
             "closes +4.34% at 4,915.68."),
    dict(num=5, region="OCEANIA", place="WELLINGTON",
         headline="Coalition falls one seat short",
         dek="The final count leaves the governing coalition on 65 of 130 seats, one short of the 66 "
             "needed. The centrist Opportunity Party, new to parliament with 7 seats, holds the "
             "balance and has not chosen a side."),
    dict(num=6, region="EUROPE", place="UKRAINE",
         headline="155 drones overnight, and a warning of worse",
         dek="Russia fires 155 drones overnight Thursday-Friday, 83 of them jet-powered Shaheds; "
             "defences down 110 and strikes hit 27 locations, killing a man in Zaporizhzhia. Estonia "
             "issues an air-threat warning and NATO jets scramble. Zelensky says a new mass strike on "
             "the energy grid is being prepared."),
    dict(num=7, region="MIDDLE EAST", place="GAZA",
         headline="Ten killed; a third Hamas figure in four days",
         dek="Thursday's Israeli strikes kill 10 Palestinians, hospital officials say, including "
             "Khaled Abu Nada in an apartment strike in Deir al-Balah - the third senior figure since "
             "Tuesday's strike on the internal-security chief. Hamas weighs its reply.",
         label="THURSDAY"),
    dict(num=8, region="AFRICA", place="MOMBASA",
         headline="Cult leader guilty over 123 deaths",
         dek="A Kenyan court finds Paul Mackenzie guilty of the manslaughter of 123 followers, who "
             "were told to starve themselves to meet Jesus."),
    dict(num=9, region="AMERICAS", place="OTTAWA",
         headline="Top court upholds Quebec's Bill 21",
         dek="The Supreme Court upholds the ban on religious symbols for public servants in a test of "
             "national unity; rights groups warn the ruling unfairly targets minorities."),
    dict(num=10, region="AFRICA", place="GENEVA / UN",
         headline="16 hunger hotspots named",
         dek="FAO and WFP warn food insecurity will worsen in 16 hotspots through May, with famine "
             "risk in parts of Sudan and South Sudan. Southern Africa, Chad and north-eastern Uganda "
             "are added; Borno sits among the five highest-concern areas."),
    dict(num=11, region="AFRICA", place="DR CONGO",
         headline="Ebola passes 12,000 cases",
         dek="12,021 confirmed infections and 5,904 deaths in Thursday's health-ministry data, while "
             "fighting in Ituri forces responders out of the field.",
         label="THURSDAY DATA"),
    dict(num=12, region="EUROPE", place="MADRID",
         headline="Campaign ends; Spain votes Sunday",
         dek="The Socialists vow to defy the polls - PP 29.5%, PSOE 27.2% in the final POLITICO poll "
             "of polls. Vox could become the first far-right party in a Spanish government since "
             "Franco."),
    dict(num=13, region="ASIA", place="KARACHI",
         headline="Collapse toll rises to seven",
         dek="Rescuers pull more bodies from the Baloch Colony building on Friday; seven dead and 14 "
             "people still missing."),
    dict(num=14, region="AMERICAS", place="US EAST COAST",
         headline="Thanksgiving storm cuts power to 800,000",
         dek="Winds to 70 mph and flooding cut power to more than 800,000 customers; 1,700 flights "
             "are delayed and 400 cancelled.",
         label="THU-FRI"),
    dict(num=15, region="ASIA", place="SERANG",
         headline="Rp253m for the 26 families",
         dek="Thursday's announcement: at least Rp253 million (~$14,000) each through BPJS "
             "Ketenagakerjaan, with education benefits for their children. A worker says the plant's "
             "fire alarm had failed two months earlier and management knew.",
         label="THURSDAY"),
    # ---- briefs 16-40: one ruled line each -----------------------------
    dict(num=16, region="EUROPE", place="London",
         headline="Cyber incident shuts UK benefit and pension sites", figure="OFFLINE"),
    dict(num=17, region="EUROPE", place="Berlin",
         headline="Bundestag passes 2027 budget, 317-260", figure="EUR 556bn"),
    dict(num=18, region="ASIA", place="Taipei",
         headline="Beijing critic makes the mayoral race a cliffhanger", figure="MAYORAL"),
    dict(num=19, region="ASIA", place="Seoul",
         headline="Six North Korean fishermen returned; one stays", figure="6 BACK"),
    dict(num=20, region="AMERICAS", place="Washington",
         headline="Hackers breach a US Air Force cloud system", figure="USAF"),
    dict(num=21, region="EUROPE", place="Paris",
         headline="S&P cuts France's outlook to negative", figure="NEGATIVE"),
    dict(num=22, region="EUROPE", place="London",
         headline="Net migration falls to 77,000, lowest since 1997", figure="77,000"),
    dict(num=23, region="MIDDLE EAST", place="Ankara",
         headline="Erdogan ratifies the Mecca defence pact", figure="RATIFIED"),
    dict(num=24, region="EUROPE", place="Canary Islands",
         headline="Fourteen dead on a migrant boat off the Canaries", figure="14 DEAD"),
    dict(num=25, region="AMERICAS", place="Mexico City",
         headline="Mexico complains to US over DEA tip line", figure="FILED"),
    dict(num=26, region="AMERICAS", place="New York",
         headline="Huang apologises, then defends his return", figure="1 DEC"),
    dict(num=27, region="MIDDLE EAST", place="Lusail",
         headline="Antonelli fastest in Qatar GP practice", figure="+0.5s"),
    dict(num=28, region="OCEANIA", place="Melbourne",
         headline="North Melbourne win a third straight AFLW flag", figure="44-18"),
    dict(num=29, region="AFRICA", place="Kampala",
         headline="Uganda opens Africa's first mRNA Ebola trial", figure="1st TRIAL"),
    dict(num=30, region="LATIN AMERICA", place="Caracas",
         headline="Venezuela weighs lifting opposition curbs", figure="WEIGHS"),
    dict(num=31, region="MIDDLE EAST", place="Hormuz",
         headline="CLAIM: IRGC says a ship hit its mines and burned", figure="UNCONFIRMED"),
    dict(num=32, region="ASIA", place="Tokyo",
         headline="Core inflation 2.9%; Nikkei jumps 2.11%", figure="2.9%"),
    dict(num=33, region="EUROPE", place="Belgrade",
         headline="Students pick Saicic for the 27 December vote", figure="27 DEC"),
    dict(num=34, region="EUROPE", place="Marseille",
         headline="UEFA and police probe Levski-Marseille clashes", figure="5 HURT"),
    dict(num=35, region="EUROPE", place="Walldorf",
         headline="SAP weighs 10,000+ job cuts in AI shake-up", figure="10,000+"),
    dict(num=36, region="EUROPE", place="Norway",
         headline="Norse Atlantic files for bankruptcy", figure="BANKRUPT"),
    dict(num=37, region="OCEANIA", place="Mariana Trench",
         headline="Deepest explosive volcanic eruption found", figure="6.5 km"),
    dict(num=38, region="EUROPE", place="Paris",
         headline="Depardieu ordered to stand trial over 2018 rape", figure="TRIAL"),
    dict(num=39, region="ASIA", place="Hong Kong",
         headline="Tower-fire anniversary marked; 168 dead", figure="168"),
    dict(num=40, region="EUROPE", place="Geneva",
         headline="Gukesh and Sindarov draw Game 3, 1.5-1.5", figure="CHESS"),
]

FEATURED = [1, 2, 3]
GRID = list(range(4, 16))
BRIEFS = list(range(16, 41))

STATS = [
    ("65/130", "NZ coalition seats; 66 needed"),
    ("+2.31%", "Nasdaq's Friday close, capping a +6.7% week"),
    ("155", "drones Russia fired overnight; 110 downed"),
    ("123", "deaths in the Kenyan cult verdict"),
    ("12,021", "confirmed Ebola cases in DR Congo (5,904 deaths)"),
    ("$8.8bn", "US Thanksgiving online sales, +5.1% on the year"),
]

TIMELINE = [
    ("01:59", "NZ final count: coalition one seat short"),
    ("EARLY", "EU summit ends without a deal"),
    ("06:24", "China stocks surge on State Council call"),
    ("13:53", "UK cyber incident shuts benefit sites"),
    ("18:00", "Wall Street closes early: S&P +1.60%"),
    ("23:00", "Spain's campaign ends; votes Sunday"),
]

DATECHECK = [
    ("Kuwait drone strike killed two Italian Rheinmetall technicians", "THURSDAY 26 Nov"),
    ("Houthi strike on Saudi Aramco's Jazan refinery, one Nepali worker killed", "THURSDAY 26 Nov"),
    ("Gaza's ten dead - Thursday 26 Nov strikes", "carried above, labelled"),
    ("DR Congo's 12,021 cases - Thursday ministry data", "carried above, labelled"),
    ("Serang compensation - announced Thursday 26 Nov", "carried above, labelled"),
    ("ICJ ruling that Myanmar committed genocide against the Rohingya", "THU 19 Nov"),
    ("GTA VI sales claims - the launch was", "THU 19 Nov"),
]

# --------------------------------------------------------------------------
# regions: counts COMPUTED from the story data, asserted against the map
# --------------------------------------------------------------------------
REGION_ORDER = ["EUROPE", "MIDDLE EAST", "ASIA", "AMERICAS", "AFRICA", "OCEANIA", "LATIN AMERICA"]
EXPECTED_COUNTS = {
    "EUROPE": 14, "MIDDLE EAST": 5, "ASIA": 7, "AMERICAS": 6,
    "AFRICA": 4, "OCEANIA": 3, "LATIN AMERICA": 1,
}
EXPECTED_MEMBERS = {
    "EUROPE": [2, 6, 12, 16, 17, 21, 22, 24, 33, 34, 35, 36, 38, 40],
    "MIDDLE EAST": [1, 7, 23, 27, 31],
    "ASIA": [4, 13, 15, 18, 19, 32, 39],
    "AMERICAS": [3, 9, 14, 20, 25, 26],
    "AFRICA": [8, 10, 11, 29],
    "OCEANIA": [5, 28, 37],
    "LATIN AMERICA": [30],
}

# pin centres on the map strip (page coordinates)
PINS = {
    1: (700, 878),    # Gulf of Oman
    2: (508, 864),    # Brussels
    3: (300, 872),    # New York
    4: (868, 876),    # Shanghai
    5: (1006, 922),   # Wellington
    6: (572, 856),    # Ukraine
    7: (612, 890),    # Gaza
    8: (628, 914),    # Mombasa
    9: (272, 858),    # Ottawa
    10: (584, 900),   # Sudan
    11: (546, 912),   # DR Congo
    12: (484, 872),   # Madrid
    13: (712, 894),   # Karachi
    14: (256, 872),   # US East Coast
    15: (818, 908),   # Serang / Java
}

MAP_TOP, MAP_H = 852, 84

# --------------------------------------------------------------------------
# band geometry (page coordinates)
# --------------------------------------------------------------------------
B = dict(
    mast_h=96, date_h=148,
    chips_top=148, chips_h=14,
    time_top=166, time_h=18,
    lead_top=182, lead_h=84,
    leadtext_top=266, leadtext_h=64,
    well_top=336, well_h=104,
    grid_top=442, grid_h=202, grid_row=33.6,
    stat_top=644, stat_h=38,
    brief_head=690,
    brief_top=702, brief_h=150, brief_row=11.5,
    map_top=852, map_h=84,
    foot_top=936,
)


def compute_regions():
    counts, members = {}, {}
    for s in STORIES:
        counts[s["region"]] = counts.get(s["region"], 0) + 1
        members.setdefault(s["region"], []).append(s["num"])
    for r in members:
        members[r].sort()
    return counts, members


def check_data():
    counts, members = compute_regions()
    assert len(STORIES) == 40, len(STORIES)
    assert sorted(s["num"] for s in STORIES) == list(range(1, 41))
    assert set(counts) == set(REGION_ORDER), sorted(counts)
    assert sum(counts.values()) == 40, sum(counts.values())
    for r in REGION_ORDER:
        assert counts[r] == EXPECTED_COUNTS[r], (r, counts[r], EXPECTED_COUNTS[r])
        assert members[r] == EXPECTED_MEMBERS[r], (r, members[r])
    assert len(STATS) == 6 and len(TIMELINE) == 6 and len(DATECHECK) == 7
    assert sorted(PINS) == list(range(1, 16))
    # pins never crowd each other
    ks = sorted(PINS)
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            (x1, y1), (x2, y2) = PINS[ks[i]], PINS[ks[j]]
            d = math.hypot(x1 - x2, y1 - y2)
            assert d >= 13.5, "pins %d and %d only %.1f apart" % (ks[i], ks[j], d)
    return counts, members


def by_num(n):
    for s in STORIES:
        if s["num"] == n:
            return s
    raise KeyError(n)


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# --------------------------------------------------------------------------
# inline SVG scenes
# --------------------------------------------------------------------------
def scene_lead():
    """Gulf of Oman: dawn sea, disabled bulk carrier, smoke at the stern,
    a warship silhouette far off. Rendered 1024x84."""
    p = []
    a = p.append
    a('<svg viewBox="0 0 1024 84" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">')
    a('<defs>')
    a('<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
      '<stop offset="0" stop-color="#243440"/><stop offset="0.5" stop-color="#66797f"/>'
      '<stop offset="1" stop-color="#c7bfae"/></linearGradient>')
    a('<linearGradient id="sea" x1="0" y1="0" x2="0" y2="1">'
      '<stop offset="0" stop-color="#5b6d74"/><stop offset="0.4" stop-color="#3f5159"/>'
      '<stop offset="1" stop-color="#26343c"/></linearGradient>')
    a('</defs>')
    a('<rect x="0" y="0" width="1024" height="84" fill="url(#sky)"/>')
    a('<rect x="0" y="40" width="1024" height="6" fill="#dcc9a4" opacity="0.35"/>')
    a('<circle cx="150" cy="34" r="10" fill="#eadfc4" opacity="0.55"/>')
    a('<rect x="0" y="46" width="1024" height="38" fill="url(#sea)"/>')
    for i, y in enumerate((51, 57, 63, 69, 75, 81)):
        a('<path d="M0 %d Q128 %d 256 %d T512 %d T768 %d T1024 %d" stroke="#86999f" stroke-width="1" '
          'fill="none" opacity="%.2f"/>' % (y, y - 2, y, y - 2, y, y, 0.30 - i * 0.04))
    # distant warship
    a('<g fill="#1c272e">'
      '<path d="M318 46 l9 0 l3 2 l26 0 l3 2 l-36 0 l-7 -4 z"/>'
      '<rect x="329" y="41" width="15" height="5"/>'
      '<rect x="337" y="36" width="2.5" height="10"/></g>')
    # the bulk carrier
    a('<path d="M452 70 L556 70 L592 62 L606 54 L606 49 L452 49 Z" fill="#182127"/>')
    a('<rect x="452" y="49" width="154" height="2.4" fill="#c8102e" opacity="0.9"/>')
    a('<rect x="452" y="46" width="154" height="2" fill="#0d1418"/>')
    for x in range(458, 546, 13):
        a('<rect x="%d" y="42" width="9" height="4" fill="#33424a"/>' % x)
    # superstructure aft
    a('<rect x="558" y="28" width="32" height="18" fill="#e4e0d6"/>')
    a('<rect x="558" y="28" width="32" height="18" fill="none" stroke="#1c272e" stroke-width="0.9"/>')
    for wy in (32, 37, 42):
        for wx in (562, 569, 576, 583):
            a('<rect x="%d" y="%d" width="3.5" height="2.6" fill="#2d3b43"/>' % (wx, wy))
    a('<rect x="553" y="33" width="6" height="7" fill="#e4e0d6"/>')
    # funnel with red band and mast
    a('<rect x="580" y="16" width="11" height="13" fill="#28363e"/>')
    a('<rect x="580" y="19" width="11" height="3.4" fill="#c8102e"/>')
    a('<rect x="558" y="10" width="1.8" height="18" fill="#1c272e"/>')
    # smoke drifting left
    a('<g opacity="0.5">'
      '<circle cx="587" cy="12" r="6" fill="#8c9aa0"/>'
      '<circle cx="577" cy="7" r="8" fill="#7c8a91"/>'
      '<circle cx="563" cy="2" r="9" fill="#6e7c84"/>'
      '<circle cx="546" cy="-2" r="10" fill="#616f78" opacity="0.8"/></g>')
    a('<ellipse cx="524" cy="71" rx="74" ry="2.6" fill="#0e181e" opacity="0.55"/>')
    a('<rect x="0" y="45" width="1024" height="1.6" fill="#eadfc4" opacity="0.22"/>')
    a('</svg>')
    return "".join(p)


def scene_summit():
    """Brussels: long table, chairs, microphones, flag row, clock at 03:00."""
    p = []
    a = p.append
    a('<svg viewBox="0 0 470 40" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">')
    a('<rect x="0" y="0" width="470" height="40" fill="#1d2733"/>')
    a('<rect x="0" y="0" width="470" height="26" fill="#243040"/>')
    for x in range(0, 470, 30):
        a('<rect x="%d" y="0" width="1" height="26" fill="#2e3c4d"/>' % x)
    cols = ["#c8102e", "#1b3a6b", "#111111", "#c8102e", "#1b3a6b", "#d9b44a", "#c8102e", "#1b3a6b"]
    for i, c in enumerate(cols):
        x = 26 + i * 52
        a('<rect x="%d" y="7" width="1.6" height="13" fill="#8b97a3"/>' % x)
        a('<rect x="%d" y="7" width="11" height="6" fill="%s"/>' % (x + 1.6, c))
    # clock reading 03:00
    a('<circle cx="430" cy="12" r="8.5" fill="#f3f1ee" stroke="#8b97a3" stroke-width="1.2"/>')
    a('<line x1="430" y1="12" x2="430" y2="7" stroke="#111111" stroke-width="1.6"/>')
    a('<line x1="430" y1="12" x2="434" y2="12" stroke="#c8102e" stroke-width="1.6"/>')
    a('<circle cx="430" cy="12" r="1" fill="#111111"/>')
    # table
    a('<path d="M10 40 L460 40 L428 26 L42 26 Z" fill="#5a4633"/>')
    a('<path d="M42 26 L428 26 L424 23 L46 23 Z" fill="#6d5540"/>')
    a('<path d="M10 40 L460 40 L460 43 L10 43 Z" fill="#3f3125"/>')
    # chairs
    for x in (70, 150, 230, 310, 390):
        a('<rect x="%d" y="17" width="26" height="9" rx="2" fill="#2b2118"/>' % x)
        a('<rect x="%d" y="15" width="26" height="3.5" rx="1.5" fill="#3a2c20"/>' % x)
    # microphones
    for x in (110, 232, 352):
        a('<line x1="%d" y1="33" x2="%d" y2="26" stroke="#c9c2b4" stroke-width="1.3"/>' % (x, x + 3))
        a('<ellipse cx="%d" cy="25" rx="2.4" ry="1.6" fill="#c8102e"/>' % (x + 3))
    # papers
    a('<rect x="168" y="30" width="18" height="7" fill="#e6e2d8" transform="rotate(-5 177 33)"/>')
    a('<rect x="290" y="31" width="15" height="6" fill="#d8d3c6" transform="rotate(4 297 34)"/>')
    a('</svg>')
    return "".join(p)


def scene_market():
    """New York: exchange ticker board and a rising chart line."""
    p = []
    a = p.append
    a('<svg viewBox="0 0 470 40" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">')
    a('<rect x="0" y="0" width="470" height="40" fill="#0e1a24"/>')
    a('<rect x="8" y="3" width="454" height="14" fill="#0a131b" stroke="#1f3547" stroke-width="0.8"/>')
    for r in range(2):
        for c in range(18):
            x = 13 + c * 24.5
            y = 6 + r * 6
            a('<rect x="%.1f" y="%d" width="17" height="3" fill="%s"/>'
              % (x, y, "#1c4a3a" if (r + c) % 3 else "#4a1c22"))
    a('<path d="M10 37 L60 33 L110 34 L160 26 L210 28 L265 18 L320 21 L380 11 L440 7 L462 5 '
      'L462 39 L10 39 Z" fill="#c8102e" opacity="0.16"/>')
    a('<path d="M10 37 L60 33 L110 34 L160 26 L210 28 L265 18 L320 21 L380 11 L440 7 L462 5" '
      'stroke="#e8465f" stroke-width="1.6" fill="none"/>')
    for (x, y) in ((60, 33), (160, 26), (265, 18), (380, 11), (462, 5)):
        a('<circle cx="%d" cy="%d" r="1.6" fill="#f3f1ee"/>' % (x, y))
    for i, h in enumerate((3, 5, 4, 7, 6)):
        a('<rect x="%d" y="%d" width="3" height="%d" fill="#c8102e" opacity="0.75"/>'
          % (430 + i * 6, 39 - h, h))
    a('</svg>')
    return "".join(p)


def mp(lon, lat):
    """lon/lat -> strip-relative coords inside the map SVG's viewBox."""
    x = (lon + 180.0) / 360.0 * 1024.0
    y = (78.0 - lat) / 138.0 * MAP_H
    return x, y


def poly(pts, fill):
    d = " ".join("%.1f,%.1f" % mp(lon, lat) for lon, lat in pts)
    return '<polygon points="%s" fill="%s"/>' % (d, fill)


def scene_map():
    """Flat world strip; pins are HTML overlays."""
    p = []
    a = p.append
    a('<svg viewBox="0 0 1024 %d" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">' % MAP_H)
    a('<rect x="0" y="0" width="1024" height="%d" fill="%s"/>' % (MAP_H, TINT))
    for x in range(0, 1024, 64):
        a('<line x1="%d" y1="0" x2="%d" y2="%d" stroke="#e4dfd6" stroke-width="1"/>' % (x, x, MAP_H))
    for y in range(0, MAP_H, 21):
        a('<line x1="0" y1="%d" x2="1024" y2="%d" stroke="#e4dfd6" stroke-width="1"/>' % (y, y))
    land = "#d5cdbd"
    a('<g id="mapland" data-role="mapland" fill="%s">' % land)
    a(poly([(-168, 65), (-140, 70), (-120, 72), (-95, 73), (-80, 70), (-60, 60), (-55, 50),
            (-65, 45), (-70, 42), (-75, 35), (-81, 25), (-97, 26), (-105, 20), (-115, 30),
            (-125, 40), (-130, 55), (-140, 60)], land))
    a(poly([(-80, 10), (-60, 12), (-50, 0), (-35, -5), (-38, -22), (-48, -30), (-58, -40),
            (-70, -52), (-75, -45), (-72, -30), (-78, -15), (-80, 0)], land))
    a(poly([(-10, 36), (0, 44), (10, 45), (20, 55), (30, 70), (45, 68), (50, 55), (40, 45),
            (30, 40), (15, 37)], land))
    a(poly([(-17, 15), (0, 15), (15, 15), (32, 31), (43, 12), (51, 12), (40, -5), (35, -20),
            (25, -34), (15, -30), (10, -5), (0, 5)], land))
    a(poly([(30, 70), (60, 75), (100, 77), (140, 72), (160, 68), (170, 60), (140, 50),
            (135, 35), (120, 30), (110, 20), (100, 10), (95, 20), (80, 10), (70, 25),
            (55, 25), (45, 40), (40, 55)], land))
    a(poly([(68, 24), (72, 8), (80, 8), (88, 22), (80, 30), (72, 30)], land))
    a(poly([(95, 10), (120, 20), (140, 0), (120, -8), (100, -5)], land))
    a(poly([(114, -22), (130, -12), (145, -15), (153, -28), (145, -38), (130, -32), (115, -34)], land))
    a(poly([(170, -35), (178, -38), (174, -45), (167, -46)], land))
    a('</g>')
    a('</svg>')
    return "".join(p)


# --------------------------------------------------------------------------
# CSS
# --------------------------------------------------------------------------
CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { margin: 0; padding: 0; background: %(white)s; }
#page { position: relative; width: 1024px; height: 1024px; overflow: hidden;
        background: %(white)s; color: %(ink)s; font-family: %(sans)s; }
.abs { position: absolute; }
.chip { display: inline-block; vertical-align: top; height: 13px; line-height: 13px; padding: 0 5px;
        background: %(tint)s; font: 700 7.9px/13px %(sans)s; letter-spacing: 0.2px;
        white-space: nowrap; margin-right: 4px; }
.scene { display: block; width: 100%%; height: 100%%; }
.tilehl { font-family: %(serif)s; font-weight: 700; letter-spacing: -0.2px; }
""" % dict(white=WHITE, ink=INK, tint=TINT, sans=SANS, serif=SERIF)


def tile(num, x, y, w, h, scene, hl_size, dek_size, dek_w, with_dek, scene_h=0):
    s = by_num(num)
    o = ['<div class="abs" data-role="tile" data-num="%d" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx">'
         % (num, x, y, w, h)]
    if scene:
        o.append('<div class="abs" style="left:0;top:0;width:%dpx;height:%dpx;overflow:hidden">%s</div>'
                 % (w, scene_h, scene))
    ty = scene_h + 2
    # Same story numeral convention as the lead block: bold red sans at the
    # tile's left edge, with the place line shifted 18px right, as on tile 1.
    o.append('<div class="abs" data-role="tilenum" data-num="%d" style="left:0;top:%dpx;'
             'font:700 7.6px/8px %s;color:%s">%d</div>'
             % (num, ty, SANS, RED, num))
    has_label = bool(s.get("label"))
    # reserve room on the right for the day-label badge; place text is clipped
    # the widest badge ("THURSDAY DATA") needs ~77 px plus a gap
    place_w = (w - int(6.4 * len(s["label"]) + 12) - 18) if has_label else (w - 18)
    o.append('<div class="abs" data-role="tileplace" style="left:18px;top:%dpx;width:%dpx;'
             'font:700 7.6px/1 %s;letter-spacing:1.1px;color:%s;white-space:nowrap;overflow:hidden">%s</div>'
             % (ty, place_w, SANS, RED, esc(s["place"])))
    if has_label:
        o.append('<div class="abs" data-role="label" style="right:0;top:%dpx;'
                 'font:700 7.5px/1 %s;letter-spacing:0.2px;color:%s;background:%s;padding:1px 2px;'
                 'white-space:nowrap">%s</div>'
                 % (ty - 1, SANS, WHITE, RED, esc(s["label"])))
    ty += 9
    o.append('<div class="abs tilehl" data-role="headline" style="left:0;top:%dpx;width:%dpx;'
             'font-size:%spx;line-height:1.1">%s</div>' % (ty, w - 4, hl_size, esc(s["headline"])))
    if with_dek:
        dy = ty + int(hl_size * 1.12) + 2
        o.append('<div class="abs" data-role="dek" style="left:0;top:%dpx;width:%dpx;'
                 'font:400 %spx/1.24 %s;color:%s">%s</div>'
                 % (dy, dek_w, dek_size, SERIF, GREY, esc(s["dek"])))
    o.append('</div>')
    return "".join(o)


def build_html():
    counts, members = check_data()
    H = []
    a = H.append
    a('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">')
    a('<title>The Friday Ledger - 27 November 2026</title>')
    a('<style>%s</style></head><body>' % CSS)
    a('<div id="page">')

    # ---------------- masthead 0-148 ----------------
    a('<div class="abs" style="left:0;top:0;width:1024px;height:%dpx;background:%s"></div>' % (B["mast_h"], INK))
    a('<div class="abs" data-role="brand" style="left:20px;top:12px;font:700 42px/46px %s;color:%s;'
      'letter-spacing:0.4px;white-space:nowrap">THE FRIDAY LEDGER</div>' % (SERIF, WHITE))
    a('<div class="abs" style="left:22px;top:64px;font:400 10.5px/1 %s;color:#b6b6b6;'
      'letter-spacing:2.2px">A ONE-PAGE EDITION OF THE DAY &middot; 40 STORIES</div>' % SANS)
    # red date block, right, hanging below the bar
    a('<div class="abs" data-role="dateblock" style="left:560px;top:0;width:464px;height:%dpx;background:%s"></div>' % (B["date_h"], RED))
    a('<div class="abs" data-role="date" style="left:576px;top:2px;width:436px;height:94px;'
      'font:700 82px/94px %s;color:%s;letter-spacing:0px;white-space:nowrap">FRIDAY</div>' % (SANS, WHITE))
    a('<div class="abs" data-role="date2" style="left:578px;top:99px;width:436px;height:42px;'
      'font:700 34px/42px %s;color:%s;letter-spacing:-0.4px;white-space:nowrap">27 NOVEMBER 2026</div>'
      % (SANS, WHITE))
    # rule + counts under the bar
    a('<div class="abs" style="left:0;top:%dpx;width:596px;height:2px;background:%s"></div>' % (B["mast_h"], INK))
    a('<div class="abs" data-role="mastcount" style="left:20px;top:102px;font:700 12px/1 %s;'
      'letter-spacing:2.0px">40 STORIES &middot; 7 REGIONS &middot; ONE DAY</div>' % SANS)
    a('<div class="abs" style="left:20px;top:120px;font:400 8.6px/1 %s;color:%s;letter-spacing:1.2px">'
      'FRIDAY 27 NOVEMBER 2026 &middot; THE DAY IN FULL</div>' % (SANS, GREY))

    # ---------------- region chips 148-162 ----------------
    a('<div class="abs" data-role="chips" style="left:20px;top:%dpx;height:13px;width:600px;'
      'font-size:0;line-height:0;white-space:nowrap;overflow:hidden">' % B["chips_top"])
    for r in REGION_ORDER:
        a('<span class="chip" data-role="chip">%s %d</span>' % (r, counts[r]))
    a('</div>')

    # ---------------- UTC timeline 166-184 ----------------
    a('<div class="abs" data-role="timeline" style="left:20px;top:%dpx;width:1004px;font:400 7.9px/8.4px %s;'
      'color:%s">' % (B["time_top"], SANS, GREY))
    a('<span style="font-weight:700;color:%s;letter-spacing:1.4px">UTC&nbsp;</span>' % INK)
    a("&nbsp;&nbsp;".join("<b style='color:%s'>%s</b> %s" % (INK, t, esc(d)) for t, d in TIMELINE))
    a('</div>')

    # ---------------- lead scene 184-268 ----------------
    a('<div class="abs" data-role="leadscene" style="left:0;top:%dpx;width:1024px;height:%dpx;overflow:hidden">'
      % (B["lead_top"], B["lead_h"]))
    a(scene_lead())
    a('</div>')

    # ---------------- lead text 268-336 ----------------
    s1 = by_num(1)
    a('<div class="abs" data-role="leadblock" data-num="1" style="left:20px;top:266px;width:984px;height:66px">')
    a('<div class="abs" data-role="leadnum" style="left:0;top:4px;font:700 13px/1 %s;color:%s">1</div>' % (SANS, RED))
    a('<div class="abs" data-role="leadplace" style="left:18px;top:5px;font:700 9px/1 %s;color:%s;'
      'letter-spacing:1.4px;white-space:nowrap">GULF OF OMAN &middot; MIDDLE EAST</div>' % (SANS, GREY))
    a('<div class="abs tilehl" data-role="leadhead" style="left:0;top:20px;width:590px;font-size:25px;'
      'line-height:1.08;letter-spacing:-0.5px">%s</div>' % esc(s1["headline"]))
    a('<div class="abs" data-role="leaddek" style="left:608px;top:20px;width:376px;font:400 8.6px/1.28 %s;'
      'color:%s">%s</div>' % (SERIF, GREY, esc(s1["dek"])))
    a('</div>')

    # ---------------- two-column well: 2 and 3 ----------------
    a(tile(2, 20, B["well_top"], 486, B["well_h"], scene_summit(), 15, 8.2, 486, True, 38))
    a(tile(3, 518, B["well_top"], 486, B["well_h"], scene_market(), 15, 8.2, 486, True, 38))

    # ---------------- grid 4-15, two columns, six rows ----------------
    for i, n in enumerate(GRID):
        col, row = i % 2, i // 2
        x = 20 if col == 0 else 518
        y = B["grid_top"] + row * B["grid_row"]
        a(tile(n, x, y, 486, B["grid_row"] - 3, None, 12.4, 8.0, 486, False))

    # ---------------- stat strip: red band ----------------
    a('<div class="abs" data-role="stats" style="left:0;top:%dpx;width:1024px;height:%dpx;background:%s">'
      % (B["stat_top"], B["stat_h"], RED))
    for i, (val, cap) in enumerate(STATS):
        x = 14 + i * 168
        a('<div class="abs" data-role="stat" style="left:%dpx;top:3px;width:158px">' % x)
        a('<div style="font:700 15px/16px %s;color:%s">%s</div>' % (SERIF, WHITE, esc(val)))
        a('<div style="font:400 7.5px/9px %s;color:#f6d9dd;margin-top:1px">%s</div>' % (SANS, esc(cap)))
        a('</div>')
    a('</div>')

    # ---------------- briefs: ruled ledger ----------------
    a('<div class="abs" data-role="briefhead" style="left:20px;top:%dpx;font:700 9.6px/1 %s;'
      'letter-spacing:1.8px">THE LEDGER &mdash; 25 BRIEFS</div>' % (B["brief_head"], SANS))
    briefs = [by_num(n) for n in BRIEFS]
    a(brief_column(briefs[:13], 20, B["brief_top"], 486))
    a(brief_column(briefs[13:], 518, B["brief_top"], 486))

    # ---------------- map strip ----------------
    a('<div class="abs" data-role="map" style="left:0;top:%dpx;width:1024px;height:%dpx;overflow:hidden">'
      % (B["map_top"], B["map_h"]))
    a(scene_map())
    a('</div>')
    a('<div class="abs" data-role="maplabel" style="left:18px;top:%dpx;font:700 8.6px/1 %s;'
      'letter-spacing:1.4px;color:%s">WORLD &middot; 15 PINS</div>' % (B["map_top"] + 6, SANS, INK))
    a('<div class="abs" style="left:18px;top:%dpx;font:400 7.6px/1 %s;color:%s;letter-spacing:0.8px">'
      'STORIES 1-15 SHOWN</div>' % (B["map_top"] + 18, SANS, GREY))
    for n, (px, py) in sorted(PINS.items()):
        a('<div class="abs" data-role="pin" data-num="%d" style="left:%dpx;top:%dpx;width:14px;height:14px;'
          'margin:-7px 0 0 -7px;border-radius:50%%;background:%s;border:1px solid %s;'
          'font:700 7.6px/12px %s;color:%s;text-align:center">%d</div>'
          % (n, px, py, RED, WHITE, SANS, WHITE, n))

    # ---------------- DATE CHECK footer ----------------
    a('<div class="abs" data-role="footer" style="left:0;top:%dpx;width:1024px;height:%dpx;background:%s">'
      % (B["foot_top"], 1024 - B["foot_top"], INK))
    a('<div class="abs" data-role="foothead" style="left:20px;top:7px;font:700 9.4px/1 %s;color:%s;'
      'letter-spacing:1.8px">DATE CHECK &mdash; OTHER DAYS&rsquo; NEWS, HELD OUT</div>'
      % (SANS, WHITE))
    a('<div class="abs" style="left:20px;top:22px;width:1004px;height:1px;background:#4a4a4a"></div>')
    for i, (what, when) in enumerate(DATECHECK):
        col, row = (0, i) if i < 4 else (1, i - 4)
        x = 20 if col == 0 else 520
        y = 28 + row * 12
        a('<div class="abs" data-role="dcrow" style="left:%dpx;top:%dpx;width:484px;font:400 7.7px/10px %s;'
          'color:#cfcfcf;white-space:nowrap">' % (x, y, SANS))
        a('<span style="color:%s">&bull;</span> %s <span style="color:%s">%s</span>'
          % (RED, esc(what), WHITE, esc(when)))
        a('</div>')

    a('</div>')  # page
    a(MEASURE_SCRIPT)
    a('</body></html>')
    return "".join(H)


def brief_column(items, x, y, w):
    o = ['<div class="abs" data-role="briefcol" style="left:%dpx;top:%dpx;width:%dpx">' % (x, y, w)]
    for i, s in enumerate(items):
        top = i * B["brief_row"]
        o.append('<div class="abs" data-role="brief" data-num="%d" style="left:0;top:%.2fpx;width:%dpx;'
                 'height:%.2fpx;border-bottom:1px dotted #c3bdb2">' % (s["num"], top, w, B["brief_row"]))
        o.append('<span data-role="briefnum" style="position:absolute;left:0;top:0;width:16px;'
                 'font:700 7.5px/10px %s;color:%s">%d</span>' % (SANS, RED, s["num"]))
        o.append('<span data-role="briefcity" style="position:absolute;left:18px;top:0;width:78px;'
                 'font:700 7.5px/10px %s;color:%s;white-space:nowrap">%s</span>'
                 % (SANS, INK, esc(s["place"])))
        o.append('<span data-role="brieffig" style="position:absolute;right:0;top:0;'
                 'font:700 7.5px/10px %s;color:%s;white-space:nowrap">%s</span>'
                 % (SANS, INK, esc(s["figure"])))
        o.append('<span data-role="brieftxt" style="position:absolute;left:100px;right:%dpx;top:0;'
                 'font:400 7.5px/10px %s;color:%s;white-space:nowrap;overflow:hidden">%s</span>'
                 % (int(len(s["figure"]) * 5.9) + 14, SANS, GREY, esc(s["headline"])))
        o.append('</div>')
    o.append('</div>')
    return "".join(o)


MEASURE_SCRIPT = """
<pre id="layout-report" style="position:absolute;left:0;top:0;width:1px;height:1px;opacity:0;overflow:hidden;font:4px/1 monospace"></pre>
<script>
window.__measure = function () {
  var out = { boxes: [], text: [], warnings: [], widest: null, tilenums: [], land: null };
  var nodes = document.querySelectorAll('[data-role]');
  for (var i = 0; i < nodes.length; i++) {
    var el = nodes[i];
    var r = el.getBoundingClientRect();
    var role = el.getAttribute('data-role');
    var rec = { role: role, num: el.getAttribute('data-num'), x: r.x, y: r.y, w: r.width, h: r.height };
    out.boxes.push(rec);
    var cs = getComputedStyle(el);
    var fs = parseFloat(cs.fontSize) || 0;
    var hasText = el.textContent && el.textContent.trim().length > 0;
    if (fs > 0 && hasText && el.children.length === 0) {
      out.text.push({ role: role, num: el.getAttribute('data-num'), x: r.x, y: r.y, w: r.width, h: r.height,
                      fs: fs, sw: el.scrollWidth, cw: el.clientWidth, sh: el.scrollHeight, ch: el.clientHeight });
      if (el.clientHeight > 0 && el.scrollHeight > el.clientHeight + 1) {
        out.warnings.push('overflow-y ' + role + ' #' + (rec.num || '') + ' sh=' + el.scrollHeight + ' ch=' + el.clientHeight);
      }
      if (el.clientWidth > 0 && el.scrollWidth > el.clientWidth + 1 && cs.overflow !== 'visible') {
        out.warnings.push('overflow-x ' + role + ' #' + (rec.num || '') + ' sw=' + el.scrollWidth + ' cw=' + el.clientWidth);
      }
      if (fs < 7.5) { out.warnings.push('small-type ' + role + ' #' + (rec.num || '') + ' ' + fs.toFixed(2)); }

      // Measure the painted text range, not just the element box: a nowrap
      // span can paint far beyond its declared width without changing r.width.
      var range = document.createRange();
      range.selectNodeContents(el);
      var rr = range.getBoundingClientRect();
      var rec2 = { role: role, num: el.getAttribute('data-num'),
                   x: rr.x, y: rr.y, w: rr.width, h: rr.height, fs: fs };
      out.text[out.text.length - 1].range = rec2;
      if (!out.widest || rr.width > out.widest.w) { out.widest = rec2; }
      if (rr.right > 1018 || rr.bottom > 1018 || rr.left < 0 || rr.top < 0) {
        out.warnings.push('text-range outside safe area ' + role + ' #' + (rec.num || '') +
          ' L=' + rr.left.toFixed(1) + ' T=' + rr.top.toFixed(1) +
          ' R=' + rr.right.toFixed(1) + ' B=' + rr.bottom.toFixed(1));
      }
    }
  }
  // Every pictured tile 2..15 must carry its own numeral, inside the tile
  // box, clear of the place text and the day-label badge.
  var tiles = document.querySelectorAll('[data-role="tile"]');
  for (var k = 0; k < tiles.length; k++) {
    var tile = tiles[k];
    var tn = tile.getAttribute('data-num');
    var tb = tile.getBoundingClientRect();
    var numEl = tile.querySelector('[data-role="tilenum"]');
    var placeEl = tile.querySelector('[data-role="tileplace"]');
    var labelEl = tile.querySelector('[data-role="label"]');
    var nr = numEl ? numEl.getBoundingClientRect() : null;
    var pr = placeEl ? placeEl.getBoundingClientRect() : null;
    var lr = labelEl ? labelEl.getBoundingClientRect() : null;
    function hit(a, b) {
      if (!a || !b) return false;
      return Math.min(a.right, b.right) - Math.max(a.left, b.left) > 0.5 &&
             Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 0.5;
    }
    var rec = { num: tn, text: numEl ? numEl.textContent.trim() : null,
                hasNum: !!numEl, textRole: placeEl ? placeEl.textContent.trim() : null,
                inside: !!(nr && nr.left >= tb.left - 0.5 && nr.top >= tb.top - 0.5 &&
                           nr.right <= tb.right + 0.5 && nr.bottom <= tb.bottom + 0.5),
                hitsPlace: hit(nr, pr), hitsLabel: hit(nr, lr),
                placeOneLine: !!(placeEl && placeEl.scrollHeight <= placeEl.clientHeight + 1) };
    out.tilenums.push(rec);
    if (rec.text !== String(tn)) {
      out.warnings.push('tile numeral #' + tn + ' reads "' + rec.text + '"');
    }
    if (!rec.inside) { out.warnings.push('tile numeral #' + tn + ' outside tile box'); }
    if (rec.hitsPlace) { out.warnings.push('tile numeral #' + tn + ' touches place text'); }
    if (rec.hitsLabel) { out.warnings.push('tile numeral #' + tn + ' touches day label'); }
    if (!rec.placeOneLine) { out.warnings.push('tile place #' + tn + ' wraps'); }
  }

  // The land group must be inside the map strip and cover at least 15%.
  var mapBox = document.querySelector('[data-role="map"]');
  var landGroup = document.querySelector('#mapland');
  if (mapBox && landGroup) {
    var mb = mapBox.getBoundingClientRect();
    var lb = landGroup.getBoundingClientRect();
    out.land = { x: lb.x, y: lb.y, w: lb.width, h: lb.height,
                 inside: lb.left >= mb.left - 0.5 && lb.top >= mb.top - 0.5 &&
                         lb.right <= mb.right + 0.5 && lb.bottom <= mb.bottom + 0.5,
                 frac: (lb.width * lb.height) / (mb.width * mb.height),
                 fill: landGroup.getAttribute('fill') };
    if (!out.land.inside) { out.warnings.push('land group outside map strip'); }
    if (out.land.frac < 0.15) {
      out.warnings.push('land bbox covers only ' + (out.land.frac * 100).toFixed(1) + '% of map strip');
    }
  } else {
    out.warnings.push('map land group missing');
  }

  // Every pin box, at full size, stays >=1px clear of all canvas edges.
  var pins = document.querySelectorAll('[data-role="pin"]');
  for (var j = 0; j < pins.length; j++) {
    var p = pins[j].getBoundingClientRect();
    if (p.left < 1 || p.top < 1 || p.right > 1023 || p.bottom > 1023) {
      out.warnings.push('pin #' + pins[j].getAttribute('data-num') + ' touches canvas edge ' +
        'L=' + p.left.toFixed(1) + ' T=' + p.top.toFixed(1) +
        ' R=' + p.right.toFixed(1) + ' B=' + p.bottom.toFixed(1));
    }
  }

  document.getElementById('layout-report').textContent = 'REPORTJSON' + JSON.stringify(out) + 'ENDREPORT';
  document.title = 'measured';
  return out;
};
window.__measure();
window.addEventListener('load', window.__measure);
if (document.fonts && document.fonts.ready) { document.fonts.ready.then(window.__measure).catch(function(){}); }
</script>
"""


def write_page():
    html = build_html()
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(html)
    return html


class Chrome:
    """Minimal DevTools-pipe client: gives an exact viewport instead of the
    CLI's window-size (whose chrome steals 87 px off the bottom)."""

    def __init__(self, force_dsf=None):
        self.r_cmd, self.w_cmd = os.pipe()
        self.r_res, self.w_res = os.pipe()
        saved = []
        for src, dst in ((self.r_cmd, 3), (self.w_res, 4)):
            saved.append((dst, os.dup(dst)))
            os.dup2(src, dst)
        args = [CHROME, "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                "--remote-debugging-pipe", "--no-first-run", "--no-default-browser-check",
                "--disable-extensions", "--mute-audio"]
        if force_dsf is not None:
            args.append("--force-device-scale-factor=%s" % force_dsf)
        args.append("about:blank")
        self.proc = subprocess.Popen(
            args,
            pass_fds=(3, 4), close_fds=True,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for dst, old in saved:
            os.dup2(old, dst)
            os.close(old)
        os.close(self.r_cmd)
        os.close(self.w_res)
        self.buf = b""
        self.next_id = 0

    def _write(self, obj):
        os.write(self.w_cmd, json.dumps(obj).encode() + b"\0")

    def _read(self):
        while b"\0" not in self.buf:
            chunk = os.read(self.r_res, 1 << 16)
            if not chunk:
                raise RuntimeError("devtools pipe closed")
            self.buf += chunk
        msg, _, self.buf = self.buf.partition(b"\0")
        return json.loads(msg)

    def call(self, method, params=None, session=None):
        self.next_id += 1
        mid = self.next_id
        msg = {"id": mid, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        self._write(msg)
        while True:
            resp = self._read()
            if resp.get("id") == mid:
                if "error" in resp:
                    raise RuntimeError("%s: %s" % (method, resp["error"]))
                return resp.get("result", {})

    def open_page(self, url, width=1024, height=1024, scale=1.0):
        t = self.call("Target.createTarget", {"url": "about:blank"})
        tid = t["targetId"]
        s = self.call("Target.attachToTarget", {"targetId": tid, "flatten": True})
        sid = s["sessionId"]
        self.call("Page.enable", session=sid)
        self.call("Emulation.setDeviceMetricsOverride",
                  {"width": width, "height": height, "deviceScaleFactor": scale,
                   "mobile": False}, session=sid)
        self.call("Page.navigate", {"url": url}, session=sid)
        # wait for load event
        for _ in range(400):
            msg = self._read()
            if msg.get("method") == "Page.loadEventFired":
                break
        return sid, tid

    def screenshot(self, sid, path, scale=1.0):
        import base64
        r = self.call("Page.captureScreenshot",
                      {"format": "png", "captureBeyondViewport": False,
                       "clip": {"x": 0, "y": 0, "width": 1024, "height": 1024,
                                "scale": scale}},
                      session=sid)
        data = base64.b64decode(r["data"])
        with open(path, "wb") as f:
            f.write(data)
        return data

    def dom(self, sid):
        r = self.call("Runtime.evaluate",
                      {"expression": "document.documentElement.outerHTML",
                       "returnByValue": True}, session=sid)
        return r["result"]["value"]

    def wait_report(self, sid, tries=200):
        for _ in range(tries):
            r = self.call("Runtime.evaluate",
                          {"expression": "(document.getElementById('layout-report')||{}).textContent||''",
                           "returnByValue": True}, session=sid)
            txt = r["result"]["value"]
            if "REPORTJSON" in txt:
                return txt
            time.sleep(0.05)
        return ""

    def close(self):
        try:
            self.proc.kill()
        except Exception:
            pass


def render(screenshot=ENTRY, scale=1.0, width=1024, height=1024, want_report=False,
           force_dsf=None):
    """Render page.html at an exact viewport; optionally return the report."""
    c = Chrome(force_dsf=force_dsf)
    try:
        # The CLI flag clamps sub-0.5 DSF; the CDP override honours it exactly.
        sid, _ = c.open_page("file://%s" % os.path.abspath(PAGE), width, height,
                             force_dsf if force_dsf is not None else scale)
        time.sleep(0.35)
        # device metrics already scale the capture; clip scale stays 1
        data = c.screenshot(sid, screenshot, scale=1.0)
        rep = c.wait_report(sid) if want_report else ""
        return data, rep
    finally:
        c.close()


def png_info(path):
    with open(path, "rb") as f:
        d = f.read()
    assert d[:8] == b"\x89PNG\r\n\x1a\n", "not a png"
    w, h = struct.unpack(">II", d[16:24])
    return w, h, len(d)


def png_pixels(path):
    """Decode the PNG far enough to sample pixels (8-bit RGB/RGBA, no interlace)."""
    import zlib
    with open(path, "rb") as f:
        d = f.read()
    pos = 8
    w = h = bitdepth = ctype = interlace = None
    idat = b""
    while pos < len(d):
        ln = struct.unpack(">I", d[pos:pos + 4])[0]
        typ = d[pos + 4:pos + 8]
        body = d[pos + 8:pos + 8 + ln]
        if typ == b"IHDR":
            w, h, bitdepth, ctype, comp, filt, interlace = struct.unpack(">IIBBBBB", body)
        elif typ == b"IDAT":
            idat += body
        elif typ == b"IEND":
            break
        pos += 12 + ln
    assert bitdepth == 8 and interlace == 0 and ctype in (2, 6), (bitdepth, ctype, interlace)
    ch = 3 if ctype == 2 else 4
    raw = zlib.decompress(idat)
    stride = w * ch
    out = bytearray(w * h * ch)
    prev = bytearray(stride)
    p = 0
    for y in range(h):
        ft = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if ft == 1:
            for i in range(ch, stride):
                line[i] = (line[i] + line[i - ch]) & 0xFF
        elif ft == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ft == 3:
            for i in range(stride):
                a = line[i - ch] if i >= ch else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif ft == 4:
            for i in range(stride):
                a = line[i - ch] if i >= ch else 0
                b = prev[i]
                c = prev[i - ch] if i >= ch else 0
                pp = a + b - c
                pa, pb, pc = abs(pp - a), abs(pp - b), abs(pp - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        out[y * stride:(y + 1) * stride] = line
        prev = line
    return w, h, ch, out


def band_report():
    """Summarise what is actually drawn in each band of the rendered PNG."""
    w, h, ch, px = png_pixels(ENTRY)

    def sample(x0, y0, x1, y1, step=4):
        cols = {}
        n = 0
        for y in range(y0, y1, step):
            row = y * w * ch
            for x in range(x0, x1, step):
                i = row + x * ch
                k = (px[i] // 24, px[i + 1] // 24, px[i + 2] // 24)
                cols[k] = cols.get(k, 0) + 1
                n += 1
        return cols, n

    bands = [
        ("masthead", 0, 0, 1024, 96),
        ("dateblock", 596, 0, 1024, 148),
        ("chips+timeline", 0, 148, 1024, 184),
        ("lead scene", 0, 184, 1024, 268),
        ("lead text", 0, 268, 1024, 336),
        ("tile 2 scene", 20, 336, 506, 374),
        ("tile 3 scene", 518, 336, 1004, 374),
        ("grid", 0, 442, 1024, 652),
        ("stats", 0, 652, 1024, 690),
        ("briefs", 0, 690, 1024, 852),
        ("map", 0, 852, 1024, 936),
        ("footer", 0, 936, 1024, 1024),
    ]
    print("--- band pixel diversity (distinct colour buckets / sampled px) ---")
    for name, x0, y0, x1, y1 in bands:
        cols, n = sample(x0, y0, x1, y1)
        top = sorted(cols.items(), key=lambda kv: -kv[1])[:3]
        frac = ", ".join("%d,%d,%d:%d%%" % (k[0] * 24, k[1] * 24, k[2] * 24, 100 * v // max(1, n))
                         for k, v in top)
        print("  %-16s %3d buckets  top %s" % (name, len(cols), frac))
    return True


LEAF_ROLES = {"headline", "dek", "leadhead", "leaddek", "brieftxt", "briefcity", "brieffig",
              "briefnum", "chip", "date", "date2", "leadplace", "leadnum", "tilenum", "maplabel",
              "dcrow", "brand", "foothead", "mastcount", "tileplace", "label", "stat"}

# containers whose rects legitimately contain their children
CONTAINERS = {"tile", "brief", "leadblock", "briefcol", "chips", "stats", "map", "footer",
              "leadscene", "dateblock"}


def audit(report):
    problems = []
    boxes = report["boxes"]

    # 1. every element inside the 1024 canvas
    for b in boxes:
        if b["x"] < -0.5 or b["y"] < -0.5 or b["x"] + b["w"] > 1024.5 or b["y"] + b["h"] > 1024.5:
            problems.append("out of canvas: %s #%s at %.1f,%.1f %.1fx%.1f"
                            % (b["role"], b["num"], b["x"], b["y"], b["w"], b["h"]))

    # 2. no text box overflows its own box
    for w in report["warnings"]:
        if w.startswith("overflow"):
            problems.append("warn: " + w)

    # 3. nothing below 7.5 px
    for t in report["text"]:
        if t["fs"] < 7.5:
            problems.append("type too small: %s #%s %.2fpx" % (t["role"], t["num"], t["fs"]))

    # 4. exactly stories 1..40, once each
    nums = [int(b["num"]) for b in boxes if b["role"] in ("tile", "brief", "leadblock") and b["num"]]
    if sorted(nums) != list(range(1, 41)):
        problems.append("story numbers: %d entries, %d unique, missing %s"
                        % (len(nums), len(set(nums)),
                           sorted(set(range(1, 41)) - set(nums))))

    # 5. pins 1..15, well separated
    pins = {int(b["num"]): (b["x"] + b["w"] / 2, b["y"] + b["h"] / 2)
            for b in boxes if b["role"] == "pin"}
    if sorted(pins) != list(range(1, 16)):
        problems.append("pins: %s" % sorted(pins))
    ks = sorted(pins)
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            d = math.hypot(pins[ks[i]][0] - pins[ks[j]][0], pins[ks[i]][1] - pins[ks[j]][1])
            if d < 13:
                problems.append("pins %d/%d only %.1f px apart" % (ks[i], ks[j], d))

    # 6. no two leaf text rects collide (parents excluded)
    leaf = [b for b in boxes if b["role"] in LEAF_ROLES and b["w"] > 0 and b["h"] > 0
            and b["role"] not in CONTAINERS]
    for i in range(len(leaf)):
        for j in range(i + 1, len(leaf)):
            p, q = leaf[i], leaf[j]
            ox = min(p["x"] + p["w"], q["x"] + q["w"]) - max(p["x"], q["x"])
            oy = min(p["y"] + p["h"], q["y"] + q["h"]) - max(p["y"], q["y"])
            if ox > 1 and oy > 1:
                problems.append("text overlap: %s#%s / %s#%s (%.0fx%.0f)"
                                % (p["role"], p["num"], q["role"], q["num"], ox, oy))

    # 7. the giant date is present and dominant
    date = [b for b in boxes if b["role"] == "date"]
    if not date:
        problems.append("no giant date element")
    else:
        d = date[0]
        if d["h"] < 74:
            problems.append("giant date only %.1f px tall" % d["h"])
        for t in report["text"]:
            if t["role"] == "date" and t["fs"] < 74:
                problems.append("date font %.1f px, want >=74" % t["fs"])

    # 8. masthead count == region sum == story count
    counts, _ = compute_regions()
    if sum(counts.values()) != 40:
        problems.append("region counts sum to %d" % sum(counts.values()))

    # 9. hard band separation: stat band < briefs < map < footer
    def one(role):
        return [b for b in boxes if b["role"] == role]

    def bottom(role):
        return max((b["y"] + b["h"] for b in one(role)), default=-1)

    def top(role):
        return min((b["y"] for b in one(role)), default=1e9)

    pairs = [("stats", "briefhead"), ("stats", "brief"), ("brief", "map"),
             ("briefhead", "brief"), ("map", "footer")]
    for upper, lower in pairs:
        gap = top(lower) - bottom(upper)
        # map and footer are deliberately adjacent (no gutter, no overlap)
        min_gap = 0.0 if (upper, lower) == ("map", "footer") else 0.5
        if gap < min_gap:
            problems.append("band collision %s ends %.1f, %s starts %.1f (gap %.1f)"
                            % (upper, bottom(upper), lower, top(lower), gap))

    # 10. stat captions must stay inside the red band
    sb = one("stats")
    if sb:
        lo, hi = sb[0]["y"], sb[0]["y"] + sb[0]["h"]
        for t in report["text"]:
            if t["role"] == "stat" and (t["y"] + t["h"] > hi + 0.5 or t["y"] < lo - 0.5):
                problems.append("stat text outside band: y=%.1f..%.1f" % (t["y"], t["y"] + t["h"]))

    # 11. every painted text range inside the 6 px safe area
    for t in report["text"]:
        q = t.get("range")
        if not q:
            problems.append("no text range for %s" % t["role"])
            continue
        if q["x"] < 0 or q["y"] < 0 or q["x"] + q["w"] > 1018 or q["y"] + q["h"] > 1018:
            problems.append("text range outside safe area: %s L=%.1f T=%.1f R=%.1f B=%.1f"
                            % (t["role"], q["x"], q["y"], q["x"] + q["w"], q["y"] + q["h"]))

    # 12. the two date lines do not touch
    ranges = {t["role"]: t.get("range") for t in report["text"] if t["role"] in ("date", "date2")}
    if ranges.get("date") and ranges.get("date2"):
        gap = ranges["date2"]["y"] - (ranges["date"]["y"] + ranges["date"]["h"])
        if gap < 4:
            problems.append("date lines only %.1f px apart" % gap)

    # 13. every pictured tile 2..15 has its own numeral, inside the tile and
    #     clear of both the place line and any day-label badge
    tnums = report.get("tilenums", [])
    expected = {str(n): str(n) for n in range(2, 16)}
    got = {rec["num"]: rec for rec in tnums}
    if set(got) != set(expected):
        problems.append("tile numerals: %s" % sorted(got))
    for n in sorted(expected):
        rec = got.get(n)
        if not rec:
            problems.append("tile %s has no numeral" % n)
            continue
        if rec.get("text") != expected[n]:
            problems.append("tile %s numeral reads %r" % (n, rec.get("text")))
        if not rec.get("inside"):
            problems.append("tile %s numeral outside its tile box" % n)
        if rec.get("hitsPlace"):
            problems.append("tile %s numeral touches the place text" % n)
        if rec.get("hitsLabel"):
            problems.append("tile %s numeral touches the day label" % n)
        if not rec.get("placeOneLine"):
            problems.append("tile %s place text wraps" % n)

    # 14. land group inside the map strip, covering >=15% of its bounding box
    land = report.get("land")
    if not land:
        problems.append("no map land measurement")
    else:
        if not land.get("inside"):
            problems.append("land group outside map strip: %.1f,%.1f %.1fx%.1f"
                            % (land["x"], land["y"], land["w"], land["h"]))
        if land.get("frac", 0) < 0.15:
            problems.append("land bbox covers only %.1f%% of map strip" % (100 * land["frac"]))
        if land.get("fill", "").lower() != "#d5cdbd":
            problems.append("land fill is %r, want #d5cdbd" % land.get("fill"))

    # 15. every pin has >=1px clear space to each canvas edge
    for b in boxes:
        if b["role"] == "pin" and (b["x"] < 1 or b["y"] < 1 or
                                   b["x"] + b["w"] > 1023 or b["y"] + b["h"] > 1023):
            problems.append("pin #%s insufficient edge clearance: %.1f,%.1f %.1fx%.1f"
                            % (b["num"], b["x"], b["y"], b["w"], b["h"]))

    return problems


def main():
    write_page()
    data, rep = render(want_report=True)
    if not os.path.exists(ENTRY):
        print("render failed")
        return 1
    w, h, n = png_info(ENTRY)
    print("entry.png: %d bytes, IHDR %dx%d" % (n, w, h))
    m = re.search(r"REPORTJSON(.*?)ENDREPORT", rep, re.S)
    if not m:
        print("no report found")
        return 1
    report = json.loads(m.group(1))
    print("boxes: %d  text: %d  warnings: %d" % (len(report["boxes"]), len(report["text"]), len(report["warnings"])))
    problems = audit(report)
    print("problems: %d" % len(problems))
    for p in problems[:60]:
        print("  " + p)
    band_report()
    # 300 px downscale check: Chromium with the literal scale-factor flag.
    down = "/tmp/ledger/down300.png"
    render(screenshot=down, scale=0.2930, force_dsf=0.2930)
    dw, dh, dn = png_info(down)
    print("downscale 0.2930: IHDR %dx%d, %d bytes" % (dw, dh, dn))
    if (dw, dh) != (300, 300):
        print("DOWNSCALE WRONG SIZE")
        return 1
    if n > 1048576:
        print("TOO BIG")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
