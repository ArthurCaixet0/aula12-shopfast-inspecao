import sys
from pathlib import Path
from odf.opendocument import load, OpenDocument
from odf.table import Table, TableRow, TableCell
from odf.namespaces import TABLENS, METANS
from odf import meta, teletype

def _patched_replace_generator(self):
    for m in self.meta.childNodes[:]:
        if hasattr(m, "qname") and m.qname == (METANS, "generator"):
            self.meta.removeChild(m)
    self.meta.addElement(meta.Generator(text="odfpy"))

OpenDocument._OpenDocument__replaceGenerator = _patched_replace_generator

BASE = Path("/Users/gomescarlosjr/Documents/98. Dev Folder/uniEvangélica")
ODS_IN = BASE / "grading_reports/112970111-07B20261 Notas.ods"
doc = load(str(ODS_IN))
sheet = doc.body.getElementsByType(Table)[0]

students = []
rows = sheet.getElementsByType(TableRow)
for i, row in enumerate(rows[1:], 1):
    cells = row.getElementsByType(TableCell)
    expanded = []
    for c in cells:
        rep_str = c.attributes.get((TABLENS, "number-columns-repeated"))
        rep = int(rep_str) if rep_str else 1
        expanded.extend([c] * rep)
    
    if len(expanded) < 3:
        continue
        
    nome_first = teletype.extractText(expanded[0]).strip()
    nome_last = teletype.extractText(expanded[1]).strip()
    matricula = teletype.extractText(expanded[2]).strip()
    full_name = f"{nome_first} {nome_last}".strip()
    if full_name and matricula:
        students.append(f'    ("{full_name}", "{matricula}", "UNKNOWN", None, None),')

print("STUDENTS_7OB = [")
for s in students:
    print(s)
print("]")
