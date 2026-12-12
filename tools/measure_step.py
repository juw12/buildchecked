"""Independent look at an assembly STEP file: every solid, its box and volume, and for
each pair of neighbouring solids the smallest gap and any shared volume.

Needs cadquery-ocp (OpenCascade).  python measure_step.py assembly.step out.json [--near 1.5]
"""
import json
import sys

from OCP.Bnd import Bnd_Box
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS


def volume_of(shape):
    properties = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, properties)
    return properties.Mass()


def box_of(shape):
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box, False, False)
    low, high = box.CornerMin(), box.CornerMax()
    return [low.X(), low.Y(), low.Z()], [high.X(), high.Y(), high.Z()]


def box_gap(first, second):
    gaps = []
    for axis in range(3):
        gaps.append(max(first[0][axis] - second[1][axis], second[0][axis] - first[1][axis], 0.0))
    return max(gaps)


def main():
    path, out_path = sys.argv[1], sys.argv[2]
    near = float(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[3] == "--near" else 1.5
    reader = STEPControl_Reader()
    if reader.ReadFile(path) != IFSelect_RetDone:
        raise SystemExit("could not read " + path)
    reader.TransferRoots()
    shape = reader.OneShape()
    solids = []
    explorer = TopExp_Explorer(shape, TopAbs_SOLID)
    while explorer.More():
        cast = getattr(TopoDS, "Solid_s", None) or TopoDS.Solid
        solids.append(cast(explorer.Current()))
        explorer.Next()
    facts = []
    for index, solid in enumerate(solids):
        low, high = box_of(solid)
        facts.append({
            "index": index,
            "low": [round(v, 3) for v in low],
            "high": [round(v, 3) for v in high],
            "size": [round(high[i] - low[i], 3) for i in range(3)],
            "volume_mm3": round(volume_of(solid), 2),
        })
    pairs = []
    for first in range(len(solids)):
        for second in range(first + 1, len(solids)):
            a, b = facts[first], facts[second]
            if box_gap((a["low"], a["high"]), (b["low"], b["high"])) > near:
                continue
            distance = BRepExtrema_DistShapeShape(solids[first], solids[second])
            distance.Perform()
            gap = distance.Value() if distance.IsDone() else None
            shared = 0.0
            if gap is not None and gap < 1e-6:
                common = BRepAlgoAPI_Common(solids[first], solids[second])
                if common.IsDone():
                    shared = volume_of(common.Shape())
            pairs.append({"a": first, "b": second,
                          "gap_mm": None if gap is None else round(gap, 4),
                          "shared_mm3": round(shared, 4)})
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump({"file": path.replace("\\", "/").split("/")[-1], "solids": facts, "pairs": pairs}, handle, indent=1)
    print("solids", len(solids), "pairs", len(pairs))


if __name__ == "__main__":
    main()
