"""gen_cabine_mb.py  -  volante e painel Mercedes-Benz do chassi O 500 RSD (20/11/2026), copiados do mi_v2.

Rode da raiz do mod com o Blender (le o g8dd_cabine_mb a partir do mod mi_v2 do usuario, Millenium V O 500 U):
  blender -b --factory-startup --python _conversao_scripts/gen_cabine_mb.py -- <pasta do mi_v2> vehicles/g8_1800dd

Le (so leitura) <mi_v2>/vehicles/mi5_o500u/mi5_o500u.dae e as texturas dele, e grava:
  vehicles/g8_1800dd/g8dd_cabine_mb.dae          malhas novas (o g8dd.dae nao muda):
      g8dd_mb_volante                volante Mercedes de 4 bracos com botoes (prop, malha local do mi5_volante)
      g8dd_mb_ponteiro_vel/rpm/ar/gas  ponteiros (props, malhas locais dos mi5_pn_ponteiro*)
      g8dd_mb_painel                 cluster (face, janelas das luzes-espia e display central), na posicao do
                                     cluster Scania; flexbody da peca g8dd_chassi_mercedes
      g8dd_mb_fundo                  placa escura atras do cluster (tapa a abertura do painel Scania escondido)
  vehicles/g8_1800dd/textures/mb_volante.color.png    textura do volante (volante_mi5 do mi_v2)
  vehicles/g8_1800dd/painel/painel_mb_fundo.png        arte dos mostradores (Painel_Instrumentos do mi_v2, 1024 px,
                                                       gravada linear: o jogo nao decodifica sRGB em textura HTML)
  vehicles/g8_1800dd/cabine_mb.materials.json          materiais das malhas novas e o material invisivel
  vehicles/g8_1800dd/painel/painel_mb_geo.js           geometria dos mostradores no espaco da pagina (painel_mb.html)
  _conversao_scripts/cabine_mb.json                    pivos e escalas dos props (lido pelo gen_jbeam.py)

Molduras: o mi5 tem o cluster a 62 graus da horizontal; aqui ele vai para o plano do cluster Scania (normal (0, 0.8, 0.6),
centro entre os pivos dos ponteiros Scania). O volante e um prop com a mesma moldura de nos do volante Scania
(sw0/swx/swy) e os ponteiros usam a moldura gs0/gsx/gsy: nenhum no novo.
A face e as janelas das luzes usam a textura HTML @g8dd_painel_mb (painel/painel_mb.html, mantida a mao), com o UV
da arte do mi5 (Painel_Instrumentos); as janelas recebem UV por projecao plana na mesma arte. O display central
mantem o UV do mi5 (textura @g8dd_painel_mb_tela, painel/painel_mb_tela.html).
"""
import sys, os, re, json, math, shutil
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
MI5, VEH = argv[0], os.path.abspath(argv[1])
SRC = os.path.join(MI5, "vehicles", "mi5_o500u")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DAE = os.path.join(VEH, "g8dd_cabine_mb.dae")

# ------------------------------------------------------------------ G8 (Scania) cluster and wheel frames
O_G = np.array([0.61067, -5.53567, 1.26988])        # midpoint of the Scania needle pivots (gs0 / gr0)
Z_G = np.array([0.0, 0.8, 0.6])                      # Scania dial normal = gs0->gsy (towards the driver)
LIFT = 0.0                                           # extra offset of the Mercedes cluster along Z_G (m)
X = np.array([1.0, 0.0, 0.0])

CLUSTER_MATS = {"mi5_painel_instr": "face", "mi5_mat_051": "tela", "mi5_mat_050": "lamp", "mi5_mat_052": "lamp",
                "mi5_mat_053": "lamp", "mi5_mat_055": "lamp", "mi5_mat_056": "lamp"}
BOX = ((0.47, 0.87), (-5.76, -5.64), (1.60, 1.77))   # mi5 cluster region (mi5 coordinates)
NEEDLES = {   # mi5 mesh, electric, degrees per unit (clockwise for the driver), full scale (in the electric's unit)
    # (the game clamps value * multiplier between the prop min and max, so the jbeam max is in degrees)
    "vel": ("mi5_pn_ponteirovel", "wheelspeed", 6.0, 36.111),            # 0-130 km/h, 1,667 graus por km/h
    "rpm": ("mi5_pn_ponteirorpm", "rpm", 0.065, 3000),                   # 0-3.000 rpm
    "ar": ("mi5_pn_ponteiroar", "mainAirTank_pressureRelative", 0.00016, 1000000),   # 0-10 bar (Pa relativo)
    "gas": ("mi5_pn_ponteirogas", "fuel", 80.0, 1),                      # 0-1
}
PAGE = 1024           # painel_mb.html: 1024 x 1024, the whole UV square of the dial art

txt = open(os.path.join(SRC, "mi5_o500u.dae"), encoding="utf-8").read()


def node_matrix(name):
    m = re.search(r'<node id="%s"[^>]*>\s*<matrix[^>]*>([^<]*)</matrix>' % re.escape(name), txt)
    return np.array(m.group(1).split(), float).reshape(4, 4)


def geometry(gid, wanted=None):
    """{material: (P[n,3,3], N[n,3,3], UV[n,3,2])} of a COLLADA geometry (mesh coordinates)."""
    a = txt.index('<geometry id="%s"' % gid)
    g = txt[a:txt.index("</geometry>", a)]
    src = {}
    for m in re.finditer(r'<source id="([^"]+)">\s*<float_array[^>]*>([^<]*)</float_array>.*?stride="(\d+)"', g, re.S):
        src[m.group(1)] = np.array(m.group(2).split(), float).reshape(-1, int(m.group(3)))
    vpos = re.search(r'<vertices id="([^"]+)">\s*<input semantic="POSITION" source="#([^"]+)"', g)
    out = {}
    for tm in re.finditer(r'<triangles[^>]*material="([^"]+)"[^>]*>(.*?)</triangles>', g, re.S):
        mat = tm.group(1).replace("-material", "")
        if wanted and mat not in wanted:
            continue
        ins = re.findall(r'<input semantic="(\w+)" source="#([^"]+)" offset="(\d+)"(?: set="\d+")?', tm.group(2))
        stride = max(int(o) for _, _, o in ins) + 1
        p = np.array(re.search(r"<p>([^<]*)</p>", tm.group(2)).group(1).split(), int).reshape(-1, 3, stride)
        d = {}
        for sem, sid, off in ins:
            key = vpos.group(2) if sem == "VERTEX" else sid
            if sem in d or sem not in ("VERTEX", "NORMAL", "TEXCOORD"):
                continue
            d[sem] = src[key][p[:, :, int(off)]]
        out.setdefault(mat, []).append((d["VERTEX"], d.get("NORMAL"), d["TEXCOORD"][..., :2]))
    return {k: tuple(np.concatenate(x, 0) for x in zip(*v)) for k, v in out.items()}


def apply(Mx, P, w=1.0):
    return P @ Mx[:3, :3].T + (Mx[:3, 3] if w else 0)


# ------------------------------------------------------------------ mi5 cluster frame
piv_m = {k: node_matrix(v[0])[:3, 3] for k, v in NEEDLES.items()}
Z_M = node_matrix(NEEDLES["vel"][0])[:3, 2]           # needle local Z = dial normal (0, 0.884, 0.467)
Z_M /= np.linalg.norm(Z_M)
O_M = (piv_m["vel"] + piv_m["rpm"]) / 2
Y_M, Y_G = np.cross(Z_M, X), np.cross(Z_G, X)
B_M, B_G = np.stack([X, Y_M, Z_M], 1), np.stack([X, Y_G, Z_G], 1)
ROT = B_G @ B_M.T                                     # mi5 cluster frame -> G8 cluster frame
O_GL = O_G + LIFT * Z_G


def to_g8(P):
    return (P - O_M) @ ROT.T + O_GL


body = geometry("mi5_body-mesh", set(CLUSTER_MATS))
assert np.allclose(node_matrix("mi5_body"), np.eye(4))
parts = {}
for mat, (P, N, UV) in body.items():
    c = P.mean(1)
    sel = np.all([(c[:, i] > BOX[i][0]) & (c[:, i] < BOX[i][1]) for i in range(3)], 0)
    parts[mat] = (P[sel], N[sel], UV[sel].copy())
    print(mat, int(sel.sum()), "faces")

# affine map (in-plane mi5 coordinates -> UV of the dial art) fitted on the flat faces of the dial face
P, N, UV = parts["mi5_painel_instr"]
fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
flat = (fn @ Z_M) / (np.linalg.norm(fn, axis=1) + 1e-12) > math.cos(math.radians(15))


def plane(Q):
    d = Q - O_M
    return np.stack([d @ X, d @ Y_M], -1)


A = np.c_[plane(P[flat].reshape(-1, 3)), np.ones(flat.sum() * 3)]
coef, res, *_ = np.linalg.lstsq(A, UV[flat].reshape(-1, 2), rcond=None)
err = np.abs(A @ coef - UV[flat].reshape(-1, 2)).max() * PAGE
print("ajuste plano->UV: erro max %.2f px da pagina; px/m u %s v %s" % (err, (coef[0] * PAGE).round(1), (coef[1] * PAGE).round(1)))


def to_uv(Q):
    return np.c_[plane(Q.reshape(-1, 3)), np.ones(Q.size // 3)] @ coef


def to_page(Q):
    uv = to_uv(np.asarray(Q, float))
    return np.c_[uv[:, 0] * PAGE, (1 - uv[:, 1]) * PAGE]


lamps = {}
for mat, kind in CLUSTER_MATS.items():
    if kind == "lamp" and mat in parts:
        P_, N_, UV_ = parts[mat]
        parts[mat] = (P_, N_, to_uv(P_).reshape(-1, 3, 2))
        pg = to_page(P_)
        lamps[mat] = [round(float(x), 1) for x in (*pg.min(0), *pg.max(0))]

# ------------------------------------------------------------------ needles and wheel (local prop meshes)
props = {}
for k, (mesh, func, mult, mx) in NEEDLES.items():
    g = geometry(mesh + "-mesh")
    (Pn, Nn, Un), = g.values()
    M = node_matrix(mesh)
    assert np.allclose(M[:3, 0], X, atol=1e-4) and np.allclose(M[:3, 2], Z_M, atol=1e-3), mesh
    tipl = Pn.reshape(-1, 3)[np.argmax(np.linalg.norm(Pn.reshape(-1, 3)[:, :2], axis=1))]
    props[k] = {"mesh": "g8dd_mb_ponteiro_" + k, "src": mesh, "geo": (Pn, Nn, Un), "func": func, "mult": mult,
                "max": mx, "pivot": to_g8(piv_m[k][None])[0], "tip_local": tipl, "M": M}
gw = geometry("mi5_volante-mesh")
(Pw, Nw, Uw), = gw.values()
Mw = node_matrix("mi5_volante")
assert np.allclose(Mw[:3, 0], X, atol=1e-4)
print("volante: %d faces, raio %.3f m, espessura %.3f m" % (len(Pw), np.linalg.norm(Pw.reshape(-1, 3)[:, :2], axis=1).max(),
                                                              np.ptp(Pw[..., 2])))

# ------------------------------------------------------------------ dial geometry for painel_mb.html
# The dial art is stretched in the UV (2,15 x taller than wide), so the page draws in the plane of the dial, in metres
# (x to the driver's right, y down the face), through an SVG matrix plane -> page: px = ax * x + ex, py = dy * y + fy.
ax, ex = -coef[0, 0] * PAGE, coef[2, 0] * PAGE                  # u = c0 * planeX + c2;  x = -planeX
dy, fy = -coef[1, 1] * PAGE, (1 - coef[2, 1]) * PAGE            # page y = (1 - v) * PAGE
assert abs(coef[1, 0]) * PAGE < 0.5 and abs(coef[0, 1]) * PAGE < 0.5      # no shear


def pl(Q):
    q = plane(np.asarray(Q, float).reshape(-1, 3))
    return np.c_[-q[:, 0], q[:, 1]]


gauges = {}
for k, p in props.items():
    c = pl(piv_m[k])[0]
    tip = pl(apply(p["M"], p["tip_local"][None]))[0] - c
    gauges[k] = {"c": [round(float(v), 5) for v in c], "len": round(float(np.linalg.norm(tip)), 5),
                 "a0": round(math.degrees(math.atan2(tip[1], tip[0])), 2), "degPorUnidade": p["mult"]}
geo = {"W": PAGE, "H": PAGE, "m": [round(float(ax), 3), round(float(ex), 3), round(float(dy), 3), round(float(fy), 3)],
       "gauges": gauges, "lamps": lamps}

# ------------------------------------------------------------------ G8 placement of the cluster
cl_tris = []           # (mesh-name, material, P, N, UV)
for mat, kind in CLUSTER_MATS.items():
    if mat not in parts or not len(parts[mat][0]):
        continue
    P_, N_, UV_ = parts[mat]
    Pg = to_g8(P_.reshape(-1, 3)).reshape(-1, 3, 3)
    Ng = (N_.reshape(-1, 3) @ ROT.T).reshape(-1, 3, 3) if N_ is not None else None
    cl_tris.append(("g8dd_mb_tela" if kind == "tela" else "g8dd_mb_painel", Pg, Ng, UV_))

# backing plate behind the cluster: covers the opening left by the hidden Scania cluster
allP = np.concatenate([t[1].reshape(-1, 3) for t in cl_tris])
loc = np.stack([(allP - O_GL) @ X, (allP - O_GL) @ Y_G, (allP - O_GL) @ Z_G], 1)
FX, FY = (-0.205, 0.205), (-0.115, 0.105)            # plate in the G8 cluster frame (x left, y down the face)
fz = loc[:, 2].min() - 0.004
corners = [O_GL + X * x + Y_G * y + Z_G * fz for x, y in ((FX[0], FY[0]), (FX[1], FY[0]), (FX[1], FY[1]), (FX[0], FY[1]))]
plate_P = np.array([[corners[0], corners[1], corners[2]], [corners[0], corners[2], corners[3]]])
if (np.cross(plate_P[0, 1] - plate_P[0, 0], plate_P[0, 2] - plate_P[0, 0]) @ Z_G) < 0:
    plate_P = plate_P[:, ::-1]
plate_N = np.tile(Z_G, (2, 3, 1))
plate_UV = np.full((2, 3, 2), 0.5)
print("cluster G8: x %.3f..%.3f  profundidade %.4f..%.4f m; placa a %.4f m" % (allP[:, 0].min(), allP[:, 0].max(),
                                                                                loc[:, 2].min(), loc[:, 2].max(), fz))


# ------------------------------------------------------------------ COLLADA writer
def fmt(a):
    return " ".join("%.6g" % x for x in np.asarray(a).ravel())


def normals_of(P, N):
    if N is not None:
        return N
    fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12
    return np.repeat(fn[:, None], 3, 1)


def geom_xml(name, groups):
    """groups: [(material, P[n,3,3], N, UV[n,3,2])] -> <geometry> with one <triangles> per material"""
    P = np.concatenate([g[1] for g in groups]).reshape(-1, 3)
    N = np.concatenate([normals_of(g[1], g[2]) for g in groups]).reshape(-1, 3)
    U = np.concatenate([g[3] for g in groups]).reshape(-1, 2)
    s = []
    for kind, arr, params in (("positions", P, "XYZ"), ("normals", N, "XYZ"), ("map", U, "ST")):
        s.append('        <source id="{m}-{k}">\n          <float_array id="{m}-{k}-array" count="{c}">{d}</float_array>\n'
                 '          <technique_common>\n            <accessor source="#{m}-{k}-array" count="{n}" stride="{st}">\n{p}'
                 '            </accessor>\n          </technique_common>\n        </source>\n'.format(
                     m=name, k=kind, c=arr.size, d=fmt(arr), n=len(arr), st=len(params),
                     p="".join('              <param name="%s" type="float"/>\n' % x for x in params)))
    s.append('        <vertices id="%s-vertices">\n          <input semantic="POSITION" source="#%s-positions"/>\n'
             '        </vertices>\n' % (name, name))
    base = 0
    for mat, Pg, _, _ in groups:
        n = len(Pg)
        idx = np.repeat(np.arange(base, base + 3 * n), 3)
        s.append('        <triangles material="%s-material" count="%d">\n'
                 '          <input semantic="VERTEX" source="#%s-vertices" offset="0"/>\n'
                 '          <input semantic="NORMAL" source="#%s-normals" offset="1"/>\n'
                 '          <input semantic="TEXCOORD" source="#%s-map" offset="2" set="0"/>\n'
                 '          <p>%s</p>\n        </triangles>\n' % (mat, n, name, name, name, " ".join(map(str, idx))))
        base += 3 * n
    return '    <geometry id="%s-mesh" name="%s">\n      <mesh>\n%s      </mesh>\n    </geometry>\n' % (name, name, "".join(s))


def node_xml(name, mats):
    b = "".join('              <instance_material symbol="%s-material" target="#%s-material">\n'
                '                <bind_vertex_input semantic="UVMap" input_semantic="TEXCOORD" input_set="0"/>\n'
                '              </instance_material>\n' % (m, m) for m in mats)
    return ('      <node id="%s" name="%s" type="NODE">\n        <matrix sid="transform">1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1</matrix>\n'
            '        <instance_geometry url="#%s-mesh" name="%s">\n          <bind_material>\n            <technique_common>\n%s'
            '            </technique_common>\n          </bind_material>\n        </instance_geometry>\n      </node>\n') % (name, name, name, name, b)


meshes = []      # (name, groups)
meshes.append(("g8dd_mb_volante", [("g8dd_mb_volante", Pw, Nw, Uw)]))
for k, p in props.items():
    Pn, Nn, Un = p["geo"]
    meshes.append((p["mesh"], [("g8dd_mb_ponteiro", Pn, Nn, Un)]))
groups = {}
for mat, Pg, Ng, UVg in cl_tris:
    groups.setdefault(mat, []).append((Pg, Ng, UVg))
meshes.append(("g8dd_mb_painel", [(m, np.concatenate([g[0] for g in v]), np.concatenate([normals_of(g[0], g[1]) for g in v]),
                                   np.concatenate([g[2] for g in v])) for m, v in groups.items()]))
meshes.append(("g8dd_mb_fundo", [("g8dd_mb_fundo", plate_P, plate_N, plate_UV)]))
all_mats = sorted({g[0] for _, gs in meshes for g in gs})
effects = "".join('    <effect id="%s-effect"><profile_COMMON><technique sid="common"><lambert><diffuse><color sid="diffuse">'
                  '0.1 0.1 0.1 1</color></diffuse></lambert></technique></profile_COMMON></effect>\n' % m for m in all_mats)
materials = "".join('    <material id="%s-material" name="%s"><instance_effect url="#%s-effect"/></material>\n' % (m, m, m)
                    for m in all_mats)
dae = ('<?xml version="1.0" encoding="utf-8"?>\n<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">\n'
       '  <asset>\n    <contributor><authoring_tool>G8 1800 DD _conversao_scripts/gen_cabine_mb.py (malhas do mi_v2)</authoring_tool></contributor>\n'
       '    <unit name="meter" meter="1"/>\n    <up_axis>Z_UP</up_axis>\n  </asset>\n'
       '  <library_effects>\n%s  </library_effects>\n  <library_materials>\n%s  </library_materials>\n'
       '  <library_geometries>\n%s  </library_geometries>\n'
       '  <library_visual_scenes>\n    <visual_scene id="Scene" name="Scene">\n%s    </visual_scene>\n  </library_visual_scenes>\n'
       '  <scene>\n    <instance_visual_scene url="#Scene"/>\n  </scene>\n</COLLADA>\n') % (
    effects, materials, "".join(geom_xml(n, g) for n, g in meshes),
    "".join(node_xml(n, [x[0] for x in g]) for n, g in meshes))
with open(OUT_DAE, "w", encoding="utf-8", newline="\n") as f:
    f.write(dae)
print("%s: %d kB, malhas %s" % (OUT_DAE, len(dae) // 1024, ", ".join(n for n, _ in meshes)))

# ------------------------------------------------------------------ data for gen_jbeam.py and painel_mb.html
info = {"volante": {"mesh": "g8dd_mb_volante"},
        "ponteiros": [{"key": k, "mesh": p["mesh"], "func": p["func"], "mult": p["mult"], "max": round(p["max"] * p["mult"], 1),
                       "pivot": [round(float(x), 4) for x in p["pivot"]]} for k, p in props.items()],
        "painel": "g8dd_mb_painel", "fundo": "g8dd_mb_fundo"}
json.dump(info, open(os.path.join(HERE, "cabine_mb.json"), "w", encoding="utf-8"), indent=1)
os.makedirs(os.path.join(VEH, "painel"), exist_ok=True)
with open(os.path.join(VEH, "painel", "painel_mb_geo.js"), "w", encoding="utf-8", newline="\n") as f:
    f.write("// GERADO por _conversao_scripts/gen_cabine_mb.py: mostradores do painel Mercedes no espaco da pagina\n"
            "// (1024 x 1024 = UV da arte). m = [ax, ex, dy, fy]: pagina = (ax * x + ex, dy * y + fy), com x, y em metros no\n"
            "// plano do mostrador (x para a direita do motorista, y para baixo). gauges: c = centro, len = ponteiro, a0 =\n"
            "// angulo do zero (graus, horario = crescente). lamps = janelas das luzes [x0, y0, x1, y1] em px da pagina.\n"
            "window.GEO = %s;\n" % json.dumps(geo))
print(json.dumps(geo))

# ------------------------------------------------------------------ materials (own file: gen_materials.py does not change)


def material(name, stage, **kw):
    m = {"name": name, "mapTo": name, "class": "Material", "Stages": [stage, {}, {}, {}], "doubleSided": True,
         "materialTag0": "beamng", "materialTag1": "vehicle", "version": 1.5}
    m.update(kw)
    return m


TEXP = "/vehicles/g8_1800dd/textures/"
mats = {
    # volante do mi5 (mi5_mat_019); acabamento "com aparencia de couro" do O 500 RSD 2445: um pouco menos fosco
    "g8dd_mb_volante": material("g8dd_mb_volante", {"baseColorMap": TEXP + "mb_volante.color.png",
                                                     "roughnessFactor": 0.6, "metallicFactor": 0}, dynamicCubemap=True),
    # ponteiros laranja do mi5 (mi5_mat_054), com um pouco de brilho proprio para a noite
    "g8dd_mb_ponteiro": material("g8dd_mb_ponteiro", {"baseColorFactor": [0.9, 0.16, 0.04, 1], "roughnessFactor": 0.5,
                                                       "metallicFactor": 0, "emissiveFactor": [0.45, 0.08, 0.02]}),
    # face do cluster e janelas das luzes-espia: pagina HTML (painel/painel_mb.html), como o painel Scania
    "g8dd_mb_painel": material("g8dd_mb_painel", {"baseColorMap": "@g8dd_painel_mb", "emissiveMap": "@g8dd_painel_mb",
                                                   "emissiveFactor": [0.8, 0.8, 0.8], "roughnessFactor": 0.9,
                                                   "metallicFactor": 0}),
    # display central (computador de bordo): painel/painel_mb_tela.html
    "g8dd_mb_tela": material("g8dd_mb_tela", {"baseColorMap": "@g8dd_painel_mb_tela", "emissiveMap": "@g8dd_painel_mb_tela",
                                               "emissiveFactor": [0.9, 0.9, 0.9], "roughnessFactor": 0.3,
                                               "metallicFactor": 0}),
    "g8dd_mb_fundo": material("g8dd_mb_fundo", {"baseColorFactor": [0.025, 0.026, 0.028, 1], "roughnessFactor": 0.8,
                                                 "metallicFactor": 0}),
    # invisivel: o glowMap da peca Mercedes troca o cluster Scania por este (como as luzes de gen_luzes.py)
    "g8dd_mb_oculto": material("g8dd_mb_oculto", {"baseColorFactor": [0, 0, 0, 0], "opacityFactor": 0},
                               translucent=True, translucentBlendOp="AddAlpha", castShadows=False),
}
json.dump(mats, open(os.path.join(VEH, "cabine_mb.materials.json"), "w", encoding="utf-8", newline="\n"), indent=2)

# ------------------------------------------------------------------ textures (Blender only)
try:
    import bpy
except ImportError:
    bpy = None
if bpy:
    tex = os.path.join(VEH, "textures")
    shutil.copyfile(os.path.join(SRC, "textures", "volante_mi5.color.png"), os.path.join(tex, "mb_volante.color.png"))
    im = bpy.data.images.load(os.path.join(SRC, "textures", "Painel_Instrumentos.color.png"))
    im.scale(PAGE, PAGE)
    # the game reads HTML textures as linear (no sRGB decode): a dark grey #1d1e21 came out as a light grey.
    # The page shows this picture as is, so it is stored already linearised (sRGB -> linear).
    px = np.array(im.pixels[:], np.float32).reshape(-1, 4)
    c = px[:, :3]
    px[:, :3] = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw = os.path.join(VEH, "painel", "painel_mb_fundo.png")
    im.file_format = "PNG"
    im.save()
    print("texturas: mb_volante.color.png, painel/painel_mb_fundo.png")
else:
    print("sem bpy: texturas nao copiadas (rode pelo Blender)")
