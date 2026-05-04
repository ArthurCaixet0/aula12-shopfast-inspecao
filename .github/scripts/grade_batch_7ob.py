#!/usr/bin/env python3
"""
grade_batch.py — Correcao em lote Aula 11, Turma 7oA
=====================================================
Atividade 1: Pratica11  (test_pagamentos.py)            -- 1.0 pt (4 x 0.25)
Atividade 2: Lab Avancado (test_carrinho_integracao.py) -- 1.0 pt (gabarito 16 testes)

Saida:
  grading_reports/grade-<Matricula>-<Nome>.txt
  grading_reports/final-grades.csv

Uso:
  python scripts/grade_batch.py              # corrige todos
  python scripts/grade_batch.py --dry-run    # mostra mapa de PRs sem executar
  python scripts/grade_batch.py --matricula 2313275
"""

import ast
import csv
import os
import re
import shutil
import subprocess
import sys
import json
from pathlib import Path
from datetime import datetime

# --- CONFIG -----------------------------------------------------------------
WORKSPACE    = Path(__file__).resolve().parent.parent
REPO_P11     = WORKSPACE / "2026-2-unievangelica-payments"      # Pratica11 PRs (base/template)
REPO_LAB     = WORKSPACE / "2026-2-unievangelica-payments-7ob"  # Lab PRs (turma 7oB)
GH_REPO_P11  = "UniCode-UniEvangelica/2026-2-unievangelica-payments"
GH_REPO_LAB  = "UniCode-UniEvangelica/2026-2-unievangelica-payments-7ob"
GABARITO_P11 = WORKSPACE / "GABARITO_test_pagamentos.py"
GABARITO_LAB = WORKSPACE / "GABARITO_test_carrinho_integracao.py"
REPORTS_DIR  = WORKSPACE / "grading_reports" / "7oB"
PYTHON       = sys.executable

LAB_GABARITO_TOTAL = 16
LAB_BANDS = [(16, 1.00), (12, 0.75), (8, 0.50), (1, 0.25), (0, 0.00)]

# --- CADASTRO DE ALUNOS (base: ODS Moodle + links de entrega HTML) ----------
# pratica11_pr -> repo base/template (GH_REPO_P11)
# lab11_pr     -> repo 7ob          (GH_REPO_LAB)
STUDENTS = [
    dict(name="Diego Augusto Siqueira Batista",        matricula="2520665", login="diegoconecttec-sys",      pratica11_pr=37,   lab11_pr=None),
    dict(name="Jessica Beatriz de Sousa Cordeiro",     matricula="2310777", login="JessicaBeatrizC",         pratica11_pr=47,   lab11_pr=66),
    dict(name="Wagdo Braga Gomes Junior",               matricula="2411093", login="WagdoJR",                pratica11_pr=13,   lab11_pr=None),
    dict(name="Igor Brandao Miranda",                   matricula="2321060", login="Eagle-Aps",              pratica11_pr=33,   lab11_pr=None),
    dict(name="Juliann Costa Nascimento",               matricula="2313107", login="JuliannCN",              pratica11_pr=None, lab11_pr=None),
    dict(name="Samuel Custodio de Carvalho Rodrigues",  matricula="2312079", login="UNKNOWN",                pratica11_pr=None, lab11_pr=None),
    dict(name="Gutto de Souza Sales",                   matricula="2310431", login="unger0",                 pratica11_pr=None, lab11_pr=None,  notes="P11: fork externo (unger0), sem PR na org"),
    dict(name="Rafael Dias Ferreira Santos",            matricula="2310165", login="RafaelDias133",          pratica11_pr=19,   lab11_pr=None),
    dict(name="Fellipe Domingos Silva",                 matricula="2311469", login="fellipegps",             pratica11_pr=24,   lab11_pr=None),
    dict(name="Victor Duarte Madaleno",                 matricula="2310684", login="victor-duarte-madaleno", pratica11_pr=20,   lab11_pr=None,  notes="Lab: compare URL em 7ob sem PR numerado"),
    dict(name="Enzo Eduardo de Paula Lima",             matricula="2310728", login="Enzo-Eduardo",           pratica11_pr=35,   lab11_pr=None),
    dict(name="Karllos Eduardo Gomes Silva",            matricula="2320573", login="karllos96",              pratica11_pr=32,   lab11_pr=67),
    dict(name="Luis Fernando Pereira",                  matricula="2310111", login="UNKNOWN",                pratica11_pr=None, lab11_pr=None),
    dict(name="Gabriel Francisco Vaz Azevedo",          matricula="2313079", login="ogabrielfrancisco",      pratica11_pr=45,   lab11_pr=None),
    dict(name="Anny Gabrielly Goncalves de Oliveira",   matricula="2310019", login="annygabb",               pratica11_pr=None, lab11_pr=None,  notes="Lab: fork externo (annygabb), sem PR na org"),
    dict(name="Gustavo Garcia Neres",                   matricula="2310967", login="GustavoNeres0",          pratica11_pr=50,   lab11_pr=None),
    dict(name="Higor Giovane Monteiro Torres",          matricula="2310870", login="higorxi",                pratica11_pr=12,   lab11_pr=None,  notes="Lab: commit em fork (higorxi), sem PR na org"),
    dict(name="Gustavo Henrique Carvalho",              matricula="2312718", login="ImGustav",               pratica11_pr=30,   lab11_pr=61),
    dict(name="Ryan Henrique Costa",                    matricula="2210200", login="RyanCosta22",            pratica11_pr=None, lab11_pr=60,    notes="P11: branch em fork (RyanCosta22), sem PR na org"),
    dict(name="Luiz Henrique Cunha Siqueira",           matricula="2311269", login="LuizHenrique1811",       pratica11_pr=17,   lab11_pr=None),
    dict(name="Caio Henrique Duarte de Arruda",         matricula="2310187", login="caioarruda00",           pratica11_pr=None, lab11_pr=74),
    dict(name="Pedro Henrique Matias Echebarria",       matricula="2310055", login="PedroEchebarria",        pratica11_pr=11,   lab11_pr=57),
    dict(name="Gabriel Henrique Ventura Pinto",         matricula="2312227", login="UNKNOWN",                pratica11_pr=None, lab11_pr=None),
    dict(name="Erick Kawan Gomes da Rocha",             matricula="2312115", login="ErickKawan",             pratica11_pr=None, lab11_pr=None,  notes="Sem links validos no Moodle"),
    dict(name="Andre Lucas Silva Rocha",                matricula="2312495", login="Andre-Lucas-Dev",        pratica11_pr=42,   lab11_pr=58),
    dict(name="Joao Luccas Marques",                    matricula="2310209", login="JoaoLu2cas",             pratica11_pr=22,   lab11_pr=64),
    dict(name="Victor Manoel de Moraes",                matricula="2311453", login="VictorMoraes-PRO",       pratica11_pr=38,   lab11_pr=73),
    dict(name="Gustavo Marques dos Santos",             matricula="2320892", login="GustavoMarques22",       pratica11_pr=34,   lab11_pr=63),
    dict(name="Matheus Marques Portela",                matricula="2310823", login="oPortela",               pratica11_pr=16,   lab11_pr=59),
    dict(name="Gabriel Mendes Dujardin",                matricula="2310006", login="gabrielmdujardin",       pratica11_pr=49,   lab11_pr=None,  notes="Lab: PR em fork (gabrielmdujardin), sem PR na org"),
    dict(name="Augusto Mendes Martins",                 matricula="2311091", login="99guto",                 pratica11_pr=None, lab11_pr=None),
    dict(name="Dalton Neias de Carvalho Junior",        matricula="2310249", login="DaltonJunior",          pratica11_pr=23,   lab11_pr=62),
    dict(name="Erick Nepomuceno Ribeiro Silva",         matricula="2310817", login="erick3460",              pratica11_pr=None, lab11_pr=None,  notes="Ambos em fork externo (erick3460), sem PR na org"),
    dict(name="Wendell Novais Campos",                  matricula="2311441", login="UNKNOWN",                pratica11_pr=None, lab11_pr=None),
    dict(name="Joao Paulo Arantes De Lima",             matricula="2310138", login="joaopauloarantes",       pratica11_pr=31,   lab11_pr=None),
    dict(name="Marcos Paulo Moreira Damascena",         matricula="2310004", login="MarcosPaulo801",         pratica11_pr=28,   lab11_pr=65),
    dict(name="Caroline Pereira Xavier",                matricula="2312225", login="carolware",              pratica11_pr=None, lab11_pr=56,    notes="P11: fork externo (carolware), sem PR na org"),
    dict(name="Brunno Rafael Magalhaes Silva",          matricula="2310130", login="BrunnoRa",               pratica11_pr=14,   lab11_pr=None,  notes="Lab: branch em fork (BrunnoRa), sem PR na org"),
    dict(name="Leilane Rafaela Silva Portes",           matricula="2310478", login="LelePortes",             pratica11_pr=46,   lab11_pr=None),
    dict(name="Camilla Regina Andrade Sousa",           matricula="2310795", login="Cxreso",                 pratica11_pr=None, lab11_pr=None,  notes="P11: fork externo (Cxreso), sem PR na org"),
    dict(name="Lidia Souza de Oliveira Pietrobon",      matricula="2211131", login="Oliveira-Pietrobon",     pratica11_pr=27,   lab11_pr=None,  notes="Lab: repositorio externo diferente"),
    dict(name="Rodrigo Victorio de Lima",               matricula="2312554", login="UNKNOWN",                pratica11_pr=None, lab11_pr=None),
    dict(name="Joao Vitor de Almeida Lima",             matricula="2312455", login="Joaovazlima",            pratica11_pr=None, lab11_pr=None),
    dict(name="Gustavo Vitor dos Reis",                 matricula="2311194", login="gustavo-reis666",        pratica11_pr=21,   lab11_pr=None),
    dict(name="Nicolle Xavier Nunes",                   matricula="2312319", login="Nyxaves",                pratica11_pr=29,   lab11_pr=None),
]

# --- GIT HELPERS ------------------------------------------------------------

def _git(repo, *args, check=True):
    return subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True, check=check)

def checkout_pr_p11(pr_number):
    """Checkout Pratica11 PR from base template repo."""
    r = _git(REPO_P11, "fetch", "origin", f"refs/pull/{pr_number}/head",
             "--force", "--quiet", check=False)
    if r.returncode != 0:
        return False, f"fetch falhou (base): {r.stderr.strip()}"
    r = _git(REPO_P11, "checkout", "-f", "FETCH_HEAD", "--quiet", check=False)
    if r.returncode != 0:
        return False, f"checkout falhou (base): {r.stderr.strip()}"
    return True, ""

def checkout_pr_lab(pr_number):
    """Checkout Lab PR from 7ob repo."""
    r = _git(REPO_LAB, "fetch", "origin", f"refs/pull/{pr_number}/head",
             "--force", "--quiet", check=False)
    if r.returncode != 0:
        return False, f"fetch falhou (7ob): {r.stderr.strip()}"
    r = _git(REPO_LAB, "checkout", "-f", "FETCH_HEAD", "--quiet", check=False)
    if r.returncode != 0:
        return False, f"checkout falhou (7ob): {r.stderr.strip()}"
    return True, ""

def restore_branches(branch_p11, branch_lab):
    _git(REPO_P11, "checkout", "-f", branch_p11, "--quiet", check=False)
    _git(REPO_LAB, "checkout", "-f", branch_lab,  "--quiet", check=False)

def current_branches():
    r_p11 = _git(REPO_P11, "symbolic-ref", "--short", "HEAD", check=False)
    r_lab = _git(REPO_LAB, "symbolic-ref", "--short", "HEAD", check=False)
    return (r_p11.stdout.strip() or "main"), (r_lab.stdout.strip() or "main")

# --- PYTEST HELPERS ---------------------------------------------------------


def check_commits_count(pr_number, gh_repo, res):
    """Check commit count for a PR in the given gh_repo and record observation."""
    cmd = f"gh pr view {pr_number} --repo {gh_repo} --json commits"
    res_cmd = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    try:
        commits = json.loads(res_cmd.stdout).get("commits", [])
        n = len(commits)
        if n != 2:
            res["issues"].append(
                f"Atencao: Requisito de 2 commits NAO ATENDIDO — "
                f"O aluno submeteu {n} commit(s) neste PR.")
        else:
            res["issues"].append("Validacao Git: Requisito de 2 commits atingido com sucesso.")
    except Exception:
        pass


def _env_p11():
    return {**os.environ, "PYTHONPATH": str(REPO_P11)}

def _env_lab():
    return {**os.environ, "PYTHONPATH": str(REPO_LAB)}

def run_single_test(filepath, test_name, env, cwd):
    r = subprocess.run(
        [PYTHON, "-m", "pytest", f"{filepath}::{test_name}",
         "-v", "--tb=short", "--no-header", "-q"],
        capture_output=True, text=True, env=env, cwd=str(cwd)
    )
    return r.returncode == 0, (r.stdout + r.stderr).strip()

def run_file_tests(filepath, env, cwd):
    r = subprocess.run(
        [PYTHON, "-m", "pytest", str(filepath), "-v", "--tb=short", "--no-header"],
        capture_output=True, text=True, env=env, cwd=str(cwd)
    )
    out = r.stdout + r.stderr
    passed = len(re.findall(r" PASSED", out))
    total  = len(re.findall(r" PASSED| FAILED| ERROR", out))
    return passed, total, out.strip()

# --- CODE ANALYSIS ----------------------------------------------------------

def check_aaa_comments(filepath):
    """Returns (funcs_with_all_aaa, total_test_funcs)."""
    try:
        source = filepath.read_text(encoding="utf-8")
    except Exception:
        return 0, 0
    # Split on function definitions (handles both class methods and module-level)
    chunks = re.split(r'\n(?=    def test_|\ndef test_)', source)
    test_chunks = [c for c in chunks if re.match(r'\s*def test_', c)]
    if not test_chunks:
        chunks = re.split(r'\n(?=def test_)', source)
        test_chunks = [c for c in chunks if c.strip().startswith("def test_")]
    total = len(test_chunks)
    with_aaa = sum(
        1 for c in test_chunks
        if "# Arrange" in c and "# Act" in c and "# Assert" in c
    )
    return with_aaa, total

def count_asserts_in_func(filepath, func_name):
    try:
        tree = ast.parse(filepath.read_text(encoding="utf-8"))
    except Exception:
        return 0
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == func_name:
            return sum(1 for n in ast.walk(node) if isinstance(n, ast.Assert))
    return 0

def has_bug_fix(filepath):
    try:
        return "105.0" in filepath.read_text(encoding="utf-8")
    except Exception:
        return False

# --- GRADING: PRATICA11 (base template repo) --------------------------------

def grade_pratica11(pr_number, student):
    res = dict(score=0.0,
               criteria=dict(C1=0.0, C2=0.0, C3=0.0, C4=0.0),
               issues=[], raw="", pr=pr_number)

    ok, err = checkout_pr_p11(pr_number)
    check_commits_count(pr_number, GH_REPO_P11, res)

    if not ok:
        res["issues"].append(f"Checkout falhou para PR #{pr_number}: {err}")
        return res

    tf = REPO_P11 / "tests" / "test_pagamentos.py"
    if not tf.exists():
        res["issues"].append(
            f"tests/test_pagamentos.py nao encontrado no PR #{pr_number}. "
            "Verifique se o arquivo foi commitado na branch correta.")
        return res

    # C1 — Bug fix: assert == 105.0
    fixed = has_bug_fix(tf)
    passed_c1, out_c1 = run_single_test(tf, "test_aplicar_juros_atraso", _env_p11(), REPO_P11)
    res["raw"] += f"\n[C1]\n{out_c1}\n"
    if fixed and passed_c1:
        res["criteria"]["C1"] = 0.25
    elif fixed and not passed_c1:
        res["criteria"]["C1"] = 0.12
        res["issues"].append(
            "C1 parcial (0.12): '105.0' presente no arquivo mas test_aplicar_juros_atraso "
            "ainda falha. Verifique a logica de juros em app/pagamentos.py "
            "(formula correta: capital + capital * taxa * dias = 100 + 100*0.01*5 = 105.0).")
    else:
        res["issues"].append(
            "C1 (0.00): bug nao corrigido. O assert em test_aplicar_juros_atraso "
            "deve verificar '== 105.0'. Juros simples 1%/dia por 5 dias sobre R$100 = R$105.00.")

    # C2 — Estrutura AAA
    with_aaa, total_f = check_aaa_comments(tf)
    if total_f == 0:
        res["issues"].append("C2 (0.00): nenhuma funcao test_* encontrada no arquivo.")
    elif with_aaa == total_f:
        res["criteria"]["C2"] = 0.25
    elif with_aaa >= total_f / 2:
        res["criteria"]["C2"] = 0.12
        res["issues"].append(
            f"C2 parcial (0.12): apenas {with_aaa}/{total_f} funcoes tem # Arrange / # Act / # Assert. "
            "Adicione os 3 comentarios de secao em TODOS os test_*.")
    else:
        res["issues"].append(
            f"C2 (0.00): estrutura AAA ausente em {total_f - with_aaa}/{total_f} funcoes. "
            "Cada test_* deve conter # Arrange, # Act e # Assert separando as secoes.")

    # C3 — BVA: test_processar_reembolso com >= 3 asserts
    passed_c3, out_c3 = run_single_test(tf, "test_processar_reembolso", _env_p11(), REPO_P11)
    n_assert = count_asserts_in_func(tf, "test_processar_reembolso")
    res["raw"] += f"\n[C3]\n{out_c3}\n"
    if passed_c3 and n_assert >= 3:
        res["criteria"]["C3"] = 0.25
    elif passed_c3 and n_assert in (1, 2):
        res["criteria"]["C3"] = 0.12
        res["issues"].append(
            f"C3 parcial (0.12): test_processar_reembolso passa mas tem apenas {n_assert} assert(s). "
            "Minimo 3 casos de valor limite: (1) reembolso parcial=50.0, "
            "(2) reembolso total=100.0, (3) reembolso invalido -> retorna -1.0.")
    elif not passed_c3:
        res["issues"].append(
            f"C3 (0.00): test_processar_reembolso falha (asserts detectados: {n_assert}). "
            "Verifique os 3 casos BVA: parcial=50.0, limite=100.0, invalido (> valor_pago)=-1.0.")
    else:
        res["issues"].append(
            "C3 (0.00): test_processar_reembolso nao implementado (sem asserts).")

    # C4 — CI verde: todos os testes passam
    passed_all, total_all, out_all = run_file_tests(tf, _env_p11(), REPO_P11)
    res["raw"] += f"\n[C4]\n{out_all}\n"
    if total_all == 0:
        res["issues"].append("C4 (0.00): pytest nao coletou nenhum teste do arquivo.")
    elif passed_all == total_all:
        res["criteria"]["C4"] = 0.25
    else:
        res["issues"].append(
            f"C4 (0.00): {total_all - passed_all} de {total_all} teste(s) falham. "
            "Todos os testes devem passar (CI verde) para obter este criterio.")

    res["score"] = sum(res["criteria"].values())
    return res

# --- GRADING: LAB AVANCADO (7ob repo) --------------------------------------

def grade_lab11(pr_number, student):
    """
    Executa GABARITO_test_carrinho_integracao.py contra app/carrinho_db.py do aluno.
    Score em bandas: 16=1.00, >=12=0.75, >=8=0.50, >=1=0.25, 0=0.00
    """
    res = dict(score=0.0, passed=0, total=LAB_GABARITO_TOTAL,
               issues=[], raw="", pr=pr_number)

    ok, err = checkout_pr_lab(pr_number)
    check_commits_count(pr_number, GH_REPO_LAB, res)

    if not ok:
        res["issues"].append(f"Checkout falhou para PR #{pr_number}: {err}")
        return res

    db_file = REPO_LAB / "app" / "carrinho_db.py"
    if not db_file.exists():
        res["issues"].append(
            f"app/carrinho_db.py nao encontrado no PR #{pr_number}. "
            "Implemente todas as funcoes: criar_tabela, adicionar_item, "
            "listar_itens, calcular_total, limpar_carrinho.")
        return res

    # Copy gabarito into tests/ to avoid pytest path-with-spaces rootdir bug
    gab_tmp = REPO_LAB / "tests" / "_gabarito_lab11.py"
    shutil.copy2(GABARITO_LAB, gab_tmp)
    try:
        r = subprocess.run(
            [PYTHON, "-m", "pytest", "tests/_gabarito_lab11.py", "-v", "--tb=short", "--no-header"],
            capture_output=True, text=True, env=_env_lab(), cwd=str(REPO_LAB)
        )
    finally:
        gab_tmp.unlink(missing_ok=True)
    out = r.stdout + r.stderr
    passed = len(re.findall(r" PASSED", out))
    failed = len(re.findall(r" FAILED| ERROR", out))
    res["passed"] = passed
    res["raw"]    = out.strip()

    for min_p, nota in LAB_BANDS:
        if passed >= min_p:
            res["score"] = nota
            break

    if failed:
        failures = re.findall(r"FAILED [^\s]*::(\w+)", out)
        for f in failures[:6]:
            res["issues"].append(
                f"Gabarito falhou: {f} -- verifique a implementacao correspondente "
                "em app/carrinho_db.py")

    if not (REPO_LAB / "tests" / "test_carrinho_integracao.py").exists():
        res["issues"].append(
            "tests/test_carrinho_integracao.py nao encontrado no PR. "
            "Inclua o arquivo de testes de integracao junto ao app/carrinho_db.py.")

    return res

# --- OUTPUT -----------------------------------------------------------------

def _slug(name):
    return re.sub(r"[^a-zA-Z0-9_-]", "_", name)[:40]

def write_grade_file(student, p11, lab):
    REPORTS_DIR.mkdir(exist_ok=True)
    mat   = student["matricula"]
    path  = REPORTS_DIR / f"grade-{mat}-{_slug(student['name'])}.txt"
    total = round(p11["score"] + lab["score"], 2)
    SEP   = "=" * 65
    DIV   = "-" * 65

    L = [
        SEP,
        f"  NOTA FINAL -- {student['name']}",
        f"  Matricula : {mat}",
        f"  GitHub    : {student.get('login', '--')}",
        f"  Avaliado  : {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        SEP, "",
        "  PRATICA 11 -- Testes Unitarios (test_pagamentos.py)",
        f"  Repo      : {GH_REPO_P11}",
        f"  PR: {'#' + str(p11['pr']) if p11['pr'] else 'Nao submetido'}",
        f"  C1  Bug juros (assert == 105.0)    : {p11['criteria']['C1']:.2f} / 0.25",
        f"  C2  Estrutura AAA                  : {p11['criteria']['C2']:.2f} / 0.25",
        f"  C3  BVA test_processar_reembolso   : {p11['criteria']['C3']:.2f} / 0.25",
        f"  C4  CI verde (todos os testes)      : {p11['criteria']['C4']:.2f} / 0.25",
        f"  SUBTOTAL Pratica11                 : {p11['score']:.2f} / 1.00",
    ]
    if p11["issues"]:
        L += ["", "  Observacoes Pratica11:"]
        L += [f"    * {i}" for i in p11["issues"]]

    L += [
        "",
        "  LAB AVANCADO -- Integracao SQLite (app/carrinho_db.py)",
        f"  Repo      : {GH_REPO_LAB}",
        f"  PR: {'#' + str(lab['pr']) if lab['pr'] else 'Nao submetido'}",
        f"  Gabarito  : {lab['passed']} / {lab['total']} testes passaram",
        f"  SUBTOTAL Lab Avancado              : {lab['score']:.2f} / 1.00",
    ]
    if lab["issues"]:
        L += ["", "  Observacoes Lab Avancado:"]
        L += [f"    * {i}" for i in lab["issues"]]

    if student.get("notes"):
        L += ["", f"  Obs geral: {student['notes']}"]

    L += ["", DIV,
          f"  NOTA FINAL (Pratica11 + Lab)       : {total:.2f} / 2.00",
          SEP]

    # Notification block (technical text for professor to send student)
    all_issues = p11["issues"] + lab["issues"]
    if total < 2.0 and all_issues:
        L += ["", "  TEXTO PARA NOTIFICACAO DO ALUNO", DIV]
        if p11["pr"] and p11["issues"]:
            L += [f"  [Pratica11 -- PR #{p11['pr']} em {GH_REPO_P11}]"]
            for i in p11["issues"]:
                L += [f"    - {i}"]
        elif p11["pr"] is None:
            L += ["  [Pratica11] PR nao encontrado na org.",
                  "  -> Submeta um PR na branch pratica11/NomeSobrenome-Matricula",
                  f"     no repositorio: {GH_REPO_P11}",
                  "     com o arquivo tests/test_pagamentos.py corrigido."]
        if lab["pr"] and lab["issues"]:
            L += ["", f"  [Lab Avancado -- PR #{lab['pr']} em {GH_REPO_LAB}]"]
            for i in lab["issues"]:
                L += [f"    - {i}"]
        elif lab["pr"] is None:
            L += ["", "  [Lab Avancado] PR nao encontrado na org.",
                  "  -> Submeta um PR na branch lab11-extra/NomeSobrenome-Matricula",
                  f"     no repositorio: {GH_REPO_LAB}",
                  "     com app/carrinho_db.py e tests/test_carrinho_integracao.py."]
        L += [DIV]

    path.write_text("\n".join(L) + "\n", encoding="utf-8")
    return path

def write_csv(all_results):
    p = REPORTS_DIR / "final-grades.csv"
    fields = ["matricula", "nome", "login",
              "pratica11_pr", "p11_C1", "p11_C2", "p11_C3", "p11_C4", "pratica11_total",
              "lab11_pr", "lab11_gabarito_passed", "lab11_gabarito_total", "lab11_total",
              "nota_final", "observacoes"]
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for s, p11, lab in all_results:
            obs = "; ".join(filter(None,
                                   p11["issues"] + lab["issues"] + [s.get("notes", "")]))
            w.writerow(dict(
                matricula             = s["matricula"],
                nome                  = s["name"],
                login                 = s.get("login", ""),
                pratica11_pr          = p11.get("pr") or "",
                p11_C1                = p11["criteria"]["C1"],
                p11_C2                = p11["criteria"]["C2"],
                p11_C3                = p11["criteria"]["C3"],
                p11_C4                = p11["criteria"]["C4"],
                pratica11_total       = round(p11["score"], 2),
                lab11_pr              = lab.get("pr") or "",
                lab11_gabarito_passed = lab["passed"],
                lab11_gabarito_total  = lab["total"],
                lab11_total           = round(lab["score"], 2),
                nota_final            = round(p11["score"] + lab["score"], 2),
                observacoes           = obs.strip("; "),
            ))
    return p

# --- EMPTY RESULTS (sem PR) -------------------------------------------------

def empty_p11(pr=None, issues=None):
    return dict(score=0.0,
                criteria=dict(C1=0.0, C2=0.0, C3=0.0, C4=0.0),
                issues=issues or ["PR de Pratica11 nao submetido ou nao localizado"],
                raw="", pr=pr)

def empty_lab(pr=None, issues=None):
    return dict(score=0.0, passed=0, total=LAB_GABARITO_TOTAL,
                issues=issues or ["PR de Lab Avancado nao submetido ou nao localizado"],
                raw="", pr=pr)

# --- MAIN -------------------------------------------------------------------

def main():
    dry_run    = "--dry-run" in sys.argv
    filter_mat = None
    if "--matricula" in sys.argv:
        idx = sys.argv.index("--matricula")
        if idx + 1 < len(sys.argv):
            filter_mat = sys.argv[idx + 1]

    REPORTS_DIR.mkdir(exist_ok=True, parents=True)

    for req in [REPO_P11, REPO_LAB, GABARITO_LAB, GABARITO_P11]:
        if not req.exists():
            print(f"ERRO: nao encontrado: {req}", file=sys.stderr)
            sys.exit(1)

    orig_p11, orig_lab = current_branches()
    students = [s for s in STUDENTS
                if not filter_mat or s["matricula"] == filter_mat]

    print(f"Branch base (P11): {orig_p11}  |  Branch 7ob (Lab): {orig_lab}")
    print(f"Alunos a processar  : {len(students)}")
    print()

    if dry_run:
        print(f"{'ALUNO':<45} {'MAT':<10} {'P11 PR (base)':<15} {'LAB PR (7ob)':<14} NOTES")
        print("-" * 115)
        for s in students:
            p = f"#{s['pratica11_pr']}" if s.get("pratica11_pr") else "--"
            l = f"#{s['lab11_pr']}"     if s.get("lab11_pr")     else "--"
            print(f"{s['name']:<45} {s['matricula']:<10} {p:<15} {l:<14} {s.get('notes', '')}")
        print(f"\nTotal: {len(students)} alunos")
        return

    all_results = []

    for s in students:
        print(f"\n-- {s['name']} ({s['matricula']}) --")

        if s.get("pratica11_pr"):
            print(f"   Pratica11  PR #{s['pratica11_pr']} (base) ...", end=" ", flush=True)
            p11 = grade_pratica11(s["pratica11_pr"], s)
            _git(REPO_P11, "checkout", "-f", orig_p11, "--quiet", check=False)
            print(f"{p11['score']:.2f}/1.00")
        else:
            notes = [s["notes"]] if s.get("notes") else []
            p11 = empty_p11(issues=["PR de Pratica11 nao submetido ou fork externo"] + notes)
            print("   Pratica11  -> sem PR na org -> 0.00/1.00")

        if s.get("lab11_pr"):
            print(f"   Lab Avancado PR #{s['lab11_pr']} (7ob) ...", end=" ", flush=True)
            lab = grade_lab11(s["lab11_pr"], s)
            _git(REPO_LAB, "checkout", "-f", orig_lab, "--quiet", check=False)
            print(f"{lab['passed']}/{lab['total']} gabarito -> {lab['score']:.2f}/1.00")
        else:
            notes = [s["notes"]] if s.get("notes") else []
            lab = empty_lab(issues=["PR de Lab Avancado nao submetido ou fork externo"] + notes)
            print("   Lab Avancado -> sem PR na org -> 0.00/1.00")

        gf    = write_grade_file(s, p11, lab)
        total = round(p11["score"] + lab["score"], 2)
        print(f"   NOTA FINAL: {total:.2f}/2.00 -> {gf.name}")
        all_results.append((s, p11, lab))

    restore_branches(orig_p11, orig_lab)

    if not filter_mat:
        csv_path = write_csv(all_results)
        print(f"\n{'=' * 65}")
        print(f"  CORRECAO 7oB CONCLUIDA -- {len(all_results)} alunos")
        print(f"  CSV : {csv_path}")
        print(f"  TXT : {REPORTS_DIR}/grade-*.txt")
        print(f"{'=' * 65}")
    else:
        print(f"\nArquivo de nota em: {REPORTS_DIR}/")


if __name__ == "__main__":
    main()
