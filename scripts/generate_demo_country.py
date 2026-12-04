"""Génère le jeu de données de démonstration : la République démocratique de Drissu, un pays fictif.

Tout est inventé (silhouette, découpage, noms, stations, entreprises) afin que le dépôt puisse
être publié sans aucune contrainte juridique. La silhouette s'inspire librement de la RDC
(couloir vers l'océan, appendice au sud-est) et de la France (corps hexagonal), sans reprendre
aucune frontière réelle. Le pays est placé dans une zone d'océan vide de l'Atlantique Sud :
les coordonnées sont de vraies coordonnées WGS 84 mais ne tombent sur aucune terre émergée.

La génération est déterministe (graine fixe) : relancer le script produit les mêmes fichiers.

Usage :
    uv run --group data python scripts/generate_demo_country.py
"""

from __future__ import annotations

import json
import math
import random
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import MultiPoint, MultiPolygon, Point, Polygon, mapping
from shapely.ops import unary_union

SEED = 20241212  # date du premier commit du projet d'origine
ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "demo"
PREVIEW = ROOT / "docs" / "carte-drissu.svg"
PRECISION = 5

COUNTRY_NAME = "République démocratique de Drissu"
CAPITAL_NAME = "Bala-Ville"

# --- Silhouette -------------------------------------------------------------------------------
# (longitude, latitude), sens horaire, à partir de la pointe du couloir maritime.
OUTLINE = [
    (-22.6, -22.7),
    (-19.7, -22.0),
    (-18.7, -19.6),
    (-15.8, -18.1),
    (-12.6, -18.5),
    (-9.9, -20.3),
    (-8.8, -23.2),
    (-9.6, -26.4),
    (-11.1, -27.5),
    (-10.3, -29.6),
    (-11.6, -30.7),
    (-13.1, -29.9),
    (-14.3, -28.3),
    (-17.0, -28.7),
    (-19.8, -26.2),
    (-19.6, -23.9),
    (-22.6, -23.5),
]

# --- Noms -------------------------------------------------------------------------------------
PROVINCES = [
    # (nom, graine fixe éventuelle) : les graines fixes ancrent les provinces caractéristiques.
    ("Ngoyère-Maritime", (-21.2, -23.1)),
    ("Monts-Kabrelle", (-11.4, -29.4)),
    ("Équatelle", (-14.6, -23.6)),
    ("Haute-Lukasse", None),
    ("Basse-Lukasse", None),
    ("Mbandorie", None),
    ("Kivellois", None),
    ("Lomarais", None),
    ("Sankelune", None),
    ("Tshimbarelle", None),
    ("Kalavienne", None),
    ("Ilumbrie", None),
]

STEMS = [
    "ka",
    "ki",
    "ko",
    "lu",
    "lo",
    "ma",
    "mba",
    "mbo",
    "nga",
    "ngo",
    "nyi",
    "sa",
    "se",
    "shi",
    "ta",
    "tshi",
    "bu",
    "ba",
    "mwa",
    "ya",
    "ke",
    "di",
    "du",
    "le",
    "ri",
    "va",
    "zo",
    "fu",
]
SUFFIXES = [
    "elle",
    "ville",
    "ac",
    "ière",
    "ois",
    "ange",
    "ance",
    "eaux",
    "ay",
    "ine",
    "once",
    "ard",
]
PREFIXES = ["Saint-", "Val-", "Mont-", "Bois-", "Port-", "Haut-", "Pont-", "Rive-"]

# Fragments de toponymes réels à éviter, par précaution.
FORBIDDEN = [
    "kinshasa",
    "kisangani",
    "lubumbashi",
    "bukavu",
    "goma",
    "matadi",
    "boma",
    "kananga",
    "mbandaka",
    "kikwit",
    "likasi",
    "kolwezi",
    "tshikapa",
    "uvira",
    "butembo",
    "bunia",
    "isiro",
    "kindu",
    "gemena",
    "lusaka",
    "kigali",
    "bujumbura",
    "kampala",
    "luanda",
    "brazza",
    "kasai",
    "katanga",
    "kivu",
    "ituri",
    "kwilu",
    "kwango",
    "maniema",
    "sankuru",
    "lomami",
    "lualaba",
    "tanganyika",
    "mongala",
    "tshopo",
    "tshuapa",
    "ubangi",
    "uele",
    "paris",
    "lyon",
    "marseille",
    "nice",
    "lille",
    "nantes",
    "bordeaux",
    "toulouse",
    "congo",
    "zaire",
    "france",
]

STREETS = [
    "avenue des Manguiers",
    "boulevard du Fleuve",
    "rue des Palmiers",
    "avenue de l'Indépendance",
    "route de la Corniche",
    "rue du Marché",
    "avenue des Baobabs",
    "boulevard de l'Équateur",
    "rue des Pêcheurs",
    "avenue des Collines",
    "route nationale 2",
    "route nationale 7",
]

STATION_TYPES = ["Station-service", "Dépôt", "Détaillant"]
STATES = ["Opérationnelle"] * 7 + ["En travaux", "Fermée temporairement"]
COMPANIES = [  # (raison sociale, enseigne)
    ("PétroDrissu SA", "PétroDrissu"),
    ("Bala Énergies SARL", "Bala Énergies"),
    ("Lukasse Carburants SA", "Lukasse Carburants"),
    ("Société équatelloise des carburants", "SEC"),
    ("Ngoyère Gaz SARL", "NgoGaz"),
    ("Mbandorie Distribution", "MbaDis"),
    ("Coopérative kivelloise des détaillants", "CoopKiv"),
    ("Sankelune Lubrifiants", "Sankel"),
]
NAME_PATTERNS = {
    "Station-service": "{brand} {place}",
    "Dépôt": "Dépôt {brand} de {place}",
    "Détaillant": "Point de vente {brand} {place}",
}
PRODUCTS = ["Essence", "Gasoil", "Pétrole lampant", "GPL", "Jet A-1", "Lubrifiants"]
SERVICES = ["Boutique", "Lavage", "Gonflage", "Restauration", "Atelier", "Paiement mobile"]
SOURCES = ["Raffinerie de Port-Ngoyère", "Terminal pétrolier de Valmer", "Importation maritime"]


# --- Outils géométriques ----------------------------------------------------------------------
def roughen(points: list[tuple[float, float]], rng: random.Random, iterations: int = 4):
    """Déplacement de points médians : donne un trait de côte naturel."""
    pts = points
    for i in range(iterations):
        amplitude = 0.16 / (1.6**i)
        new: list[tuple[float, float]] = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1], strict=True):
            dx, dy = x2 - x1, y2 - y1
            length = math.hypot(dx, dy)
            offset = rng.uniform(-amplitude, amplitude) * length
            mx, my = (x1 + x2) / 2 - dy / length * offset, (y1 + y2) / 2 + dx / length * offset
            new += [(x1, y1), (mx, my)]
        pts = new
    return pts


def random_points_in(poly, count: int, rng: random.Random) -> list[Point]:
    minx, miny, maxx, maxy = poly.bounds
    points: list[Point] = []
    while len(points) < count:
        p = Point(rng.uniform(minx, maxx), rng.uniform(miny, maxy))
        if poly.contains(p):
            points.append(p)
    return points


def as_multipolygon(geom) -> MultiPolygon:
    if isinstance(geom, Polygon):
        return MultiPolygon([geom])
    if isinstance(geom, MultiPolygon):
        return geom
    polys = [g for g in getattr(geom, "geoms", []) if isinstance(g, Polygon)]
    return MultiPolygon(polys)


def anchor_point(geom) -> Point:
    """Centroïde s'il tombe dans la géométrie, sinon un point garanti à l'intérieur."""
    c = geom.centroid
    return c if geom.contains(c) else geom.representative_point()


def subdivide(poly, seeds: list[Point], fixed: set[int], lloyd: int = 4) -> list[MultiPolygon]:
    """Découpe `poly` en cellules de Voronoï (relaxation de Lloyd), une par graine."""
    seeds = list(seeds)
    cells: list = []
    for iteration in range(lloyd + 1):
        diagram = shapely.voronoi_polygons(MultiPoint(seeds), extend_to=poly.envelope.buffer(10))
        cells = []
        for seed in seeds:
            cell = next(c for c in diagram.geoms if c.covers(seed))
            cells.append(cell.intersection(poly))
        if iteration < lloyd:
            seeds = [
                s if i in fixed or cells[i].is_empty else anchor_point(cells[i])
                for i, s in enumerate(seeds)
            ]
    return [as_multipolygon(cleanup(c)) for c in cells]


def cleanup(geom):
    """Retire les éclats minuscules produits par le découpage."""
    parts = list(getattr(geom, "geoms", [geom]))
    parts = [p for p in parts if isinstance(p, Polygon)]
    biggest = max(p.area for p in parts)
    kept = [p for p in parts if p.area >= biggest * 0.02]
    return unary_union(kept)


def round_geom(geom):
    return shapely.set_precision(geom, 10**-PRECISION)


class NoiseField:
    """Champ de déplacement lisse : déforme les frontières de façon cohérente entre voisins."""

    def __init__(self, rng: random.Random, waves: int = 5):
        self.waves = [
            (rng.uniform(1.2, 4.5), rng.uniform(0, math.tau), rng.uniform(0, math.tau))
            for _ in range(waves * 2)
        ]

    def displacement(self, x, y):
        half = len(self.waves) // 2

        def wave(f, a, p):
            return np.sin(f * (x * math.cos(a) + y * math.sin(a)) + p)

        dx = sum(wave(*w) for w in self.waves[:half])
        dy = sum(wave(*w) for w in self.waves[half:])
        return dx / half, dy / half


def warp(geom, frozen, field: NoiseField, amplitude: float) -> MultiPolygon:
    """Densifie puis déplace les sommets intérieurs.

    Le déplacement s'atténue à l'approche de `frozen` (frontière du parent) et s'annule dessus :
    les limites héritées restent intactes et aucune frontière ne peut franchir la côte.
    """
    import numpy as np

    dense = shapely.segmentize(geom, 0.06)
    coords = shapely.get_coordinates(dense)
    distance = shapely.distance(shapely.points(coords), frozen)
    taper = np.clip(distance / (amplitude * 2.5), 0.0, 1.0)
    dx, dy = field.displacement(coords[:, 0], coords[:, 1])
    moved = coords + amplitude * np.column_stack([dx, dy]) * taper[:, None]
    warped = shapely.set_coordinates(shapely.from_wkb(dense.wkb), moved)
    warped = shapely.set_precision(warped, 10**-PRECISION, mode="pointwise")
    return as_multipolygon(cleanup(shapely.make_valid(warped)))


# --- Noms -------------------------------------------------------------------------------------
def ascii_lower(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def make_name(rng: random.Random, used: set[str]) -> str:
    while True:
        # Un nom sans suffixe français garde trois syllabes : les noms courts risquent davantage
        # de coïncider avec un mot ou un lieu réel.
        if rng.random() < 0.6:
            stem = "".join(rng.choice(STEMS) for _ in range(rng.choice([2, 2, 3])))
            suffix = rng.choice(SUFFIXES)
            if stem[-1] in "aeiou" and suffix[0] in "aeiouéè":
                stem = stem[:-1]
            name = stem + suffix
        else:
            name = "".join(rng.choice(STEMS) for _ in range(3))
        name = name.capitalize()
        if rng.random() < 0.18:
            name = rng.choice(PREFIXES) + name
        key = ascii_lower(name)
        if key in used or any(bad in key for bad in FORBIDDEN) or len(key) < 5:
            continue
        used.add(key)
        return name


# --- Modèle de sortie -------------------------------------------------------------------------
@dataclass
class Area:
    code: str
    name: str
    geometry: MultiPolygon
    parent: str | None = None
    extra: dict = field(default_factory=dict)

    def feature(self) -> dict:
        center = anchor_point(self.geometry)
        props = {
            "code": self.code,
            "name": self.name,
            "parent_code": self.parent,
            "centroid": [round(center.x, PRECISION), round(center.y, PRECISION)],
            **self.extra,
        }
        return {"type": "Feature", "properties": props, "geometry": mapping(self.geometry)}


def write_geojson(path: Path, features: list[dict]) -> None:
    payload = {"type": "FeatureCollection", "features": features}
    path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")


# --- Génération -------------------------------------------------------------------------------
def build_country(rng: random.Random):
    outline = Polygon(roughen(OUTLINE, rng)).buffer(0)
    return round_geom(outline)


def build_provinces(country, rng: random.Random) -> list[Area]:
    seeds: list[Point] = []
    fixed: set[int] = set()
    for i, (_, anchor) in enumerate(PROVINCES):
        if anchor:
            seeds.append(Point(anchor))
            fixed.add(i)
    free = [n for n, a in PROVINCES if not a]
    candidates = random_points_in(country, len(free) * 6, rng)
    # Graines libres bien réparties : on garde les plus éloignées des graines existantes.
    for _ in free:
        best = max(candidates, key=lambda p: min(p.distance(s) for s in seeds))
        seeds.append(best)
        candidates.remove(best)
    cells = subdivide(country, seeds, fixed)
    field = NoiseField(rng)
    cells = [warp(round_geom(c), country.boundary, field, 0.22) for c in cells]

    names = [n for n, a in PROVINCES if a] + free
    return [
        Area(code=f"P{i + 1:02d}", name=name, geometry=cell)
        for i, (name, cell) in enumerate(zip(names, cells, strict=True))
    ]


def build_children(
    parents: list[Area], prefix: str, sizes: tuple[int, int], amplitude: float, rng, used
):
    children: list[Area] = []
    field = NoiseField(rng)
    for parent in parents:
        geom = parent.geometry
        count = rng.randint(*sizes)
        seeds = random_points_in(geom, count, rng)
        cells = subdivide(geom, seeds, fixed=set(), lloyd=3)
        for j, cell in enumerate(cells, start=1):
            if cell.is_empty:
                continue
            children.append(
                Area(
                    code=f"{parent.code}-{prefix}{j:02d}",
                    name=make_name(rng, used),
                    geometry=warp(round_geom(cell), geom.boundary, field, amplitude),
                    parent=parent.code,
                )
            )
    return children


def build_stations(sectors: list[Area], capital: Point, rng: random.Random) -> list[dict]:
    stations: list[dict] = []
    weights = [s.geometry.area for s in sectors]
    picks = rng.choices(sectors, weights=weights, k=42)
    capital_sector = next(s for s in sectors if s.geometry.contains(capital))
    picks += [capital_sector] * 6  # la capitale concentre davantage de points de vente

    for i, sector in enumerate(picks, start=1):
        if sector is capital_sector:
            zone = capital.buffer(0.25).intersection(sector.geometry)
            point = random_points_in(zone, 1, rng)[0]
        else:
            point = random_points_in(sector.geometry, 1, rng)[0]
        kind = rng.choices(STATION_TYPES, weights=[6, 1.5, 2.5])[0]
        company, brand = rng.choice(COMPANIES)
        opening = rng.choice(["06:00", "06:30", "07:00", "00:00"])
        closing = rng.choice(["19:00", "20:00", "21:00", "22:00"])
        if opening == "00:00":
            closing = "23:59"
        stations.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [round(point.x, PRECISION), round(point.y, PRECISION)],
                },
                "properties": {
                    "code": f"ST{i:03d}",
                    "name": NAME_PATTERNS[kind].format(brand=brand, place=sector.name),
                    "type": kind,
                    "operator": company,
                    "address": f"{rng.randint(1, 250)}, {rng.choice(STREETS)}, {sector.name}",
                    "sector_code": sector.code,
                    "status": rng.choice(STATES),
                    "storage_capacity_m3": (
                        rng.choice([500, 1000, 2500, 5000])
                        if kind == "Dépôt"
                        else rng.choice([20, 30, 45, 60, 90])
                    ),
                    "opening_time": opening,
                    "closing_time": closing,
                    "products": sorted(rng.sample(PRODUCTS, rng.randint(2, 4))),
                    "services": sorted(rng.sample(SERVICES, rng.randint(0, 3))),
                    "sources": sorted(rng.sample(SOURCES, rng.randint(1, 2))),
                },
            }
        )
    return stations


# --- Aperçu SVG -------------------------------------------------------------------------------
def render_svg(country, provinces, territories, stations, capital, path: Path) -> None:
    minx, miny, maxx, maxy = country.bounds
    pad = 0.6
    minx, miny, maxx, maxy = minx - pad, miny - pad, maxx + pad, maxy + pad
    kx = math.cos(math.radians((miny + maxy) / 2))
    width = 960
    scale = width / ((maxx - minx) * kx)
    height = int((maxy - miny) * scale)

    def xy(x, y):
        return f"{(x - minx) * kx * scale:.1f},{(maxy - y) * scale:.1f}"

    def path_d(geom):
        d = []
        for poly in getattr(geom, "geoms", [geom]):
            for ring in [poly.exterior, *poly.interiors]:
                d.append("M" + " L".join(xy(x, y) for x, y in ring.coords) + " Z")
        return " ".join(d)

    colors = ["#cfe8ef", "#d8eedd", "#f4e9cf", "#e6dcf2", "#f6dcd5", "#dbe7f6"]
    marker = {"Station-service": "#0E6E8C", "Dépôt": "#7C3AED", "Détaillant": "#F2A900"}
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'font-family="Inter, Helvetica, Arial, sans-serif">',
        f'<rect width="{width}" height="{height}" fill="#eaf4f8"/>',
    ]
    # Coloration gloutonne : deux provinces voisines n'ont jamais la même teinte.
    palette: dict[str, str] = {}
    for p in provinces:
        taken = {
            palette[q.code]
            for q in provinces
            if q.code in palette and p.geometry.buffer(1e-4).intersects(q.geometry)
        }
        palette[p.code] = next(c for c in colors if c not in taken)
    for p in provinces:
        out.append(f'<path d="{path_d(p.geometry)}" fill="{palette[p.code]}"/>')
    for t in territories:
        out.append(
            f'<path d="{path_d(t.geometry)}" fill="none" stroke="#7f9aa6" stroke-width="0.6"/>'
        )
    for p in provinces:
        out.append(
            f'<path d="{path_d(p.geometry)}" fill="none" stroke="#0B2A3C" stroke-width="1.6"/>'
        )
    out.append(f'<path d="{path_d(country)}" fill="none" stroke="#0B2A3C" stroke-width="2.4"/>')
    for s in stations:
        x, y = s["geometry"]["coordinates"]
        cx, cy = xy(x, y).split(",")
        color = marker[s["properties"]["type"]]
        out.append(
            f'<circle cx="{cx}" cy="{cy}" r="4" fill="{color}" stroke="#fff" stroke-width="1.2"/>'
        )
    for p in provinces:
        c = anchor_point(p.geometry)
        cx, cy = xy(c.x, c.y).split(",")
        out.append(
            f'<text x="{cx}" y="{cy}" text-anchor="middle" font-size="13" font-weight="600" '
            f'fill="#0B2A3C" stroke="#ffffff" stroke-width="3" paint-order="stroke">'
            f"{p.name}</text>"
        )
    cx, cy = xy(capital.x, capital.y).split(",")
    out += [
        f'<circle cx="{cx}" cy="{cy}" r="7" fill="#C2410C" stroke="#fff" stroke-width="2"/>',
        f'<text x="{float(cx) + 10}" y="{float(cy) + 20}" font-size="12" font-style="italic" '
        f'fill="#7c2d12" stroke="#fff" stroke-width="3" paint-order="stroke">'
        f"★ {CAPITAL_NAME}</text>",
        f'<text x="20" y="34" font-size="22" font-weight="700" fill="#0B2A3C">'
        f"{COUNTRY_NAME}</text>",
        '<text x="20" y="56" font-size="12" fill="#3f5f6b">Pays fictif · données de démonstration'
        "</text>",
    ]
    legend_y = height - 80
    for i, (label, color) in enumerate(marker.items()):
        y = legend_y + i * 20
        out += [
            f'<circle cx="28" cy="{y}" r="5" fill="{color}" stroke="#fff" stroke-width="1.2"/>',
            f'<text x="40" y="{y + 4}" font-size="12" fill="#0B2A3C">{label}</text>',
        ]
    out.append("</svg>")
    path.write_text("\n".join(out) + "\n")


def main() -> None:
    rng = random.Random(SEED)  # noqa: S311 - reproductibilité, pas de cryptographie
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)

    country = build_country(rng)
    provinces = build_provinces(country, rng)

    used = {ascii_lower(n) for n, _ in PROVINCES} | {ascii_lower(CAPITAL_NAME)}
    territories = build_children(provinces, "T", (3, 5), 0.09, rng, used)
    sectors = build_children(territories, "S", (3, 4), 0.04, rng, used)

    capital_province = next(p for p in provinces if p.name == "Équatelle")
    center = anchor_point(capital_province.geometry)
    capital = Point(center.x + 0.7, center.y - 0.6)  # à l'écart de l'étiquette de la province
    if not capital_province.geometry.contains(capital):
        capital = center
    capital_province.extra["capital"] = CAPITAL_NAME
    stations = build_stations(sectors, capital, rng)

    country_area = Area(
        code="DRS",
        name=COUNTRY_NAME,
        geometry=as_multipolygon(country),
        extra={
            "capital": CAPITAL_NAME,
            "capital_point": [round(capital.x, PRECISION), round(capital.y, PRECISION)],
        },
    )
    write_geojson(OUT_DIR / "country.geojson", [country_area.feature()])
    write_geojson(OUT_DIR / "provinces.geojson", [p.feature() for p in provinces])
    write_geojson(OUT_DIR / "territories.geojson", [t.feature() for t in territories])
    write_geojson(OUT_DIR / "sectors.geojson", [s.feature() for s in sectors])
    write_geojson(OUT_DIR / "stations.geojson", stations)
    render_svg(country, provinces, territories, stations, capital, PREVIEW)

    print(
        f"{COUNTRY_NAME} : {len(provinces)} provinces, {len(territories)} territoires, "
        f"{len(sectors)} secteurs, {len(stations)} stations"
    )


if __name__ == "__main__":
    main()
