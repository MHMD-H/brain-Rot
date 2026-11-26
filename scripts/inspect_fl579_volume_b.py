"""Print aggregate question headings from local FL579 Volume B workbooks.

The workbooks are read-only sources in data/reference_workbooks (Git ignored).
This helper prints only the first populated cells of each question sheet.
"""

import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path


NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def inspect(path):
    with zipfile.ZipFile(path) as archive:
        names = [x.attrib["name"] for x in ET.fromstring(archive.read("xl/workbook.xml"))
                 .find(f"{NS}sheets")]
        strings = ["".join(t.text or "" for t in si.iter(f"{NS}t"))
                   for si in ET.fromstring(archive.read("xl/sharedStrings.xml"))]
        for number, name in enumerate(names, 1):
            if name == "Table of Contents":
                continue
            cells = []
            with archive.open(f"xl/worksheets/sheet{number}.xml") as stream:
                for _, element in ET.iterparse(stream, events=("end",)):
                    if element.tag != f"{NS}row":
                        continue
                    for cell in element.findall(f"{NS}c"):
                        value = cell.find(f"{NS}v")
                        inline = cell.find(f"{NS}is")
                        if value is not None:
                            item = strings[int(value.text)] if cell.attrib.get("t") == "s" else value.text
                        elif inline is not None:
                            item = "".join(t.text or "" for t in inline.iter(f"{NS}t"))
                        else:
                            continue
                        if item and item.strip():
                            cells.append((cell.attrib["r"], item.strip()))
                    element.clear()
                    if int(element.attrib.get("r", "0")) >= 35:
                        break
            headings = [(ref, value) for ref, value in cells
                        if ref.startswith("B") or ref.startswith("C")]
            print(f"{path.stem} {name}: {headings[:35]}")


if __name__ == "__main__":
    for filename in sys.argv[1:]:
        inspect(Path(filename))
