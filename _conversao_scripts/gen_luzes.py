"""gen_luzes.py  -  lights the converted model cannot show by itself (16/11/2026).

Usage (from the mod root, Blender only for PNG reading/writing):
    blender -b --factory-startup --python _conversao_scripts/gen_luzes.py -- vehicles/g8_1800dd

In the PBSU model several lights are only *sprites* (flat pictures drawn by the bus simulator), not lit faces:
  - the LED DRL strip ("led direito/esquerdo") of the headlight, which is also the front turn signal
    ("seta direita/esquerda"): the hook-shaped strip has faces (texture foco), but its glow picture
    focoN.png has the hooks painted black, and build_mesh.py put the faces in the low-beam material;
  - the rear white LED strip (reverse "lanterna re 2" and turn signal "seta" sprites on the same strip);
  - the brake LEDs (Z_Led_Freio) on the chevron of the rear lamp and on the strip under the rear window;
  - the amber side markers / repeaters (seta.png, 5 per side, posY 0.71).
BeamNG has no sprites, so this script writes a small overlay mesh, g8dd_luzes.dae: copies of those faces of
g8dd.dae (same UVs), pushed 1.5 - 4.5 mm outwards, each group with its own material.  The overlay material is
invisible; the glowMap (luzes.json -> gen_jbeam.py) switches it to an additive emissive material masked to the
LED shape (textures/luz_*.png, made here from foco/lanterna/focoN).  g8dd.dae (78 MB) is not touched.
The side markers have no faces in the model: small amber lenses are added at the PBSU positions.

Outputs: <veh>/g8dd_luzes.dae, <veh>/luzes.materials.json, <veh>/textures/luz_*.png and
_conversao_scripts/luzes.json (meshes + glowMap + electrics, read by gen_jbeam.py; run this first).
"""
import sys, os, json
import xml.etree.ElementTree as ET
import numpy as np
import bpy

veh_dir = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
HERE = os.path.dirname(os.path.abspath(__file__))
P, VEH = "g8dd", os.path.basename(os.path.normpath(veh_dir))
TEX = os.path.join(veh_dir, "textures")
TEXP = "/vehicles/%s/textures/" % VEH
C = "{http://www.collada.org/2005/11/COLLADASchema}"


# ------------------------------------------------------------------ images
def load(name):
    im = bpy.data.images.load(os.path.join(TEX, name), check_existing=False)
    w, h = im.size
    px = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    return px.reshape(h, w, 4)          # row 0 = bottom (v = 0), like the dae UVs


def blur(m, r):
    """box blur, radius r pixels, twice (soft LED edge)"""
    for _ in range(2):
        k = 2 * r + 1
        c = np.cumsum(np.pad(m, ((r + 1, r), (0, 0)), mode="edge"), axis=0)
        m = (c[k:] - c[:-k]) / k
        c = np.cumsum(np.pad(m, ((0, 0), (r + 1, r)), mode="edge"), axis=1)
        m = (c[:, k:] - c[:, :-k]) / k
    return m


def save(mask, name):
    h, w = mask.shape
    out = np.empty((h, w, 4), dtype=np.float32)
    out[..., 0] = out[..., 1] = out[..., 2] = np.clip(mask, 0, 1)
    out[..., 3] = 1
    im = bpy.data.images.new("m", w, h, alpha=False)
    im.pixels.foreach_set(out.ravel())
    im.filepath_raw = os.path.join(TEX, name)
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)
    return TEXP + name


def sat(px):
    mx, mn = px[..., :3].max(-1), px[..., :3].min(-1)
    return mx, (mx - mn) / (mx + 1e-6)


foco, focon = load("foco.color.png"), load("focon.color.png")
lant, lanton = load("lanterna.color.png"), load("lanternaon.color.png")
H, W = foco.shape[:2]
vv, uu = (np.mgrid[0:H, 0:W] + 0.5) / [[[H]], [[W]]]
# DRL hooks: the upper pair of grey hooks in foco.color (u 0.14-0.78, v 0.44-0.67); the small headlight
# photos at the left edge (u < 0.19, v < 0.61) are not part of it
mx, st = sat(foco)
hook = (mx > 0.3) & (st < 0.3) & (uu > 0.14) & (uu < 0.78) & (vv > 0.44) & (vv < 0.67) & ~((uu < 0.19) & (vv < 0.61))
m_drl = np.clip(blur(hook.astype(np.float32), 1) * 1.6, 0, 1)
# brake strip under the rear window: the long red bar of focoN (v 0.80-0.90 in the texture)
red_f = (focon[..., 0] > 0.25) & (focon[..., 1] < 0.2)
m_ffoco = np.clip(blur(red_f.astype(np.float32), 1) * 1.4, 0, 1)
# rear lamp: red LED shapes = lanternaon; white LED strip = light grey, unsaturated pixels of lanterna
red_l = lanton[..., 0] > 0.3
mx, st = sat(lant)
strip = (mx > 0.22) & (st < 0.3) & ~red_l
m_strip = np.clip(blur(strip.astype(np.float32), 3) * 2.0, 0, 1)
m_red = np.clip(blur(red_l.astype(np.float32), 2) * 1.3, 0, 1)
MASK = {"drl": save(m_drl, "luz_drl.data.png"), "freio_foco": save(m_ffoco, "luz_freio_foco.data.png"),
        "faixa": save(m_strip, "luz_faixa.data.png"), "freio": save(m_red, "luz_freio.data.png")}

# ------------------------------------------------------------------ source faces from g8dd.dae
root = ET.parse(os.path.join(veh_dir, P + ".dae")).getroot()
faces = {}          # material -> (pos[n,3,3], uv[n,3,2])
for g in root.iter(C + "geometry"):
    mesh = g.find(C + "mesh")
    srcs = {s.get("id"): s for s in mesh.findall(C + "source")}
    ps = mesh.find(C + "vertices").find(C + "input[@semantic='POSITION']").get("source")[1:]
    pos = np.array(srcs[ps].find(C + "float_array").text.split(), dtype=np.float64).reshape(-1, 3)
    for tri in mesh.findall(C + "triangles"):
        mat = tri.get("material").replace("-material", "")
        inp = tri.findall(C + "input")
        stride = max(int(i.get("offset")) for i in inp) + 1
        vo = int([i for i in inp if i.get("semantic") == "VERTEX"][0].get("offset"))
        ti = [i for i in inp if i.get("semantic") == "TEXCOORD"][0]
        uv = np.array(srcs[ti.get("source")[1:]].find(C + "float_array").text.split(), dtype=np.float64).reshape(-1, 2)
        p = np.array(tri.find(C + "p").text.split(), dtype=np.int64).reshape(-1, stride)
        a, b = pos[p[:, vo]].reshape(-1, 3, 3), uv[p[:, int(ti.get("offset"))]].reshape(-1, 3, 2)
        if mat in faces:
            a, b = np.concatenate([faces[mat][0], a]), np.concatenate([faces[mat][1], b])
        faces[mat] = (a, b)


def pick(mats, test):
    V, T = [], []
    for m in mats:
        if m not in faces:
            continue
        a, b = faces[m]
        c = a.mean(1)
        k = test(c, b)
        V.append(a[k]); T.append(b[k])
    return np.concatenate(V), np.concatenate(T)


def uv_in(mask, thr=0.3):
    def f(uvs):
        u = uvs.mean(1) % 1.0
        x = np.clip((u[:, 0] * W).astype(int), 0, W - 1)
        y = np.clip((u[:, 1] * H).astype(int), 0, H - 1)
        return mask[y, x] > thr
    return f


hook_uv = uv_in(m_drl)
FOCO_F = [P + "_lamp_lowbeam_foco", P + "_lamp_highbeam_foco"]
LANT = [P + "_lamp_%s_lanterna" % k for k in ("tail", "tailbrake", "signal_L", "signal_R")]


def front(side):
    return lambda c, uv: (np.sign(c[:, 0]) == side) & (c[:, 1] < -5.5) & (c[:, 2] > 0.6) & (c[:, 2] < 1.1) & hook_uv(uv)


def rear(side):
    return lambda c, uv: (np.sign(c[:, 0]) == side) & (c[:, 1] > 7.0) & (c[:, 2] < 2.0)


groups = []         # (mesh, V, T, offset_m, outward_dir)
for s, side in (("L", 1), ("R", -1)):        # BeamNG: +x = left side of the bus
    V, T = pick(FOCO_F, front(side))
    groups.append((P + "_luz_drl_" + s, V, T, 0.0015, (0, -1, 0)))
    groups.append((P + "_luz_setaF_" + s, V, T, 0.0030, (0, -1, 0)))
    V, T = pick(LANT, rear(side))
    groups.append((P + "_luz_freio_" + s, V, T, 0.0015, (0, 1, 0)))
    groups.append((P + "_luz_re_" + s, V, T, 0.0030, (0, 1, 0)))
    groups.append((P + "_luz_setaT_" + s, V, T, 0.0045, (0, 1, 0)))
V, T = pick([P + "_lamp_tail_foco"], lambda c, uv: (c[:, 1] > 7.0) & (c[:, 2] > 2.25) & (c[:, 2] < 2.55))
groups.append((P + "_luz_freio_alto", V, T, 0.0015, (0, 1, 0)))

# side markers: PBSU seta.png sprites at posY 0.71 (raw z), posZ -> BeamNG y; lens 10 x 3.5 cm on the skin
MARK_Y, MARK_Z, MW, MH = (-4.01, -0.82, 1.67, 4.14, 6.93), 0.71, 0.10, 0.035
pa = np.concatenate([a for m, (a, b) in faces.items() if "glass" not in m])
pc = pa.mean(1)
for s, side in (("L", 1), ("R", -1)):
    Vs, Ts = [], []
    for y in MARK_Y:
        for dy in (0.06, 0.15, 0.3):        # outermost skin face around the sprite (a door seam may sit there)
            k = (np.abs(pc[:, 1] - y) < dy) & (np.abs(pc[:, 2] - MARK_Z) < 0.05) & (np.sign(pc[:, 0]) == side)
            if k.any():
                break
        x = side * (max(np.abs(pc[k, 0]).max(), 1.274) + 0.002)     # recessed spots (door seams): skin line
        print("marcador", s, y, round(x, 3), int(k.sum()), dy)
        q = [(x, y - MW / 2, MARK_Z - MH / 2), (x, y + MW / 2, MARK_Z - MH / 2), (x, y + MW / 2, MARK_Z + MH / 2),
             (x, y - MW / 2, MARK_Z + MH / 2)]
        Vs += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
        Ts += [[(0, 0), (1, 0), (1, 1)], [(0, 0), (1, 1), (0, 1)]]
    groups.append((P + "_luz_lateral_" + s, np.array(Vs, float), np.array(Ts, float), 0.0, (side, 0, 0)))


# ------------------------------------------------------------------ offset + dae
def build(V, T, off, out):
    out = np.array(out, float)
    n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    flip = (n @ out) < 0
    n[flip] *= -1
    V = V.copy(); V[flip] = V[flip][:, [0, 2, 1]]; T = T.copy(); T[flip] = T[flip][:, [0, 2, 1]]
    # smooth offset: average the face normals per (rounded) position so neighbouring faces stay joined
    key = [tuple(k) for k in np.round(V.reshape(-1, 3), 5)]
    acc = {}
    for i, k in enumerate(key):
        acc[k] = acc.get(k, 0) + n[i // 3]
    vn = np.array([acc[k] / (np.linalg.norm(acc[k]) + 1e-12) for k in key])
    Pv = V.reshape(-1, 3) + vn * off
    F = np.arange(len(Pv)).reshape(-1, 3)
    return Pv, vn, T.reshape(-1, 2), F


def arr(a):
    return " ".join("%.6g" % x for x in np.asarray(a).ravel())


def source(mesh, kind, a, params):
    return ('        <source id="{m}-{k}">\n          <float_array id="{m}-{k}-array" count="{c}">{d}</float_array>\n'
            '          <technique_common>\n            <accessor source="#{m}-{k}-array" count="{n}" stride="{s}">\n{p}'
            '            </accessor>\n          </technique_common>\n        </source>\n').format(
        m=mesh, k=kind, c=a.size, d=arr(a), n=len(a), s=len(params),
        p="".join('              <param name="%s" type="float"/>\n' % x for x in params))


geo, nodes, eff, mats = [], [], [], []
stats = {}
for mesh, V, T, off, out in groups:
    Pv, N, UV, F = build(V, T, off, out)
    stats[mesh] = len(F)
    eff.append('    <effect id="%s-effect"><profile_COMMON><technique sid="common"><lambert><diffuse><color sid="diffuse">'
               '1 1 1 1</color></diffuse></lambert></technique></profile_COMMON></effect>\n' % mesh)
    mats.append('    <material id="%s-material" name="%s"><instance_effect url="#%s-effect"/></material>\n' % (mesh, mesh, mesh))
    idx = np.repeat(F.ravel(), 3)
    geo.append('    <geometry id="{m}-mesh" name="{m}">\n      <mesh>\n{a}{b}{c}        <vertices id="{m}-vertices">\n'
               '          <input semantic="POSITION" source="#{m}-positions"/>\n        </vertices>\n'
               '        <triangles material="{m}-material" count="{n}">\n'
               '          <input semantic="VERTEX" source="#{m}-vertices" offset="0"/>\n'
               '          <input semantic="NORMAL" source="#{m}-normals" offset="1"/>\n'
               '          <input semantic="TEXCOORD" source="#{m}-map" offset="2" set="0"/>\n'
               '          <p>{p}</p>\n        </triangles>\n      </mesh>\n    </geometry>\n'.format(
                   m=mesh, a=source(mesh, "positions", Pv, "XYZ"), b=source(mesh, "normals", N, "XYZ"),
                   c=source(mesh, "map", UV, "ST"), n=len(F), p=" ".join(map(str, idx))))
    nodes.append('      <node id="{m}" name="{m}" type="NODE">\n        <matrix sid="transform">1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1</matrix>\n'
                 '        <instance_geometry url="#{m}-mesh" name="{m}"><bind_material><technique_common>'
                 '<instance_material symbol="{m}-material" target="#{m}-material">'
                 '<bind_vertex_input semantic="UVMap" input_semantic="TEXCOORD" input_set="0"/></instance_material>'
                 '</technique_common></bind_material></instance_geometry>\n      </node>\n'.format(m=mesh))
dae = ('<?xml version="1.0" encoding="utf-8"?>\n<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">\n'
       '  <asset>\n    <contributor><authoring_tool>G8 1800 DD _conversao_scripts/gen_luzes.py</authoring_tool></contributor>\n'
       '    <unit name="meter" meter="1"/>\n    <up_axis>Z_UP</up_axis>\n  </asset>\n'
       '  <library_effects>\n%s  </library_effects>\n  <library_materials>\n%s  </library_materials>\n'
       '  <library_geometries>\n%s  </library_geometries>\n'
       '  <library_visual_scenes>\n    <visual_scene id="Scene" name="Scene">\n%s    </visual_scene>\n  </library_visual_scenes>\n'
       '  <scene>\n    <instance_visual_scene url="#Scene"/>\n  </scene>\n</COLLADA>\n') % ("".join(eff), "".join(mats), "".join(geo), "".join(nodes))
with open(os.path.join(veh_dir, P + "_luzes.dae"), "w", encoding="utf-8", newline="\n") as fh:
    fh.write(dae)

# ------------------------------------------------------------------ materials + glowMap
AMBER, RED, WHITE, DRL = [1, 0.28, 0.0], [1, 0.04, 0.02], [1, 1, 1], [0.92, 0.96, 1]
# mesh suffix -> (mask, tint, nits on, nits intense or None, glow function)
SPEC = {
    "drl_L": ("drl", DRL, 1500, 6000, {"g8_drl_L": 1}),
    "drl_R": ("drl", DRL, 1500, 6000, {"g8_drl_R": 1}),
    "setaF_L": ("drl", AMBER, 14000, None, "signal_L"),
    "setaF_R": ("drl", AMBER, 14000, None, "signal_R"),
    "freio_L": ("freio", RED, 7000, None, "brakelights"),
    "freio_R": ("freio", RED, 7000, None, "brakelights"),
    "freio_alto": ("freio_foco", RED, 7000, None, "brakelights"),
    "re_L": ("faixa", WHITE, 6000, None, "reverse"),
    "re_R": ("faixa", WHITE, 6000, None, "reverse"),
    "setaT_L": ("faixa", AMBER, 14000, None, "signal_L"),
    "setaT_R": ("faixa", AMBER, 14000, None, "signal_R"),
    "lateral_L": (None, AMBER, 700, 6000, {"lowhighbeam": 0.4, "signal_L": 0.6}),
    "lateral_R": (None, AMBER, 700, 6000, {"lowhighbeam": 0.4, "signal_R": 0.6}),
}


def mat(name, stage, **kw):
    m = {"name": name, "mapTo": name, "class": "Material", "Stages": [stage, {}, {}, {}],
         "materialTag0": "beamng", "materialTag1": "vehicle", "version": 1.5}
    m.update(kw)
    return m


matj, glow = {}, {}
for mesh, *_ in groups:
    mask, tint, nits, intense, func = SPEC[mesh[len(P) + 5:]]
    if mask is None:            # side marker: a visible amber lens that lights up
        base = {"baseColorFactor": [0.55, 0.22, 0.02, 1], "roughnessFactor": 0.05, "metallicFactor": 0,
                "clearCoatFactor": 1, "clearCoatRoughnessFactor": 0, "pixelSpecular": True}
        matj[mesh] = mat(mesh, dict(base), dynamicCubemap=True)
        on = lambda n: dict(base, emissiveFactor=tint, emissiveIntensityNits=n)
        kw = {"dynamicCubemap": True}
    else:                       # overlay: invisible when off, additive LED glow when on
        matj[mesh] = mat(mesh, {"baseColorFactor": [0, 0, 0, 0], "opacityFactor": 0}, translucent=True,
                         translucentBlendOp="AddAlpha", castShadows=False)
        on = lambda n: {"baseColorFactor": [0, 0, 0, 1], "emissiveMap": MASK[mask], "opacityMap": MASK[mask],
                        "emissiveFactor": tint, "emissiveIntensityNits": n}
        kw = {"translucent": True, "translucentBlendOp": "AddAlpha", "castShadows": False}
    matj[mesh + "_on"] = mat(mesh + "_on", on(nits), **kw)
    g = {"simpleFunction": func, "off": mesh, "on": mesh + "_on"}
    if intense:
        matj[mesh + "_on_intense"] = mat(mesh + "_on_intense", on(intense), **kw)
        g["on_intense"] = mesh + "_on_intense"
    glow[mesh] = g
json.dump(matj, open(os.path.join(veh_dir, "luzes.materials.json"), "w", encoding="utf-8"), indent=2)

# DRL: on with the engine running (ignition), dimmed to a position light with the headlights, off on the side
# that is signalling (the strip turns amber), like the stock vivace
drl = "clamp(electrics.ignitionLevel - 1, 0, 1) * (1 - 0.6 * electrics.lowhighbeam) * (1 - clamp(electrics.signal_%s_input + electrics.hazard_enabled, 0, 1))"
info = {"meshes": [g[0] for g in groups], "glowMap": glow,
        "customValues": [["g8_drl_L", drl % "left", 0], ["g8_drl_R", drl % "right", 0]]}
json.dump(info, open(os.path.join(HERE, "luzes.json"), "w", encoding="utf-8"), indent=1)
print("RESULT luzes", json.dumps(stats))
