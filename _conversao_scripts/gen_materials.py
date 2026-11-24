"""Write main.materials.json / skin.materials.json from the mesh metadata and list opacity-map jobs."""
import sys, os, json, re

meta_path, veh_dir, veh, jobs_out = sys.argv[1:5]
meta = json.load(open(meta_path, encoding="utf-8"))
P = "g8dd"
TEXP = "/vehicles/%s/textures/" % veh
tex_dir = os.path.join(veh_dir, "textures")


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", os.path.splitext(s)[0].lower()).strip("_")


jobs = []


def opacity_map(color_png):
    """color_png = file name inside textures/. Returns published path of its opacity map."""
    dst = color_png.replace(".color.png", "_o.data.png")
    jobs.append([os.path.join(tex_dir, color_png), os.path.join(tex_dir, dst)])
    return TEXP + dst


METAL = {"crome": (1.0, 0.12), "crome_farol": (1.0, 0.1), "crome_fosco": (1.0, 0.35), "brushed_metal": (1.0, 0.3),
         "aro_f": (0.85, 0.3), "aro_t": (0.85, 0.3), "calotas": (0.9, 0.25)}
ROUGH = {"pirelli_fr01": 0.85, "black_piano": 0.15, "tecido_03": 0.9, "cortinas": 0.9, "piso": 0.7,
         "piso_int": 0.7, "painel_plastico": 0.55, "plastico": 0.6}

# lamp: (electric/function, emissive tint, nits) ; tailbrake gets an extra intense layer for the brakes
# cabin parts whose PBSU faces point away from the driver (seen as holes in the cab)
TWO_SIDED = {"instrumental_scania_euro_6"}
# 16/11/2026: brighter, nearer the stock LED lamps (us_semi_lights: 7500 nits on, 10000 intense)
LAMP = {"lowbeam": ("lowhighbeam", [1, 1, 1], 6000), "highbeam": ("highbeam", [1, 1, 1], 9000),
        "tail": ("lowhighbeam", [1, 0.06, 0.03], 1200), "tailbrake": (None, [1, 0.06, 0.03], 1200),
        "signal_L": ("signal_L", [1, 0.35, 0.0], 6000), "signal_R": ("signal_R", [1, 0.35, 0.0], 6000),
        "reverse": ("reverse", [1, 1, 1], 1500), "marker": ("lowhighbeam", [1, 0.6, 0.1], 1500)}
LAMP_BRAKE = 7000       # tailbrake with the brake on


def stage0(**kw):
    return {k: v for k, v in kw.items() if v is not None}


def material(name, st, **extra):
    m = {"name": name, "mapTo": name, "class": "Material", "Stages": [st, {}, {}, {}],
         "dynamicCubemap": True, "materialTag0": "beamng", "materialTag1": "vehicle", "version": 1.5}
    m.update(extra)
    return m


def apply_mode(m, mode, color_png, two_sided=False):
    if mode == "alpha":
        m["Stages"][0]["opacityMap"] = opacity_map(color_png)
        m.update({"alphaTest": True, "alphaRef": 100})
        two_sided = True
    elif mode == "glass":
        m["Stages"][0]["opacityMap"] = opacity_map(color_png)
        # Glass: the camera sits inside the bus, and the dynamic cubemap captured there sprinkled the
        # reflections with black dots ("vidro com chuva", 11/2026). The doubled PBSU glass layers are removed by
        # fix_vidros_dae.py, so one doubleSided layer serves inside and outside.  With a sky cubemap
        # (global_cubemap_metalblurred) that layer reflected the bright sky, with the black dots, and the
        # windscreen and side windows looked milky white from the driver's seat ("parabrisa branco", 14/11/2026).
        # BlackSkyCubemap is what the vanilla citybus uses on its interior glass: no environment reflection, so the
        # glass is just the dark tint of the texture; sun highlights (pixelSpecular) stay.  From outside the
        # difference is small because the tint is already dark.
        m["Stages"][0].update({"metallicFactor": 1.0, "roughnessFactor": 0.06, "pixelSpecular": True})
        m.update({"translucent": True, "translucentBlendOp": "PreMulAlpha", "translucentRecvShadows": True,
                  "castShadows": False, "dynamicCubemap": False, "cubemap": "BlackSkyCubemap",
                  "alphaRef": 0})
        two_sided = True
    if two_sided:
        m["doubleSided"] = True
    return m


main, skins, glow = {}, {}, {}
for name, d in sorted(meta["materials"].items()):
    kind, mode = d["kind"], d.get("mode", "opaque")
    if kind == "color":
        main[name] = material(name, stage0(baseColorFactor=d["color"] + [1], roughnessFactor=0.6, metallicFactor=0))
        continue
    if kind == "paint":
        png = "skin_" + slug(meta["default_skin"]) + ".color.png"
        st = stage0(baseColorMap=TEXP + png, roughnessFactor=0.25 if mode == "opaque" else 0.05,
                    metallicFactor=0.0 if mode == "opaque" else 1.0, clearCoatFactor=1 if mode == "opaque" else None)
        main[name] = apply_mode(material(name, st), mode, png)
        for f, spng in meta["skins"].items():
            skin = slug(f)
            sn = "%s.skin.%s" % (name, skin)
            st = dict(st, baseColorMap=TEXP + spng)
            skins[sn] = apply_mode(material(sn, st), mode, spng)
        continue
    png = meta["textures"][d["tex"]]
    s = slug(d["tex"])
    metal, rough = METAL.get(s, (0.0, ROUGH.get(s, 0.65)))
    if kind == "emissive":
        st = stage0(baseColorMap=TEXP + png, emissiveMap=TEXP + png, emissiveFactor=[1, 1, 1],
                    emissiveIntensityNits=60, roughnessFactor=0.4, metallicFactor=0)
        main[name] = apply_mode(material(name, st), mode, png)
        continue
    if kind == "lamp":
        lamp = d["lamp"]
        if s == "lanterna" and lamp.startswith("signal"):
            # 16/11/2026: these rear-lamp faces hold part of the red chevron, not the amber LEDs; the signal
            # (and reverse) light is the LED-strip overlay of gen_luzes.py, so they glow like the rest
            lamp = "tailbrake"
        func, tint, nits = LAMP[lamp]
        # 16/11/2026 "tudo muito plastico": a glass layer (clear coat, mirror smooth) over every lamp, and
        # pixelSpecular, as on the stock lights (us_semi_lights*); reflectors stay metallic
        base = stage0(baseColorMap=TEXP + png, roughnessFactor=0.05, metallicFactor=metal, clearCoatFactor=1,
                      clearCoatRoughnessFactor=0, pixelSpecular=True)
        if s == "lanterna":     # the red LED shapes are painted full red: darker, a tinted lens when off
            base["baseColorFactor"] = [0.55, 0.55, 0.55, 1]
        main[name] = apply_mode(material(name, dict(base)), mode, png, True)
        # glow pictures: focoN for foco; lanternaon (only the red LED shapes) for the rear lamp, whose own
        # picture has a grey lens that glowed pink
        emap = (TEXP + meta["textures"].get("focoN.png", png) if s == "foco" else
                TEXP + meta["textures"].get("lanternaon.png", png) if s == "lanterna" else TEXP + png)
        on = dict(base, emissiveMap=emap, emissiveFactor=tint, emissiveIntensityNits=nits)
        main[name + "_on"] = apply_mode(material(name + "_on", on), mode, png, True)
        g = {"off": name, "on": name + "_on"}
        if lamp == "tailbrake":
            main[name + "_on_intense"] = apply_mode(
                material(name + "_on_intense", dict(on, emissiveIntensityNits=LAMP_BRAKE)), mode, png, True)
            g.update({"simpleFunction": {"lowhighbeam": 0.4, "brakelights": 0.6}, "on_intense": name + "_on_intense"})
        else:
            g["simpleFunction"] = func
        glow[name] = g
        continue
    if mode == "glass":
        metal, rough = 1.0, 0.05
    st = stage0(baseColorMap=TEXP + png, roughnessFactor=rough, metallicFactor=metal)
    main[name] = apply_mode(material(name, st), mode, png, d.get("twosided", False) or s in TWO_SIDED)

# Instrument cluster face (15/11/2026): the dial face (_cockpit_panel_, fix_painel_dae.py), its housing (base.001)
# and the display/lamp holes (g8dd_painel.dae, gen_painel_dae.py) all use this material with the UV layout of
# instrumental_scania_euro_6.  Its texture is now the HTML page of the on-board computer
# (lua/controller/g8_painel.lua -> painel/painel.html), which draws that same picture as background plus the
# display, the digital readouts and the warning lamps.  Emissive so it can be read at night (lit display).
PAINEL = P + "_instrumental_scania_euro_6"
if PAINEL in main:
    main[PAINEL]["Stages"][0] = {"baseColorMap": "@g8dd_painel", "emissiveMap": "@g8dd_painel",
                                 "emissiveFactor": [0.8, 0.8, 0.8], "roughnessFactor": 0.65, "metallicFactor": 0.0}

# Multimedia screen (16/11/2026): g8dd_central.dae (gen_central_dae.py), HTML texture @g8dd_central drawn by
# central/central.html (navigation map of the game, clock), fed by lua/controller/g8_central.lua.  Like the stock
# vivace/etk800 screens: dark base colour, the picture only as emissive (with the picture also as base colour the
# cabin light washed it out), matte enough not to mirror the sky.
main[P + "_central_tela"] = material(P + "_central_tela", stage0(
    baseColorFactor=[0.03, 0.03, 0.03, 1], emissiveMap="@g8dd_central", emissiveFactor=[1, 1, 1],
    roughnessFactor=0.9, metallicFactor=0.0))

# dedupe opacity jobs
seen, uj = set(), []
for j in jobs:
    if j[1] not in seen:
        seen.add(j[1])
        uj.append(j)
json.dump(main, open(os.path.join(veh_dir, "main.materials.json"), "w", encoding="utf-8"), indent=2)
json.dump(skins, open(os.path.join(veh_dir, "skin.materials.json"), "w", encoding="utf-8"), indent=2)
json.dump(uj, open(jobs_out, "w", encoding="utf-8"), indent=1)
json.dump(glow, open(jobs_out.replace(".json", "_glow.json"), "w", encoding="utf-8"), indent=1)
print("materials", len(main), "skins", len(skins), "opacity jobs", len(uj), "glow", len(glow))
