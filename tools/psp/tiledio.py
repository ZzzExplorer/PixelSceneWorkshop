"""Minimal but complete Tiled IO: TSX, TMX, .tiled-project and object templates.

Written by hand on purpose:
  * no third-party dependency (pytmx is not installed and does not handle
    collection-of-images tilesets anyway),
  * reading is tolerant of the encodings Tiled writes by default
    (csv / base64 + none|zlib|gzip|zstd),
  * writing produces the same structures Tiled itself produces so the files
    round-trip through the editor.
"""
from __future__ import annotations

import base64
import gzip
import json
import math
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

FLIP_H = 0x80000000
FLIP_V = 0x40000000
FLIP_D = 0x20000000
GID_MASK = 0x1FFFFFFF
ROTATE_H = 0x10000000   # 90 deg clockwise (hex maps only, kept for completeness)


# --------------------------------------------------------------------- utils
def xml_escape(value: str) -> str:
    return (str(value).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def pretty_write(path: Path, root: ET.Element) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        ET.indent(root, space=" ")
    except AttributeError:  # pragma: no cover
        pass
    xml = ET.tostring(root, encoding="unicode")
    path.write_text('<?xml version="1.0" encoding="UTF-8"?>\n' + xml + "\n", encoding="utf-8")


# ------------------------------------------------------------------ property
def prop_xml(prop: dict) -> str:
    name = xml_escape(prop["name"])
    ptype = prop.get("type", "string")
    value = prop.get("value", "")
    if ptype == "bool":
        value = "true" if value in (True, "true", "True", 1) else "false"
    if value is None:
        value = ""
    extra = ""
    if prop.get("propertytype"):
        extra += f' propertytype="{xml_escape(prop["propertytype"])}"'
    if prop.get("class"):
        # class-valued property
        return (f'<property name="{name}" type="class" propertytype="{xml_escape(prop["propertytype"])}"'
                f'{extra}>' + "".join(prop_xml(p) for p in prop.get("properties", [])) + "</property>")
    if ptype == "file":
        return f'<property name="{name}" type="file"{extra} value="{xml_escape(value)}"/>'
    return f'<property name="{name}" type="{ptype}"{extra} value="{xml_escape(value)}"/>'


# ------------------------------------------------------------------- tileset
@dataclass
class TilesetInfo:
    """Resolved tileset: enough information to draw tiles and to map gids."""
    firstgid: int
    name: str
    source: str | None                    # relative path to .tsx (None if embedded)
    tilewidth: int
    tileheight: int
    columns: int
    tilecount: int
    image: str | None = None              # relative image path (image tileset)
    image_width: int = 0
    image_height: int = 0
    margin: int = 0
    spacing: int = 0
    objectalignment: str = "unspecified"
    collection: bool = False
    tiles: dict[int, dict] = field(default_factory=dict)   # local id -> {image,width,height,type,properties}
    properties: dict = field(default_factory=dict)

    def tile_size(self, tile_id: int) -> tuple[int, int]:
        t = self.tiles.get(tile_id)
        if t and t.get("image"):
            return int(t.get("width", self.tilewidth)), int(t.get("height", self.tileheight))
        return self.tilewidth, self.tileheight

    def source_rect(self, tile_id: int) -> tuple[int, int, int, int]:
        w, h = self.tile_size(tile_id)
        if self.collection:
            return (0, 0, w, h)
        cols = max(1, self.columns)
        col = tile_id % cols
        row = tile_id // cols
        x = self.margin + col * (self.tilewidth + self.spacing)
        y = self.margin + row * (self.tileheight + self.spacing)
        return (x, y, w, h)


def _props_from_xml(node: ET.Element | None) -> dict:
    out: dict[str, Any] = {}
    if node is None:
        return out
    for p in node.findall("property"):
        value = p.get("value")
        ptype = p.get("type", "string")
        if p.find("properties") is not None:
            value = _props_from_xml(p)
        elif ptype == "int":
            value = int(value)
        elif ptype == "float":
            value = float(value)
        elif ptype == "bool":
            value = value == "true"
        out[p.get("name")] = value
    return out


def read_tileset(path: Path, firstgid: int = 1) -> TilesetInfo:
    root = ET.parse(path).getroot()
    ts = TilesetInfo(
        firstgid=firstgid,
        name=root.get("name", path.stem),
        source=path,
        tilewidth=int(root.get("tilewidth", 0)),
        tileheight=int(root.get("tileheight", 0)),
        columns=int(root.get("columns", 0)),
        tilecount=int(root.get("tilecount", 0)),
        margin=int(root.get("margin", 0)),
        spacing=int(root.get("spacing", 0)),
        objectalignment=root.get("objectalignment", "unspecified"),
        properties=_props_from_xml(root.find("properties")),
    )
    img = root.find("image")
    if img is not None:
        ts.image = str((path.parent / img.get("source")).resolve())
        ts.image_width = int(img.get("width", 0))
        ts.image_height = int(img.get("height", 0))
    else:
        ts.collection = True
    for t in root.findall("tile"):
        tid = int(t.get("id"))
        timg = t.find("image")
        entry = {
            "type": t.get("type", ""),
            "properties": _props_from_xml(t.find("properties")),
        }
        if timg is not None:
            entry["image"] = str((path.parent / timg.get("source")).resolve())
            entry["width"] = int(timg.get("width", ts.tilewidth))
            entry["height"] = int(timg.get("height", ts.tileheight))
            entry["trans"] = timg.get("trans")
        ts.tiles[tid] = entry
    if ts.collection and not ts.columns:
        ts.columns = 0
    return ts


def write_image_tileset(path: Path, *, name: str, image: str, image_width: int, image_height: int,
                        tilewidth: int, tileheight: int, columns: int, tilecount: int,
                        margin: int = 0, spacing: int = 0, tiles: list[dict] | None = None,
                        properties: list[dict] | None = None,
                        objectalignment: str | None = None,
                        grid: tuple[int, int] | None = None,
                        tiledversion: str = "1.10.2") -> Path:
    attrs = [("version", "1.10"), ("tiledversion", tiledversion), ("name", name),
             ("tilewidth", str(tilewidth)), ("tileheight", str(tileheight)),
             ("margin", str(margin)), ("spacing", str(spacing)),
             ("tilecount", str(tilecount)), ("columns", str(columns))]
    if objectalignment:
        attrs.append(("objectalignment", objectalignment))
    head = "<tileset " + " ".join(f'{k}="{xml_escape(v)}"' for k, v in attrs) + ">"
    parts = [head]
    if grid:
        parts.append(f' <grid orientation="orthogonal" width="{grid[0]}" height="{grid[1]}"/>')
    if properties:
        parts.append(" <properties>")
        parts += ["  " + prop_xml(p) for p in properties]
        parts.append(" </properties>")
    parts.append(f' <image source="{xml_escape(image)}" width="{image_width}" height="{image_height}"/>')
    for t in (tiles or []):
        attrs = f' id="{t["id"]}"'
        if t.get("type"):
            attrs += f' type="{xml_escape(t["type"])}"'
        if t.get("probability") is not None:
            attrs += f' probability="{t["probability"]}"'
        if t.get("properties"):
            parts.append(f" <tile{attrs}>")
            parts.append("  <properties>")
            parts += ["   " + prop_xml(p) for p in t["properties"]]
            parts.append("  </properties>")
            parts.append(" </tile>")
        else:
            parts.append(f" <tile{attrs}/>")
    parts.append("</tileset>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('<?xml version="1.0" encoding="UTF-8"?>\n' + "\n".join(parts) + "\n", encoding="utf-8")
    return path


def write_collection_tileset(path: Path, *, name: str, tiles: list[dict], grid: int = 16,
                             properties: list[dict] | None = None,
                             objectalignment: str = "bottomleft",
                             tiledversion: str = "1.10.2") -> Path:
    """tiles: [{id, image, width, height, type?, properties?}] paths relative to the .tsx"""
    parts = [f'<tileset version="1.10" tiledversion="{tiledversion}" name="{xml_escape(name)}" '
             f'tilewidth="0" tileheight="0" tilecount="{len(tiles)}" columns="0" '
             f'objectalignment="{objectalignment}">',
             f' <grid orientation="orthogonal" width="{grid}" height="{grid}"/>']
    if properties:
        parts.append(" <properties>")
        parts += ["  " + prop_xml(p) for p in properties]
        parts.append(" </properties>")
    for t in sorted(tiles, key=lambda x: x["id"]):
        attrs = f' id="{t["id"]}"'
        if t.get("type"):
            attrs += f' type="{xml_escape(t["type"])}"'
        parts.append(f" <tile{attrs}>")
        if t.get("properties"):
            parts.append("  <properties>")
            parts += ["   " + prop_xml(p) for p in t["properties"]]
            parts.append("  </properties>")
        parts.append(f'  <image source="{xml_escape(t["image"])}" width="{t["width"]}" height="{t["height"]}"/>')
        parts.append(" </tile>")
    parts.append("</tileset>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('<?xml version="1.0" encoding="UTF-8"?>\n' + "\n".join(parts) + "\n", encoding="utf-8")
    return path


# --------------------------------------------------------------------- layer
@dataclass
class TileLayer:
    name: str
    data: list[int]
    width: int
    height: int
    opacity: float = 1.0
    visible: bool = True
    properties: dict = field(default_factory=dict)
    locked: bool = False


@dataclass
class MapObject:
    id: int
    name: str
    type: str
    x: float
    y: float
    width: float = 0
    height: float = 0
    gid: int = 0
    rotation: float = 0
    visible: bool = True
    properties: dict = field(default_factory=dict)
    shape: str = "rect"           # rect | point | ellipse | polygon | polyline
    points: list[tuple[float, float]] = field(default_factory=list)


@dataclass
class ObjectLayer:
    name: str
    objects: list[MapObject]
    color: str | None = None
    visible: bool = True
    opacity: float = 1.0


@dataclass
class TiledMap:
    width: int
    height: int
    tilewidth: int
    tileheight: int
    properties: dict = field(default_factory=dict)
    tilesets: list[TilesetInfo] = field(default_factory=list)
    tile_layers: list[TileLayer] = field(default_factory=list)
    object_layers: list[ObjectLayer] = field(default_factory=list)
    source_path: Path | None = None

    # -- lookup -----------------------------------------------------------
    def tileset_for(self, gid: int) -> TilesetInfo | None:
        g = gid & GID_MASK
        best = None
        for ts in self.tilesets:
            if ts.firstgid <= g and (best is None or ts.firstgid > best.firstgid):
                best = ts
        return best

    def resolve(self, gid: int) -> tuple[TilesetInfo | None, int, dict]:
        ts = self.tileset_for(gid)
        if not ts:
            return None, 0, {}
        raw = gid & 0xFFFFFFFF
        return ts, (raw & GID_MASK) - ts.firstgid, {
            "flipH": bool(raw & FLIP_H),
            "flipV": bool(raw & FLIP_V),
            "flipD": bool(raw & FLIP_D),
        }

    def object_layer(self, name: str) -> ObjectLayer | None:
        for l in self.object_layers:
            if l.name == name:
                return l
        return None

    def tile_layer(self, name: str) -> TileLayer | None:
        for l in self.tile_layers:
            if l.name == name:
                return l
        return None


def _decode_layer_data(node: ET.Element, width: int, height: int) -> list[int]:
    data = node.find("data")
    if data is None:
        return [0] * (width * height)
    enc = data.get("encoding", "xml")
    comp = data.get("compression")
    if enc == "csv":
        text = (data.text or "").strip()
        vals = [int(v) for v in text.replace("\n", ",").split(",") if v.strip() != ""]
    elif enc == "base64":
        raw = base64.b64decode((data.text or "").strip())
        if comp == "zlib":
            raw = zlib.decompress(raw)
        elif comp == "gzip":
            raw = gzip.decompress(raw)
        elif comp == "zstd":
            try:
                import zstandard as zstd  # type: ignore
            except ImportError as exc:  # pragma: no cover
                raise RuntimeError("map uses zstd compression; pip install zstandard") from exc
            raw = zstd.ZstdDecompressor().decompress(raw)
        elif comp:
            raise RuntimeError(f"unsupported compression: {comp}")
        vals = list(memoryview(raw).cast("I")) if len(raw) % 4 == 0 else []
    else:  # xml tile list
        vals = [int(t.get("gid", 0)) for t in data.findall("tile")]
    if len(vals) < width * height:
        vals += [0] * (width * height - len(vals))
    return vals[:width * height]


def read_map(path: Path) -> TiledMap:
    path = Path(path)
    root = ET.parse(path).getroot()
    m = TiledMap(
        width=int(root.get("width")),
        height=int(root.get("height")),
        tilewidth=int(root.get("tilewidth")),
        tileheight=int(root.get("tileheight")),
        properties=_props_from_xml(root.find("properties")),
        source_path=path,
    )
    for tsn in root.findall("tileset"):
        src = tsn.get("source")
        firstgid = int(tsn.get("firstgid", 1))
        if src:
            ts = read_tileset((path.parent / src).resolve(), firstgid)
        else:
            ts = _read_embedded_tileset(tsn, firstgid, path.parent)
        m.tilesets.append(ts)
    for layer in root.findall("layer"):
        m.tile_layers.append(TileLayer(
            name=layer.get("name", ""),
            data=_decode_layer_data(layer, m.width, m.height),
            width=int(layer.get("width", m.width)),
            height=int(layer.get("height", m.height)),
            opacity=float(layer.get("opacity", 1)),
            visible=layer.get("visible", "1") != "0",
            properties=_props_from_xml(layer.find("properties")),
            locked=layer.get("locked", "0") == "1",
        ))
    for og in root.findall("objectgroup"):
        ol = ObjectLayer(name=og.get("name", ""), objects=[], color=og.get("color"),
                         visible=og.get("visible", "1") != "0",
                         opacity=float(og.get("opacity", 1)))
        for o in og.findall("object"):
            props = _props_from_xml(o.find("properties"))
            shape = "rect"
            points: list[tuple[float, float]] = []
            if o.find("point") is not None:
                shape = "point"
            elif o.find("ellipse") is not None:
                shape = "ellipse"
            elif o.find("polygon") is not None:
                shape = "polygon"
                points = [(float(p.get("x")), float(p.get("y"))) for p in o.find("polygon")]  # type: ignore
            elif o.find("polyline") is not None:
                shape = "polyline"
                points = [(float(p.get("x")), float(p.get("y"))) for p in o.find("polyline")]  # type: ignore

            fields = {
                "name": o.get("name", ""),
                "type": o.get("type", "") or o.get("class", ""),
                "width": float(o.get("width", 0)), "height": float(o.get("height", 0)),
                "gid": int(o.get("gid", 0)), "rotation": float(o.get("rotation", 0)),
                "visible": o.get("visible", "1") != "0",
            }
            tpl_ref = o.get("template")
            if tpl_ref:
                # Objects placed from a template only store their overrides;
                # the rest (gid, size, default properties) lives in the .tx file.
                fields, props = _merge_template(fields, props, tpl_ref, path, m)
            ol.objects.append(MapObject(
                id=int(o.get("id", 0)), name=fields["name"], type=fields["type"],
                x=float(o.get("x", 0)), y=float(o.get("y", 0)),
                width=fields["width"], height=fields["height"],
                gid=fields["gid"], rotation=fields["rotation"],
                visible=fields["visible"], properties=props, shape=shape, points=points,
            ))
        m.object_layers.append(ol)
    return m


def read_object_template(path: Path) -> dict:
    """Read a Tiled object template (.tx, JSON)."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _merge_template(fields: dict, props: dict, tpl_ref: str, map_path: Path,
                    tmap: "TiledMap") -> tuple[dict, dict]:
    """Resolve a template reference into concrete object fields."""
    tpl_path = (Path(map_path).parent / tpl_ref).resolve()
    if not tpl_path.exists():
        return fields, props
    try:
        data = read_object_template(tpl_path)
    except Exception:  # noqa: BLE001 - a broken template must not kill the export
        return fields, props
    tpl_obj = data.get("object", {})
    merged = dict(fields)
    if not merged.get("gid"):
        tpl_gid = int(tpl_obj.get("gid", 0) or 0)
        if tpl_gid:
            merged["gid"] = _remap_template_gid(tpl_gid, data.get("tileset") or {},
                                                tpl_path.parent, tmap)
    for key in ("width", "height", "rotation"):
        if not merged.get(key):
            merged[key] = float(tpl_obj.get(key, 0) or 0)
    if not merged.get("type"):
        merged["type"] = tpl_obj.get("type", "") or tpl_obj.get("class", "")
    if not merged.get("name"):
        merged["name"] = tpl_obj.get("name", "")
    tpl_props = {}
    for p in tpl_obj.get("properties", []):
        tpl_props[p.get("name")] = p.get("value")
    tpl_props.update(props)
    return merged, tpl_props


def _remap_template_gid(tpl_gid: int, tpl_tileset: dict, base: Path, tmap: "TiledMap") -> int:
    """The gid inside a template is relative to its own tileset (firstgid 1)."""
    tpl_firstgid = int(tpl_tileset.get("firstgid", 1) or 1)
    local_id = (tpl_gid & GID_MASK) - tpl_firstgid
    src = tpl_tileset.get("source")
    if not src:
        return tpl_gid
    wanted = (base / src).resolve()
    target = None
    for ts in tmap.tilesets:
        if ts.source and Path(ts.source).resolve() == wanted:
            target = ts
            break
    if target is None:                      # fall back to a name match
        for ts in tmap.tilesets:
            if ts.source and Path(ts.source).name == Path(src).name:
                target = ts
                break
    if target is None:
        return tpl_gid
    return target.firstgid + local_id


def _read_embedded_tileset(node: ET.Element, firstgid: int, base: Path) -> TilesetInfo:
    ts = TilesetInfo(firstgid=firstgid, name=node.get("name", ""), source=None,
                     tilewidth=int(node.get("tilewidth", 0)), tileheight=int(node.get("tileheight", 0)),
                     columns=int(node.get("columns", 0)), tilecount=int(node.get("tilecount", 0)),
                     margin=int(node.get("margin", 0)), spacing=int(node.get("spacing", 0)),
                     objectalignment=node.get("objectalignment", "unspecified"))
    img = node.find("image")
    if img is not None:
        ts.image = str((base / img.get("source", "")).resolve())
        ts.image_width = int(img.get("width", 0))
        ts.image_height = int(img.get("height", 0))
    else:
        ts.collection = True
    for t in node.findall("tile"):
        timg = t.find("image")
        entry = {"type": t.get("type", ""), "properties": _props_from_xml(t.find("properties"))}
        if timg is not None:
            entry["image"] = str((base / timg.get("source", "")).resolve())
            entry["width"] = int(timg.get("width", ts.tilewidth))
            entry["height"] = int(timg.get("height", ts.tileheight))
        ts.tiles[int(t.get("id"))] = entry
    return ts


# --------------------------------------------------------------------- write
class MapWriter:
    def __init__(self, width: int, height: int, *, tilewidth: int = 16, tileheight: int = 16,
                 properties: dict | None = None, tiledversion: str = "1.10.2"):
        self.width = width
        self.height = height
        self.tilewidth = tilewidth
        self.tileheight = tileheight
        self.properties = properties or {}
        self.tiledversion = tiledversion
        self.tilesets: list[tuple[int, str]] = []
        self.tile_layers: list[dict] = []
        self.object_layers: list[dict] = []
        self._next_layer_id = 1
        self._next_object_id = 1

    # -- build ------------------------------------------------------------
    def add_tileset(self, firstgid: int, source: str) -> None:
        self.tilesets.append((firstgid, source))

    def add_tile_layer(self, name: str, data: list[int], *, opacity: float = 1.0,
                       visible: bool = True, properties: dict | None = None,
                       locked: bool = False) -> None:
        assert len(data) == self.width * self.height, f"{name}: {len(data)} != {self.width * self.height}"
        self.tile_layers.append({"name": name, "data": data, "opacity": opacity,
                                 "visible": visible, "properties": properties or {},
                                 "locked": locked, "id": self._next_layer_id})
        self._next_layer_id += 1

    def add_object_layer(self, name: str, objects: list[dict], *, color: str | None = None,
                         visible: bool = True, opacity: float = 1.0) -> None:
        prepared = []
        for o in objects:
            o = dict(o)
            o.setdefault("id", self._next_object_id)
            self._next_object_id = max(self._next_object_id, o["id"]) + 1
            prepared.append(o)
        self.object_layers.append({"name": name, "objects": prepared, "color": color,
                                   "visible": visible, "opacity": opacity, "id": self._next_layer_id})
        self._next_layer_id += 1

    def new_object_id(self) -> int:
        oid = self._next_object_id
        self._next_object_id += 1
        return oid

    # -- serialize --------------------------------------------------------
    def to_xml(self) -> ET.Element:
        root = ET.Element("map", {
            "version": "1.10", "tiledversion": self.tiledversion, "orientation": "orthogonal",
            "renderorder": "right-down", "width": str(self.width), "height": str(self.height),
            "tilewidth": str(self.tilewidth), "tileheight": str(self.tileheight),
            "infinite": "0", "nextlayerid": str(self._next_layer_id),
            "nextobjectid": str(self._next_object_id),
        })
        if self.properties:
            props = ET.SubElement(root, "properties")
            for k, v in self.properties.items():
                if isinstance(v, bool):
                    props.append(ET.fromstring(f'<property name="{xml_escape(k)}" type="bool" value="{str(v).lower()}"/>'))
                elif isinstance(v, int):
                    props.append(ET.fromstring(f'<property name="{xml_escape(k)}" type="int" value="{v}"/>'))
                else:
                    props.append(ET.fromstring(f'<property name="{xml_escape(k)}" type="string" value="{xml_escape(v)}"/>'))
        for firstgid, src in self.tilesets:
            ET.SubElement(root, "tileset", {"firstgid": str(firstgid), "source": src})
        for layer in self.tile_layers:
            attrs = {"id": str(layer["id"]), "name": layer["name"], "width": str(self.width),
                     "height": str(self.height)}
            if layer["opacity"] != 1.0:
                attrs["opacity"] = str(layer["opacity"])
            if not layer["visible"]:
                attrs["visible"] = "0"
            if layer["locked"]:
                attrs["locked"] = "1"
            el = ET.SubElement(root, "layer", attrs)
            if layer["properties"]:
                pe = ET.SubElement(el, "properties")
                for k, v in layer["properties"].items():
                    pe.append(ET.fromstring(f'<property name="{xml_escape(k)}" type="string" value="{xml_escape(v)}"/>'))
            data = ET.SubElement(el, "data", {"encoding": "csv"})
            rows = []
            for y in range(self.height):
                row = layer["data"][y * self.width:(y + 1) * self.width]
                rows.append(",".join(str(v) for v in row))
            data.text = "\n" + ",\n".join(rows) + "\n"
        for layer in self.object_layers:
            attrs = {"id": str(layer["id"]), "name": layer["name"]}
            if layer["color"]:
                attrs["color"] = layer["color"]
            if not layer["visible"]:
                attrs["visible"] = "0"
            if layer["opacity"] != 1.0:
                attrs["opacity"] = str(layer["opacity"])
            el = ET.SubElement(root, "objectgroup", attrs)
            for o in layer["objects"]:
                oattrs = {"id": str(o["id"]), "name": o.get("name", ""), "x": _num(o.get("x", 0)),
                          "y": _num(o.get("y", 0))}
                if o.get("type"):
                    oattrs["type"] = o["type"]
                if o.get("width"):
                    oattrs["width"] = _num(o["width"])
                if o.get("height"):
                    oattrs["height"] = _num(o["height"])
                if o.get("gid"):
                    oattrs["gid"] = str(o["gid"])
                if o.get("rotation"):
                    oattrs["rotation"] = _num(o["rotation"])
                if o.get("visible") is False:
                    oattrs["visible"] = "0"
                oel = ET.SubElement(el, "object", oattrs)
                props = o.get("properties") or {}
                if props:
                    pe = ET.SubElement(oel, "properties")
                    for k, v in props.items():
                        pe.append(ET.fromstring(prop_xml(_auto_prop(k, v))))
                if o.get("shape") == "point":
                    ET.SubElement(oel, "point")
                elif o.get("shape") == "ellipse":
                    ET.SubElement(oel, "ellipse")
                elif o.get("shape") == "polygon" and o.get("points"):
                    ET.SubElement(oel, "polygon", {})  # points added below
                    oel[-1].set("points", " ".join(f"{_num(x)},{_num(y)}" for x, y in o["points"]))
                elif o.get("shape") == "polyline" and o.get("points"):
                    ET.SubElement(oel, "polyline", {"points": " ".join(f"{_num(x)},{_num(y)}" for x, y in o["points"])})
        return root

    def save(self, path: Path) -> Path:
        pretty_write(Path(path), self.to_xml())
        return Path(path)


def _num(v: float | int) -> str:
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    if isinstance(v, float):
        return f"{v:.3f}".rstrip("0").rstrip(".")
    return str(v)


def _auto_prop(name: str, value: Any) -> dict:
    if isinstance(value, bool):
        return {"name": name, "type": "bool", "value": value}
    if isinstance(value, int):
        return {"name": name, "type": "int", "value": value}
    if isinstance(value, float):
        return {"name": name, "type": "float", "value": value}
    return {"name": name, "type": "string", "value": "" if value is None else str(value)}


# ------------------------------------------------------------------- project
INTERACTABLE_MEMBERS = [
    {"name": "objectId", "type": "string", "value": ""},
    {"name": "displayName", "type": "string", "value": ""},
    {"name": "interactable", "type": "bool", "value": True},
    {"name": "highlightType", "type": "string", "propertyType": "HighlightType", "value": "outline"},
    {"name": "interactionType", "type": "string", "propertyType": "InteractionType", "value": "investigate"},
    {"name": "hitTestType", "type": "string", "propertyType": "HitTestType", "value": "alpha"},
    {"name": "eventId", "type": "string", "value": ""},
    {"name": "conditionId", "type": "string", "value": ""},
    {"name": "repeatable", "type": "bool", "value": True},
    {"name": "visible", "type": "bool", "value": True},
    {"name": "sortingOrder", "type": "int", "value": 0},
    {"name": "stateId", "type": "string", "value": "default"},
]


def write_project(path: Path, *, tilesets: list[str], templates: list[str] | None = None,
                  maps_folder: str = "maps", tiledversion: str = "1.10.2") -> Path:
    data = {
        "automappingRulesFile": "",
        "commands": [],
        "compatibilityVersion": 1100,
        "extensionsPath": "",
        "folders": sorted({p.split("/")[0] for p in tilesets + (templates or []) + [maps_folder + "/"]
                           if "/" in p} | {"maps", "templates", "tilesets"}),
        "propertyTypes": [
            {"name": "HighlightType", "type": "enum", "values": ["none", "outline", "bright"], "valuesAsFlags": False},
            {"name": "InteractionType", "type": "enum",
             "values": ["investigate", "pickup", "dialogue", "transition"], "valuesAsFlags": False},
            {"name": "HitTestType", "type": "enum", "values": ["alpha", "rectangle", "polygon"], "valuesAsFlags": False},
            {"name": "Interactable", "type": "class", "color": "#ffa500",
             "members": INTERACTABLE_MEMBERS},
        ],
        "tilesets": [{"path": p} for p in tilesets],
    }
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
    return path


def default_interactable_props(*, object_id: str = "", display_name: str = "",
                               interactable: bool = True, highlight: str = "outline",
                               interaction: str = "investigate", hit_test: str = "alpha",
                               event_id: str = "", condition_id: str = "",
                               repeatable: bool = True, visible: bool = True,
                               sorting: int = 0, state_id: str = "default") -> dict:
    return {
        "objectId": object_id,
        "displayName": display_name,
        "interactable": interactable,
        "highlightType": highlight,
        "interactionType": interaction,
        "hitTestType": hit_test,
        "eventId": event_id,
        "conditionId": condition_id,
        "repeatable": repeatable,
        "visible": visible,
        "sortingOrder": sorting,
        "stateId": state_id,
    }


def write_object_template(path: Path, *, name: str, tileset_source: str, tile_id: int,
                          width: int, height: int, properties: dict,
                          class_name: str = "Interactable") -> Path:
    """Write a Tiled object template (.tx) that places one collection tile."""
    props = [prop_json(k, v) for k, v in properties.items()]
    data = {
        "type": "template",
        "object": {
            "name": name,
            "type": class_name,
            "x": 0,
            "y": 0,
            "width": width,
            "height": height,
            "rotation": 0,
            "gid": tile_id + 1,
            "visible": True,
            "properties": props,
        },
        "tileset": {"firstgid": 1, "source": tileset_source},
    }
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
    return path


def prop_json(name: str, value: Any, propertytype: str | None = None) -> dict:
    ptype = "string"
    if isinstance(value, bool):
        ptype = "bool"
    elif isinstance(value, int):
        ptype = "int"
    elif isinstance(value, float):
        ptype = "float"
    out = {"name": name, "type": ptype, "value": value}
    if propertytype:
        out["propertyType"] = propertytype
    return out


def is_closed_polygon(points: list[tuple[float, float]]) -> bool:
    return len(points) >= 3


def point_in_polygon(px: float, py: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / ((yj - yi) or 1e-9) + xi):
            inside = not inside
        j = i
    return inside


def overlap_rects(a: dict, b: dict) -> dict | None:
    x1 = max(a["x"], b["x"])
    y1 = max(a["y"], b["y"])
    x2 = min(a["x"] + a["width"], b["x"] + b["width"])
    y2 = min(a["y"] + a["height"], b["y"] + b["height"])
    if x2 <= x1 or y2 <= y1:
        return None
    return {"x": x1, "y": y1, "width": x2 - x1, "height": y2 - y1,
            "area": (x2 - x1) * (y2 - y1)}


def round_up(value: float, step: int) -> int:
    return int(math.ceil(value / step) * step)
