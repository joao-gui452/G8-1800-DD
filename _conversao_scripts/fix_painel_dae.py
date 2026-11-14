"""fix_painel_dae.py <g8dd.dae> <modelo.3ds>  -  put the instrument-cluster dial face back (rerun after build_mesh.py).

build_mesh.py skips every PBSU object matching "_cockpit_" (warning-lamp states), and that also threw away
"_cockpit_panel_", the dial face itself: the cluster showed a hole with the ground behind it (11/2026).
This script appends that object to mesh g8dd_body_06 with material g8dd_instrumental_scania_euro_6
(same texture, same UVs as in the 3ds).  Idempotent: the added <triangles> carries name="cockpit_panel".
"""
import sys, os, re
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import read3ds

GEOM, MAT, OBJ, TAG = 'g8dd_body_06-mesh', 'g8dd_instrumental_scania_euro_6-material', '_cockpit_panel_', 'cockpit_panel'
dae, src = sys.argv[1], sys.argv[2]
t = open(dae, encoding='utf-8').read()
gm = re.search(r'<geometry id="%s"[^>]*>(.*?)</geometry>' % GEOM, t, re.S)
body = gm.group(1)
if 'name="%s"' % TAG in body:
    print('ja aplicado')
    sys.exit(0)

objs, _ = read3ds.read(src)
o = [x for x in objs if x['name'] == OBJ][0]
V = np.array(o['verts'], float) * np.array([-1, -1, 1])          # raw 3ds -> BeamNG (180 deg about Z)
UV = np.array(o['uvs'], float)
F = np.array(o['faces'])[:, :3]
# vertex normals = area-weighted face normals; the face must look at the driver (+y, +z)
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
if (fn @ np.array([0, 0.8, 0.6])).sum() < 0:
    F = F[:, [0, 2, 1]]
    fn = -fn
N = np.zeros_like(V)
for k in range(3):
    np.add.at(N, F[:, k], fn)
N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12


def grow(body, kind, add, ncomp):
    m = re.search(r'(<float_array id="%s-%s-array" count=")(\d+)(">)([^<]*)(<)' % (GEOM, kind), body)
    old = int(m.group(2))
    txt = m.group(4).rstrip() + ' ' + ' '.join('%.6g' % x for x in add.ravel())
    body = body[:m.start()] + m.group(1) + str(old + add.size) + m.group(3) + txt + m.group(5) + body[m.end():]
    body = re.sub(r'(<accessor source="#%s-%s-array" count=")(\d+)"' % (GEOM, kind),
                  lambda mm: mm.group(1) + str((old + add.size) // ncomp) + '"', body, count=1)
    return body, old // ncomp


body, p0 = grow(body, 'positions', V, 3)
body, n0 = grow(body, 'normals', N, 3)
body, u0 = grow(body, 'map', UV, 2)
tm = [m for m in re.finditer(r'<triangles material="([^"]+)" count="(\d+)">(.*?)</triangles>', body, re.S)
      if m.group(1) == MAT][0]
inputs = ''.join(re.findall(r'\s*<input [^>]+/>', tm.group(3)))
offs = {s: int(x) for s, x in re.findall(r'semantic="([^"]+)" source="[^"]+" offset="(\d+)"', tm.group(3))}
stride = max(offs.values()) + 1
rows = np.zeros((F.size, stride), int)
rows[:, offs['VERTEX']] = F.ravel() + p0
rows[:, offs['NORMAL']] = F.ravel() + n0
rows[:, offs['TEXCOORD']] = F.ravel() + u0
new = '\n          <triangles name="%s" material="%s" count="%d">%s\n            <p>%s</p>\n          </triangles>' % (
    TAG, MAT, len(F), inputs, ' '.join(map(str, rows.ravel())))
body = body[:tm.end()] + new + body[tm.end():]
with open(dae, 'w', encoding='utf-8', newline='\n') as f:
    f.write(t[:gm.start(1)] + body + t[gm.end(1):])
print('painel: %d faces, %d vertices acrescentados em %s' % (len(F), len(V), GEOM))
