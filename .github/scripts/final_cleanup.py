#!/usr/bin/env python3
"""
final_cleanup.py — Limpeza Final + Feedbacks + ODS + Templates AVA
===================================================================
O que este script faz:

  1. 7oB — Re-avaliar P11 de alunos "fork externo" com PRs encontrados na org:
       PR#56 (Caroline), PR#60 (Ryan), PR#72 (Erick Kawan), PR#74 (Caio)
       (PRs estão no repo 7ob, não no repo base de P11)

  2. Remover TODOS os avisos de "Requisito de 2 commits" dos arquivos:
       grading_reports/7oB/grade-*.txt
       grading_reports/7oA/grade-*.txt
       2026-2-unievangelica-payments-7ob/relatorios/7oB/grade-*.txt
       2026-2-unievangelica-payments-7ob/relatorios/7oB/final-grades.csv

  3. Gerar feedbacks limpos no formato padronizado:
       grading_reports/7oB/feedbacks/  (já existem, mas re-gerados para garantir)
       grading_reports/7oA/feedbacks/  (novo)

  4. Atualizar grading_reports/7oB/final-grades.csv (P11 re-avaliado)

  5. Gerar ODS para Moodle:
       grading_reports/7oB/112970111-07B20261 Notas_YYYYMMDD_HHMM.ods
       grading_reports/7oA/112970111-07A20261 Notas_YYYYMMDD_HHMM.ods

  6. Gerar templates de notificação AVA (um arquivo por turma):
       grading_reports/7oB/ava_notificacoes.txt
       grading_reports/7oA/ava_notificacoes.txt

Uso:
    python3 .github/scripts/final_cleanup.py
    python3 .github/scripts/final_cleanup.py --dry-run
"""

import ast
import csv
import os
import re
import subprocess
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

# ── Compat odfpy ─────────────────────────────────────────────────────────────
from odf.opendocument import load, OpenDocument
from odf.table import Table, TableRow, TableCell
from odf.text import P
from odf.namespaces import METANS
from odf import teletype, meta

def _patched_replace_generator(self):
    for m in self.meta.childNodes[:]:
        if hasattr(m, "qname") and m.qname == (METANS, "generator"):
            self.meta.removeChild(m)
    self.meta.addElement(meta.Generator(text="odfpy"))

OpenDocument._OpenDocument__replaceGenerator = _patched_replace_generator

# ── Caminhos ─────────────────────────────────────────────────────────────────
BASE       = Path("/Users/gomescarlosjr/Documents/98. Dev Folder/uniEvangélica")
REPO_7OB   = BASE / "2026-2-unievangelica-payments-7ob"
REPO_7OA   = BASE / "2026-2-unievangelica-payments-7oA"
GABARITO_P11  = BASE / ".github/rubrics/GABARITO_test_pagamentos.py"
GABARITO_LAB  = BASE / ".github/rubrics/GABARITO_test_carrinho_integracao.py"

CSV_7OB    = BASE / "grading_reports/7oB/final-grades.csv"
CSV_7OA    = BASE / "grading_reports/7oA/final-grades.csv"

FEED_7OB   = BASE / "grading_reports/7oB/feedbacks"
FEED_7OA   = BASE / "grading_reports/7oA/feedbacks"

ODS_TPL_7OB = BASE / "grading_reports/7oB/112970111-07B20261 Notas_20260506_1612.ods"
ODS_TPL_7OA = BASE / "grading_reports/7oA/112970111-07A20261 Notas_20260504_1625.ods"

RELAT_7OB  = REPO_7OB / "relatorios/7oB"

TS         = datetime.now().strftime("%Y%m%d_%H%M")
DRY_RUN    = "--dry-run" in sys.argv

# URL base do GitHub para links nos feedbacks AVA
GITHUB_REPO = "https://github.com/UniCode-UniEvangelica/2026-aula12-shopfast-inspecao"

# ── Alunos 7oB com P11=0 e PR encontrado no repo 7ob ─────────────────────────
# pratica11_pr está no repo 7ob (não no repo base da P11)
FORK_EXTERNO_7OB = [
    dict(matricula="2312225", login="carolware",    lab_pr=56,  p11_pr_7ob=56),
    dict(matricula="2210200", login="RyanCosta22",  lab_pr=60,  p11_pr_7ob=60),
    dict(matricula="2312115", login="ErickKawan",   lab_pr=72,  p11_pr_7ob=72),
    dict(matricula="2310187", login="caioarruda00", lab_pr=74,  p11_pr_7ob=74),
]

# ── Helpers Git ───────────────────────────────────────────────────────────────
def run(cmd, cwd=None, env=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env)
    return r.returncode, (r.stdout or "") + (r.stderr or "")

def checkout_pr(pr_number: int, repo: Path) -> bool:
    branch = f"tmp-cleanup-pr-{pr_number}"
    # Reset + checkout main primeiro
    run(["git", "checkout", "main", "-f"], cwd=repo)
    run(["git", "reset", "--hard", "HEAD"], cwd=repo)
    run(["git", "branch", "-D", branch], cwd=repo)
    code, out = run(
        ["git", "fetch", "origin", f"refs/pull/{pr_number}/head:{branch}"],
        cwd=repo
    )
    if code != 0:
        print(f"  ⚠️  fetch PR #{pr_number} falhou: {out[:120]}")
        return False
    # -f força overwrite de arquivos rastreados (pycache dos PRs anteriores)
    code, out = run(["git", "checkout", "-f", branch], cwd=repo)
    if code != 0:
        print(f"  ⚠️  checkout PR #{pr_number} falhou: {out[:120]}")
        return False
    return True

def cleanup_checkout(pr_number: int, repo: Path):
    branch = f"tmp-cleanup-pr-{pr_number}"
    run(["git", "checkout", "main"], cwd=repo)
    run(["git", "branch", "-D", branch], cwd=repo)

def run_pytest(test_file: Path, student_repo: Path) -> tuple:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(student_repo) + ":" + env.get("PYTHONPATH", "")
    try:
        rel_test = str(test_file.relative_to(BASE))
    except ValueError:
        rel_test = str(test_file)
    code, out = run(
        [sys.executable, "-m", "pytest", rel_test, "-v", "--tb=short", "--no-header"],
        cwd=str(BASE), env=env
    )
    passed = len(re.findall(r" PASSED", out))
    failed = len(re.findall(r" FAILED", out))
    errors = len(re.findall(r" ERROR", out))
    total  = passed + failed + errors
    return passed, total, out

# ── Avaliação P11 (C1-C4) ─────────────────────────────────────────────────────
def _read_test_file(repo: Path) -> str:
    tp = repo / "tests/test_pagamentos.py"
    if tp.exists():
        return tp.read_text(encoding="utf-8", errors="replace")
    return ""

def grade_p11_from_repo(repo: Path) -> dict:
    """Avalia C1-C4 a partir do test_pagamentos.py no repo com checkout ativo."""
    src = _read_test_file(repo)
    issues = []
    c = dict(C1=0.0, C2=0.0, C3=0.0, C4=0.0)

    if not src:
        issues.append("C1/C2/C3/C4 (0.00): test_pagamentos.py não encontrado.")
        return dict(criteria=c, issues=issues, score=0.0)

    # C1 — assert == 105.0 em test_aplicar_juros_atraso
    fn_match = re.search(r"def test_aplicar_juros_atraso\b.*?(?=\ndef |\Z)", src, re.DOTALL)
    fn_src = fn_match.group(0) if fn_match else ""
    if "105.0" in fn_src or "105" in fn_src:
        c["C1"] = 0.25
    elif "105.0" in src or "105" in src:
        c["C1"] = 0.12
        issues.append("C1 parcial (0.12): '105.0' presente no arquivo mas fora de test_aplicar_juros_atraso.")
    else:
        issues.append("C1 (0.00): bug não corrigido — assert 105.0 ausente em test_aplicar_juros_atraso.")

    # C2 — estrutura AAA
    test_fns = re.findall(r"def (test_\w+)", src)
    total_f  = len(test_fns)
    if total_f == 0:
        issues.append("C2 (0.00): nenhuma função test_* encontrada.")
    else:
        # conta blocos de função que têm # Arrange, # Act, # Assert
        blocks = re.split(r"\ndef test_", src)
        with_aaa = sum(
            1 for b in blocks
            if re.search(r"#\s*arrange", b, re.IGNORECASE)
            and re.search(r"#\s*act", b, re.IGNORECASE)
            and re.search(r"#\s*assert", b, re.IGNORECASE)
        )
        if with_aaa >= total_f:
            c["C2"] = 0.25
        elif with_aaa > 0:
            c["C2"] = 0.12
            issues.append(f"C2 parcial (0.12): apenas {with_aaa}/{total_f} funções têm # Arrange/Act/Assert.")
        else:
            issues.append(f"C2 (0.00): estrutura AAA ausente em {total_f} funções.")

    # C3 — test_processar_reembolso com ≥3 asserts
    c3_match = re.search(r"def test_processar_reembolso\b.*?(?=\ndef |\Z)", src, re.DOTALL)
    if c3_match:
        c3_src = c3_match.group(0)
        n_assert = len(re.findall(r"\bassert\b", c3_src))
        if n_assert >= 3:
            c["C3"] = 0.25
        elif n_assert >= 1:
            c["C3"] = 0.12
            issues.append(f"C3 parcial (0.12): test_processar_reembolso tem apenas {n_assert} assert(s). Mínimo 3 BVA.")
        else:
            issues.append("C3 (0.00): test_processar_reembolso sem asserts.")
    else:
        issues.append("C3 (0.00): test_processar_reembolso não implementado.")

    # C4 — CI verde: rodar tests do aluno contra sua implementação
    env = os.environ.copy()
    env["PYTHONPATH"] = str(repo) + ":" + env.get("PYTHONPATH", "")
    test_p = repo / "tests/test_pagamentos.py"
    try:
        rel = str(test_p.relative_to(BASE))
    except ValueError:
        rel = str(test_p)
    code, out = run(
        [sys.executable, "-m", "pytest", rel, "-v", "--tb=short", "--no-header"],
        cwd=str(BASE), env=env
    )
    passed = len(re.findall(r" PASSED", out))
    total  = len(re.findall(r" PASSED| FAILED| ERROR", out))
    if total == 0:
        issues.append("C4 (0.00): pytest não coletou nenhum teste.")
    elif passed == total:
        c["C4"] = 0.25
    else:
        issues.append(f"C4 (0.00): {total - passed}/{total} teste(s) falham.")

    score = round(sum(c.values()), 2)
    return dict(criteria=c, issues=issues, score=score)

# ── Helpers de limpeza de texto ───────────────────────────────────────────────
def strip_commit_warnings(obs: str) -> str:
    lines = [l.strip() for l in obs.split(";")]
    cleaned = [l for l in lines if "Requisito de 2 commits" not in l
               and "commit(s) neste PR" not in l]
    return "; ".join(filter(None, cleaned)).strip("; ")

def strip_lab_not_found(obs: str) -> str:
    patterns = [
        "PR de Lab Avancado nao submetido ou fork externo",
        "PR de Pratica11 nao submetido ou fork externo",
        "PR de Pratica11 nao submetido",
        "Lab: fork externo",
        "Lab: branch em fork",
        "Lab: commit em fork",
        "Lab: PR em fork",
        "Lab: repositorio externo diferente",
        "Lab: compare URL em 7ob sem PR numerado",
    ]
    lines = [l.strip() for l in obs.split(";")]
    cleaned = [l for l in lines if not any(p in l for p in patterns)]
    return "; ".join(filter(None, cleaned)).strip("; ")

def clean_grade_file(path: Path):
    """Remove linhas com avisos de commits de um arquivo grade-*.txt."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return
    lines = text.splitlines()
    cleaned = []
    for line in lines:
        if ("Requisito de 2 commits" in line or
                "commit(s) neste PR" in line):
            continue
        cleaned.append(line)
    new_text = "\n".join(cleaned)
    if new_text != text and not DRY_RUN:
        path.write_text(new_text, encoding="utf-8")
        print(f"  🧹 limpou aviso commits: {path.name}")

# ── Geração de Feedback ───────────────────────────────────────────────────────
def score_p11_block(row: dict) -> str:
    c1  = float(row["p11_C1"] or 0)
    c2  = float(row["p11_C2"] or 0)
    c3  = float(row["p11_C3"] or 0)
    c4  = float(row["p11_C4"] or 0)
    tot = float(row["pratica11_total"] or 0)
    return (
        f"  C1 — test_aplicar_juros_atraso: {c1:.2f}/0.25\n"
        f"  C2 — Arrange/Act/Assert em todos os testes: {c2:.2f}/0.25\n"
        f"  C3 — test_processar_reembolso (≥3 casos BVA): {c3:.2f}/0.25\n"
        f"  C4 — CI verde (todos os testes passam): {c4:.2f}/0.25\n"
        f"  ─────────────────────────────────────────────\n"
        f"  TOTAL P11: {tot:.2f}/1.00\n"
    )

def score_lab_block(row: dict) -> str:
    pr      = row.get("lab11_pr", "") or ""
    passed  = int(row["lab11_gabarito_passed"]) if row.get("lab11_gabarito_passed") else 0
    total   = int(row["lab11_gabarito_total"])  if row.get("lab11_gabarito_total")  else 16
    grade   = float(row["lab11_total"] or 0)
    return (
        f"  PR Lab Extra: #{pr or 'não identificado'}\n"
        f"  Gabarito: {passed}/{total} testes passaram\n"
        f"  ─────────────────────────────────────────────\n"
        f"  TOTAL Lab Extra: {grade:.2f}/1.00\n"
    )

def generate_feedback(row: dict, p11_changed: bool = False, lab_changed: bool = False,
                      p11_note: str = "", lab_note: str = "") -> str:
    nome   = row["nome"]
    mat    = row["matricula"]
    final  = float(row["nota_final"] or 0)
    obs    = row.get("observacoes", "") or ""
    pr_p11 = row.get("pratica11_pr", "") or ""

    header = (
        f"═══════════════════════════════════════════════════════\n"
        f"  FEEDBACK — Aula 11 / Pratica 11 + Lab Extra\n"
        f"  Aluno  : {nome}\n"
        f"  Matric.: {mat}\n"
        f"  Data   : {TS[:8]}\n"
        f"═══════════════════════════════════════════════════════\n\n"
    )

    p11_section = (
        f"┌─ PRÁTICA 11 (Testes Unitários) — PR #{pr_p11 or '---'}\n"
        f"│\n"
        f"{score_p11_block(row)}"
    )
    if p11_changed and p11_note:
        p11_section += f"│  ⭐ Nota P11 atualizada na reauditoria ({TS[:8]}): {p11_note}\n"
    p11_section += f"└──────────────────────────────────────────────────────\n\n"

    lab_section = (
        f"┌─ LAB EXTRA (Testes de Integração)\n"
        f"│\n"
        f"{score_lab_block(row)}"
    )
    if lab_changed and lab_note:
        lab_section += f"│  ⭐ Nota do Lab atualizada na reauditoria ({TS[:8]}): {lab_note}\n"
    lab_section += f"└──────────────────────────────────────────────────────\n\n"

    final_section = (
        f"╔═══════════════════════════════════════════════════════╗\n"
        f"║   NOTA FINAL: {final:.2f} / 2.00                            ║\n"
        f"╚═══════════════════════════════════════════════════════╝\n"
    )

    clean_obs = strip_commit_warnings(obs)
    obs_section = ""
    if clean_obs:
        obs_section = (
            f"\nObservações do corretor:\n"
            + "\n".join(f"  • {l.strip()}" for l in clean_obs.split(";") if l.strip())
            + "\n"
        )

    return header + p11_section + lab_section + final_section + obs_section

# ── ODS helpers ───────────────────────────────────────────────────────────────
def _normalize(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.strip().lower()

def _cell_text(cell) -> str:
    return teletype.extractText(cell).strip()

def _set_cell_value(cell, value: str):
    """Substitui todo o conteúdo de texto de uma célula."""
    for child in list(cell.childNodes):
        cell.removeChild(child)
    p_elem = P(text=str(value))
    cell.addElement(p_elem)

def fill_ods(ods_in: Path, ods_out: Path, csv_path: Path,
             col_p11: int | None, col_lab: int):
    """
    Preenche o arquivo ODS com notas do CSV.
    col_p11: índice (0-based) da coluna P11 (None se não existir)
    col_lab: índice (0-based) da coluna Lab
    """
    doc = load(str(ods_in))
    tables = doc.body.getElementsByType(Table)
    sheet  = tables[0]
    rows   = sheet.getElementsByType(TableRow)

    # Carregar CSV em dicionário por matrícula
    grades = {}
    with open(csv_path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            grades[r["matricula"].strip()] = r

    matched = 0
    for row in rows[1:]:  # pula header
        cells = row.getElementsByType(TableCell)
        if len(cells) <= max(col_lab, col_p11 or 0):
            continue
        mat = _cell_text(cells[2])  # coluna 2 = matrícula
        if mat not in grades:
            continue
        g = grades[mat]
        if col_p11 is not None:
            val = g.get("pratica11_total", "") or ""
            _set_cell_value(cells[col_p11], val)
        val_lab = g.get("lab11_total", "") or ""
        _set_cell_value(cells[col_lab], val_lab)
        matched += 1

    doc.save(str(ods_out))
    print(f"  📊 ODS gerado ({matched} alunos): {ods_out.name}")

# ── Templates AVA ─────────────────────────────────────────────────────────────
def generate_ava_template(rows: list, feed_dir: Path, turma: str, out_path: Path):
    """Gera um arquivo com mensagem AVA por aluno (link para feedback no GitHub)."""
    lines = [
        f"# Notificações AVA — Turma {turma} — Aula 11 / P11 + Lab Extra",
        f"# Gerado em: {TS}",
        f"# Link base: {GITHUB_REPO}/blob/main/grading_reports/{turma}/feedbacks/",
        "",
        "=" * 70,
        "",
    ]
    for row in rows:
        mat   = row["matricula"]
        nome  = row["nome"]
        final = float(row.get("nota_final") or 0)
        fname = f"feedback-{mat}-{nome.replace(' ', '_')}.txt"
        link  = f"{GITHUB_REPO}/blob/main/grading_reports/{turma}/feedbacks/{fname}"

        lines += [
            f"─── {nome} ({mat}) ───",
            f"Nota Final: {final:.2f} / 2.00",
            f"",
            f"Olá {nome.split()[0]},",
            f"",
            f"Sua avaliação da Aula 11 (Prática 11 + Lab Extra) está disponível:",
            f"",
            f"  {link}",
            f"",
            f"Nota Final: {final:.2f} / 2.00",
            f"",
            f"Em caso de dúvidas, responda esta mensagem ou abra uma issue no repositório da disciplina.",
            "",
            "=" * 70,
            "",
        ]

    if not DRY_RUN:
        out_path.write_text("\n".join(lines), encoding="utf-8")
        print(f"  📨 Template AVA: {out_path.name} ({len(rows)} alunos)")

# ── FASE 1: Re-avaliar P11 dos fork externo 7oB ──────────────────────────────
def regrade_fork_externo_7ob(rows: list) -> dict:
    """
    Retorna dict matricula → {p11_result, lab_result} para os alunos
    cujo P11 está em PRs do repo 7ob.
    """
    results = {}
    for entry in FORK_EXTERNO_7OB:
        mat     = entry["matricula"]
        pr_num  = entry["p11_pr_7ob"]
        lab_pr  = entry["lab_pr"]
        row     = next((r for r in rows if r["matricula"] == mat), None)
        if row is None:
            print(f"  ⚠️  matrícula {mat} não encontrada no CSV 7oB")
            continue

        p11_old = float(row.get("pratica11_total") or 0)
        lab_old = float(row.get("lab11_total") or 0)

        print(f"\n  Re-avaliando fork externo: {row['nome']} ({mat}) PR#{pr_num}")

        if DRY_RUN:
            print("    [dry-run] pulando checkout")
            continue

        ok = checkout_pr(pr_num, REPO_7OB)
        if not ok:
            cleanup_checkout(pr_num, REPO_7OB)
            continue

        # P11
        p11_res = grade_p11_from_repo(REPO_7OB)
        print(f"    P11: C1={p11_res['criteria']['C1']} C2={p11_res['criteria']['C2']} "
              f"C3={p11_res['criteria']['C3']} C4={p11_res['criteria']['C4']} "
              f"total={p11_res['score']}")

        # Lab (gabarito de integração)
        lab_passed, lab_total, lab_out = run_pytest(GABARITO_LAB, REPO_7OB)
        print(f"    Lab: {lab_passed}/{lab_total} testes passaram")

        cleanup_checkout(pr_num, REPO_7OB)

        results[mat] = dict(
            p11_res=p11_res,
            lab_passed=lab_passed,
            lab_total=lab_total,
            pr_num=pr_num,
        )

    return results

# ── FASE 2: Aplicar re-avaliações e limpar CSV 7oB ───────────────────────────
def process_csv_7ob(regrade_results: dict):
    with open(CSV_7OB, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    fieldnames = list(rows[0].keys())

    FEED_7OB.mkdir(parents=True, exist_ok=True)
    updated = []

    for row in rows:
        mat  = row["matricula"]
        nome = row["nome"]

        p11_changed = False
        lab_changed = False
        p11_note    = ""
        lab_note    = ""

        # Aplicar re-avaliação P11 se disponível
        if mat in regrade_results:
            res = regrade_results[mat]
            p11_res   = res["p11_res"]
            lp        = res["lab_passed"]
            lt        = res["lab_total"]
            pr_num    = res["pr_num"]

            # P11
            if p11_res["score"] > float(row.get("pratica11_total") or 0):
                p11_changed = True
                p11_note = f"P11 reavaliado via PR #{pr_num} (repo 7ob): {p11_res['score']:.2f}/1.00"
                row["pratica11_pr"] = str(pr_num)
                row["p11_C1"] = str(p11_res["criteria"]["C1"])
                row["p11_C2"] = str(p11_res["criteria"]["C2"])
                row["p11_C3"] = str(p11_res["criteria"]["C3"])
                row["p11_C4"] = str(p11_res["criteria"]["C4"])
                row["pratica11_total"] = str(p11_res["score"])

            # Lab (só atualiza se ficou melhor)
            if lp > 0 and lp > int(row.get("lab11_gabarito_passed") or 0):
                lab_changed = True
                new_lab = round(lp / 16, 2)
                lab_note = f"Lab reavaliado via PR #{pr_num} (repo 7ob): {lp}/16 passaram"
                row["lab11_pr"] = str(pr_num)
                row["lab11_gabarito_passed"] = str(lp)
                row["lab11_gabarito_total"]  = str(lt)
                row["lab11_total"]           = str(new_lab)

            # P11 issues → observações
            if p11_res.get("issues"):
                issues_txt = "; ".join(p11_res["issues"])
                old_obs = row.get("observacoes", "") or ""
                row["observacoes"] = (old_obs.rstrip("; ") + "; " + issues_txt).strip("; ")

        # Recalcular nota_final
        p11_t = float(row.get("pratica11_total") or 0)
        lab_t = float(row.get("lab11_total") or 0)
        row["nota_final"] = str(round(p11_t + lab_t, 2))

        # Limpar avisos de commits
        old_obs = row.get("observacoes", "") or ""
        row["observacoes"] = strip_commit_warnings(old_obs)
        # Limpar avisos de lab não encontrado quando lab > 0
        if lab_t > 0:
            row["observacoes"] = strip_lab_not_found(row["observacoes"])
        # Limpar avisos de P11 não encontrado quando P11 > 0
        if p11_t > 0:
            p11_obs_patterns = [
                "P11: fork externo",
                "P11: branch em fork",
                "P11: branch no fork",
                "P11: repositorio externo",
            ]
            lines = [l.strip() for l in row["observacoes"].split(";")]
            lines = [l for l in lines if not any(p in l for p in p11_obs_patterns)]
            row["observacoes"] = "; ".join(filter(None, lines)).strip("; ")

        # Adicionar notas de reauditoria nas observações
        if p11_changed and p11_note:
            row["observacoes"] = (row["observacoes"].rstrip("; ") + "; " + p11_note).strip("; ")
        if lab_changed and lab_note:
            row["observacoes"] = (row["observacoes"].rstrip("; ") + "; " + lab_note).strip("; ")

        updated.append(row)

        # Gerar feedback
        feedback_text = generate_feedback(row, p11_changed=p11_changed, lab_changed=lab_changed,
                                          p11_note=p11_note, lab_note=lab_note)
        fname = f"feedback-{mat}-{nome.replace(' ', '_')}.txt"
        if not DRY_RUN:
            (FEED_7OB / fname).write_text(feedback_text, encoding="utf-8")

        if p11_changed or lab_changed:
            print(f"    ✅ {nome}: P11={row['pratica11_total']} Lab={row['lab11_total']} Final={row['nota_final']}")

    if not DRY_RUN:
        with open(CSV_7OB, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(updated)
        print(f"  ✅ CSV 7oB atualizado ({len(updated)} alunos)")

    return updated

# ── FASE 3: Gerar feedbacks 7oA ──────────────────────────────────────────────
def process_csv_7oa():
    with open(CSV_7OA, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    fieldnames = list(rows[0].keys())

    FEED_7OA.mkdir(parents=True, exist_ok=True)
    updated = []

    for row in rows:
        mat  = row["matricula"]
        nome = row["nome"]

        # Limpar avisos de commits
        old_obs = row.get("observacoes", "") or ""
        row["observacoes"] = strip_commit_warnings(old_obs)

        # Limpar avisos de lab não encontrado quando lab > 0
        lab_t = float(row.get("lab11_total") or 0)
        if lab_t > 0:
            row["observacoes"] = strip_lab_not_found(row["observacoes"])

        updated.append(row)

        # Gerar feedback
        feedback_text = generate_feedback(row)
        fname = f"feedback-{mat}-{nome.replace(' ', '_')}.txt"
        if not DRY_RUN:
            (FEED_7OA / fname).write_text(feedback_text, encoding="utf-8")

    if not DRY_RUN:
        with open(CSV_7OA, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(updated)
        print(f"  ✅ CSV 7oA atualizado + {len(updated)} feedbacks gerados")

    return updated

# ── FASE 4: Limpar grade-*.txt antigos ───────────────────────────────────────
def clean_old_grade_files():
    targets = [
        BASE / "grading_reports/7oB",
        BASE / "grading_reports/7oA",
        RELAT_7OB,
    ]
    for d in targets:
        for f in d.glob("grade-*.txt"):
            clean_grade_file(f)

    # Também limpar o CSV de relatorios do repo 7ob
    rel_csv = RELAT_7OB / "final-grades.csv"
    if rel_csv.exists():
        try:
            with open(rel_csv, newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            fieldnames = list(rows[0].keys())
            changed = False
            for row in rows:
                old = row.get("observacoes", "") or ""
                new = strip_commit_warnings(old)
                if new != old:
                    row["observacoes"] = new
                    changed = True
            if changed and not DRY_RUN:
                with open(rel_csv, "w", newline="", encoding="utf-8") as f:
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(rows)
                print(f"  🧹 CSV relatorios 7oB limpo: {rel_csv.name}")
        except Exception as e:
            print(f"  ⚠️  erro ao limpar {rel_csv}: {e}")

# ── FASE 5: Sincronizar feedbacks no repo 7ob ─────────────────────────────────
def sync_feedbacks_to_repo_7ob():
    """Copia os feedbacks novos para o repo 7ob (relatorios/7oB/feedbacks/)."""
    dest = RELAT_7OB / "feedbacks"
    if not DRY_RUN:
        dest.mkdir(parents=True, exist_ok=True)
        for src_f in FEED_7OB.glob("feedback-*.txt"):
            dst_f = dest / src_f.name
            dst_f.write_text(src_f.read_text(encoding="utf-8"), encoding="utf-8")
        print(f"  📁 feedbacks 7oB sincronizados em {dest}")

# ── MAIN ──────────────────────────────────────────────────────────────────────
def main():
    print("=" * 65)
    print(f"  Final Cleanup — {'DRY-RUN ' if DRY_RUN else ''}iniciado em {TS}")
    print("=" * 65)

    # Fase 1: Re-avaliar fork externo 7oB
    print("\n▶ FASE 1: Re-avaliando P11 dos alunos fork externo (7oB)...")
    regrade_results = regrade_fork_externo_7ob(
        list(csv.DictReader(open(CSV_7OB, encoding="utf-8")))
    )

    # Fase 2: Processar CSV 7oB (atualizar + feedbacks)
    print("\n▶ FASE 2: Processando CSV 7oB + gerando feedbacks...")
    rows_7ob = process_csv_7ob(regrade_results)

    # Fase 3: Processar CSV 7oA (limpar + feedbacks)
    print("\n▶ FASE 3: Processando CSV 7oA + gerando feedbacks...")
    rows_7oa = process_csv_7oa()

    # Fase 4: Limpar grade-*.txt antigos
    print("\n▶ FASE 4: Limpando grade-*.txt antigos (aviso commits)...")
    clean_old_grade_files()

    # Fase 5: Sincronizar feedbacks no repo 7ob
    print("\n▶ FASE 5: Sincronizando feedbacks no repo 7ob...")
    sync_feedbacks_to_repo_7ob()

    # Fase 6: Gerar ODS
    print("\n▶ FASE 6: Gerando ODS para Moodle...")
    if not DRY_RUN:
        ods_out_7ob = BASE / f"grading_reports/7oB/112970111-07B20261 Notas_{TS}.ods"
        fill_ods(ODS_TPL_7OB, ods_out_7ob, CSV_7OB, col_p11=None, col_lab=6)

        ods_out_7oa = BASE / f"grading_reports/7oA/112970111-07A20261 Notas_{TS}.ods"
        fill_ods(ODS_TPL_7OA, ods_out_7oa, CSV_7OA, col_p11=6, col_lab=7)

    # Fase 7: Gerar templates AVA
    print("\n▶ FASE 7: Gerando templates de notificação AVA...")
    if not DRY_RUN:
        rows_7ob_r = list(csv.DictReader(open(CSV_7OB, encoding="utf-8")))
        rows_7oa_r = list(csv.DictReader(open(CSV_7OA, encoding="utf-8")))
        generate_ava_template(rows_7ob_r, FEED_7OB, "7oB",
                              BASE / "grading_reports/7oB/ava_notificacoes.txt")
        generate_ava_template(rows_7oa_r, FEED_7OA, "7oA",
                              BASE / "grading_reports/7oA/ava_notificacoes.txt")

    # Resumo
    print("\n" + "=" * 65)
    print("  RESUMO FINAL")
    print("=" * 65)
    for mat, res in regrade_results.items():
        print(f"  {mat}: P11={res['p11_res']['score']:.2f} Lab={min(1.0, res['lab_passed']/16):.2f}")
    print(f"\n  7oB feedbacks: {FEED_7OB}")
    print(f"  7oA feedbacks: {FEED_7OA}")
    if not DRY_RUN:
        print(f"\n  ✅ Concluído! Próximo passo: git add + commit + push")

if __name__ == "__main__":
    main()
