"""Minimal read-only XLSX sheet reader (no third-party packages)."""

import re
import zipfile
import xml.etree.ElementTree as ET

NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}


def read_sheet(path, wanted):
    with zipfile.ZipFile(path) as z:
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        target = {r.get("Id"): r.get("Target") for r in rels}
        sheet = None
        for s in wb.find("m:sheets", NS):
            if s.get("name") == wanted:
                sheet = target[s.get("{%s}id" % NS["r"])]
                break
        if sheet is None:
            raise KeyError(wanted)
        if not sheet.startswith("xl/"):
            sheet = "xl/" + sheet.lstrip("/")
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
                shared.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
        out = []
        for row in ET.fromstring(z.read(sheet)).iter("{%s}row" % NS["m"]):
            cells = {}
            for c in row.findall("m:c", NS):
                col = re.match(r"[A-Z]+", c.get("r") or "")
                col = col.group(0) if col else ""
                v = c.find("m:v", NS)
                typ = c.get("t")
                if typ == "s" and v is not None:
                    val = shared[int(v.text)]
                elif typ == "inlineStr":
                    val = "".join(t.text or "" for t in c.iter("{%s}t" % NS["m"]))
                else:
                    val = v.text if v is not None else ""
                cells[col] = val
            out.append(cells)
        return out
