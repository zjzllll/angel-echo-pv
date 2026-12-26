# -*- coding: utf-8 -*-
"""Curate public-domain / permissive CC stills and moving footage from Wikimedia Commons and NASA."""
import os, json, re, time, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed

from pathlib import Path
PROJ = str(Path(__file__).resolve().parents[1])
UA = {"User-Agent": "AngelEchoMV-Reliquary/1.0 (creative natural-history documentary study; local offline use)"}

def get_json(url, timeout=40, retries=3):
    for k in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            if k == retries-1:
                print("API fail", url[:120], e, flush=True)
                return None
            time.sleep(2+k*2)

def clean_html(s):
    return re.sub(r"<[^>]+>", "", str(s or "")).strip()

LICENSE_OK = ("public domain", "cc0", "cc by", "pd-", "attribution", "cc-by")

# (group_id, chapter_affinity, query, max_items)
STILL_QUERIES = [
    ("haeckel_radiolaria", "III", "Ernst Haeckel Radiolaria Kunstformen", 4),
    ("haeckel_medusae", "IV", "Ernst Haeckel Medusae Kunstformen", 4),
    ("haeckel_insect", "III", "Ernst Haeckel insect Kunstformen", 3),
    ("haeckel_fungi", "VIII", "Ernst Haeckel fungi Kunstformen", 3),
    ("diatoms", "III", "diatoms microscope slide arrangement", 4),
    ("foraminifera", "III", "foraminifera shells scanning electron", 3),
    ("hooke_micrographia", "III", "Robert Hooke Micrographia engraving", 3),
    ("insect_wing_macro", "III", "insect wing venation close up", 3),
    ("moth_drawer", "III", "moths pinned collection drawer", 3),
    ("butterfly_scale", "III", "butterfly wing scales microscope", 3),
    ("cicada_shell", "III", "cicada exuviae macro", 2),
    ("chrysalis", "VIII", "chrysalis butterfly hanging macro", 3),
    ("fern_xray", "III", "fern frond x-ray radiograph", 2),
    ("davinci_machine", "III", "Leonardo da Vinci flying machine drawing", 4),
    ("davinci_anatomy", "IX", "Leonardo da Vinci anatomical drawing skull", 3),
    ("microscope_brass", "V", "antique brass microscope museum", 3),
    ("astrolabe", "X", "astrolabe brass antique instrument", 3),
    ("orrery", "X", "orrery antique brass mechanism", 3),
    ("celestial_chart", "V", "celestial map constellation engraving Bode", 4),
    ("lunar_map", "V", "moon map engraving Hevelius", 3),
    ("alchemical_geom", "VII", "alchemy manuscript geometrical diagram", 3),
    ("manuscript_page", "VII", "medieval manuscript Latin parchment page", 3),
    ("geometric_woodcut", "II", "Renaissance geometry woodcut polyhedra", 3),
    ("cathedral_vault", "VII", "gothic cathedral rib vault interior dark", 3),
    ("rose_window", "II", "gothic stained glass rose window", 3),
    ("eclipse_1919", "V", "solar eclipse 1919 corona photograph", 3),
    ("solar_corona", "V", "solar eclipse corona totality", 3),
    ("lunar_craters", "V", "lunar crater surface Orbiter photograph", 3),
    ("ferrofluid", "VI", "ferrofluid spikes macro", 4),
    ("lichtenberg", "VI", "Lichtenberg figure discharge", 3),
    ("crystal_cross", "II", "calcite crystal polarized microscope", 3),
    ("petrified_wood", "III", "petrified wood polished cross section", 2),
    ("ammonite_section", "IV", "ammonite fossil cross section polished", 3),
    ("nautilus_section", "IV", "nautilus shell cross section chambers", 3),
    ("coral_skeleton", "IV", "coral skeleton macro texture", 3),
    ("spore_print", "VIII", "mushroom spore print", 3),
    ("lichen_macro", "VIII", "lichen macro crustose rock", 3),
    ("slime_mold", "VIII", "Physarum slime mold network", 3),
    ("mycelium_macro", "VIII", "fungal mycelium threads macro", 2),
    ("river_delta", "IX", "braided river delta aerial satellite", 3),
    ("star_trails", "IX", "star trails long exposure night sky", 3),
    ("salt_polygons", "XII", "salt flat polygon aerial", 3),
    ("basalt_columns", "XIII", "basalt columns rock geometry", 2),
    ("clock_gears", "X", "antique clock mechanism gears macro", 3),
    ("reliquary_glass", "II", "glass reliquary antique metalwork", 2),
]

VIDEO_QUERIES = [
    ("jellyfish_dark", "IV", "jellyfish aquarium dark", 3),
    ("ink_water", "IV", "ink in water macro", 3),
    ("slime_mold_video", "VIII", "slime mold time lapse", 2),
    ("mushroom_timelapse", "VIII", "mushroom growing time lapse", 2),
    ("mycelium_video", "VIII", "fungus growing time lapse", 2),
    ("murmuration", "IX", "starling murmuration flock", 2),
    ("storm_clouds", "V", "cumulonimbus storm clouds time lapse", 3),
    ("lightning_night", "IX", "lightning thunderstorm night slow motion", 2),
    ("aurora_video", "V", "aurora borealis time lapse sky", 2),
    ("lava_flow", "XIII", "lava flow glowing night", 2),
    ("ferrofluid_video", "VI", "ferrofluid magnetic", 2),
    ("water_ripple", "I", "water ripples dark surface", 2),
    ("candle_dark", "VII", "candle flame dark macro", 2),
    ("pendulum_video", "X", "pendulum wave physics", 2),
    ("observatory_dome", "V", "observatory telescope dome night", 2),
    ("microscope_organism", "III", "microscope microorganisms protozoa", 3),
    ("coral_polyps_video", "IV", "coral polyps feeding underwater", 2),
    ("smoke_black", "XIII", "smoke rising black background", 2),
    ("oil_bubbles", "IV", "oil droplets water abstract macro", 2),
]

def commons_search(kind, tag, chapter, query, limit):
    extra = "filetype:bitmap" if kind=="still" else "filetype:video"
    q = {
        "action": "query", "generator": "search",
        "gsrsearch": f"{query} {extra}", "gsrnamespace": 6, "gsrlimit": 15,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1920, "format": "json"
    }
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q)
    d = get_json(u)
    if not d or "query" not in d: return []
    pages = sorted(d["query"]["pages"].values(), key=lambda p: p.get("index",999))
    out = []
    for p in pages:
        title = p.get("title","")
        ii = (p.get("imageinfo") or [{}])[0]
        em = ii.get("extmetadata", {})
        lic = clean_html(em.get("LicenseShortName",{}).get("value",""))
        lic_url = em.get("LicenseUrl",{}).get("value","")
        if not any(x in lic.lower() for x in LICENSE_OK): continue
        if "nc" in lic.lower() or "nd" in lic.lower(): continue
        w = int(ii.get("width") or 0); h = int(ii.get("height") or 0)
        dur = float(ii.get("duration") or 0); size = int(ii.get("size") or 0)
        if kind == "still":
            if w < 1200 or h < 700: continue
            if title.lower().endswith(".svg"): continue
            url = ii.get("thumburl") or ii.get("url")
        else:
            if w < 1280 or h < 700 or dur < 4.5 or dur > 95 or size > 130_000_000: continue
            url = ii.get("url")
        out.append({
            "kind": kind, "tag": tag, "chapter": chapter, "query": query,
            "title": title, "url": url, "orig_url": ii.get("url"),
            "page": ii.get("descriptionurl",""), "width": w, "height": h,
            "duration": dur, "size": size,
            "license": lic, "license_url": lic_url,
            "artist": clean_html(em.get("Artist",{}).get("value",""))[:180],
            "credit": clean_html(em.get("Credit",{}).get("value",""))[:180],
            "source": "Wikimedia Commons"
        })
        if len(out) >= limit: break
    return out

selected_stills = []
for q in STILL_QUERIES:
    r = commons_search("still", *q)
    print("still query", q[0], len(r), flush=True)
    selected_stills.extend(r)
    time.sleep(0.25)

selected_videos = []
for q in VIDEO_QUERIES:
    r = commons_search("video", *q)
    print("video query", q[0], [(x['width'],x['height'],round(x['duration']),round(x['size']/1e6)) for x in r], flush=True)
    selected_videos.extend(r)
    time.sleep(0.25)

# NASA videos
NASA_QUERIES = [
    ("nasa_sun_corona", "V", "solar corona SDO"),
    ("nasa_solar_flare", "V", "solar flare close"),
    ("nasa_eclipse", "V", "solar eclipse corona"),
    ("nasa_iss_aurora", "V", "ISS aurora time lapse"),
    ("nasa_moon", "V", "moon phase orbit"),
    ("nasa_nebula", "IX", "nebula Hubble zoom"),
    ("nasa_starfield", "IX", "Milky Way starfield animation"),
    ("nasa_water_iss", "IV", "water sphere ISS microgravity"),
    ("nasa_lightning_iss", "IX", "ISS lightning thunderstorm"),
    ("nasa_jellyfish", "IV", "jellyfish microgravity"),
]
for tag, ch, q in NASA_QUERIES:
    u = "https://images-api.nasa.gov/search?" + urllib.parse.urlencode({"q":q, "media_type":"video", "page_size":6})
    d = get_json(u)
    cnt = 0
    if d:
        for it in d.get("collection",{}).get("items",[]):
            if cnt >= 2: break
            data = (it.get("data") or [{}])[0]
            href = it.get("href","").replace(" ", "%20")
            aj = get_json(href)
            if not aj: continue
            mp4s = [x for x in aj if isinstance(x,str) and x.endswith(".mp4") and "orig" not in x] or [x for x in aj if isinstance(x,str) and x.endswith(".mp4")]
            if not mp4s: continue
            mp4 = mp4s[0].replace(" ", "%20")
            selected_videos.append({
                "kind":"video", "tag":tag, "chapter":ch, "query":q,
                "title":data.get("title",tag), "nasa_id":data.get("nasa_id",""),
                "url":mp4, "orig_url":mp4, "page":mp4,
                "width":0,"height":0,"duration":0,"size":0,
                "license":"Public Domain (NASA)", "license_url":"https://www.nasa.gov/nasa-brand-center/images-and-media/",
                "artist":data.get("secondary_creator","NASA"), "credit":"NASA", "source":"NASA Image and Video Library"
            })
            cnt += 1
    print("nasa query", tag, cnt, flush=True)

os.makedirs(os.path.join(PROJ,"assets"),exist_ok=True)
manifest = os.path.join(PROJ,"assets","public_candidates.json")
json.dump({"stills":selected_stills, "videos":selected_videos}, open(manifest,"w",encoding="utf-8"), indent=2, ensure_ascii=False)
print(f"Selected {len(selected_stills)} stills and {len(selected_videos)} videos", flush=True)
