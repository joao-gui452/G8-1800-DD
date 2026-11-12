"""Minimal .3ds reader: objects (verts, faces, uvs, face materials) and materials."""
import struct


def _cstr(data, off):
    end = data.index(b"\0", off)
    raw = data[off:end]
    try:
        s = raw.decode("utf-8")
    except UnicodeDecodeError:
        s = raw.decode("latin-1")
    return s, end + 1


def _chunks(data, start, end):
    off = start
    while off + 6 <= end:
        cid, clen = struct.unpack_from("<HI", data, off)
        if clen < 6 or off + clen > end:
            break
        yield cid, off + 6, off + clen
        off += clen


def _color(data, s, e):
    col = None
    for cid, cs, ce in _chunks(data, s, e):
        if cid in (0x0010, 0x0013):
            col = struct.unpack_from("<3f", data, cs)
        elif cid in (0x0011, 0x0012) and col is None:
            col = tuple(c / 255.0 for c in struct.unpack_from("<3B", data, cs))
    return col


def _pct(data, s, e):
    for cid, cs, ce in _chunks(data, s, e):
        if cid == 0x0030:
            return struct.unpack_from("<H", data, cs)[0] / 100.0
        if cid == 0x0031:
            return struct.unpack_from("<f", data, cs)[0] / 100.0
    return None


def _map(data, s, e):
    m = {}
    for cid, cs, ce in _chunks(data, s, e):
        if cid == 0xA300:
            m["file"], _ = _cstr(data, cs)
        elif cid == 0x0030:
            m["amount"] = struct.unpack_from("<H", data, cs)[0] / 100.0
        elif cid == 0xA354:
            m["uscale"] = struct.unpack_from("<f", data, cs)[0]
        elif cid == 0xA356:
            m["vscale"] = struct.unpack_from("<f", data, cs)[0]
        elif cid == 0xA358:
            m["uoff"] = struct.unpack_from("<f", data, cs)[0]
        elif cid == 0xA35A:
            m["voff"] = struct.unpack_from("<f", data, cs)[0]
    return m


def _material(data, s, e):
    mat = {}
    for cid, cs, ce in _chunks(data, s, e):
        if cid == 0xA000:
            mat["name"], _ = _cstr(data, cs)
        elif cid == 0xA010:
            mat["ambient"] = _color(data, cs, ce)
        elif cid == 0xA020:
            mat["diffuse"] = _color(data, cs, ce)
        elif cid == 0xA030:
            mat["specular"] = _color(data, cs, ce)
        elif cid == 0xA040:
            mat["shininess"] = _pct(data, cs, ce)
        elif cid == 0xA050:
            mat["transparency"] = _pct(data, cs, ce)
        elif cid == 0xA081:
            mat["twosided"] = True
        elif cid == 0xA084:
            mat["selfillum"] = _pct(data, cs, ce)
        elif cid == 0xA200:
            mat["tex"] = _map(data, cs, ce)
        elif cid == 0xA210:
            mat["opacity_map"] = _map(data, cs, ce)
        elif cid == 0xA230:
            mat["bump_map"] = _map(data, cs, ce)
        elif cid == 0xA220:
            mat["refl_map"] = _map(data, cs, ce)
    return mat


def _trimesh(data, s, e):
    obj = {"verts": [], "faces": [], "uvs": [], "facemats": [], "matrix": None}
    for cid, cs, ce in _chunks(data, s, e):
        if cid == 0x4110:
            n = struct.unpack_from("<H", data, cs)[0]
            fl = struct.unpack_from("<%df" % (n * 3), data, cs + 2)
            obj["verts"] = [fl[i:i + 3] for i in range(0, n * 3, 3)]
        elif cid == 0x4140:
            n = struct.unpack_from("<H", data, cs)[0]
            fl = struct.unpack_from("<%df" % (n * 2), data, cs + 2)
            obj["uvs"] = [fl[i:i + 2] for i in range(0, n * 2, 2)]
        elif cid == 0x4160:
            obj["matrix"] = struct.unpack_from("<12f", data, cs)
        elif cid == 0x4120:
            n = struct.unpack_from("<H", data, cs)[0]
            raw = struct.unpack_from("<%dH" % (n * 4), data, cs + 2)
            obj["faces"] = [raw[i:i + 3] for i in range(0, n * 4, 4)]
            sub = cs + 2 + n * 8
            for scid, scs, sce in _chunks(data, sub, ce):
                if scid == 0x4130:
                    name, o = _cstr(data, scs)
                    k = struct.unpack_from("<H", data, o)[0]
                    idx = struct.unpack_from("<%dH" % k, data, o + 2)
                    obj["facemats"].append((name, idx))
                elif scid == 0x4150:
                    obj["smooth"] = struct.unpack_from("<%dI" % n, data, scs)
    return obj


def read(path):
    with open(path, "rb") as f:
        data = f.read()
    cid, clen = struct.unpack_from("<HI", data, 0)
    assert cid == 0x4D4D, "not a 3ds file"
    objects, materials = [], []
    for cid, cs, ce in _chunks(data, 6, clen):
        if cid != 0x3D3D:
            continue
        for ecid, ecs, ece in _chunks(data, cs, ce):
            if ecid == 0xAFFF:
                materials.append(_material(data, ecs, ece))
            elif ecid == 0x4000:
                name, o = _cstr(data, ecs)
                for ocid, ocs, oce in _chunks(data, o, ece):
                    if ocid == 0x4100:
                        obj = _trimesh(data, ocs, oce)
                        obj["name"] = name
                        objects.append(obj)
    return objects, materials
