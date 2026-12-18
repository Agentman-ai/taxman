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
  # The frontmatter must be valid YAML (an unquoted ": " inside a value breaks it), with string name and description.
  python3 -c '
import sys, yaml
t = open(sys.argv[1], encoding="utf-8").read().split("---", 2)
d = yaml.safe_load(t[1])
assert isinstance(d, dict) and isinstance(d.get("name"), str) and isinstance(d.get("description"), str) and d["description"].strip()
' "$f" 2>/dev/null || { echo "frontmatter is not valid YAML with a name and description: $n"; fail=1; }
done
grep -rl "tax-knowledge-standards\|tax-contracts" skills/*/SKILL.md && { echo "dangling skill reference"; fail=1; }
diff <(sed -n '/^---$/,/^---$/!p' skills/taxman-intake/SKILL.md | sed '/^$/d') <(tail -n +2 skills/taxman/intake.md | sed '/^$/d') >/dev/null \
  || { echo "skills/taxman/intake.md differs from skills/taxman-intake/SKILL.md"; fail=1; }
diff <(sed -n '/^---$/,/^---$/!p' skills/taxman-review/SKILL.md | sed '/^$/d') <(tail -n +2 skills/taxman/review.md | sed '/^$/d') >/dev/null \
  || { echo "skills/taxman/review.md differs from skills/taxman-review/SKILL.md"; fail=1; }
cmp -s DISCLAIMER.md skills/taxman/DISCLAIMER.md \
  || { echo "skills/taxman/DISCLAIMER.md differs from DISCLAIMER.md (copy the root file into the skill)"; fail=1; }
# The plugin lives in Agentman-ai/taxman-plugin. Nothing here may make this repo installable as a plugin,
# or an installer would bundle a frozen copy of the skills instead of using the connector.
{ [ -e .claude-plugin/plugin.json ] || [ -e plugin ] || [ -e commands ]; } && { echo "no plugin in this repo: it lives in Agentman-ai/taxman-plugin"; fail=1; }
python3 -c "import json; [p]=json.load(open('.claude-plugin/marketplace.json'))['plugins']; assert p['source']=={'source':'github','repo':'Agentman-ai/taxman-plugin'}" \
  || { echo ".claude-plugin/marketplace.json must point only at Agentman-ai/taxman-plugin"; fail=1; }
python3 scripts/check_references.py || fail=1
python3 scripts/build_engine.py --check || fail=1
[ $fail = 0 ] && echo "all skills valid"; exit $fail
