"""fix_vidros_dae.py <g8dd.dae>  -  remove coincident duplicate glass faces (rerun after build_mesh.py).

The PBSU model has every window twice (outer + inner layer, often with opposite windings, sometimes the same).
In BeamNG the coincident translucent layers z-fight and the glass looks covered in black "rain" speckles.
For each glass material, faces whose centroids coincide (5 mm) are reduced to ONE face, the one whose normal
points away from the bus centre, and an inward-facing layer that mirrors an outward one is dropped; the materials stay doubleSided, so the single layer is seen from both sides.
Idempotent: a second run finds nothing to remove.
"""
import sys, re
import numpy as np

GLASS = ('g8dd_paint_glass-material', 'g8dd_glass_glass-material')
CENTER = np.array([0.0, 0.8, 2.0])

path = sys.argv[1]
t = open(path, encoding='utf-8').read()
out, last, removed_total = [], 0, 0

for gm in re.finditer(r'(<geometry id="([^"]+)"[^>]*>)(.*?)(</geometry>)', t, re.S):
    body = gm.group(3)
    if not any(g in body for g in GLASS):
        continue
    P = np.array(re.search(r'positions-array" count="\d+">([^<]*)<', body).group(1).split(), float).reshape(-1, 3)
    new_body, bl = [], 0
    for tm in re.finditer(r'<triangles material="([^"]+)" count="(\d+)">(.*?)</triangles>', body, re.S):
        if tm.group(1) not in GLASS:
            continue
        tb = tm.group(3)
        offs = [int(o) for o in re.findall(r'offset="(\d+)"', tb)]
        stride = max(offs) + 1
        vo = int(re.search(r'semantic="VERTEX" source="[^"]+" offset="(\d+)"', tb).group(1))
        pm = re.search(r'<p>([^<]*)</p>', tb)
        idx = np.array(pm.group(1).split(), int).reshape(-1, 3 * stride)
        tri = P[idx.reshape(-1, stride)[:, vo].reshape(-1, 3)]
        c = tri.mean(1)
        fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        out_score = (fn * (c - CENTER)).sum(1)
        groups = {}
        for i, k in enumerate(map(tuple, np.round(c / 0.005).astype(int))):
            groups.setdefault(k, []).append(i)
        keep = np.zeros(len(tri), bool)
        for ids in groups.values():
            keep[max(ids, key=lambda i: out_score[i])] = True
        # the inner layer is often triangulated differently from the outer one, so centroids do not match:
        # when the material has (almost) as many outward faces as inward ones, drop the inward layer entirely
        outward, inward = out_score > 0, out_score <= 0
        if outward.sum() >= 0.8 * inward.sum():
            keep &= outward
        n_rm = int((~keep).sum())
        if not n_rm:
            continue
        removed_total += n_rm
        p_txt = ' '.join(map(str, idx[keep].ravel()))
        s0, s1 = tm.span()
        seg = tm.group(0)
        seg = seg.replace('count="%s"' % tm.group(2), 'count="%d"' % keep.sum(), 1)
        seg = seg[:seg.index('<p>') + 3] + p_txt + seg[seg.index('</p>'):]
        new_body.append(body[bl:s0])
        new_body.append(seg)
        bl = s1
        print('%s %s: %d -> %d faces' % (gm.group(2), tm.group(1), len(tri), keep.sum()))
    if new_body:
        new_body.append(body[bl:])
        out.append(t[last:gm.start(3)])
        out.append(''.join(new_body))
        last = gm.end(3)

if removed_total:
    out.append(t[last:])
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(''.join(out))
print('faces removidas:', removed_total)
