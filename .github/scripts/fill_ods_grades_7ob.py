"""
fill_ods_grades_7ob.py
Lê grading_reports/7oB/final-grades.csv, cruza por matrícula (ou nome
normalizado) e preenche as colunas de Pratica11 e Lab11 no arquivo .ods
da Turma 7oB.
Salva como: grading_reports/112970111-07B20261 Notas_AAAAMMDD_HHMM.ods
"""

import csv
import unicodedata
from datetime import datetime
from pathlib import Path

from odf.opendocument import load, OpenDocument
from odf.table import Table, TableRow, TableCell
from odf.text import P
from odf.namespaces import TABLENS, OFFICENS, METANS
from odf import teletype, meta

# Fix: odfpy __replaceGenerator crashes on Text nodes (Python 3.14 compat issue)
def _patched_replace_generator(self):
    for m in self.meta.childNodes[:]:
        if hasattr(m, "qname") and m.qname == (METANS, "generator"):
            self.meta.removeChild(m)
    self.meta.addElement(meta.Generator(text="odfpy"))

OpenDocument._OpenDocument__replaceGenerator = _patched_replace_generator

BASE    = Path("/Users/gomescarlosjr/Documents/98. Dev Folder/uniEvangélica")
CSV_PATH = BASE / "grading_reports/7oB/final-grades.csv"
# ODS da turma 7oB — exportado do Moodle com a coluna de Lab Extra (col 6)
ODS_IN   = BASE / "2026-2-unievangelica-payments-7ob/relatorios/7oB/112970111-07B20261 Notas_20260504_1542.ods"
TS       = datetime.now().strftime("%Y%m%d_%H%M")
ODS_OUT  = BASE / f"grading_reports/7oB/112970111-07B20261 Notas_{TS}.ods"

# ODS do 7oB tem: Col 6 = Lab Avançado (não tem col de Prática 11)
COL_P11  = None  # não existe coluna P11 neste ODS do 7oB
COL_LAB  = 6    # Lab Avançado (0-indexed)


def normalize(s: str) -> str:
    """Lowercase, remove accents, collapse spaces."""
    s = unicodedata.normalize("NFD", s.lower().strip())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(s.split())


def set_cell_string(cell, text: str):
    """Replace cell text content, keeping it as string type."""
    for child in list(cell.childNodes):
        cell.removeChild(child)
    cell.addElement(P(text=str(text)))


# ---------------------------------------------------------------------------
# 1. Load CSV grades
# ---------------------------------------------------------------------------
grades_by_mat: dict[str, dict] = {}
grades_by_name: dict[str, dict] = {}

with open(CSV_PATH, newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        mat  = row["matricula"].strip()
        nome = row["nome"].strip()
        data = {
            "nome":            nome,
            "pratica11_total": float(row.get("pratica11_total") or 0),
            "lab11_total":     float(row.get("lab11_total")     or 0),
            "nota_final":      float(row.get("nota_final")      or 0),
        }
        if mat and mat != "UNKNOWN":
            grades_by_mat[mat] = data
        grades_by_name[normalize(nome)] = data

print(f"CSV: {len(grades_by_mat)} por matrícula, {len(grades_by_name)} por nome")

# ---------------------------------------------------------------------------
# 2. Load ODS
# ---------------------------------------------------------------------------
doc   = load(str(ODS_IN))
sheet = doc.body.getElementsByType(Table)[0]
rows  = sheet.getElementsByType(TableRow)

matched    = []
not_found  = []
zero_grade = []

for i, row in enumerate(rows[1:], 1):   # skip header
    cells = row.getElementsByType(TableCell)

    # Build expanded column list (handle repeats)
    expanded: list[TableCell] = []
    for c in cells:
        rep_str = c.attributes.get((TABLENS, "number-columns-repeated"))
        rep = int(rep_str) if rep_str else 1
        expanded.extend([c] * rep)

    if len(expanded) < 8:
        continue

    nome_first = teletype.extractText(expanded[0]).strip()
    nome_last  = teletype.extractText(expanded[1]).strip()
    matricula  = teletype.extractText(expanded[2]).strip()
    full_name  = f"{nome_first} {nome_last}".strip()
    normed     = normalize(full_name)

    grade = grades_by_mat.get(matricula) or grades_by_name.get(normed)

    if grade:
        p11_val = f"{grade['pratica11_total']:.2f}"
        lab_val = f"{grade['lab11_total']:.2f}"
        if COL_P11 is not None:
            set_cell_string(expanded[COL_P11], p11_val)
        set_cell_string(expanded[COL_LAB], lab_val)
        matched.append(f"{matricula} | {full_name:<40} | P11={p11_val} Lab={lab_val}")
        if grade["nota_final"] == 0:
            zero_grade.append(f"{matricula} | {full_name}")
    else:
        not_found.append(f"{matricula} | {full_name}")

# ---------------------------------------------------------------------------
# 3. Save output
# ---------------------------------------------------------------------------
doc.save(str(ODS_OUT))

# ---------------------------------------------------------------------------
# 4. Report
# ---------------------------------------------------------------------------
print(f"\n{'='*65}")
print(f"  Preenchidos: {len(matched)}/{len(rows)-1} alunos")
print(f"  Nota 0:      {len(zero_grade)}")
print(f"  Sem nota:    {len(not_found)} (não constam no CSV)")
print(f"{'='*65}")

print(f"\n--- PREENCHIDOS ({len(matched)}) ---")
for s in sorted(matched):
    print(f"  {s}")

if zero_grade:
    print(f"\n--- NOTA ZERO ({len(zero_grade)}) ---")
    for s in zero_grade:
        print(f"  {s}")

if not_found:
    print(f"\n--- SEM NOTA / NÃO IDENTIFICADOS ({len(not_found)}) ---")
    for s in not_found:
        print(f"  {s}")

print(f"\nSalvo em: {ODS_OUT.name}")
