"""gen_painel_dae.py <modelo.3ds> <saida.dae>  -  small extra mesh for the instrument cluster (15/11/2026).

build_mesh.py drops every PBSU object matching "_cockpit_".  fix_painel_dae.py put the dial face
(_cockpit_panel_) back into g8dd.dae, but the face has holes where the PBSU lamp/display objects sit:
  _cockpit_battery_    central display + the top row of five warning lamps (14 faces)
  _cockpit_brake_ / _cockpit_handbrake_ / _cockpit_left_blinker_ / _cockpit_right_blinker_   single lamps
Through the holes one saw the ground.  This script writes those objects to a separate, small .dae (the game
loads every .dae in the vehicle folder), mesh "g8dd_painel_tela", so g8dd.dae (78 MB) is not touched.
They keep the 3ds UVs (same layout as instrumental_scania_euro_6) and the same material as the dial face,
g8dd_instrumental_scania_euro_6, which is now the HTML texture of the on-board computer (gen_materials.py,
lua/controller/g8_painel.lua, painel/painel.html): the whole cluster face is drawn by the HTML page.
Run from the mod root; the mesh is put into the body by gen_jbeam.py (flexbody g8dd_painel_tela).
"""
import sys, os
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import read3ds

OBJS = ["_cockpit_battery_", "_cockpit_brake_", "_cockpit_handbrake_", "_cockpit_left_blinker_",
        "_cockpit_right_blinker_"]
MESH, MAT = "g8dd_painel_tela", "g8dd_instrumental_scania_euro_6"
src, out = sys.argv[1], sys.argv[2]

objs, _ = read3ds.read(src)
byname = {o["name"]: o for o in objs}
P, UV, N, F = [], [], [], []
for name in OBJS:
    o = byname[name]
    V = np.array(o["verts"], float) * np.array([-1, -1, 1])      # raw 3ds -> BeamNG (180 deg about Z)
    T = np.array(o["uvs"], float)
    f = np.array(o["faces"])[:, :3]
    fn = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]])
    flip = (fn @ np.array([0, 0.8, 0.6])) < 0                  # every face must look at the driver (+y, +z)
    f[flip] = f[flip][:, [0, 2, 1]]
    fn[flip] = -fn[flip]
    nv = np.zeros_like(V)
    for k in range(3):
        np.add.at(nv, f[:, k], fn)
    nv /= np.linalg.norm(nv, axis=1, keepdims=True) + 1e-12
    base = sum(len(p) for p in P)
    P.append(V); UV.append(T); N.append(nv); F.append(f + base)
P, UV, N, F = np.vstack(P), np.vstack(UV), np.vstack(N), np.vstack(F)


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
    <contributor><authoring_tool>G8 1800 DD _conversao_scripts/gen_painel_dae.py</authoring_tool></contributor>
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
print("%s: %d faces, %d vertices (%s) -> %s" % (MESH, len(F), len(P), ", ".join(OBJS), out))
