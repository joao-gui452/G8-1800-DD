"""gen_espelhos_dae.py <modelo.3ds> <veh_dir>  -  rear-view mirror glass for BeamNG (15/11/2026).

Writes <veh_dir>/g8dd_espelhos.dae (meshes g8dd_mirror_L / g8dd_mirror_R, material "mirror" from
vehicles/common) and _conversao_scripts/espelhos.json, which gen_jbeam.py reads for the "mirrors" section
(camera position and baseRotationGlobal).  Run it before gen_jbeam.py.  g8dd.dae is not touched.

How BeamNG draws a mirror (same mechanism as fix_espelhos.py of the mi_v2): a dynamic cubemap is captured at the
mirror camera (JBeam idRef + refBaseTranslation), "focused" around the JBeam normal (baseRotationGlobal), and
sampled with the view ray reflected about the MESH normals.  So the mesh normals decide what the driver sees.

Source: the PBSU glass objects _mirror1_anim001_off_ (left) and _mirror2_anim001_off_ (right), "bus ear" mirrors
ahead of the nose.  Each has two panes: the main one and a small one on top (wide angle).  build_mesh.py keeps them
in g8dd_body_00 with a chrome texture; the copies here sit GAP metres in front of them (towards the driver) so
they cover the chrome glass without z-fighting.  Both panes of a side share one mesh and one camera (an extra
mirror camera costs another scene render).  Normals: a convex mirror per pane, aimed so the default driver eye
sees AIM at the pane centre, bent by (p - centre) / radius.
"""
import sys, os, json, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import read3ds

EYE = np.array([0.61, -4.72, 1.64])   # JBeam "driver" camera (gen_jbeam.py), BeamNG coords: +x left, -y forward
GAP = 0.004                           # glass copy sits this far in front of the PBSU chrome glass
CAMERA_GAP = 0.02                     # mirror camera this far in front of the main pane
# side: (PBSU object, mesh, label, icon, UI column, panes).  Pane: (aim yaw deg (+ = towards +x = left),
# aim pitch deg, convex radius m).  Panes are told apart by height: index 0 = main (lower, bigger),
# index 1 = wide angle (on top).
MIRRORS = {
    "L": ("_mirror1_anim001_off_.000", "g8dd_mirror_L", "Retrovisor esquerdo", "mirrorLeftBig", "left",
          [(4.0, -4.0, 1.6), (14.0, -12.0, 0.6)]),
    "R": ("_mirror2_anim001_off_.000", "g8dd_mirror_R", "Retrovisor direito", "mirrorRightBig", "right",
          [(-5.0, -4.0, 1.2), (-16.0, -12.0, 0.5)]),
}
MATERIAL = "mirror"                   # vehicles/common/main.materials.json (dynamicCubemap, metallic, roughness 0)


def direction(yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    return np.array([math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)])


def unit(v):
    return v / np.linalg.norm(v)


def reflect(d, n):
    return d - 2 * d.dot(n) * n


def yaw_pitch(v):
    return math.degrees(math.atan2(v[0], v[1])), math.degrees(math.asin(max(-1.0, min(1.0, v[2]))))


def components(faces):
    par = {}

    def fd(x):
        par.setdefault(x, x)
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for a, b, c in faces:
        par[fd(a)] = fd(b)
        par[fd(b)] = fd(c)
    out = {}
    for fi, f in enumerate(faces):
        out.setdefault(fd(f[0]), []).append(fi)
    return list(out.values())


def build(obj, panes):
    V = np.array(obj["verts"], float) * np.array([-1.0, -1.0, 1.0])     # raw 3ds -> BeamNG (180 deg about Z)
    UV = np.array(obj["uvs"], float) if len(obj["uvs"]) == len(V) else np.zeros((len(V), 2))
    F = [tuple(f[:3]) for f in obj["faces"] if len(set(f[:3])) == 3]
    comps = components(F)
    assert len(comps) == len(panes), (obj["name"], len(comps))
    info = []
    for comp in comps:
        fn = np.array([np.cross(V[F[i][1]] - V[F[i][0]], V[F[i][2]] - V[F[i][0]]) for i in comp])
        area = np.linalg.norm(fn, axis=1) / 2
        cen = np.array([V[list(F[i])].mean(axis=0) for i in comp])
        c = (cen * area[:, None]).sum(axis=0) / area.sum()
        info.append((c, comp, unit(fn.sum(axis=0))))
    info.sort(key=lambda t: t[0][2])                                     # main pane (lower) first
    pos, nor, uv, tris, views, aims = [], [], [], [], [], []
    for (c, comp, n_geo), (yaw, pitch, radius) in zip(info, panes):
        if n_geo.dot(EYE - c) < 0:                                       # reflective side must face the driver
            n_geo = -n_geo
        n = unit(direction(yaw, pitch) - unit(c - EYE))                  # reflects the eye ray into the aim
        remap = {}
        for i in comp:
            f = F[i]
            if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]).dot(n_geo) < 0:
                f = (f[0], f[2], f[1])
            row = []
            for vi in f:
                if vi not in remap:
                    remap[vi] = len(pos)
                    p = V[vi] + n_geo * GAP
                    d = p - c
                    d = d - d.dot(n) * n
                    nn = unit(n + d / radius)
                    pos.append(p); nor.append(nn); uv.append(UV[vi])
                    views.append(yaw_pitch(reflect(unit(p - EYE), nn)))
                row.append(remap[vi])
            tris.append(row)
        aims.append((c + n_geo * GAP, n))
    c0, n0 = aims[0]
    cam = c0 + n0 * CAMERA_GAP
    ys, ps = [v[0] for v in views], [v[1] for v in views]
    focus = direction((min(ys) + max(ys)) / 2, (min(ps) + max(ps)) / 2)
    nj = unit(focus - unit(cam - EYE))
    jb = {"camera": [round(float(x), 4) for x in cam],
          "baseRotationGlobal": {"x": round(math.degrees(math.atan2(-nj[2], nj[1])), 2), "y": 0,
                                 "z": round(math.degrees(math.asin(nj[0])), 2)},
          "view_yaw": [round(min(ys), 1), round(max(ys), 1)], "view_pitch": [round(min(ps), 1), round(max(ps), 1)],
          "faces": len(tris)}
    return np.array(pos), np.array(nor), np.array(uv), np.array(tris), jb


def fl(a):
    return " ".join("%.6g" % x for x in np.asarray(a).ravel())


def geometry_xml(name, P, N, UV, T):
    g = name + "-mesh"
    idx = np.repeat(T.ravel(), 3)          # same index for position, normal and uv
    return f"""    <geometry id="{g}" name="{name}">
      <mesh>
        <source id="{g}-positions">
          <float_array id="{g}-positions-array" count="{P.size}">{fl(P)}</float_array>
          <technique_common>
            <accessor source="#{g}-positions-array" count="{len(P)}" stride="3">
              <param name="X" type="float"/>
              <param name="Y" type="float"/>
              <param name="Z" type="float"/>
            </accessor>
          </technique_common>
        </source>
        <source id="{g}-normals">
          <float_array id="{g}-normals-array" count="{N.size}">{fl(N)}</float_array>
          <technique_common>
            <accessor source="#{g}-normals-array" count="{len(N)}" stride="3">
              <param name="X" type="float"/>
              <param name="Y" type="float"/>
              <param name="Z" type="float"/>
            </accessor>
          </technique_common>
        </source>
        <source id="{g}-map-0">
          <float_array id="{g}-map-0-array" count="{UV.size}">{fl(UV)}</float_array>
          <technique_common>
            <accessor source="#{g}-map-0-array" count="{len(UV)}" stride="2">
              <param name="S" type="float"/>
              <param name="T" type="float"/>
            </accessor>
          </technique_common>
        </source>
        <vertices id="{g}-vertices">
          <input semantic="POSITION" source="#{g}-positions"/>
        </vertices>
        <triangles material="{MATERIAL}-material" count="{len(T)}">
          <input semantic="VERTEX" source="#{g}-vertices" offset="0"/>
          <input semantic="NORMAL" source="#{g}-normals" offset="1"/>
          <input semantic="TEXCOORD" source="#{g}-map-0" offset="2" set="0"/>
          <p>{" ".join(str(i) for i in idx)}</p>
        </triangles>
      </mesh>
    </geometry>
"""


def node_xml(name):
    return f"""      <node id="{name}" name="{name}" type="NODE">
        <matrix sid="transform">1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1</matrix>
        <instance_geometry url="#{name}-mesh" name="{name}">
          <bind_material>
            <technique_common>
              <instance_material symbol="{MATERIAL}-material" target="#{MATERIAL}-material">
                <bind_vertex_input semantic="UVMap" input_semantic="TEXCOORD" input_set="0"/>
              </instance_material>
            </technique_common>
          </bind_material>
        </instance_geometry>
      </node>
"""


def main():
    model, veh_dir = sys.argv[1:3]
    objs, _ = read3ds.read(model)
    by_name = {o["name"]: o for o in objs}
    geoms, nodes, report = [], [], []
    for side, (src, mesh, label, icon, col, panes) in MIRRORS.items():
        P, N, UV, T, jb = build(by_name[src], panes)
        geoms.append(geometry_xml(mesh, P, N, UV, T))
        nodes.append(node_xml(mesh))
        report.append(dict(side=side, mesh=mesh, label=label, icon=icon, UiColumn=col, **jb))
    dae = f"""<?xml version="1.0" encoding="utf-8"?>
<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">
  <asset>
    <contributor>
      <authoring_tool>gen_espelhos_dae.py</authoring_tool>
    </contributor>
    <unit name="meter" meter="1"/>
    <up_axis>Z_UP</up_axis>
  </asset>
  <library_effects>
    <effect id="{MATERIAL}-effect">
      <profile_COMMON>
        <technique sid="common">
          <lambert>
            <diffuse>
              <color sid="diffuse">0.8 0.8 0.8 1</color>
            </diffuse>
          </lambert>
        </technique>
      </profile_COMMON>
    </effect>
  </library_effects>
  <library_materials>
    <material id="{MATERIAL}-material" name="{MATERIAL}">
      <instance_effect url="#{MATERIAL}-effect"/>
    </material>
  </library_materials>
  <library_geometries>
{"".join(geoms)}  </library_geometries>
  <library_visual_scenes>
    <visual_scene id="Scene" name="Scene">
{"".join(nodes)}    </visual_scene>
  </library_visual_scenes>
  <scene>
    <instance_visual_scene url="#Scene"/>
  </scene>
</COLLADA>
"""
    with open(os.path.join(veh_dir, "g8dd_espelhos.dae"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dae)
    with open(os.path.join(HERE, "espelhos.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(report, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
