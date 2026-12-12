"""First pass of a build check: what a stranger would trip over before touching a tool.

Reads a checked-out hardware project and reports, without running any of its code:
  1. what is there (printable meshes, CAD, parts list, firmware, build guide, licence)
  2. each STL: closed surface or not, size, whether it fits common printers
  3. files the documents point to that are not in the repository
  4. the parts list: lines without a link, lines whose price is marked as an estimate
  5. firmware: which build files exist (nothing is compiled here)

Standard library only.  python buildcheck.py <folder> [--json out.json] [--md out.md]
"""
import argparse
import csv
import io
import json
import os
import re
import struct
import sys

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".pio"}
LOOSE_EXT = {".py", ".cpp", ".c", ".h", ".json", ".ino", ".png", ".jpg"}
MESH_EXT = {".stl"}
CAD_EXT = {".step", ".stp", ".f3d", ".fcstd", ".scad", ".sldprt", ".3mf"}
FIRMWARE_MARKERS = {"platformio.ini", "CMakeLists.txt", "Makefile", "sdkconfig"}
DOC_EXT = {".md", ".csv", ".txt"}
MAX_MESH_BYTES = 30000000
REFERENCE = re.compile(r"(?<![\w/.:\-*])((?:[\w\-.]+/)*[\w\-]+\.(?:md|csv|stl|step|stp|ino|py|json|png|jpg|h|cpp|c|form|3mf|pdf))(?![\w\-])", re.IGNORECASE)
PRINTERS = [("180 x 180 x 180 mm bed (small desktop printers)", (180.0, 180.0, 180.0)),
            ("145 x 145 x 185 mm (Formlabs Form 3 class resin printer)", (145.0, 145.0, 185.0))]


def walk(root):
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            full = os.path.join(folder, name)
            yield os.path.relpath(full, root).replace("\\", "/"), full


def read_stl(path):
    with open(path, "rb") as handle:
        data = handle.read()
    triangles = []
    if len(data) >= 84:
        count = struct.unpack_from("<I", data, 80)[0]
        if 84 + count * 50 == len(data):
            for index in range(count):
                values = struct.unpack_from("<12f", data, 84 + index * 50)
                triangles.append((values[3:6], values[6:9], values[9:12]))
            return triangles
    points = [tuple(float(v) for v in m.groups()) for m in re.finditer(
        r"vertex\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)", data.decode("ascii", "replace"))]
    return [tuple(points[i:i + 3]) for i in range(0, len(points) - 2, 3)]


def mesh_facts(path):
    if os.path.getsize(path) > MAX_MESH_BYTES:
        return {"triangles": 0, "closed": False, "skipped": True,
                "note": "larger than %d MB: not read in the first pass" % (MAX_MESH_BYTES // 1000000)}
    triangles = read_stl(path)
    if not triangles:
        return {"triangles": 0, "closed": False, "note": "could not be read as STL"}
    key = lambda p: (round(p[0], 4), round(p[1], 4), round(p[2], 4))
    edges = {}
    volume = 0.0
    low = [float("inf")] * 3
    high = [float("-inf")] * 3
    for a, b, c in triangles:
        for point in (a, b, c):
            for axis in range(3):
                low[axis] = min(low[axis], point[axis])
                high[axis] = max(high[axis], point[axis])
        volume += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                   + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
        ka, kb, kc = key(a), key(b), key(c)
        for first, second in ((ka, kb), (kb, kc), (kc, ka)):
            edge = (first, second) if first <= second else (second, first)
            edges[edge] = edges.get(edge, 0) + 1
    open_edges = sum(1 for uses in edges.values() if uses != 2)
    size = [round(high[i] - low[i], 2) for i in range(3)]
    ordered = sorted(size, reverse=True)
    fits = {}
    for label, bed in PRINTERS:
        fits[label] = all(ordered[i] <= sorted(bed, reverse=True)[i] for i in range(3))
    return {"triangles": len(triangles), "closed": open_edges == 0, "open_edges": open_edges,
            "size_mm": size, "volume_ml": round(abs(volume) / 1000.0, 2), "fits": fits}


def find_references(files):
    names = {relative.lower() for relative in files}
    basenames = {relative.rsplit("/", 1)[-1].lower() for relative in files}
    missing = {}
    for relative, full in files.items():
        if os.path.splitext(relative)[1].lower() not in DOC_EXT:
            continue
        try:
            body = open(full, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        body = re.sub(r"https?://\S+", " ", body)
        folder = relative.rsplit("/", 1)[0] + "/" if "/" in relative else ""
        for match in REFERENCE.finditer(body):
            target = match.group(1).lstrip("./")
            lowered = target.lower()
            if lowered in names or (folder + target).lower() in names:
                continue
            if "/" not in target and lowered in basenames:
                continue
            if "*" in target or "<" in target:
                continue
            missing.setdefault(target, set()).add(relative)
    return {target: sorted(sources) for target, sources in sorted(missing.items())}


def parts_facts(relative, full):
    body = open(full, encoding="utf-8", errors="replace").read()
    rows = []
    if relative.lower().endswith(".csv"):
        rows = [row for row in csv.reader(io.StringIO(body)) if any(cell.strip() for cell in row)]
    else:
        for line in body.splitlines():
            if line.strip().startswith("|") and not re.match(r"^\s*\|[\s:\-|]+\|\s*$", line):
                rows.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    if len(rows) < 2:
        return None
    lines = [row for row in rows[1:] if row and row[0].strip() and not row[0].strip().upper().startswith("TOTAL")
             and re.match(r"^\d+$", row[0].strip() or "x")] or rows[1:]
    no_link = [row for row in lines if not re.search(r"https?://", " ".join(row))]
    estimates = [row for row in lines if re.search(r"estimate|not looked up|tbd|unknown", " ".join(row), re.IGNORECASE)]
    return {"file": relative, "lines": len(lines), "lines_without_link": len(no_link),
            "lines_marked_estimate": len(estimates),
            "examples_without_link": [" ".join(row[:2])[:70] for row in no_link[:4]]}


def check(root):
    files = dict(walk(root))
    report = {"files": len(files), "findings": [], "ok": [], "notes": []}
    meshes = sorted(r for r in files if os.path.splitext(r)[1].lower() in MESH_EXT)
    cad = sorted(r for r in files if os.path.splitext(r)[1].lower() in CAD_EXT)
    sketches = sorted(r for r in files if r.lower().endswith(".ino"))
    markers = sorted(r for r in files if r.rsplit("/", 1)[-1] in FIRMWARE_MARKERS)
    guides = sorted(r for r in files if re.search(r"(^|/)(build|assembly|assemble|instructions)[\w\-]*\.md$", r, re.IGNORECASE))
    parts_files = sorted(r for r in files if re.search(r"(parts|bom|bill[-_ ]of[-_ ]materials|order|kit|shopping)[\w\-]*\.(csv|md)$", r, re.IGNORECASE))
    licence = [r for r in files if r.lower().startswith(("license", "licence", "copying"))]
    readmes = [r for r in files if r.lower() == "readme.md"]
    report["inventory"] = {"meshes": meshes, "cad": cad, "sketches": sketches, "build_files": markers,
                           "guides": guides, "parts_lists": parts_files, "licence": licence}

    if not meshes:
        report["findings"].append("No STL file in the repository: a builder has nothing to print.")
    report["meshes"] = {}
    for relative in meshes:
        facts = mesh_facts(files[relative])
        report["meshes"][relative] = facts
        if facts.get("skipped"):
            report["notes"].append("%s is %s." % (relative, facts["note"]))
            continue
        if not facts["triangles"]:
            report["findings"].append("%s could not be read as an STL." % relative)
            continue
        if not facts["closed"]:
            report["findings"].append("%s is not a closed surface (%d open edges): slicers may fill or drop walls."
                                      % (relative, facts["open_edges"]))
        for label, fit in facts["fits"].items():
            if not fit:
                report["findings"].append("%s (%s mm) does not fit a %s." % (relative, " x ".join(map(str, facts["size_mm"])), label))
    closed = [r for r, f in report["meshes"].items() if f.get("closed")]
    if closed:
        report["ok"].append("%d of %d STL files are closed surfaces." % (len(closed), len(meshes)))

    if guides:
        report["ok"].append("Build guide found: %s." % ", ".join(guides))
    else:
        heading = False
        for relative in readmes:
            body = open(files[relative], encoding="utf-8", errors="replace").read()
            heading = bool(re.search(r"^#{1,4}\s.*\b(build|assembl|how to make|putting it together)", body, re.IGNORECASE | re.MULTILINE))
        if heading:
            report["notes"].append("No separate build guide; the README has a build section.")
        else:
            report["findings"].append("No build guide: no BUILD or ASSEMBLY file and no build section in the README.")

    report["parts"] = []
    for relative in parts_files:
        facts = parts_facts(relative, files[relative])
        if facts:
            report["parts"].append(facts)
            if facts["lines_without_link"]:
                report["findings"].append("%s: %d of %d lines have no link to a shop or a datasheet (for example: %s)."
                                          % (relative, facts["lines_without_link"], facts["lines"], "; ".join(facts["examples_without_link"][:2])))
            if facts["lines_marked_estimate"]:
                report["findings"].append("%s: %d of %d lines carry a price marked as an estimate or not looked up."
                                          % (relative, facts["lines_marked_estimate"], facts["lines"]))
    if not report["parts"]:
        report["findings"].append("No parts list found as a file (parts, bom or order in a .csv or .md name).")

    missing = find_references(files)
    report["missing_references"] = missing
    firm = 0
    for target, sources in missing.items():
        loose = "/" not in target and os.path.splitext(target)[1].lower() in LOOSE_EXT
        line = "%s is named in %s but is not in this repository" % (target, ", ".join(sources[:3]))
        if loose:
            report["notes"].append(line + " (a bare file name: it may be a tool or a file from elsewhere).")
        else:
            firm += 1
            report["findings"].append(line + ".")
    if not firm:
        report["ok"].append("Every document, print file and path the documents name is in the repository.")

    if sketches or markers:
        report["notes"].append("Firmware found (%s). Nothing is compiled in the first pass." % ", ".join((sketches + markers)[:4]))
    else:
        report["notes"].append("No firmware build files found (.ino, platformio.ini, CMakeLists.txt).")
    if not licence:
        report["findings"].append("No licence file: nobody can tell whether they may build or sell it.")
    return report


def to_markdown(report, title):
    out = ["## First pass: %s" % title, "",
           "%d findings, %d things in order, %d notes. Nothing was printed, compiled or bought." % (
               len(report["findings"]), len(report["ok"]), len(report["notes"])), ""]
    if report["findings"]:
        out += ["### Findings", ""] + ["- %s" % line for line in report["findings"]] + [""]
    if report["ok"]:
        out += ["### In order", ""] + ["- %s" % line for line in report["ok"]] + [""]
    if report["notes"]:
        out += ["### Notes", ""] + ["- %s" % line for line in report["notes"]] + [""]
    if report["meshes"]:
        out += ["### Printable files", "", "| file | size (mm) | volume (mL) | closed |", "| --- | --- | ---: | --- |"]
        for relative, facts in report["meshes"].items():
            if facts.get("triangles"):
                out.append("| %s | %s | %s | %s |" % (relative, " x ".join(map(str, facts["size_mm"])), facts["volume_ml"],
                                                    "yes" if facts["closed"] else "no"))
        out.append("")
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("folder")
    parser.add_argument("--title", default=None)
    parser.add_argument("--json")
    parser.add_argument("--md")
    arguments = parser.parse_args(argv)
    if not os.path.isdir(arguments.folder):
        print("error: %s is not a folder" % arguments.folder, file=sys.stderr)
        return 2
    report = check(arguments.folder)
    markdown = to_markdown(report, arguments.title or os.path.basename(os.path.abspath(arguments.folder)))
    if arguments.json:
        with open(arguments.json, "w", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2)
    if arguments.md:
        with open(arguments.md, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(markdown)
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(markdown)
    return 0


if __name__ == "__main__":
    sys.exit(main())
