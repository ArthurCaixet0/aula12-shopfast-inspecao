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
from pathlib import Path
from datetime import datetime

# --- CONFIG -----------------------------------------------------------------
WORKSPACE    = Path(__file__).resolve().parent.parent
REPO_7OA     = WORKSPACE / "2026-2-unievangelica-payments-7oA"
GABARITO_P11 = WORKSPACE / "GABARITO_test_pagamentos.py"
GABARITO_LAB = WORKSPACE / "GABARITO_test_carrinho_integracao.py"
REPORTS_DIR  = WORKSPACE / "grading_reports"
PYTHON       = sys.executable

LAB_GABARITO_TOTAL = 16
LAB_BANDS = [(16, 1.00), (12, 0.75), (8, 0.50), (1, 0.25), (0, 0.00)]

# --- CADASTRO DE ALUNOS -----------------------------------------------------
STUDENTS = [
    dict(name="Geovanna Teresa Felix",              matricula="2313275", login="geovannaffelixx",    pratica11_pr=40,   lab11_pr=49),
    dict(name="Vinicius Rodrigues Martins",         matricula="2311066", login="VIN1RM",             pratica11_pr=52,   lab11_pr=53),
    dict(name="Camilly Christine Sacch Floriano",   matricula="2312301", login="CamillyFloriano",    pratica11_pr=50,   lab11_pr=54,  notes="lab11 fork branch=main"),
    dict(name="Fernando Sergio Ribeiro da Silva",   matricula="2310254", login="Nando006",           pratica11_pr=48,   lab11_pr=55,  notes="lab11 fork branch=main"),
    dict(name="Wanderley Pereira de Souza Neto",   matricula="2313397", login="UniWanderley",        pratica11_pr=42,   lab11_pr=56),
    dict(name="Gabriel Bertonsin Silva Brito",      matricula="2321135", login="GBertonsin",         pratica11_pr=1,    lab11_pr=57,  notes="pratica11 PR#1 branch=pratica11/GabrielBertonsin-2321135"),
    dict(name="Ryan Gustavo Leite Teodoro",         matricula="2311671", login="RyanLeiteGit",       pratica11_pr=58,   lab11_pr=58,  notes="lab11 no mesmo PR que pratica11 (branch unica)"),
    dict(name="Andre Marcos de Sousa Tavares",      matricula="2313280", login="AndreST141",         pratica11_pr=12,   lab11_pr=59,  notes="pratica11 PR#12; lab11 branch=pratica11-integracao PR#59"),
    dict(name="Joao Marcelo Conceicao Sousa",       matricula="2311149", login="joaomarceloo1",      pratica11_pr=60,   lab11_pr=60,  notes="lab11 no mesmo PR que pratica11 (branch unica)"),
    dict(name="Kayran Henrique Reis Teixeira",      matricula="2310370", login="kayran-teixeira",    pratica11_pr=31,   lab11_pr=61),
    dict(name="Rafael Souto Sena",                  matricula="2310095", login="rafaelsoutoo",       pratica11_pr=4,    lab11_pr=62,  notes="pratica11 PR#4 branch=main; lab11 PR#62 sem conteudo"),
    dict(name="Allan Silveira de Lima",             matricula="2311427", login="Allan-2004",         pratica11_pr=39,   lab11_pr=63,  notes="lab11 fork branch=main"),
    dict(name="Nicolas Amaral de Almeida",          matricula="2310794", login="nicollinoxx",        pratica11_pr=65,   lab11_pr=65,  notes="lab11 no mesmo PR que pratica11 (branch unica)"),
    dict(name="Adriel Fernandes Campos",            matricula="2310107", login="AdrielCampos134",    pratica11_pr=64,   lab11_pr=66,  notes="lab11 branch=pratica11-integracao"),
    dict(name="Arthur Caixeta de Souza",            matricula="2310864", login="ArthurCaixet0",      pratica11_pr=27,   lab11_pr=67,  notes="pratica11 PR#27; lab11 branch=pratica12"),
    dict(name="Rafael Franca Martins",              matricula="2310947", login="RafaelMartins8",     pratica11_pr=44,   lab11_pr=68,  notes="lab11 branch=AtividadeExtra-SQLite"),
    dict(name="Kalleb Claudino de Souza",           matricula="2312735", login="Kalleb12s",          pratica11_pr=41,   lab11_pr=69,  notes="lab11 PR#69 (branch unica com pratica11 em PR#41)"),
    dict(name="Guilherme Poloniato Salomao",        matricula="2310359", login="GuiPoloniato",       pratica11_pr=11,   lab11_pr=70,  notes="pratica11 PR#11"),
    dict(name="Felipe Rodrigues Sousa",             matricula="2310179", login="FelipeRodrigues07",  pratica11_pr=43,   lab11_pr=71),
    dict(name="Rachel Vieira Ramos Alves",          matricula="2310775", login="Rachel-ftng",        pratica11_pr=22,   lab11_pr=72,  notes="pratica11 PR#22 (tambem tem lab11); lab11 principal=PR#72"),
    dict(name="Juliano Quirino Junior",             matricula="2311420", login="Arkhm",              pratica11_pr=47,   lab11_pr=73,  notes="lab11 branch=teste-integracao"),
    dict(name="Hugo Gabriel Cunha Alves",           matricula="2312923", login="HugoTGabriel",       pratica11_pr=75,   lab11_pr=75,  notes="lab11 no mesmo PR que pratica11 (branch unica)"),
    dict(name="Leticia de Fatima Barcelos Porto",   matricula="2311089", login="Dheakne",            pratica11_pr=77,   lab11_pr=78),
    dict(name="Ana Clara Rodrigues Pires",          matricula="2311991", login="Anaclararp2023",     pratica11_pr=79,   lab11_pr=79,  notes="lab11 no mesmo PR que pratica11 (branch unica)"),
    dict(name="Kaua Barbosa Goncalves",             matricula="2311131", login="KauaGoncalves27",    pratica11_pr=80,   lab11_pr=80,  notes="lab11 no mesmo PR que pratica11 (branch unica)"),
    dict(name="Eduardo Fernandes Habib Vieira",     matricula="2310935", login="eduardofhabib",      pratica11_pr=15,   lab11_pr=15,  notes="ambas atividades na mesma branch (main fork PR#15); mat da titulo do PR"),
    dict(name="Vitor de Aguiar Adriao",             matricula="2310796", login="vitordeaguiargm-bot", pratica11_pr=6,  lab11_pr=6,   notes="lab11 no mesmo PR que pratica11 (branch unica)"),
    dict(name="Samuel Elias Morais Pereira",        matricula="2310544", login="samuelempGIT",       pratica11_pr=36,   lab11_pr=36,  notes="lab11 no mesmo PR que pratica11 (branch unica)"),
    dict(name="Beatriz Araujo Nogueira Lima",       matricula="UNKNOWN", login="UNKNOWN",            pratica11_pr=None, lab11_pr=None, notes="Codigo colado no Moodle, sem PR"),
    dict(name="Guilherme Miguel Pereira Oliveira",  matricula="2310078", login="guilhermeMiguel123", pratica11_pr=38,   lab11_pr=None, notes="lab11 nao submetido"),
    dict(name="Victor Hugo Aquino dos Santos",      matricula="2310096", login="Victor-Hugo-Aquino", pratica11_pr=5,    lab11_pr=74,  notes="pratica11 PR#5"),
    dict(name="Andre Filho Nunes dos Santos",       matricula="UNKNOWN", login="UNKNOWN",            pratica11_pr=None, lab11_pr=None, notes="Fork externo, sem PR na org"),
    dict(name="Gustavo Henrique Tavares Borges",    matricula="UNKNOWN", login="UNKNOWN",            pratica11_pr=None, lab11_pr=None, notes="Fork externo, sem PR na org"),
    dict(name="Jonatas Camargo Brandao",            matricula="2312616", login="Jonatassss",         pratica11_pr=45,   lab11_pr=76,  notes="pratica11 branch=entrega-final (nao-padrao)"),
    dict(name="Joao Pedro Barbosa Moreira",         matricula="2312662", login="barbooosa",          pratica11_pr=None, lab11_pr=None, notes="PR no repo errado (7oB) PR#71 fechado"),
    dict(name="Jullio Cesar Godoi Dutra",           matricula="UNKNOWN", login="UNKNOWN",            pratica11_pr=None, lab11_pr=None, notes="PR no repo errado (7oB)"),
    dict(name="Vinicius Fernandes de Jesus",        matricula="UNKNOWN", login="UNKNOWN",            pratica11_pr=None, lab11_pr=None, notes="PR no repo errado (7oB)"),
    dict(name="Eduardo de Oliveira Araujo",         matricula="2310173", login="Eduardo876",         pratica11_pr=51,   lab11_pr=51,  notes="lab11 no mesmo PR que pratica11 (branch unica)"),
    dict(name="Gabriel Pedro Silva Dutra",          matricula="UNKNOWN", login="UNKNOWN",            pratica11_pr=None, lab11_pr=None, notes="PR nao verificado"),
    # --- Identificados por branch/descricao de PR em 2026-05-04 ---
    dict(name="Kauan Alexander Alves Santos",       matricula="2310656", login="kakalexander",       pratica11_pr=2,    lab11_pr=None),
    dict(name="Luiz Felipe Bento de Souza Lima",    matricula="2121213", login="Lu1zF3lipe",          pratica11_pr=7,    lab11_pr=7,   notes="ambas atividades na mesma branch (main fork PR#7)"),
    dict(name="Fabricio Pereira da Costa Filho",    matricula="2312255", login="FabricioPereira008",  pratica11_pr=8,    lab11_pr=None),
    dict(name="Felipe da Silva Pereira Alves",      matricula="2310995", login="fdasilvapa",          pratica11_pr=9,    lab11_pr=9,   notes="ambas atividades na mesma branch (PR#9); screenshot confirma testes passando"),
    dict(name="Felipe Rocha Martins",               matricula="2313096", login="FelipeRochaMartins",  pratica11_pr=10,   lab11_pr=None),
    dict(name="Igor Augusto Ribeiro de Paula",      matricula="2312271", login="1gor4august0",        pratica11_pr=13,   lab11_pr=None),
    dict(name="Joao Marcelo Gomes Pereira Pinto",   matricula="2310685", login="JoaoMarceloGomesPereira", pratica11_pr=14, lab11_pr=None),
    dict(name="Gabriel Weidlich Santos",            matricula="2310272", login="GabrielWeidlich",     pratica11_pr=16,   lab11_pr=None, notes="branch=pratica11/GabrielWeidlich-23101272 (typo no branch)"),
    dict(name="Joao Vitor Macieira de Andrade",     matricula="2310287", login="joaovmandrade",       pratica11_pr=17,   lab11_pr=None),
    dict(name="Carlos Eduardo Silva Costa",         matricula="2311250", login="Sukhiino",            pratica11_pr=18,   lab11_pr=None),
    dict(name="Sofia Silva Vieira D'abadia",        matricula="2311087", login="gahlure",             pratica11_pr=20,   lab11_pr=None),
    dict(name="Matheus Abrao Flores",               matricula="2310200", login="maflores04",          pratica11_pr=21,   lab11_pr=None, notes="pyc de carrinho commitado mas sem source lab11"),
    dict(name="Matheus Sabino Ribeiro",             matricula="2313148", login="Madara062",           pratica11_pr=23,   lab11_pr=None),
    dict(name="Deusmair Junio Souza Prado",         matricula="2310074", login="JuniorPrado99",       pratica11_pr=29,   lab11_pr=None),
    dict(name="Clara Luz Lopes Dias Cruz",          matricula="2310133", login="claraluzlopes",       pratica11_pr=30,   lab11_pr=None),
    dict(name="Hamilton Naranjo Junior",            matricula="2310262", login="Hamilton1014",        pratica11_pr=33,   lab11_pr=None),
    dict(name="Ian Correa Couto",                   matricula="2310137", login="IanCoutoFTT",         pratica11_pr=35,   lab11_pr=None, notes="apenas pyc commitados; source test pode estar sem modificacao"),
    dict(name="Lucas Bastos Franco",                matricula="2310622", login="LucasfcBastos",       pratica11_pr=37,   lab11_pr=None),
    dict(name="Davi Maestri Ribeiro",               matricula="2311143", login="davimaestri",         pratica11_pr=46,   lab11_pr=None),
]

# --- GIT HELPERS ------------------------------------------------------------

def _git(repo, *args, check=True):
    return subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True, check=check)

def checkout_pr(pr_number):
    """Fetch PR head via FETCH_HEAD (bypasses .DS_Store conflict)."""
    r = _git(REPO_7OA, "fetch", "origin", f"refs/pull/{pr_number}/head",
             "--force", "--quiet", check=False)
    if r.returncode != 0:
        return False, f"fetch falhou: {r.stderr.strip()}"
    r = _git(REPO_7OA, "checkout", "-f", "FETCH_HEAD", "--quiet", check=False)
    if r.returncode != 0:
        return False, f"checkout falhou: {r.stderr.strip()}"
    return True, ""

def restore_branch(branch):
    _git(REPO_7OA, "checkout", "-f", branch, "--quiet", check=False)

def current_branch():
    r = _git(REPO_7OA, "symbolic-ref", "--short", "HEAD", check=False)
    return r.stdout.strip() or "main"

# --- PYTEST HELPERS ---------------------------------------------------------

def _env():
    return {**os.environ, "PYTHONPATH": str(REPO_7OA)}

def run_single_test(filepath, test_name):
    r = subprocess.run(
        [PYTHON, "-m", "pytest", f"{filepath}::{test_name}",
         "-v", "--tb=short", "--no-header", "-q"],
        capture_output=True, text=True, env=_env(), cwd=str(REPO_7OA)
    )
    return r.returncode == 0, (r.stdout + r.stderr).strip()

def run_file_tests(filepath):
    r = subprocess.run(
        [PYTHON, "-m", "pytest", str(filepath), "-v", "--tb=short", "--no-header"],
        capture_output=True, text=True, env=_env(), cwd=str(REPO_7OA)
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

# --- GRADING: PRATICA11 -----------------------------------------------------

def grade_pratica11(pr_number, student):
    res = dict(score=0.0,
               criteria=dict(C1=0.0, C2=0.0, C3=0.0, C4=0.0),
               issues=[], raw="", pr=pr_number)

    ok, err = checkout_pr(pr_number)
    if not ok:
        res["issues"].append(f"Checkout falhou para PR #{pr_number}: {err}")
        return res

    tf = REPO_7OA / "tests" / "test_pagamentos.py"
    if not tf.exists():
        res["issues"].append(
            f"tests/test_pagamentos.py nao encontrado no PR #{pr_number}. "
            "Verifique se o arquivo foi commitado na branch correta.")
        return res

    # C1 — Bug fix: assert == 105.0
    fixed = has_bug_fix(tf)
    passed_c1, out_c1 = run_single_test(tf, "test_aplicar_juros_atraso")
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
    passed_c3, out_c3 = run_single_test(tf, "test_processar_reembolso")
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
    passed_all, total_all, out_all = run_file_tests(tf)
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

# --- GRADING: LAB AVANCADO --------------------------------------------------

def grade_lab11(pr_number, student):
    """
    Executa GABARITO_test_carrinho_integracao.py contra app/carrinho_db.py do aluno.
    Score em bandas: 16=1.00, >=12=0.75, >=8=0.50, >=1=0.25, 0=0.00
    """
    res = dict(score=0.0, passed=0, total=LAB_GABARITO_TOTAL,
               issues=[], raw="", pr=pr_number)

    ok, err = checkout_pr(pr_number)
    if not ok:
        res["issues"].append(f"Checkout falhou para PR #{pr_number}: {err}")
        return res

    db_file = REPO_7OA / "app" / "carrinho_db.py"
    if not db_file.exists():
        res["issues"].append(
            f"app/carrinho_db.py nao encontrado no PR #{pr_number}. "
            "Implemente todas as funcoes: criar_tabela, adicionar_item, "
            "listar_itens, calcular_total, limpar_carrinho.")
        return res

    # Copy gabarito into tests/ to avoid pytest path-with-spaces rootdir bug
    gab_tmp = REPO_7OA / "tests" / "_gabarito_lab11.py"
    shutil.copy2(GABARITO_LAB, gab_tmp)
    try:
        r = subprocess.run(
            [PYTHON, "-m", "pytest", "tests/_gabarito_lab11.py", "-v", "--tb=short", "--no-header"],
            capture_output=True, text=True, env=_env(), cwd=str(REPO_7OA)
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

    if not (REPO_7OA / "tests" / "test_carrinho_integracao.py").exists():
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
            L += [f"  [Pratica11 -- PR #{p11['pr']}]"]
            for i in p11["issues"]:
                L += [f"    - {i}"]
        elif p11["pr"] is None:
            L += ["  [Pratica11] PR nao encontrado.",
                  "  -> Submeta um PR na branch pratica11/NomeSobrenome-Matricula",
                  "     com o arquivo tests/test_pagamentos.py corrigido."]
        if lab["pr"] and lab["issues"]:
            L += ["", f"  [Lab Avancado -- PR #{lab['pr']}]"]
            for i in lab["issues"]:
                L += [f"    - {i}"]
        elif lab["pr"] is None:
            L += ["", "  [Lab Avancado] PR nao encontrado.",
                  "  -> Submeta um PR na branch lab11-extra/NomeSobrenome-Matricula",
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

    REPORTS_DIR.mkdir(exist_ok=True)

    for req in [REPO_7OA, GABARITO_LAB, GABARITO_P11]:
        if not req.exists():
            print(f"ERRO: nao encontrado: {req}", file=sys.stderr)
            sys.exit(1)

    original = current_branch()
    students = [s for s in STUDENTS
                if not filter_mat or s["matricula"] == filter_mat]

    print(f"Branch atual do repo: {original}")
    print(f"Alunos a processar  : {len(students)}")
    print()

    if dry_run:
        print(f"{'ALUNO':<45} {'MAT':<10} {'P11 PR':<8} {'LAB PR':<8} NOTES")
        print("-" * 105)
        for s in students:
            p = f"#{s['pratica11_pr']}" if s.get("pratica11_pr") else "--"
            l = f"#{s['lab11_pr']}"     if s.get("lab11_pr")     else "--"
            print(f"{s['name']:<45} {s['matricula']:<10} {p:<8} {l:<8} {s.get('notes', '')}")
        print(f"\nTotal: {len(students)} alunos")
        return

    all_results = []

    for s in students:
        print(f"\n-- {s['name']} ({s['matricula']}) --")

        if s.get("pratica11_pr"):
            print(f"   Pratica11  PR #{s['pratica11_pr']} ...", end=" ", flush=True)
            p11 = grade_pratica11(s["pratica11_pr"], s)
            restore_branch(original)
            print(f"{p11['score']:.2f}/1.00")
        else:
            notes = [s["notes"]] if s.get("notes") else []
            p11 = empty_p11(issues=["PR de Pratica11 nao submetido"] + notes)
            print("   Pratica11  -> sem PR -> 0.00/1.00")

        if s.get("lab11_pr"):
            print(f"   Lab Avancado PR #{s['lab11_pr']} ...", end=" ", flush=True)
            lab = grade_lab11(s["lab11_pr"], s)
            restore_branch(original)
            print(f"{lab['passed']}/{lab['total']} gabarito -> {lab['score']:.2f}/1.00")
        else:
            notes = [s["notes"]] if s.get("notes") else []
            lab = empty_lab(issues=["PR de Lab Avancado nao submetido"] + notes)
            print("   Lab Avancado -> sem PR -> 0.00/1.00")

        gf    = write_grade_file(s, p11, lab)
        total = round(p11["score"] + lab["score"], 2)
        print(f"   NOTA FINAL: {total:.2f}/2.00 -> {gf.name}")
        all_results.append((s, p11, lab))

    restore_branch(original)

    if not filter_mat:
        csv_path = write_csv(all_results)
        print(f"\n{'=' * 65}")
        print(f"  CORRECAO CONCLUIDA -- {len(all_results)} alunos")
        print(f"  CSV : {csv_path}")
        print(f"  TXT : {REPORTS_DIR}/grade-*.txt")
        print(f"{'=' * 65}")
    else:
        print(f"\nArquivo de nota em: {REPORTS_DIR}/")


if __name__ == "__main__":
    main()
