"""Static cross-reference checks for the generated vehicle."""
import sys, os, json, re, glob, zipfile

veh_dir, common_zip = sys.argv[1], sys.argv[2]
errors, warns = [], []
parts = {}
for f in glob.glob(os.path.join(veh_dir, "*.jbeam")):
    d = json.load(open(f, encoding="utf-8"))
    for k, v in d.items():
        if k in parts:
            errors.append("duplicate part " + k)
        parts[k] = v

# common part names (slot defaults that are not ours)
common_parts = set()
with zipfile.ZipFile(common_zip) as z:
    for n in z.namelist():
        if n.endswith(".jbeam") and ("lightEmitters" in n or "sound" in n.lower() or "horn" in n.lower()):
            txt = z.read(n).decode("utf-8", "replace")
            common_parts.update(re.findall(r'^\s{0,4}"([A-Za-z0-9_]+)"\s*:\s*\{', txt, re.M))

# nodes / groups
nodes, groups = {}, set()
for pn, p in parts.items():
    rows = p.get("nodes", [])
    cur_group = ""
    for r in rows[1:]:
        if isinstance(r, dict):
            if "group" in r:
                cur_group = r["group"]
            continue
        name = r[0]
        if name in nodes:
            errors.append("duplicate node %s (%s and %s)" % (name, nodes[name], pn))
        nodes[name] = pn
        g = r[4].get("group", cur_group) if len(r) > 4 and isinstance(r[4], dict) else cur_group
        for gg in (g if isinstance(g, list) else [g]):
            if gg:
                groups.add(gg)
for pn, p in parts.items():
    for r in p.get("pressureWheels", [])[1:]:
        if isinstance(r, list):
            groups.update([r[1], r[2]])


def need(n, where):
    if n not in nodes:
        errors.append("missing node %s in %s" % (n, where))


for pn, p in parts.items():
    for sec, cols in (("beams", 2), ("triangles", 3), ("hydros", 2)):
        for r in p.get(sec, [])[1:]:
            if isinstance(r, list):
                for n in r[:cols]:
                    need(n, pn + "." + sec)
    for r in p.get("pressureWheels", [])[1:]:
        if isinstance(r, list):
            for n in (r[3], r[4], r[6]):
                need(n, pn + ".pressureWheels")
            for k, v in (r[8] if len(r) > 8 else {}).items():
                if k.endswith(":"):
                    need(v, pn + ".pressureWheels." + k)
    for r in p.get("props", [])[1:]:
        if isinstance(r, list):
            for n in r[2:5]:
                need(n, pn + ".props")
    for r in p.get("camerasInternal", [])[1:]:
        if isinstance(r, list):
            for n in r[5:11]:
                need(n, pn + ".camerasInternal")
    for r in p.get("refNodes", [])[1:]:
        for n in r:
            need(n, pn + ".refNodes")
    for r in p.get("flexbodies", [])[1:]:
        if isinstance(r, list):
            for g in r[1]:
                if g not in groups:
                    errors.append("flexbody %s group %s not defined" % (r[0], g))
    for r in p.get("slots2", [])[1:]:
        default = r[3]
        if default and default not in parts and default not in common_parts:
            errors.append("slot %s default part %s not found" % (r[0], default))
        opts = r[5] if len(r) > 5 else {}
        for k, v in opts.get("variables", {}).items():
            if k.startswith("$node"):
                need(v, pn + ".slot " + r[0])
    for k in ("torqueReactionNodes:",):
        for sub in ("mainEngine", "torsionReactorR"):
            for n in p.get(sub, {}).get(k, []):
                need(n, pn + "." + sub)

# meshes / materials in the DAE
dae = open(os.path.join(veh_dir, "g8dd.dae"), encoding="utf-8").read()
dae_nodes = set(re.findall(r'<node id="([^"]+)"', dae))
dae_mats = set(re.findall(r'<material id="[^"]+" name="([^"]+)"', dae))
for pn, p in parts.items():
    for r in p.get("flexbodies", [])[1:]:
        if isinstance(r, list) and r[0] not in dae_nodes:
            errors.append("flexbody mesh %s missing in DAE" % r[0])
    for r in p.get("props", [])[1:]:
        if isinstance(r, list) and r[1] not in dae_nodes:
            errors.append("prop mesh %s missing in DAE" % r[1])
mats = json.load(open(os.path.join(veh_dir, "main.materials.json"), encoding="utf-8"))
skins = json.load(open(os.path.join(veh_dir, "skin.materials.json"), encoding="utf-8"))
for m in dae_mats:
    if m not in mats:
        errors.append("DAE material %s has no materials.json entry" % m)
for pn, p in parts.items():
    for k, g in p.get("glowMap", {}).items():
        for kk in ("off", "on", "on_intense"):
            if kk in g and g[kk] not in mats:
                errors.append("glowMap %s -> %s missing" % (k, g[kk]))
        if k not in dae_mats:
            warns.append("glowMap key %s not used in DAE" % k)
for m in list(mats.values()) + list(skins.values()):
    for st in m["Stages"]:
        for k, v in st.items():
            if k.endswith("Map") and isinstance(v, str):
                path = os.path.join(veh_dir, *v.split("/")[3:])
                if not os.path.exists(path):
                    errors.append("texture missing for %s.%s: %s" % (m["name"], k, v))

print("parts", len(parts), "nodes", len(nodes), "groups", len(groups), "dae meshes", len(dae_nodes), "dae materials", len(dae_mats))
print("ERRORS", len(errors))
for e in errors[:60]:
    print("  E", e)
print("WARNINGS", len(warns))
for w in warns[:30]:
    print("  W", w)
