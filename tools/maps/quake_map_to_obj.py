"""A Quake .map (brush source) as one gray OBJ mesh, for an Unreal gray-box blockout.

Usage: python quake_map_to_obj.py <in.map> <out.obj> [--scale 3.2]

Only the solid shape comes across: no textures, lights or items. Sky, clip, trigger and liquid brushes are
dropped. The player starts (info_player_deathmatch) are written beside the mesh as <out>.starts.json, in
Unreal centimetres, so the level can get PlayerStarts in the same places.
Axes: Quake is X forward, Y left, Z up; Unreal is X forward, Y right, Z up, so Y is flipped (and each face's
winding with it). Scale 3.2 cm per unit matches a Quake player (56 units) to a Firebird player (184 cm).
"""
import argparse
import json
import re
from itertools import combinations
from pathlib import Path

import numpy as np

SKIP = ('sky', 'clip', 'trigger', 'skip', 'hint', 'origin')
SOLID = {'worldspawn', 'func_wall', 'func_detail', 'func_group', 'func_detail_wall', 'func_plat', 'func_door'}
PLANE = re.compile(r'\(\s*(\S+)\s+(\S+)\s+(\S+)\s*\)\s*\(\s*(\S+)\s+(\S+)\s+(\S+)\s*\)\s*\(\s*(\S+)\s+(\S+)\s+(\S+)\s*\)\s*(\S+)')


def read(path):
    brushes, starts, kv, planes, pending, depth = [], [], {}, [], [], 0
    for line in Path(path).read_text(encoding='latin-1').splitlines():
        line = line.strip()
        if not line or line.startswith('//'):
            continue
        if line == '{':
            depth += 1
            if depth == 1:
                kv, pending = {}, []
            else:
                planes = []
            continue
        if line == '}':
            if depth == 2 and planes:
                pending.append(planes)
            if depth == 1:
                c = kv.get('classname', '')
                if c in SOLID:
                    brushes += pending
                if c == 'info_player_deathmatch':
                    o = [float(v) for v in kv['origin'].split()]
                    starts.append({'at': o, 'yaw': float(kv.get('angle', 0))})
            depth -= 1
            continue
        if depth == 1:
            m = re.match(r'"([^"]*)"\s+"([^"]*)"', line)
            if m:
                kv[m[1]] = m[2]
        elif depth == 2:
            m = PLANE.match(line)
            if m:
                p = np.array([float(m[i]) for i in range(1, 10)]).reshape(3, 3)
                n = np.cross(p[2] - p[0], p[1] - p[0])      # Quake winding: normal points out of the brush
                L = np.linalg.norm(n)
                if L > 0:
                    planes.append((n / L, float(n @ p[0] / L), m[10].lower()))
    return brushes, starts


def faces(planes):
    """Each face of a convex brush as an ordered polygon (outward normal)."""
    pts = []
    for (a, b, c) in combinations(range(len(planes)), 3):
        M = np.array([planes[a][0], planes[b][0], planes[c][0]])
        if abs(np.linalg.det(M)) < 1e-6:
            continue
        x = np.linalg.solve(M, [planes[a][1], planes[b][1], planes[c][1]])
        if all(n @ x <= d + .01 for n, d, _ in planes):
            pts.append(x)
    if len(pts) < 4:
        return []
    pts = np.unique(np.round(np.array(pts), 3), axis=0)
    out = []
    for n, d, tex in planes:
        on = pts[np.abs(pts @ n - d) < .02]
        if len(on) < 3:
            continue
        c = on.mean(0)
        u = on[0] - c
        u /= np.linalg.norm(u) or 1
        v = np.cross(n, u)
        order = np.argsort(np.arctan2((on - c) @ v, (on - c) @ u))
        out.append((on[order], tex))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('out')
    ap.add_argument('--scale', type=float, default=3.2)
    a = ap.parse_args()
    brushes, starts = read(a.src)
    verts, polys, kept = [], [], 0
    for planes in brushes:
        tex = [t for _, _, t in planes]
        if all(any(s in t for s in SKIP) or t.startswith('*') for t in tex):
            continue
        kept += 1
        for poly, t in faces(planes):
            if any(s in t for s in SKIP) or t.startswith('*'):
                continue
            base = len(verts)
            for p in poly:
                verts.append((p[0] * a.scale, -p[1] * a.scale, p[2] * a.scale))
            polys.append(list(range(base + len(poly) - 1, base - 1, -1)))     # Y flipped: reverse the winding
    out = Path(a.out)
    with out.open('w', encoding='ascii', newline='\n') as f:
        f.write(f'# {Path(a.src).name}: {kept} brushes, from LibreQuake (BSD licence, see LICENSE-LibreQuake.txt)\n')
        for x, y, z in verts:
            f.write(f'v {x:.2f} {y:.2f} {z:.2f}\n')
        for p in polys:
            f.write('f ' + ' '.join(str(i + 1) for i in p) + '\n')
    js = [{'at': [s['at'][0] * a.scale, -s['at'][1] * a.scale, s['at'][2] * a.scale], 'yaw': -s['yaw']} for s in starts]
    out.with_suffix('.starts.json').write_text(json.dumps(js, indent=1), encoding='utf-8')
    lo, hi = np.min(verts, 0), np.max(verts, 0)
    print(f'{kept} brushes, {len(polys)} faces, {len(verts)} points, {len(js)} starts, size {(hi - lo) / 100} m')


if __name__ == '__main__':
    main()
