"""gen_central_dae.py <modelo.3ds> <saida.dae>  -  screen of the multimedia unit (central multimidia), 16/11/2026.

The dark screen right of the instrument cluster (driver's view) is _key_off_ in g8dd.dae (material pecas.png, an
"off" screen).  The PBSU had a lit copy, _emissive_key_stage1_ (texture "tela g8 on.png", 1.1 mm in front),
that build_mesh.py drops (rule _emissive_key_stage).  This script takes that copy's 16 faces, pushes them 2 mm
towards the driver and gives them a clean UV: projected on the screen plane and normalised to 0..1 over the
screen (u left->right, v bottom->top as seen by the driver), so the HTML page fills the screen without
distortion.  Mesh "g8dd_central_tela", material "g8dd_central_tela" (gen_materials.py: HTML texture
@g8dd_central drawn by vehicles/g8_1800dd/central/central.html, fed by lua/controller/g8_central.lua).
g8dd.dae (78 MB) is not touched.  Run from the mod root; the mesh goes into the body via gen_jbeam.py.
Prints the screen size and the aspect ratio the HTML page should use.
"""
import sys, os
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import read3ds

OBJ = "_emissive_key_stage1_"
MESH, MAT = "g8dd_central_tela", "g8dd_central_tela"
PUSH = 0.002                                   # m towards the driver, in front of _key_off_
src, out = sys.argv[1], sys.argv[2]

objs, _ = read3ds.read(src)
o = {x["name"]: x for x in objs}[OBJ]
V = np.array(o["verts"], float) * np.array([-1, -1, 1])          # raw 3ds -> BeamNG (180 deg about Z)
T0 = np.array(o["uvs"], float)
F = np.array(o["faces"])[:, :3]
# screen axes from the original UVs (least squares: V - c = a*(u-uc) + b*(v-vc))
c, tc = V.mean(0), T0.mean(0)
A = np.linalg.lstsq(T0 - tc, V - c, rcond=None)[0]                 # rows: d pos / du, d pos / dv
eu, ev = A[0] / np.linalg.norm(A[0]), A[1] / np.linalg.norm(A[1])
n = np.cross(eu, ev); n /= np.linalg.norm(n)
if n @ np.array([0, 0.8, 0.6]) < 0:                                # normal must look at the driver (+y, +z)
    n = -n
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
flip = (fn @ n) < 0
F[flip] = F[flip][:, [0, 2, 1]]
V = V + n * PUSH
pu, pv = (V - c) @ eu, (V - c) @ ev
UV = np.stack([(pu - pu.min()) / np.ptp(pu), (pv - pv.min()) / np.ptp(pv)], 1)
N = np.tile(n, (len(V), 1))
P = V
print("tela: %.3f x %.3f m (aspecto %.3f), centro %s, normal %s" % (np.ptp(pu), np.ptp(pv), np.ptp(pu) / np.ptp(pv),
      np.round(c, 4), np.round(n, 3)))


def arr(a):
    return " ".join("%.6g" % x for x in a.ravel())


def source(kind, a, params):
    n = len(params)
    return ('        <source id="{m}-mesh-{k}">\n          <float_array id="{m}-mesh-{k}-array" count="{c}">{d}</float_array>\n'
            '          <technique_common>\n            <accessor source="#{m}-mesh-{k}-array" count="{n}" stride="{s}">\n{p}'
            '            </accessor>\n          </technique_common>\n        </source>\n').format(
        m=MESH, k=kind, c=a.size, d=arr(a), n=len(a), s=n,
        p="".join('              <param name="%s" type="float"/>\n' % x for x in params))


idx = np.repeat(F.ravel(), 3).reshape(-1, 3)        # same index for position, normal and uv
dae = f'''<?xml version="1.0" encoding="utf-8"?>
<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">
  <asset>
    <contributor><authoring_tool>G8 1800 DD _conversao_scripts/gen_central_dae.py</authoring_tool></contributor>
    <unit name="meter" meter="1"/>
    <up_axis>Z_UP</up_axis>
  </asset>
  <library_effects>
    <effect id="{MAT}-effect">
      <profile_COMMON>
        <technique sid="common">
          <lambert>
            <diffuse><color sid="diffuse">0.1 0.1 0.1 1</color></diffuse>
          </lambert>
        </technique>
      </profile_COMMON>
    </effect>
  </library_effects>
  <library_materials>
    <material id="{MAT}-material" name="{MAT}">
      <instance_effect url="#{MAT}-effect"/>
    </material>
  </library_materials>
  <library_geometries>
    <geometry id="{MESH}-mesh" name="{MESH}">
      <mesh>
{source("positions", P, "XYZ")}{source("normals", N, "XYZ")}{source("map", UV, "ST")}        <vertices id="{MESH}-mesh-vertices">
          <input semantic="POSITION" source="#{MESH}-mesh-positions"/>
        </vertices>
        <triangles material="{MAT}-material" count="{len(F)}">
          <input semantic="VERTEX" source="#{MESH}-mesh-vertices" offset="0"/>
          <input semantic="NORMAL" source="#{MESH}-mesh-normals" offset="1"/>
          <input semantic="TEXCOORD" source="#{MESH}-mesh-map" offset="2" set="0"/>
          <p>{" ".join(map(str, idx.ravel()))}</p>
        </triangles>
      </mesh>
    </geometry>
  </library_geometries>
  <library_visual_scenes>
    <visual_scene id="Scene" name="Scene">
      <node id="{MESH}" name="{MESH}" type="NODE">
        <matrix sid="transform">1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1</matrix>
        <instance_geometry url="#{MESH}-mesh" name="{MESH}">
          <bind_material>
            <technique_common>
              <instance_material symbol="{MAT}-material" target="#{MAT}-material">
                <bind_vertex_input semantic="UVMap" input_semantic="TEXCOORD" input_set="0"/>
              </instance_material>
            </technique_common>
          </bind_material>
        </instance_geometry>
      </node>
    </visual_scene>
  </library_visual_scenes>
  <scene>
    <instance_visual_scene url="#Scene"/>
  </scene>
</COLLADA>
'''
with open(out, "w", encoding="utf-8", newline="\n") as fh:
    fh.write(dae)
print("%s: %d faces, %d vertices (%s) -> %s" % (MESH, len(F), len(P), OBJ, out))
