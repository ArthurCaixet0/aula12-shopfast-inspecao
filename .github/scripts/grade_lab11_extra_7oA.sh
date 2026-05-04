#!/usr/bin/env bash
# =============================================================================
# grade_lab11_extra_7oA.sh — Lab Avançado Testes de Integração (Carrinho UniPay)
#
# Checks out each valid student PR, runs pytest on test_carrinho_integracao.py,
# and generates an HTML report per student in grading_reports/.
#
# Requirements: gh CLI (authenticated as gomescarlosrjr), python3 + pytest-html
# Usage: bash scripts/grade_lab11_extra_7oA.sh
# =============================================================================
set -euo pipefail

WORKSPACE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_LOCAL="$WORKSPACE_DIR/2026-2-unievangelica-payments-7oA"
REPO_SLUG="UniCode-UniEvangelica/2026-2-unievangelica-payments-7oA"
REPORTS_DIR="$WORKSPACE_DIR/grading_reports"
VENV_PYTHON="$WORKSPACE_DIR/.venv/bin/python"
PYTHON="${VENV_PYTHON}"
[ ! -f "$PYTHON" ] && PYTHON="python3"

# ---------------------------------------------------------------------------
# Student PRs to evaluate — format: "PR_NUMBER|STUDENT_LABEL|STATUS"
# Status: APPROVED | REVIEW
# ---------------------------------------------------------------------------
declare -a STUDENTS=(
  "49|GeovannaTeresaFelix-2313275|APPROVED"
  "53|ViniciusRodrigues-2311066|APPROVED"
  "56|WanderleyNeto-2313397|APPROVED"
  "57|GabrielBertonsin-2321135|APPROVED"
  "61|KayranHenriqueReisTeixeira-2310370|APPROVED"
  "70|GuilhermePoloniato-2310359|APPROVED"
  "71|FelipeRodrigues-2310179|APPROVED"
  "78|LeticiaPorto-2311089|APPROVED"
  "54|CamillyChristine-3140977|REVIEW"
  "55|FernandoSergio-3140978|REVIEW"
  "59|AndreMarcos-2313280|REVIEW"
  "63|AllanSilveira-3141062|REVIEW"
  "66|AdrielCampos-2310107|REVIEW"
  "68|RafaelFranca-2310947|REVIEW"
  "72|RachelVieira-3140999|REVIEW"
  "73|JulianoQuirino-3141026|REVIEW"
  "15|EduardoHabib-3141035|REVIEW"
)

# ---------------------------------------------------------------------------
mkdir -p "$REPORTS_DIR"

echo "Checking pytest-html..."
"$PYTHON" -m pip install --quiet pytest pytest-html

if [[ ! -d "$REPO_LOCAL/.git" ]]; then
  echo "❌ Repo not found at $REPO_LOCAL"
  exit 1
fi

ORIGINAL_BRANCH=$(git -C "$REPO_LOCAL" symbolic-ref --short HEAD 2>/dev/null || echo "main")
echo "Current branch: $ORIGINAL_BRANCH"
echo ""

TOTAL=0
SUCCESS=0
FAILED=0
SKIPPED=0

for ENTRY in "${STUDENTS[@]}"; do
  IFS="|" read -r PR_NUM LABEL STATUS <<< "$ENTRY"
  REPORT_FILE="$REPORTS_DIR/7oA-${LABEL}.html"

  echo "────────────────────────────────────────────────────"
  echo "PR #$PR_NUM | $LABEL | [$STATUS]"
  echo "  → $REPORT_FILE"

  TOTAL=$((TOTAL + 1))

  # Fetch the PR head into FETCH_HEAD (no named branch — avoids "already checked out" errors)
  if ! git -C "$REPO_LOCAL" fetch origin "refs/pull/$PR_NUM/head" --force --quiet 2>&1; then
    echo "  ❌ Could not fetch PR #$PR_NUM — skipping."
    SKIPPED=$((SKIPPED + 1))
    continue
  fi

  if ! git -C "$REPO_LOCAL" checkout -f FETCH_HEAD --quiet 2>&1; then
    echo "  ❌ Could not checkout PR #$PR_NUM — skipping."
    SKIPPED=$((SKIPPED + 1))
    continue
  fi

  TEST_FILE="$REPO_LOCAL/tests/test_carrinho_integracao.py"
  if [[ ! -f "$TEST_FILE" ]]; then
    echo "  ⚠️  test_carrinho_integracao.py not found in this PR."
    # Still run pytest so the report captures the missing file
  fi

  set +e
  "$PYTHON" -m pytest "$TEST_FILE" \
    --html="$REPORT_FILE" \
    --self-contained-html \
    --tb=short \
    -v \
    --rootdir="$REPO_LOCAL" \
    2>&1
  EXIT_CODE=$?
  set -e

  if [[ $EXIT_CODE -eq 0 ]]; then
    echo "  ✅ All tests passed"
    SUCCESS=$((SUCCESS + 1))
  else
    echo "  ⚠️  Some tests failed (exit $EXIT_CODE) — report saved"
    FAILED=$((FAILED + 1))
  fi

  git -C "$REPO_LOCAL" checkout -f "$ORIGINAL_BRANCH" --quiet 2>/dev/null || true
  echo ""
done

# Final restore
git -C "$REPO_LOCAL" checkout -f "$ORIGINAL_BRANCH" --quiet 2>/dev/null || true
git -C "$REPO_LOCAL" branch -D _pr_eval_branch --quiet 2>/dev/null || true

echo "============================================================"
echo " DONE: $TOTAL PRs | ✅ $SUCCESS passed | ⚠️ $FAILED with failures | ⏭️ $SKIPPED skipped"
echo " Reports → $REPORTS_DIR"
echo "============================================================"
