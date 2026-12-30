#!/usr/bin/env bash
# Zwei Review-Läufe auf derselben Fassung, ein Bericht (Skill fresh-eyes-spec-review).
set -uo pipefail

SPEC="/home/speedy/projects/OntologyGate/SPEC.md"
SKILL="${HOME}/.hermes/skills/software-development/fresh-eyes-spec-review"
OUT_DIR="${HOME}/.hermes/reviews/OntologyGate"
OUT="${OUT_DIR}/SPEC-2026-12-30-fassung1.md"
mkdir -p "$OUT_DIR"

{
  echo "# Fresh-eyes review: SPEC.md"
  echo "Datei: $SPEC"
  echo "Datum: 2026-12-30"
  echo "Standard: feature-spec-standard"
  echo "Reviewer: design_critic (fresh context), Modell glm-5.3-flash"
  echo
  echo "## Lauf 1"
  echo
  bash "${SKILL}/scripts/run_review.sh" "$SPEC" 2>&1 || echo "[Lauf 1 endete mit Fehler]"
  echo
  echo "## zweiter Lauf auf demselben Dokument"
  echo
  bash "${SKILL}/scripts/run_review.sh" "$SPEC" 2>&1 || echo "[Lauf 2 endete mit Fehler]"
} > "$OUT" 2>&1
echo "Bericht: $OUT"
wc -l "$OUT"
