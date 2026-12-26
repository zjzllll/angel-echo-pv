# -*- coding: utf-8 -*-
"""108 bespoke MOSS-Image prompts derived from design_tokens.json and chapter palettes."""
import json, os, random

from pathlib import Path
PROJ = str(Path(__file__).resolve().parents[1])
OUT_DIR = os.path.join(PROJ, "assets", "moss")
os.makedirs(OUT_DIR, exist_ok=True)

QUALITY = (
    "Museum-grade natural history documentary photography, analog 35mm film grain, exquisite micro-texture, "
    "sculptural chiaroscuro, deep velvety blacks, realistic materials, no fantasy glow trails, no sci-fi neon, "
    "no text, no letters, no numbers, no watermark, no logo, widescreen 40:17 cinematic composition."
)
PAL = {
    "void": "dominated by deep obsidian black (#050607) negative space",
    "bone": "aged bone ivory (#D8D2C4), charcoal black and cold ash silver",
    "verdigris": "oxidized copper verdigris (#4E7C7A) glints over carbon black and bone ivory",
    "amber": "warm specimen amber (#C67B3C) rim light against pitch-black negative space and bone highlights",
    "rust": "iron oxide ochre (#8B432B) and dark umber against matte black and aged bone",
    "cobalt": "a restrained trace of mineral cobalt ultramarine (#2447B8) pigment on monochrome black and bone",
    "sage": "subdued lichen sage green (#7E9478) with damp carbon black and pale bone mycelium",
    "violet": "a trace of smoky bruised violet-grey (#574A78) mineral pigment within dark bone and obsidian",
    "chalk": "high-key chalk white and bone porcelain balanced against sharp carbon-black crevices"
}
COMP = [
    "exactly centered subject isolated on a pure black archival background, generous dark margins",
    "extreme macro close-up filling the central frame, shallow depth of field, edges dissolving into darkness",
    "top-down museum specimen tray photograph with dark metal dividers and fine brass pins, symmetrical layout",
    "viewed through thick antique optical glass with slight refraction and dark circular vignette",
    "low-angle architectural wide shot, a tiny solitary object in a vast dark concrete vault, central perspective",
    "oblique side-lit still life on matte black slate, one dramatic grazing beam from upper left",
    "asymmetric close detail occupying only the left-center, right half almost pure black negative space",
    "symmetrical scientific diptych-like arrangement of two related specimens separated by narrow black space"
]

CH = [
    ("01_I", [
        ("a tiny rusted iron bell suspended by a single hair-fine wire inside a dark ventilation shaft, faint shaft of cold light", "bone", 4),
        ("an unlabeled glass specimen slide holding a tiny translucent insect wing fragment, dust motes in one narrow beam", "verdigris", 3),
        ("a blackened brass astrolabe ring resting at the bottom of dark still water, faint caustic hairlines", "amber", 2),
        ("charcoal-black volcanic glass lens with a single pinpoint of pale light refracted in its center", "bone", 0),
        ("a dark stone niche containing an empty porcelain oval form with two narrow vertical ventilation slits, abstract relic not a face", "rust", 4),
        ("a thin cross-section of meteorite showing metallic Widmanstatten crystalline lines on black velvet", "bone", 3),
    ]),
    ("02_II", [
        ("an antique pipe organ facade partially encased in pale mineral salt crystals in a dark stone chapel", "bone", 4),
        ("overlapping translucent moth wings pinned inside an oxidized copper ring reliquary", "verdigris", 0),
        ("a raw geode split open to reveal razor-thin calcite blades catching a narrow ember rim light", "amber", 5),
        ("extreme macro of microscopic scales on a dark butterfly wing arranged like metallic roof tiles, iridescent bronze edge", "amber", 1),
        ("a cracked porcelain sound horn wrapped in oxidized copper wire, suspended in pitch darkness", "rust", 5),
        ("black obsidian prism refracting a single thin white beam into faint verdigris and copper edges", "verdigris", 2),
        ("a petri dish of salt crystals grown into radial feather-like dendrites on dark agar, microscope photography", "bone", 3),
        ("weathered gothic rose window fragment from a collapsed chapel lying on dark ash, backlit from behind", "amber", 4),
        ("delicate brass tuning forks bound together with blackened thread, one tine slightly bent, macro", "bone", 7),
    ]),
    ("03_III", [
        ("a giant cicada exoskeleton split cleanly along its back revealing empty translucent interior, macro entomology plate", "amber", 0),
        ("cross-section of a dragonfly wing node showing branching capillary-like veins and tiny pigment cells", "verdigris", 1),
        ("translucent x-ray style photograph of overlapping fern fiddleheads and fine leaf venation on black film", "bone", 2),
        ("a drawer of pinned nocturnal moths with desaturated grey and bone wings, seen straight down, some wings broken", "bone", 2),
        ("dried sea urchin test skeleton with perfect geometric pore columns and brittle calcite spines, studio macro", "verdigris", 5),
        ("thin slice of petrified wood polished to reveal cells and iron-stained growth rings", "rust", 1),
        ("an insect compound eye under scanning electron microscope, hexagonal facets dusted with fine pollen, monochrome silver", "bone", 3),
        ("a single shed snakeskin stretched translucent over black glass, scale lattice catching cold verdigris light", "verdigris", 0),
        ("botanical cross-section of a seed capsule opening into five fibrous chambers, scientific engraving realism", "amber", 7),
    ]),
    ("04_IV", [
        ("a translucent deep-sea jellyfish with fine vermilion-brown gonad filaments suspended in pitch-black water", "abyss" if "abyss" in PAL else "verdigris", 1),
        ("dense black ink blooming underwater and forming delicate turbulent tendrils around a pale jellyfish bell", "verdigris", 0),
        ("bioluminescent dinoflagellates sparkling faintly along the edge of dark breaking waves at night, long exposure", "verdigris", 4),
        ("extreme macro of coral polyps opening like tiny translucent mouths on dark reef skeleton", "bone", 1),
        ("a glass ampoule containing dark seawater and suspended marine snow, photographed in a dark laboratory", "verdigris", 3),
        ("nautilus shell cut precisely in half showing mother-of-pearl chambers fading from bone to dark silver", "bone", 0),
        ("thin-film interference on a soap bubble membrane with oil-slick verdigris, bronze and slate sheen over black", "verdigris", 1),
        ("skeletal deep-sea glass sponge lattice (Euplectella) glowing faintly with internal light against abyssal black", "verdigris", 4),
        ("rippling water caustics projected onto a submerged carved limestone relief in a dark flooded crypt", "bone", 4),
    ]),
    ("05_V", [
        ("total solar eclipse at maximum, pearly bone-white corona streamers against ink-black sky, long-focal astronomical photograph", "bone", 0),
        ("antique refracting telescope objective lens covered in fine dust and oxidation, reflecting a crescent of pale light", "amber", 3),
        ("surface of a lunar meteorite or high-detail lunar terminator photograph showing deep crater shadows", "bone", 1),
        ("an antique brass heliometer and overlapping optical glass plates in a dark Victorian observatory", "amber", 4),
        ("sunspots and chromospheric filaments on the solar disk photographed through a narrowband filter, monochrome graphite texture", "amber", 2),
        ("a hand-drawn nineteenth-century celestial chart on darkened bone paper with ecliptic circles and star positions, no legible words", "bone", 2),
        ("a dark stone sundial gnomon casting an impossibly long thin shadow across cracked slate", "cobalt", 5),
        ("occultation of a bright star behind the dark limb of the moon, pinpoint flare and black lunar horizon", "cobalt", 0),
        ("stack of glass astronomical dry plates with silver emulsion scratches and faint star tracks on a light table in darkness", "bone", 6),
        ("a giant Fresnel lighthouse lens segment with concentric stepped glass rings catching copper light in darkness", "cobalt", 1),
    ]),
    ("06_VI", [
        ("ferrofluid spikes arranged in hexagonal magnetic fields, glossy black liquid metal with bone-white specular edges", "bone", 0),
        ("crushed black-and-white photographic negatives partially melted into silver emulsion blisters", "cobalt", 1),
        ("a shattered cathode-ray oscilloscope glass screen with fine concentric cracks and phosphor dust, dark room", "verdigris", 1),
        ("extreme macro of etched copper circuit traces being overgrown by black mineral crystals and verdigris corrosion", "cobalt", 2),
        ("a high-contrast cyanotype photogram of fern and mechanical spring overlapping, Prussian cobalt blue and bone white paper grain", "cobalt", 2),
        ("silver gelatin print with dark chemical developer stains blooming like black flowers from the center", "bone", 0),
        ("a glass plate negative of a cathedral interior fractured into sharp triangular shards held together by wire", "cobalt", 3),
        ("ferromagnetic sand grains self-organizing into labyrinthine ridges around a hidden magnet under black paper", "amber", 2),
        ("charred paper edges curled into thin carbon ash flakes, negative space of pure black between delicate burned lace", "bone", 1),
        ("prismatic dispersion through a chipped lead crystal prism onto dark frosted glass, cold white core with cobalt and copper fringes", "cobalt", 5),
    ]),
    ("07_VII", [
        ("an enormous subterranean stone cistern with black water reflecting a single distant candle flame, deep architectural darkness", "rust", 4),
        ("ancient oxidized bronze temple bell with verdigris patina hanging in complete darkness, lit only by a narrow grazing beam", "amber", 0),
        ("thick black volcanic sand and iron filings layered in slow horizontal sediment ripples", "rust", 2),
        ("a smooth polished obsidian mirror lying flat in darkness with a faint circle of dust on its surface", "bone", 3),
        ("carved stone crypt ribs descending into blackness, no light at the far end, minimal chiaroscuro", "bone", 4),
        ("heavy lead mineral ore sample with dull metallic crystals and dark oxide crust, museum macro", "amber", 5),
        ("a narrow vertical shaft of warm amber light cutting through dense underground mist above black water", "amber", 4),
    ]),
    ("08_VIII", [
        ("delicate translucent fungal mycelium threads spreading across dark wet bark like an endless microscopic railway map", "sage", 1),
        ("slime mold Physarum polycephalum network forming branching yellow-ochre veins across a dark moist petri dish", "amber", 2),
        ("bioluminescent ghost mushrooms with pale bone gills growing from a rotten log in pitch-dark forest mist", "sage", 4),
        ("macro of lichen rosettes and pale grey-green crusts colonizing an antique brass astronomical dial", "sage", 3),
        ("spore print of a mushroom in radial cream and olive-brown powder on matte black paper, exact natural pattern", "bone", 0),
        ("fern fiddleheads unfurling through damp black volcanic ash, tiny water droplets on curled fronds", "sage", 4),
        ("cross-section of a puffball fungus filled with dark olive-brown spore mass and pale fibrous chambers", "sage", 1),
        ("pale mycelium colonizing the pages of a darkened antique book until paper and fungus are indistinguishable", "sage", 5),
    ]),
    ("09_IX", [
        ("bioluminescent neurons with branching dendrites and tiny pale synaptic boutons suspended over deep teal-black darkness, scientific imaging", "verdigris", 0),
        ("aerial top-down photograph of a braided glacial river delta forming organic branching veins in black volcanic sand", "bone", 2),
        ("brain coral skeleton with labyrinthine gyri and sulci catching faint warm side light in a dark cabinet", "rust", 1),
        ("long-exposure star trails reflected in a perfectly still black high-altitude lake surrounded by dark rock silhouettes", "verdigris", 4),
        ("high-voltage Lichtenberg fractal discharge patterns burned into dark acrylic glass, bone-white branching filaments", "bone", 3),
        ("murmuration of thousands of starlings forming an organic cellular shape against a dark slate overcast sky, distant black silhouettes", "bone", 4),
        ("two overlapping microphotographs of neural tissue and leaf venation printed on translucent emulsion layers", "sage", 3),
        ("a glass jar of dark hydrogel threaded by pale root-like filaments reaching toward a tiny overhead light", "sage", 3),
    ]),
    ("10_X", [
        ("an antique brass grand orrery with nested concentric planetary rings and tiny ivory spheres in a pitch-black hall", "amber", 0),
        ("precision clockwork mechanism made of oxidized copper gears and ruby-less jeweled bearings, macro engineering plate", "rust", 3),
        ("array of twenty iron pendulums of different lengths hanging in phase wave patterns in a dark concrete gallery", "bone", 4),
        ("brass gyroscope rings spinning with motion blur around a perfectly still matte black sphere", "amber", 0),
        ("meteoritic iron sphere suspended inside three intersecting stone astrolabe rings in a dark stone observatory", "bone", 2),
        ("a Foucault pendulum bob cutting through a ring of fine sand, tracing geometric overlap patterns on black slate", "amber", 2),
        ("antique brass microscope rack-and-pinion gears, screws and engraved vernier arcs arranged on dark felt, no readable markings", "bone", 2),
        ("a kinetic sculpture of fine steel wires forming a moire interference volume suspended in darkness", "verdigris", 4),
    ]),
    ("11_XI", [
        ("cracked dry clay earth recombining into smooth grey clay along razor-thin geometric seams, surreal documentary realism", "rust", 1),
        ("shards of blue-grey cathedral stained glass suspended mid-air and fusing back into a luminous circular aperture", "violet", 4),
        ("petals of a pale withered flower crystallizing into sharp translucent quartz edges, macro studio still life", "violet", 0),
        ("black magnetic tape ribbon spilling from a broken reel and forming an intricate nested spiral across dark paper", "bone", 2),
        ("melting clockwork gears and fossil ammonites fused together into one corroded metamorphic mineral block", "rust", 5),
        ("inverted silver-nitrate botanical photogram where leaves appear luminous bone-white and background pure carbon black", "bone", 2),
        ("a glass jar of layered pigments and rust particles swirling in reverse-looking helical plumes", "violet", 5),
        ("a palimpsest of faded botanical drawings, geometric circles and scratched corrections on darkened parchment, abstract markings only", "violet", 2),
    ]),
    ("12_XII", [
        ("a monolithic slab of white chalk split open by a single razor-thin black fault line, stark museum studio light", "chalk", 0),
        ("shattered bone-white porcelain plates suspended in zero gravity with pitch-black void between every fragment", "chalk", 3),
        ("dense cumulus clouds lit from above to extreme chalk-white brightness with deep carbon-grey undersides, dramatic aerial view", "chalk", 4),
        ("white salt flat crust patterns cracked into polygonal networks under harsh overhead light, abstract aerial photograph", "chalk", 2),
        ("a hollow limestone sarcophagus filled with blinding white light leaking through hairline cracks into a dark chamber", "chalk", 4),
        ("bleached coral branches arranged like white marble lightning over pure matte black velvet", "chalk", 0),
    ]),
    ("13_XIII_CODA", [
        ("a field of fine grey ash settled over broken black glass prisms, a few glowing amber embers almost extinguished", "rust", 2),
        ("cracked frosted glass orb lying in grey volcanic ash, one small crescent of cold light inside", "bone", 0),
        ("dissolving silver gelatin photograph where half the emulsion has lifted away in pale smoke-like veils", "bone", 1),
        ("a dried moth wing crumbling into tiny grey scales on black archival paper, extreme macro", "rust", 1),
        ("bare winter tree branches in heavy fog reduced to faint graphite lines on a dark grey sky", "bone", 4),
        ("a thin ring of smoke suspended perfectly still in a completely black room, barely visible bone-grey edge", "bone", 0),
        ("a single drop of mercury on dark slate surrounded by tiny receding droplets, minimalist still life", "bone", 3),
        ("dust settling inside an abandoned museum vitrine illuminated by the last narrow beam of twilight", "amber", 4),
        ("concentric ripples on pitch-black water expanding outward and flattening into glassy darkness", "bone", 4),
        ("a nearly extinguished pinhole of warm light seen through frosted dark glass, vast black surround", "amber", 0),
    ]),
]

jobs = []
seed_rng = random.Random(19095)
for ch_tag, items in CH:
    for i, (subj, pkey, ci) in enumerate(items):
        p = f"{subj}, {PAL[pkey]}, {COMP[ci % len(COMP)]}. {QUALITY}"
        seed = 900000 + len(jobs)*131 + seed_rng.randint(1, 999)
        jobs.append({
            "id": f"{ch_tag}_{i+1:02d}",
            "chapter_tag": ch_tag,
            "palette_key": pkey,
            "composition_index": ci % len(COMP),
            "prompt": p,
            "negative": "nsfw, worst quality, bad anatomy, watermark, jpeg artifact, text, letters, numbers, logo, signature, neon cyberpunk, oversaturated colors, cartoon, anime, fantasy human angel with feathered wings",
            "w": 1344, "h": 560, "steps": 20, "cfg": 2.5, "seed": seed,
            "filename_prefix": f"ae_mv_moss/{ch_tag}_{i+1:02d}",
            "out": os.path.join(OUT_DIR, f"{ch_tag}_{i+1:02d}.png")
        })

manifest = os.path.join(PROJ, "comfy", "moss_jobs.json")
os.makedirs(os.path.dirname(manifest), exist_ok=True)
json.dump(jobs, open(manifest, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print("Wrote", len(jobs), "MOSS jobs to", manifest)
