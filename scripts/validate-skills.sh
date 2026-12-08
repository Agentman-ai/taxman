#!/usr/bin/env bash
# Checks every skill before a release: SKILL.md present, frontmatter name equals the folder name, a description,
# no dangling references, the taxman intake and review copies in sync, and the engine copy current.
set -u; fail=0; cd "$(dirname "$0")/.."
for d in skills/*/; do
  n=$(basename "$d"); f="$d/SKILL.md"
  [ -f "$f" ] || { echo "missing SKILL.md: $n"; fail=1; continue; }
  name=$(awk '/^---/{c++; next} c==1 && /^name:/{sub(/^name:[ ]*/,""); gsub(/"/,""); print; exit}' "$f")
  [ "$name" = "$n" ] || { echo "name mismatch: folder $n, SKILL.md says '$name'"; fail=1; }
  grep -q '^description:' "$f" || { echo "no description: $n"; fail=1; }
done
grep -rl "tax-knowledge-standards\|tax-contracts" skills/*/SKILL.md && { echo "dangling skill reference"; fail=1; }
diff <(sed -n '/^---$/,/^---$/!p' skills/taxman-intake/SKILL.md | sed '/^$/d') <(tail -n +2 skills/taxman/intake.md | sed '/^$/d') >/dev/null \
  || { echo "skills/taxman/intake.md differs from skills/taxman-intake/SKILL.md"; fail=1; }
diff <(sed -n '/^---$/,/^---$/!p' skills/taxman-review/SKILL.md | sed '/^$/d') <(tail -n +2 skills/taxman/review.md | sed '/^$/d') >/dev/null \
  || { echo "skills/taxman/review.md differs from skills/taxman-review/SKILL.md"; fail=1; }
cmp -s DISCLAIMER.md skills/taxman/DISCLAIMER.md \
  || { echo "skills/taxman/DISCLAIMER.md differs from DISCLAIMER.md (copy the root file into the skill)"; fail=1; }
for c in commands/*.md; do
  awk '/^---/{c++; next} c==1 && /^description:/{f=1} END{exit !f}' "$c" || { echo "no description: $c"; fail=1; }
  grep -o 'skills/[a-z0-9-]*' "$c" | sort -u | while read -r d; do [ -d "$d" ] || echo "$c points to missing $d"; done | grep . && fail=1
done
python3 scripts/check_references.py || fail=1
python3 scripts/build_engine.py --check || fail=1
[ $fail = 0 ] && echo "all skills valid"; exit $fail
