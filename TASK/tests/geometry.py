"""Read visible model-space meshes and measure the delivered geometry in meters."""
from dataclasses import dataclass
from itertools import groupby

import ezdxf
import numpy as np
from ezdxf.colors import aci2rgb
from PIL import Image, ImageDraw


class InvalidDrawing(ValueError):
    pass


@dataclass
class Part:
    vertices: np.ndarray
    faces: list
    rgb: tuple


def read(path):
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 64 * 1024**2:
        raise InvalidDrawing("Missing, linked or oversized DXF (limit 64 MiB).")
    try:
        doc = ezdxf.readfile(path)
        if doc.audit().has_errors:
            raise InvalidDrawing("DXF audit found unrecoverable errors.")
        parts = []
        for m in doc.modelspace().query('MESH'):
            layer = doc.layers.get(m.dxf.layer)
            if layer.is_off() or layer.is_frozen() or m.dxf.get('invisible', 0):
                continue
            v = np.asarray(m.vertices, dtype=float)
            if v.size == 0:
                continue
            if not np.isfinite(v).all():
                raise InvalidDrawing("Nonfinite mesh coordinates.")
            aci = m.dxf.get('color', 256)
            rgb = m.rgb or (layer.rgb if aci == 256 else None)
            if rgb is None:
                index = layer.color if aci == 256 else aci
                rgb = aci2rgb(index if 1 <= index <= 255 else 7)
            faces = [list(f) for f in m.faces if len(f) >= 3]
            if faces:
                indices = [i for f in faces for i in f]
                if min(indices) < 0 or max(indices) >= len(v):
                    raise InvalidDrawing("Invalid mesh indices.")
                parts.append(Part(v, faces, rgb))
        if not parts:
            raise InvalidDrawing("No visible editable MESH geometry.")
        return doc, parts
    except (ezdxf.DXFError, ValueError, KeyError, IndexError, OverflowError) as exc:
        raise InvalidDrawing(str(exc)) from exc


def tower_mask(parts, station):
    # Orthographic transverse silhouette sampled every 0.5 m.
    mask = Image.new('1', (145, 465))
    draw = ImageDraw.Draw(mask)
    for part in parts:
        v = part.vertices
        local = abs(v[:, 0] - station) <= 25
        if not local.any():
            continue
        yz = np.rint((v[:, 1:] + [36, 2]) * 2).astype(int).tolist()
        for f in part.faces:
            if local[f].all():
                draw.polygon([tuple(yz[i]) for i in f], fill=1)
    return np.asarray(mask)


def at(mask, y, z, tolerance=0):
    x, row = round(2*(y+36)), round(2*(z+2))
    k = round(tolerance*2)
    return mask[row-k:row+k+1, x-k:x+k+1].any()


def portals(mask):
    # Four clear runs separated by spanning beams, bounded laterally by both legs.
    rows = [(z, sum(at(mask, y, z) for y in (-8, -4, 0, 4, 8)) < 2)
            for z in range(77, 228)]
    openings = []
    for clear, run in groupby(rows, key=lambda v: v[1]):
        levels = [z for z, _ in run]
        if clear and len(levels) >= 12:
            openings.append(levels)
    if len(openings) != 4:
        return False
    for levels in openings:
        z = levels[len(levels)//2]
        if not all(any(at(mask, sign*y, z) for y in range(12, 21)) for sign in (-1, 1)):
            return False
    return any(all(at(mask, y, z) for y in (-8, 0, 8)) for z in range(openings[-1][-1]+1, 229))


def crossed(mask, bottom, top):
    # Positive samples follow both diagonals; negative probes reject filled panels.
    for sign in (-1, 1):
        for t in (.15, .32, .5, .68, .85):
            if not at(mask, sign*(2*t-1)*15, bottom+(top-bottom)*t, 2.5):
                return False
    mid = (bottom+top)/2
    return all(not at(mask, y, mid) for y in (-9, 9)) and not at(mask, 0, bottom+5)


def views(doc):
    def valid(name, perspective):
        if name not in doc.views:
            return False
        view = doc.views.get(name).dxf
        return camera_ok(view, perspective)
    vp = doc.viewports.get_config('*Active')[0].dxf
    return valid('Tower perspective', True) and camera_ok(vp, True), valid('Full bridge', False)


def camera_ok(view, perspective):
    d = np.array(view.direction)
    t = np.array(view.target)
    if not np.isfinite([*d, *t]).all() or np.linalg.norm(d) < 1e-6:
        return False
    if bool(view.get('view_mode', 0) & 1) != perspective:
        return False
    if perspective:
        eye = t+d
        return (eye[0] > 640 and d[0] > 1.3*abs(d[1]) and abs(d[2]) < .45*d[0]
                and 15 < eye[2] < 240 and 10 <= view.focal_length <= 100)
    return abs(t[0]) < 400 and 0 < d[2] < np.linalg.norm(d[:2]) and view.height >= 350


def measure(doc, parts):
    masks = [tower_mask(parts, station) for station in (-640, 640)]
    # Test intersection of actual projected faces at independent span stations.
    deck = Image.new('1', (2101, 81))
    cables = [Image.new('1', (2101, 241)) for _ in range(2)]
    water = Image.new('1', (181, 91))
    shore_samples = [[], []]
    road_draw = ImageDraw.Draw(deck)
    cable_draw = [ImageDraw.Draw(im) for im in cables]
    water_draw = ImageDraw.Draw(water)
    for part in parts:
        for face in part.faces:
            v = part.vertices[face]
            low, high = v.min(0), v.max(0)
            dx, dy, dz = high-low
            if low[2] >= 69 and high[2] <= 83 and dx > 0 and dy > 0:
                xy = np.rint(v[:, :2]+[1050, 40]).astype(int)
                road_draw.polygon([tuple(i) for i in xy], fill=1)
            if low[2] >= 74 and dx > 0 and np.max(abs(v[:, 1])) < 30 and np.min(abs(v[:, 1])) > 8:
                xz = np.rint(v[:, [0, 2]]+[1050, 0]).astype(int)
                cable_draw[int(low[1] > 0)].polygon([tuple(i) for i in xz], fill=1)
            if np.max(abs(v[:, 2])) <= 3:
                xy = np.rint(v[:, :2]/10+[90,45]).astype(int)
                water_draw.polygon([tuple(i) for i in xy], fill=1)
            # Shore samples must come from sloping surfaces outside the deck footprint.
            if dx > 0 and dy > 0 and dz > 0 and low[2] < 180 and np.max(abs(v[:,1])) > 40:
                for side,sign in enumerate((-1,1)):
                    if np.min(sign*v[:,0]) > 720:
                        shore_samples[side].extend(v.tolist())
    land = []
    for samples in shore_samples:
        v = np.asarray(samples)
        land.append(bool(len(v) and np.ptp(v[:,1]) >= 30 and v[:,2].min() <= 10 and v[:,2].max() >= 18))
    road = all(deck.getpixel((1050+x,y+40)) for x in range(-950,951,50) for y in (-7,0,7))
    cable_samples = [(0, 85),(-320,120),(320,120),(-630,221),(630,221)]
    cable = all(any(img.getpixel((1050+x,k)) for k in range(z-8,z+9)) for img in cables for x,z in cable_samples)
    water_ok = all(water.getpixel((90+x,45+y)) for x in (-60,0,60) for y in (-20,0,20))
    hero, full = views(doc)
    checks = {'meter_scale_and_deck': 5*int(doc.units==6 and road), 'paired_cable_profiles': 5*int(cable),
              'upper_portals': 5*sum(portals(m) for m in masks),
              'lower_bracing': 2.5*sum(crossed(m,a,b) for m in masks for a,b in [(9,36),(38,63)]),
              'water': 5*int(water_ok), 'headlands': 2.5*sum(land),
              'tower_view_and_opening_view': 5*int(hero), 'full_view': 5*int(full)}
    return {k:float(v) for k,v in checks.items()}
