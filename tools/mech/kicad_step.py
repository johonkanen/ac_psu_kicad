"""Read a KiCad board STEP file: one entry per component, with its reference designator and colours.

CadQuery's own importer stops on the files of KiCad 10.0.7: every component holds a nested product with the package's
name, and it wants those names to be unique.
"""
import cadquery as cq
from OCP.IFSelect import IFSelect_RetDone
from OCP.Quantity import Quantity_ColorRGBA
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.TopLoc import TopLoc_Location
from OCP.XCAFDoc import XCAFDoc_ColorTool, XCAFDoc_ColorType, XCAFDoc_DocumentTool, XCAFDoc_ShapeTool as ST


def _seq(fill):
    s = TDF_LabelSequence()
    fill(s)
    return [s.Value(i) for i in range(1, s.Length() + 1)]


def _name(label):
    n = TDataStd_Name()
    return n.Get().ToExtString() if label.FindAttribute(TDataStd_Name.GetID_s(), n) else ""


def read(path):
    """-> [(name, shape in its own frame, cq.Location, [(subshape, cq.Color)])]; equal packages share one shape."""
    doc = TDocStd_Document(TCollection_ExtendedString("kicad"))
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    reader.SetColorMode(True)
    if reader.ReadFile(path) != IFSelect_RetDone or not reader.Transfer(doc):
        raise SystemExit(f"cannot read {path}")
    shapes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())

    def colour(label):
        c = Quantity_ColorRGBA()
        for kind in (XCAFDoc_ColorType.XCAFDoc_ColorSurf, XCAFDoc_ColorType.XCAFDoc_ColorGen):
            if XCAFDoc_ColorTool.GetColor_s(label, kind, c):
                rgb = c.GetRGB()
                return cq.Color(rgb.Red(), rgb.Green(), rgb.Blue(), c.Alpha(), srgb=False)
        return None

    def coloured(label, loc):
        """Coloured shapes below a product, each moved to its place in it."""
        out = []
        ref = TDF_Label()
        if ST.IsReference_s(label):
            ST.GetReferredShape_s(label, ref)
            return coloured(ref, loc.Multiplied(ST.GetLocation_s(label)))
        if ST.IsAssembly_s(label):
            for c in _seq(lambda s: ST.GetComponents_s(label, s)):
                out += coloured(c, loc)
            return out
        for q in [label] + _seq(lambda s: ST.GetSubShapes_s(label, s)):
            c = colour(q)
            if c:
                out.append((cq.Shape.cast(ST.GetShape_s(q).Moved(loc)), c))
        return out

    roots = _seq(shapes.GetFreeShapes)
    if len(roots) != 1:
        raise SystemExit(f"{path}: expected one top product, found {len(roots)}")
    cache, res = {}, []
    for comp in _seq(lambda s: ST.GetComponents_s(roots[0], s)):
        ref = TDF_Label()
        ST.GetReferredShape_s(comp, ref)
        key = ref.Tag()
        if key not in cache:
            cache[key] = (cq.Shape.cast(ST.GetShape_s(ref)), coloured(ref, TopLoc_Location()))
        s, cols = cache[key]
        res.append((_name(comp), s, cq.Location(ST.GetLocation_s(comp)), cols))
    return res
