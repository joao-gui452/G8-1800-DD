"""Run inside Blender (background): convert the PBSU .3ds into a BeamNG-ready DAE + metadata.

Usage: blender --background --factory-startup --python build_mesh.py -- <config.json>
"""
import bpy, sys, os, json, re, math, shutil
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import read3ds, pbsu_lights

cfg = json.load(open(sys.argv[sys.argv.index("--") + 1], encoding="utf-8-sig"))
MODEL, TEX_DIR, SKIN_DIR = cfg["model"], cfg["tex_dir"], cfg["skin_dir"]
VEH_DIR, META_OUT, BLEND_OUT = cfg["veh_dir"], cfg["meta_out"], cfg["blend_out"]
LIGHTS_SCRIPT, ALPHA_JSON = cfg["lights_script"], cfg["alpha_json"]
VEH = cfg["vehicle"]            # folder name inside vehicles/
P = cfg["prefix"]               # unique prefix for meshes/materials
DEFAULT_SKIN = cfg["default_skin"]
MAX_CHUNK_VERTS = 60000


def slug(s):
    s = os.path.splitext(s)[0].lower()
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s


def to_bng(p):
    # raw 3ds (x right, y forward, z up) -> BeamNG (x left, y back, z up): 180 deg about Z
    return (-p[0], -p[1], p[2])


# ---------------------------------------------------------------- textures
tex_files = {f.lower(): f for f in os.listdir(TEX_DIR)}
alpha_info = {os.path.basename(k).lower(): v for k, v in json.load(open(ALPHA_JSON, encoding="utf-8")).items()}


def resolve_tex(name):
    if not name:
        return None
    n = name.lower()
    if n in tex_files:
        return tex_files[n]
    base = os.path.splitext(n)[0]
    for ext in (".png",):
        if base + ext in tex_files:
            return tex_files[base + ext]
    return None


def tex_has_alpha(tex):
    a = alpha_info.get(tex.lower(), {})
    return a.get("alpha_lt_0.5", 0) > 0.005 or a.get("alpha_partial", 0) > 0.02


# skin alpha lookup for splitting painted faces into opaque / tinted glass
skin_img = bpy.data.images.load(os.path.join(SKIN_DIR, DEFAULT_SKIN), check_existing=False)
SW, SH = skin_img.size
_px = np.empty(SW * SH * 4, dtype=np.float32)
skin_img.pixels.foreach_get(_px)
SKIN_ALPHA = _px[3::4].reshape(SH, SW)
del _px


def skin_alpha_at(u, v):
    x = int((u % 1.0) * (SW - 1))
    y = int((v % 1.0) * (SH - 1))
    return SKIN_ALPHA[y, x]


# ---------------------------------------------------------------- lights (PBSU sprites)
lights = []
for L in pbsu_lights.parse(LIGHTS_SCRIPT):
    kind = L["kind"]
    if kind in ("brake", "low_beam", "high_beam", "reverse", "left_blinker", "right_blinker"):
        lights.append((kind, np.array(L["raw"]), L.get("picture", "")))

LAMP_TEX = {"lanterna.png", "foco.png", "crome_farol.png", "farol.png", "xenon.png", "led.png"}


def lamp_category(c):
    """c = face centroid in raw coords. Returns lamp category name."""
    best = {}
    for kind, p, pic in lights:
        d = float(np.linalg.norm(c - p))
        if d < best.get(kind, (9e9,))[0]:
            best[kind] = (d, pic)
    near = lambda k, r: best.get(k, (9e9,))[0] < r
    front, rear = c[1] > 5.0, c[1] < -7.3
    side = "signal_R" if c[0] > 0 else "signal_L"          # raw +x = right side
    if rear:
        # the PBSU sprites overlap on the rear clusters, so split the lenses by region instead
        ax, z = abs(c[0]), c[2]
        if z > 3.5:
            return "tailbrake" if ax < 0.35 else "tail"
        if z >= 1.33:
            return "tail"
        if z >= 0.85:
            return side if ax >= 1.14 else "tailbrake"
        return "tail"
    if not front and (near("left_blinker", 0.08) or near("right_blinker", 0.08)):
        return side
    if front and near("high_beam", 0.10) and not near("low_beam", 0.10):
        return "highbeam"
    if front:
        return "lowbeam"
    if rear:
        return "tail"
    return "marker"


# ---------------------------------------------------------------- object filtering
DROP_EXACT_RE = [
    r"_anim\d+_on_", r"^_r1[a-z]\d+", r"_sit_", r"_before_", r"_teleport_", r"_waitdoor_",
    r"_release_", r"_pp_", r"_anim010_", r"_parking_brake_on_", r"_btlowbeam_on_",
    r"_autogear_[dr]_on_", r"_manualgear", r"_key_stage\d_chave_", r"_blinkers_button_[lr]_",
    r"_key_stage\d_emissive_", r"_emissive_key_stage\d_", r"_cockpit_", r"_wet_", r"_wetorclear",
]


def keep_object(o):
    name = o["name"]
    if not o["faces"]:
        return False
    m = re.search(r"_wipers\d_(\d+)_?", name)
    if m and m.group(1) != "00":
        return False
    for pat in DROP_EXACT_RE:
        if re.search(pat, name):
            return False
    return True


def target_of(o):
    name = o["name"]
    if "_steering_wheel_" in name:
        return "steer"
    if name.startswith("_speed_"):
        return "needle_speed"
    if name.startswith("_rpm_"):
        return "needle_rpm"
    m = re.search(r"_wheel_(fl|fr|rl2|rr2|rl|rr)_", name)
    if m:
        return "wheel_" + {"fl": "FL", "fr": "FR", "rl": "RL", "rr": "RR", "rl2": "TL", "rr2": "TR"}[m.group(1)]
    return "body"


# ---------------------------------------------------------------- read model
objects, materials3ds = read3ds.read(MODEL)
mat3 = {m.get("name"): m for m in materials3ds}

material_defs = {}     # bng material name -> definition
used_textures = set()


def color_material(m):
    col = m.get("diffuse") or (0.5, 0.5, 0.5)
    name = "%s_col_%02x%02x%02x" % (P, *(int(max(0, min(1, c)) * 255) for c in col))
    material_defs.setdefault(name, {"kind": "color", "color": list(col), "mode": "opaque"})
    return name


def face_material(o, m3, uv_centroid, c_raw):
    name = o["name"]
    transparent = "_transparent_" in name or "_glass" in name
    if "_skin001_" in name:
        a = skin_alpha_at(*uv_centroid) if uv_centroid is not None else 1.0
        if a < 0.97:
            material_defs.setdefault(P + "_paint_glass", {"kind": "paint", "mode": "glass"})
            return P + "_paint_glass"
        material_defs.setdefault(P + "_paint", {"kind": "paint", "mode": "opaque"})
        return P + "_paint"
    tex = resolve_tex((m3.get("tex") or {}).get("file")) if m3 else None
    if not tex:
        return color_material(m3 or {})
    used_textures.add(tex)
    s = slug(tex)
    if tex.lower() in LAMP_TEX:
        cat = lamp_category(c_raw)
        n = "%s_lamp_%s_%s" % (P, cat, s)
        material_defs.setdefault(n, {"kind": "lamp", "lamp": cat, "tex": tex, "mode": "alpha" if tex_has_alpha(tex) else "opaque"})
        return n
    if "_emissive_" in name:
        n = "%s_%s_emissive" % (P, s)
        material_defs.setdefault(n, {"kind": "emissive", "tex": tex, "mode": "alpha" if tex_has_alpha(tex) else "opaque"})
        return n
    has_a = tex_has_alpha(tex)
    if has_a and (transparent or tex.lower() in ("glass.png", "vidrochuva.png")):
        mode = "glass"
    elif has_a:
        mode = "alpha"
    else:
        mode = "opaque"
    n = "%s_%s" % (P, s) + ("" if mode == "opaque" else "_" + mode)
    material_defs.setdefault(n, {"kind": "tex", "tex": tex, "mode": mode,
                                 "twosided": bool(m3.get("twosided"))})
    return n


class Acc:
    def __init__(self, name):
        self.name = name
        self.verts, self.uvs, self.faces, self.fmats = [], [], [], []
        self.objects = []


accs = {}
body_chunks = []


def body_acc(nv):
    if not body_chunks or len(body_chunks[-1].verts) + nv > MAX_CHUNK_VERTS:
        body_chunks.append(Acc("%s_body_%02d" % (P, len(body_chunks))))
    return body_chunks[-1]


stats = {"kept": 0, "dropped": 0, "faces": 0}
for o in objects:
    if not keep_object(o):
        stats["dropped"] += 1
        continue
    stats["kept"] += 1
    tgt = target_of(o)
    nv = len(o["verts"])
    if tgt == "body":
        acc = body_acc(nv)
    else:
        acc = accs.setdefault(tgt, Acc(P + "_" + tgt))
    base = len(acc.verts)
    raw_v = np.array(o["verts"], dtype=np.float64)
    uvs = o["uvs"] if len(o["uvs"]) == nv else [(0.0, 0.0)] * nv
    fm = [None] * len(o["faces"])
    for mn, idx in o["facemats"]:
        for i in idx:
            fm[i] = mn
    for fi, f in enumerate(o["faces"]):
        if f[0] == f[1] or f[1] == f[2] or f[0] == f[2]:
            continue
        uvc = ((uvs[f[0]][0] + uvs[f[1]][0] + uvs[f[2]][0]) / 3.0,
               (uvs[f[0]][1] + uvs[f[1]][1] + uvs[f[2]][1]) / 3.0)
        c_raw = raw_v[list(f)].mean(axis=0)
        mname = face_material(o, mat3.get(fm[fi]), uvc, c_raw)
        acc.faces.append((f[0] + base, f[1] + base, f[2] + base))
        acc.fmats.append(mname)
    acc.verts.extend(to_bng(v) for v in o["verts"])
    acc.uvs.extend(uvs)
    acc.objects.append(o["name"])
    stats["faces"] += len(o["faces"])

all_accs = body_chunks + [accs[k] for k in sorted(accs)]

# ---------------------------------------------------------------- props (modelled flat in PBSU, tilted at runtime)
# pivots come from the PBSU scripts (Unity coords -> BeamNG: (-x, -z, y)); meshes become pivot-local
props_info = {}
for key, piv in cfg["prop_pivots"].items():
    if key not in accs:
        continue
    c = np.array([-piv["unity"][0], -piv["unity"][2], piv["unity"][1]])
    accs[key].verts = [tuple(np.array(p) - c) for p in accs[key].verts]
    props_info[key] = {"pivot": c.tolist(), "tilt": piv["tilt"]}

# ---------------------------------------------------------------- blender scene
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)

bl_mats = {}


def get_bl_mat(name):
    if name in bl_mats:
        return bl_mats[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    d = material_defs.get(name, {})
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    texfile = d.get("tex")
    if d.get("kind") == "paint":
        texfile = None
        img_path = os.path.join(SKIN_DIR, DEFAULT_SKIN)
    else:
        img_path = os.path.join(TEX_DIR, texfile) if texfile else None
    if img_path and os.path.exists(img_path):
        tn = mat.node_tree.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.get(os.path.basename(img_path)) or bpy.data.images.load(img_path)
        tn.image = img
        mat.node_tree.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
        if d.get("mode") in ("alpha", "glass"):
            mat.node_tree.links.new(tn.outputs["Alpha"], bsdf.inputs["Alpha"])
    elif d.get("color"):
        bsdf.inputs["Base Color"].default_value = (*d["color"], 1.0)
    bl_mats[name] = mat
    return mat


mesh_info = []
for acc in all_accs:
    if not acc.faces:
        continue
    me = bpy.data.meshes.new(acc.name)
    me.from_pydata(acc.verts, [], acc.faces)
    uvl = me.uv_layers.new(name="UVMap")
    loop_vi = np.empty(len(me.loops), dtype=np.int64)
    me.loops.foreach_get("vertex_index", loop_vi)
    uv_arr = np.array(acc.uvs, dtype=np.float32)[loop_vi]
    uvl.data.foreach_set("uv", uv_arr.ravel())
    names = sorted(set(acc.fmats))
    for n in names:
        me.materials.append(get_bl_mat(n))
    idx = {n: i for i, n in enumerate(names)}
    me.polygons.foreach_set("material_index", [idx[n] for n in acc.fmats])
    # validate after assigning per-face data so dropped faces take their attributes with them
    me.validate(clean_customdata=False)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(40))
    ob = bpy.data.objects.new(acc.name, me)
    bpy.context.scene.collection.objects.link(ob)
    V = np.array(acc.verts)
    mesh_info.append({"name": acc.name, "verts": len(acc.verts), "faces": len(acc.faces),
                      "min": V.min(axis=0).tolist(), "max": V.max(axis=0).tolist(),
                      "materials": names, "objects": acc.objects})

# ---------------------------------------------------------------- export DAE
os.makedirs(VEH_DIR, exist_ok=True)
dae_path = os.path.join(VEH_DIR, P + ".dae")
bpy.ops.wm.collada_export(filepath=dae_path, apply_modifiers=True, triangulate=True,
                          use_texture_copies=False, active_uv_only=True, sort_by_name=True,
                          selected=False, include_children=False, use_blender_profile=False)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)

# ---------------------------------------------------------------- copy textures
tex_out = os.path.join(VEH_DIR, "textures")
os.makedirs(tex_out, exist_ok=True)
copied = {}
for t in sorted(used_textures):
    dst = slug(t) + ".color.png"
    shutil.copyfile(os.path.join(TEX_DIR, t), os.path.join(tex_out, dst))
    copied[t] = dst
for t in ("focoN.png", "lanternaon.png"):
    if t in tex_files.values():
        shutil.copyfile(os.path.join(TEX_DIR, t), os.path.join(tex_out, slug(t) + ".color.png"))
        copied[t] = slug(t) + ".color.png"
skins = {}
for f in sorted(os.listdir(SKIN_DIR)):
    if f.lower().endswith(".png"):
        dst = "skin_" + slug(f) + ".color.png"
        shutil.copyfile(os.path.join(SKIN_DIR, f), os.path.join(tex_out, dst))
        skins[f] = dst

# ---------------------------------------------------------------- body profile for jbeam
body_V = np.concatenate([np.array(a.verts) for a in body_chunks])
profile = []
for y0 in np.arange(-6.5, 8.25, 0.25):
    sel = body_V[(body_V[:, 1] >= y0) & (body_V[:, 1] < y0 + 0.25) & (np.abs(body_V[:, 0]) < 1.36)]
    if len(sel) == 0:
        continue
    profile.append({"y": float(y0 + 0.125), "xmax": float(np.abs(sel[:, 0]).max()),
                    "zmin": float(sel[:, 2].min()), "zmax": float(sel[:, 2].max()), "n": int(len(sel))})

light_pts = [{"kind": k, "pos": list(to_bng(p)), "pic": pic} for k, p, pic in lights]

meta = {"stats": stats, "meshes": mesh_info, "materials": material_defs, "textures": copied,
        "skins": skins, "default_skin": DEFAULT_SKIN, "props": props_info, "profile": profile,
        "lights": light_pts, "bbox": [body_V.min(axis=0).tolist(), body_V.max(axis=0).tolist()]}
json.dump(meta, open(META_OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("RESULT", json.dumps(stats), "meshes", len(mesh_info), "materials", len(material_defs))
