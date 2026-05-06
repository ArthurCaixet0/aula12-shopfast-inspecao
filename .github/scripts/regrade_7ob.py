#!/usr/bin/env python3
"""
Regrade 7oB — Auditoria e Correção Completa
============================================
Problemas identificados no ciclo de correção original:

  1. Lab Extra com nota 0 quando o aluno incluiu carrinho_db.py no mesmo PR da P11
     (o grader esperava um PR separado para o Lab, mas muitos alunos submeteram tudo
     em um único PR)

  2. Critério de 2 commits: falso‑positivo que afetou TODOS os alunos (contador
     somava commits históricos, não do PR)

  3. C3 parcial (processar_reembolso): gabarito usa `valor_reembolso_limite = 100.0`
     e espera retorno 100.0, mas o template fornecido retorna 0.0 — bug no gabarito,
     não nos alunos

  ESTRATÉGIA DE RE-CORREÇÃO:
  - Para cada aluno com pratica11_pr e lab11_total == 0:
      • Faz checkout do PR da P11
      • Executa GABARITO_test_carrinho_integracao.py
      • Se passar ≥ 1 teste → atualiza lab11_total = passed/16 (proporcional)
  - Mantém P11 original (C1-C4 foram avaliados manualmente + CI)
  - Remove observações de "2 commits" (falso‑positivo sistêmico)
  - Gera feedback individual por aluno em grading_reports/7oB/feedbacks/
  - Atualiza grading_reports/7oB/final-grades.csv com revisedAt flag

Uso:
    python3 .github/scripts/regrade_7ob.py
    python3 .github/scripts/regrade_7ob.py --dry-run  (só mostra o que faria)
"""
import csv
import os
import subprocess
import sys
import re
from pathlib import Path
from datetime import datetime

# ─── Configuração de Caminhos ────────────────────────────────────────────────
BASE       = Path("/Users/gomescarlosjr/Documents/98. Dev Folder/uniEvangélica")
REPO_7OB   = BASE / "2026-2-unievangelica-payments-7ob"
GABARITO_P11  = BASE / ".github/rubrics/GABARITO_test_pagamentos.py"
GABARITO_LAB  = BASE / ".github/rubrics/GABARITO_test_carrinho_integracao.py"
CSV_IN     = BASE / "grading_reports/7oB/final-grades.csv"
CSV_OUT    = BASE / "grading_reports/7oB/final-grades.csv"   # sobrescreve
FEED_DIR   = BASE / "grading_reports/7oB/feedbacks"
TS         = datetime.now().strftime("%Y%m%d_%H%M")

DRY_RUN = "--dry-run" in sys.argv

# ─── Helpers ─────────────────────────────────────────────────────────────────
def run(cmd, cwd=None, capture=True, env=None):
    """Executa comando e retorna (returncode, stdout+stderr)."""
    result = subprocess.run(
        cmd, cwd=cwd, capture_output=capture, text=True, env=env
    )
    return result.returncode, (result.stdout or "") + (result.stderr or "")

def checkout_pr(pr_number: int) -> bool:
    """Faz fetch + checkout de um PR pelo número. Retorna True se OK."""
    branch = f"regrade-pr-{pr_number}"
    # Deleta branch local se já existir
    run(["git", "branch", "-D", branch], cwd=REPO_7OB)
    code, out = run(
        ["git", "fetch", "origin", f"refs/pull/{pr_number}/head:{branch}"],
        cwd=REPO_7OB
    )
    if code != 0:
        print(f"  ⚠️  fetch PR #{pr_number} falhou: {out[:120]}")
        return False
    code, out = run(["git", "checkout", branch], cwd=REPO_7OB)
    if code != 0:
        print(f"  ⚠️  checkout PR #{pr_number} falhou: {out[:120]}")
        return False
    return True

def run_pytest(test_file: Path, student_repo: Path) -> tuple[int, int, str]:
    """
    Executa pytest em test_file com PYTHONPATH apontando para student_repo.
    Retorna (passed, total, output).
    Usa path relativo a BASE para evitar que pytest resolva rootdir incorretamente
    quando recebe um path absoluto fora do cwd.
    """
    env = os.environ.copy()
    env["PYTHONPATH"] = str(student_repo) + ":" + env.get("PYTHONPATH", "")
    # Path relativo a BASE (cwd do subprocess) para pytest encontrar o arquivo corretamente
    try:
        rel_test = str(test_file.relative_to(BASE))
    except ValueError:
        rel_test = str(test_file)
    code, out = run(
        [sys.executable, "-m", "pytest", rel_test, "-v", "--tb=short", "--no-header"],
        cwd=str(BASE),
        env=env
    )
    # Parse "X passed" e "X failed" do output
    passed = len(re.findall(r" PASSED", out))
    failed = len(re.findall(r" FAILED", out))
    errors = len(re.findall(r" ERROR", out))
    total_run = passed + failed + errors
    return passed, total_run, out

def cleanup_branch(pr_number: int):
    """Remove branch local temporária."""
    branch = f"regrade-pr-{pr_number}"
    run(["git", "checkout", "main"], cwd=REPO_7OB)
    run(["git", "branch", "-D", branch], cwd=REPO_7OB)

def strip_commit_warnings(obs: str) -> str:
    """Remove avisos de falso-positivo de commits do campo observações."""
    lines = [l.strip() for l in obs.split(";")]
    cleaned = [l for l in lines if "Requisito de 2 commits" not in l]
    return "; ".join(filter(None, cleaned)).strip("; ")

def strip_lab_not_found(obs: str) -> str:
    """Remove avisos de 'lab não encontrado' quando o lab já foi validado."""
    patterns = [
        "PR de Lab Avancado nao submetido ou fork externo",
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

# ─── Score Breakdown para feedback ───────────────────────────────────────────
def score_p11(row: dict) -> str:
    c1   = float(row["p11_C1"])
    c2   = float(row["p11_C2"])
    c3   = float(row["p11_C3"])
    c4   = float(row["p11_C4"])
    tot  = float(row["pratica11_total"])
    return (
        f"  C1 — test_aplicar_juros_atraso: {c1:.2f}/0.25\n"
        f"  C2 — Arrange/Act/Assert em todos os testes: {c2:.2f}/0.25\n"
        f"  C3 — test_processar_reembolso (≥3 casos BVA): {c3:.2f}/0.25\n"
        f"  C4 — CI verde (todos os testes passam): {c4:.2f}/0.25\n"
        f"  ─────────────────────────────────────────────\n"
        f"  TOTAL P11: {tot:.2f}/1.00\n"
    )

def score_lab(row: dict) -> str:
    pr   = row["lab11_pr"]
    passed = int(row["lab11_gabarito_passed"]) if row["lab11_gabarito_passed"] else 0
    total  = int(row["lab11_gabarito_total"])  if row["lab11_gabarito_total"]  else 16
    grade  = float(row["lab11_total"])
    return (
        f"  PR Lab Extra: #{pr or 'não identificado'}\n"
        f"  Gabarito: {passed}/{total} testes passaram\n"
        f"  ─────────────────────────────────────────────\n"
        f"  TOTAL Lab Extra: {grade:.2f}/1.00\n"
    )

def generate_feedback(row: dict, lab_changed: bool = False, lab_note: str = "") -> str:
    nome  = row["nome"]
    mat   = row["matricula"]
    final = float(row["nota_final"])
    obs   = row.get("observacoes", "")
    pr_p11 = row["pratica11_pr"]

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
        f"{score_p11(row)}"
        f"└──────────────────────────────────────────────────────\n\n"
    )

    lab_section = (
        f"┌─ LAB EXTRA (Testes de Integração)\n"
        f"│\n"
        f"{score_lab(row)}"
    )
    if lab_changed:
        lab_section += f"│  ⭐ Nota do Lab foi ATUALIZADA na reauditoria ({TS[:8]})\n"
        if lab_note:
            lab_section += f"│  ℹ️  {lab_note}\n"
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

# ─── Loop Principal ───────────────────────────────────────────────────────────
def main():
    FEED_DIR.mkdir(parents=True, exist_ok=True)

    with open(CSV_IN, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    fieldnames = list(rows[0].keys())
    updated_rows = []
    summary = []

    total = len(rows)
    for i, row in enumerate(rows):
        nome    = row["nome"]
        mat     = row["matricula"]
        pr_p11  = row["pratica11_pr"].strip()
        lab_pr  = row["lab11_pr"].strip()
        lab_tot = float(row["lab11_total"]) if row["lab11_total"] else 0.0
        lab_passed_old = int(row["lab11_gabarito_passed"]) if row["lab11_gabarito_passed"] else 0

        print(f"\n[{i+1}/{total}] {nome} — matric. {mat}")

        lab_changed  = False
        lab_note_txt = ""
        new_lab_passed = lab_passed_old
        new_lab_total  = lab_tot

        # ── Re-avaliar Lab Extra se nota = 0 e existe PR da P11 ──────────
        if lab_tot == 0.0 and pr_p11:
            print(f"  → Lab zerado, tentando via PR P11 #{pr_p11}...")
            if not DRY_RUN:
                ok = checkout_pr(int(pr_p11))
                if ok:
                    passed, total_tests, output = run_pytest(GABARITO_LAB, REPO_7OB)
                    print(f"  → Lab gabarito: {passed}/{total_tests} passaram")
                    if passed > 0:
                        lab_changed       = True
                        new_lab_passed    = passed
                        new_lab_total     = round(passed / 16, 2)
                        lab_note_txt      = f"Gabarito Lab rodado no PR P11 #{pr_p11}: {passed}/16 passaram."
                        row["lab11_pr"]             = pr_p11    # PR da P11 continha o Lab
                        row["lab11_gabarito_passed"] = str(passed)
                        row["lab11_gabarito_total"]  = str(total_tests)
                        row["lab11_total"]           = str(new_lab_total)
                    cleanup_branch(int(pr_p11))
            else:
                print("  [dry-run] pulando execução real.")

        # ── Recalcular nota_final ─────────────────────────────────────────
        p11_total = float(row["pratica11_total"]) if row["pratica11_total"] else 0.0
        if lab_changed:
            new_final = round(p11_total + new_lab_total, 2)
            row["nota_final"] = str(new_final)
            print(f"  ✅ nota atualizada: {p11_total} + {new_lab_total} = {new_final}")
        else:
            new_final = float(row["nota_final"]) if row["nota_final"] else 0.0

        # ── Limpar observações de falso-positivo de commits ───────────────
        old_obs = row.get("observacoes", "")
        row["observacoes"] = strip_commit_warnings(old_obs)
        # Remove avisos de lab não encontrado sempre que o lab tiver nota > 0
        current_lab = float(row["lab11_total"]) if row["lab11_total"] else 0.0
        if current_lab > 0:
            row["observacoes"] = strip_lab_not_found(row["observacoes"])
        if lab_changed and lab_note_txt:
            row["observacoes"] = (row["observacoes"].rstrip("; ") + "; " + lab_note_txt).strip("; ")

        updated_rows.append(row)

        # ── Gerar feedback ────────────────────────────────────────────────
        feedback_text = generate_feedback(row, lab_changed=lab_changed, lab_note=lab_note_txt)
        feedback_path = FEED_DIR / f"feedback-{mat}-{nome.replace(' ', '_')}.txt"
        if not DRY_RUN:
            feedback_path.write_text(feedback_text, encoding="utf-8")
            print(f"  📄 feedback salvo: feedbacks/{feedback_path.name}")

        # ── Resumo para log ───────────────────────────────────────────────
        status = "ATUALIZADO" if lab_changed else "sem_mudanca"
        summary.append((mat, nome, p11_total, new_lab_total, new_final, status))

    # ── Escrever novo CSV ─────────────────────────────────────────────────
    if not DRY_RUN:
        with open(CSV_OUT, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(updated_rows)
        print(f"\n✅ CSV atualizado: {CSV_OUT}")

    # ── Imprimir sumário ──────────────────────────────────────────────────
    print("\n" + "═" * 65)
    print(f"{'MATRÍCULA':<10} {'NOME':<35} {'P11':>4} {'LAB':>4} {'FINAL':>6} STATUS")
    print("─" * 65)
    for mat, nome, p11, lab, final, status in summary:
        flag = "⭐" if status == "ATUALIZADO" else "  "
        print(f"{mat:<10} {nome[:35]:<35} {p11:>4.2f} {lab:>4.2f} {final:>6.2f} {flag}")
    print("═" * 65)

    changed = sum(1 for *_, s in summary if s == "ATUALIZADO")
    print(f"\n  Total alunos: {len(summary)}")
    print(f"  Lab atualizado: {changed}")
    print(f"  Feedbacks em: {FEED_DIR}")

if __name__ == "__main__":
    main()
