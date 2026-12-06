"""The 5 December 2026 edition, in reading order."""

MASTHEAD = "THE WORLD EDITION"
DATE = "SATURDAY, 5 DECEMBER 2026"
LEAD = ("China tunnel fire", "toll rises to 26")
LEAD_DECK = "A truck caught fire in Ningde, Fujian."
GAMBIA = ("The Gambia", "votes for", "president")
GAMBIA_DECK = ("Marble ballots.", "Barrow eyes term 3")
PAKISTAN = ("Pakistan concludes", "Reko Diq rescue")
UKRAINE = ("Russian strikes kill", "at least 12 in Ukraine")
DOHA = ("MI6 chief urges", "independent AI testing")
FOOTER = "WORLD BRIEFING  /  SATURDAY EDITION"

# Two lines followed by an illustration name, if the story is pictured.
# The first 18 briefs form the 23-story layout. The rest fill the stretch grid.
BRIEFS = (
    ("China's Tianwen-2", "collects asteroid samples", "sampler"),
    ("Germany: Mercedes", "deal keeps factories open", "factory"),
    ("Abu Dhabi: Hadjar", "claims first F1 pole", "race"),
    ("Venezuela: Stones hit", "Machado's convoy", None),
    ("Manila reports China", "coast guard close call", None),
    ("Aramco cuts Jan.", "oil prices for Asia", "oil"),
    ("NZ: Slips close SH6", "before 1 pm reopening", "road"),
    ("Europe: Seven earn", "Women's World Cup spots", "football"),
    ("Fiji region shaken", "by magnitude 6.4 quake", None),
    ("Somalia: MPs clash", "over election law", None),
    ("Saudi-led coalition", "responds to Houthi attacks", None),
    ("DR Congo: Allies urge", "halt to rebel push on Uvira", None),
    ("Perth contains", "Bertram-area bushfire", None),
    ("US probes possible", "friendly fire in F-16 crash", None),
    ("Sudan: Officials report", "35 dead in drone strikes", None),
    ("Brazil: Lula renews", "Mercosur trade warning", None),
    ("Cape Town: South Africa", "beat Spain 36-14 in sevens", None),
    ("Mexico City: 178 get", "permanent health jobs", None),
    ("Ukraine: Local truce", "for plant power line repairs", None),
    ("Qatar and World Bank", "sign co-financing pact", None),
    ("Syria awaits new Israeli", "govt for security deal", None),
    ("Chile's Niemann leads", "Australian Open by four", None),
    ("Nigeria: Rights group", "reports 72 dead in Plateau", None),
)

BASE_SCENES = frozenset(("sampler", "factory", "race"))
EXTRA_SCENES = frozenset(("oil", "road", "football"))
