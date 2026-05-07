"""
fix_lab_false_positives_7ob.py
Corrige 17 falsos positivos no Lab 7oB onde test_carrinho_integracao.py
era idêntico ao template (funções pass/TODO sem asserts).
Atualiza: CSV, feedbacks (ambas as localizações), ODS, AVA notificações.
"""
import csv
import unicodedata
import re
from datetime import datetime
from pathlib import Path
from io import StringIO

BASE = Path("/Users/gomescarlosjr/Documents/98. Dev Folder/uniEvangélica")
CSV_PATH = BASE / "grading_reports/7oB/final-grades.csv"
ODS_PATH = BASE / "grading_reports/7oB/112970111-07B20261 Notas.ods"
AVA_PATH = BASE / "grading_reports/7oB/ava_notificacoes.txt"
FB_MAIN  = BASE / "grading_reports/7oB/feedbacks"
FB_REPO  = BASE / "2026-2-unievangelica-payments-7ob/relatorios/7oB/feedbacks"
MAIN_REPO_FB_LINK = (
    "https://github.com/UniCode-UniEvangelica/2026-aula12-shopfast-inspecao"
    "/blob/main/grading_reports/7oB/feedbacks"
)

# Matículas confirmadas como falso positivo (blob = template 28ce9bbc...)
FALSE_POSITIVE_MATS = {
    "2520665",  # Diego
    "2411093",  # Wagdo
    "2321060",  # Igor
    "2310165",  # Rafael Dias
    "2311469",  # Fellipe
    "2310728",  # Enzo
    "2313079",  # Gabriel Vaz
    "2310967",  # Gustavo Garcia
    "2310870",  # Higor
    "2210200",  # Ryan
    "2311269",  # Luiz Henrique
    "2310187",  # Caio
    "2310006",  # Gabriel Mendes
    "2310138",  # Joao Paulo
    "2310478",  # Leilane
    "2311194",  # Gustavo Vitor
    "2312319",  # Nicolle
}

TODAY = datetime.now().strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def normalize(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower().strip())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(s.split())


def nome_para_arquivo(nome: str) -> str:
    """Converte nome para formato de arquivo: espaços→_, remove acentos."""
    n = unicodedata.normalize("NFD", nome.strip())
    n = "".join(c for c in n if unicodedata.category(c) != "Mn")
    n = re.sub(r"[^\w\s]", "", n)
    return "_".join(n.split())


def fmt(val, denom="0.25") -> str:
    try:
        return f"{float(val):.2f}"
    except (ValueError, TypeError):
        return "0.00"


def make_feedback(row: dict) -> str:
    mat       = row["matricula"]
    nome      = row["nome"]
    p11_pr    = row.get("pratica11_pr", "")
    lab_pr    = row.get("lab11_pr", "")
    c1        = fmt(row.get("p11_C1", 0))
    c2        = fmt(row.get("p11_C2", 0))
    c3        = fmt(row.get("p11_C3", 0))
    c4        = fmt(row.get("p11_C4", 0))
    p11_tot   = fmt(row.get("pratica11_total", 0))
    lab_pass  = row.get("lab11_gabarito_passed", 0)
    lab_tot   = fmt(row.get("lab11_total", 0))
    final     = fmt(row.get("nota_final", 0))
    obs_raw   = row.get("observacoes", "").strip()

    p11_pr_str = f"PR #{p11_pr}" if p11_pr and str(p11_pr).strip() else "—"
    lab_pr_str = f"PR #{lab_pr}" if lab_pr and str(lab_pr).strip() else "—"

    lines = [
        "FEEDBACK — Aula 11 | Prática 11 + Lab Extra | Turma 7oB",
        f"Aluno  : {nome}",
        f"Matric.: {mat}",
        f"Data   : {TODAY}",
        "",
        f"── PRÁTICA 11 — Testes Unitários ({p11_pr_str})",
        f"   C1  test_aplicar_juros_atraso .............. {c1}/0.25",
        f"   C2  Arrange/Act/Assert (todos os testes) ... {c2}/0.25",
        f"   C3  test_processar_reembolso (≥3 BVA) ...... {c3}/0.25",
        f"   C4  CI verde (todos passam) ................. {c4}/0.25",
        f"   TOTAL P11 ................................. {p11_tot}/1.00",
        "",
        f"── LAB EXTRA — Testes de Integração com SQLite ({lab_pr_str})",
        f"   Gabarito: {lab_pass}/16 testes passaram",
        f"   TOTAL Lab ................................. {lab_tot}/1.00",
        "",
        f"══ NOTA FINAL: {final}/2.00 ══",
    ]

    if obs_raw:
        lines.append("")
        lines.append("Observações:")
        for obs in obs_raw.split(";"):
            obs = obs.strip()
            if obs:
                lines.append(f"  • {obs}")

    return "\n".join(lines) + "\n"


def make_ava_entry(row: dict) -> str:
    mat      = row["matricula"]
    nome     = row["nome"]
    final    = fmt(row.get("nota_final", 0))
    primeiro = nome.split()[0]
    fname    = nome_para_arquivo(nome)
    link     = f"{MAIN_REPO_FB_LINK}/feedback-{mat}-{fname}.txt"
    return (
        "=" * 70 + "\n"
        f"─── {nome} ({mat}) ───\n"
        f"Nota Final: {final} / 2.00\n"
        "\n"
        f"Olá {primeiro},\n"
        "\n"
        "Sua avaliação da Aula 11 (Prática 11 + Lab Extra) está disponível:\n"
        "\n"
        f"  {link}\n"
        "\n"
        f"Nota Final: {final} / 2.00\n"
        "\n"
        "Em caso de dúvidas, responda esta mensagem ou abra uma issue no "
        "repositório da disciplina.\n"
        "\n"
    )


# ---------------------------------------------------------------------------
# 1. Read CSV, apply corrections
# ---------------------------------------------------------------------------
rows = []
with open(CSV_PATH, newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    fieldnames = reader.fieldnames
    for row in reader:
        rows.append(dict(row))

corrections_applied = []

for row in rows:
    mat = row["matricula"].strip()
    if mat not in FALSE_POSITIVE_MATS:
        continue

    old_lab   = row.get("lab11_total", "0")
    old_final = row.get("nota_final", "0")
    lab_pr    = str(row.get("lab11_pr", "")).strip()

    # Build new observacoes
    existing_obs = row.get("observacoes", "").strip()
    fp_note = (
        f"Lab nao implementado: test_carrinho_integracao.py identico ao "
        f"template no PR #{lab_pr} (funcoes pass/TODO sem asserts)"
    )
    # Keep only non-lab-gabarito obs, add new note
    obs_parts = [
        p.strip() for p in existing_obs.split(";")
        if p.strip() and "Gabarito Lab rodado no PR" not in p
        and "Re-avaliacao PR" not in p
        and "Lab Extra 16/16" not in p
    ]
    obs_parts.append(fp_note)
    new_obs = "; ".join(obs_parts)

    # Recalculate nota_final
    p11_total = float(row.get("pratica11_total", 0) or 0)
    new_final = p11_total  # lab=0

    row["lab11_gabarito_passed"] = "0"
    row["lab11_total"]           = "0.0"
    row["nota_final"]            = str(round(new_final, 2))
    row["observacoes"]           = new_obs

    corrections_applied.append(
        f"  {mat} | {row['nome']:<40} | lab: {old_lab}→0.0 | "
        f"final: {old_final}→{row['nota_final']}"
    )

print(f"Correções aplicadas: {len(corrections_applied)}")
for c in corrections_applied:
    print(c)

# Write corrected CSV
with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
print(f"\nCSV atualizado: {CSV_PATH}")


# ---------------------------------------------------------------------------
# 2. Regenerate feedbacks for affected students
# ---------------------------------------------------------------------------
FB_MAIN.mkdir(parents=True, exist_ok=True)
FB_REPO.mkdir(parents=True, exist_ok=True)

regenerated = []
for row in rows:
    mat = row["matricula"].strip()
    if mat not in FALSE_POSITIVE_MATS:
        continue
    nome    = row["nome"].strip()
    fname   = nome_para_arquivo(nome)
    fb_name = f"feedback-{mat}-{fname}.txt"
    content = make_feedback(row)

    (FB_MAIN / fb_name).write_text(content, encoding="utf-8")
    (FB_REPO / fb_name).write_text(content, encoding="utf-8")
    regenerated.append(fb_name)

print(f"\nFeedbacks regenerados: {len(regenerated)}")
for f in sorted(regenerated):
    print(f"  {f}")


# ---------------------------------------------------------------------------
# 3. Regenerate ODS (in-place)
# ---------------------------------------------------------------------------
from odf.opendocument import load, OpenDocument
from odf.table import Table, TableRow, TableCell
from odf.text import P
from odf.namespaces import TABLENS, METANS
from odf import teletype, meta

def _patched_replace_generator(self):
    for m in self.meta.childNodes[:]:
        if hasattr(m, "qname") and m.qname == (METANS, "generator"):
            self.meta.removeChild(m)
    self.meta.addElement(meta.Generator(text="odfpy"))

OpenDocument._OpenDocument__replaceGenerator = _patched_replace_generator

COL_P11 = 6
COL_LAB = 7

grades_by_mat  = {}
grades_by_name = {}
for row in rows:
    mat  = row["matricula"].strip()
    nome = row["nome"].strip()
    data = {
        "pratica11_total": float(row.get("pratica11_total") or 0),
        "lab11_total":     float(row.get("lab11_total")     or 0),
        "nota_final":      float(row.get("nota_final")      or 0),
    }
    if mat and mat != "UNKNOWN":
        grades_by_mat[mat] = data
    grades_by_name[normalize(nome)] = data

def set_cell_string(cell, text: str):
    for child in list(cell.childNodes):
        cell.removeChild(child)
    cell.addElement(P(text=str(text)))

doc   = load(str(ODS_PATH))
sheet = doc.body.getElementsByType(Table)[0]
ods_rows = sheet.getElementsByType(TableRow)

matched   = []
not_found = []
col8_check = []

for i, ods_row in enumerate(ods_rows[1:], 1):
    cells = ods_row.getElementsByType(TableCell)
    expanded = []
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

    # Save col8 value (must not be touched)
    col8_before = teletype.extractText(expanded[8]).strip() if len(expanded) > 8 else ""

    grade = grades_by_mat.get(matricula) or grades_by_name.get(normed)
    if grade:
        p11_val = f"{grade['pratica11_total']:.2f}"
        lab_val = f"{grade['lab11_total']:.2f}"
        set_cell_string(expanded[COL_P11], p11_val)
        set_cell_string(expanded[COL_LAB], lab_val)
        matched.append(f"{matricula} | {full_name:<40} P11={p11_val} Lab={lab_val}")
        col8_after = teletype.extractText(expanded[8]).strip() if len(expanded) > 8 else ""
        if col8_before != col8_after:
            col8_check.append(f"AVISO col8 mudou: {matricula} | {full_name}: '{col8_before}'→'{col8_after}'")
    else:
        not_found.append(f"{matricula} | {full_name}")

doc.save(str(ODS_PATH))
print(f"\nODS atualizado: {ODS_PATH.name}")
print(f"  Matched: {len(matched)}/{len(ods_rows)-1}")
if not_found:
    print(f"  Não encontrados: {len(not_found)}")
    for s in not_found:
        print(f"    {s}")
if col8_check:
    for w in col8_check:
        print(f"  {w}")


# ---------------------------------------------------------------------------
# 4. Regenerate AVA notificações (complete, all 45 students)
# ---------------------------------------------------------------------------
ava_lines = [
    "# Notificações AVA — Turma 7oB — Aula 11 / P11 + Lab Extra",
    f"# Gerado em: {TODAY}",
    f"# Link base: {MAIN_REPO_FB_LINK}/",
    "",
]
for row in rows:
    ava_lines.append(make_ava_entry(row))

AVA_PATH.write_text("\n".join(ava_lines), encoding="utf-8")
print(f"\nAVA notificações regeneradas: {AVA_PATH.name}")
print(f"  Total entradas: {len(rows)}")
print("\nConcluído!")
