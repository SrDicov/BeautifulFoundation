#!/usr/bin/env bash
# Prove the FCS rules in lints/fcs.package fire: every `// expect: FCSxxxx`
# marker in lints/check must match a real finding on that line, nothing else may
# report, and every recommended rule code appears in the fixture.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CHECK="$ROOT/lints/check"
TABLE="$ROOT/lints/fcs.package"
COMPILER="${FOUNDATIONC:-}"

if [ -z "$COMPILER" ]; then
    COMPILER="$(command -v foundationc || true)"
fi
if [ -z "$COMPILER" ] || [ ! -x "$COMPILER" ]; then
    echo "check-lints: foundationc not found; set FOUNDATIONC" >&2
    exit 2
fi

set +e
OUTPUT="$(cd "$CHECK" && "$COMPILER" lint . 2>&1)"
STATUS=$?
set -e

if [ "$STATUS" -ne 1 ]; then
    echo "check-lints: foundationc lint exited $STATUS; expected 1 with findings" >&2
    printf '%s\n' "$OUTPUT" >&2
    exit 1
fi

python3 - "$CHECK" "$TABLE" "$OUTPUT" <<'PY'
import re
import sys
from pathlib import Path

check = Path(sys.argv[1])
table = Path(sys.argv[2])
output = sys.argv[3]

EXPECT = re.compile(r"//\s*expect:\s*(FCS\d+)")
DIAG = re.compile(r"^(?P<path>.+?):(?P<line>\d+):(?P<col>\d+): "
                  r"(?P<level>warning|error)\[(?P<code>FCS\d+)\]: (?P<message>.*)$")

def marker_line(path: Path, number: int) -> int:
    """A trailing marker marks its line; a comment-only marker marks the next code line."""
    line = path.read_text().splitlines()[number - 1]
    before = line.split("// expect:", 1)[0].strip()
    if before:
        return number
    lines = path.read_text().splitlines()
    for later in range(number, len(lines)):
        stripped = lines[later].strip()
        if stripped and not stripped.startswith("//"):
            return later + 1
    return number

expected = set()
for path in sorted((check / "src").glob("*.fn")):
    rel = path.relative_to(check).as_posix()
    for number, line in enumerate(path.read_text().splitlines(), 1):
        for code in EXPECT.findall(line):
            expected.add((rel, marker_line(path, number), code))

fired = {}
for raw in output.splitlines():
    match = DIAG.match(raw.strip())
    if not match:
        continue
    key = (match.group("path").replace("./", ""), int(match.group("line")), match.group("code"))
    fired[key] = match.group("message").strip()

missing = sorted(expected - set(fired))
unexpected = sorted(key for key in fired if key not in expected)
table_codes = set(re.findall(r"^fcs_rule\s+(FCS\d+)", table.read_text(), re.M))
unproven = sorted(table_codes - {code for _, _, code in expected})

failed = False
if missing:
    failed = True
    print("expected findings that did not fire:")
    for path, line, code in missing:
        print(f"  {path}:{line}: {code}")
if unexpected:
    failed = True
    print("unexpected findings:")
    for path, line, code in unexpected:
        print(f"  {path}:{line}: {code}: {fired[(path, line, code)]}")
if unproven:
    failed = True
    print("recommended rules with no fixture expectation: %s" % ", ".join(unproven))

width = max((len(code) for _, _, code in expected), default=4)
for path, line, code in sorted(expected):
    status = "fired" if (path, line, code) in fired else "MISSING"
    print(f"{code.ljust(width)}  {path}:{line}  {status}")

if failed:
    sys.exit(1)
print()
print(f"{len(expected)} expected findings fired; {len(table_codes)} recommended rules proven")
PY

# Prove lints/fcs.package promotes its rules to errors, so lint fails CI on them.
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
cp -r "$CHECK"/. "$WORK"/
grep -v '^fcs' "$CHECK/foundation.package" > "$WORK/foundation.package"
cat "$TABLE" >> "$WORK/foundation.package"
set +e
PROMOTED="$(cd "$WORK" && "$COMPILER" lint . 2>&1)"
set -e
python3 - "$TABLE" "$PROMOTED" <<'PY'
import re
import sys
from pathlib import Path

table, output = Path(sys.argv[1]), sys.argv[2]
codes = re.findall(r"^fcs_rule\s+(FCS\d+)", table.read_text(), re.M)
errors = set(re.findall(r"error\[(FCS\d+)\]", output))
missing = [code for code in codes if code not in errors]
if missing:
    print("recommended rules that did not become errors: %s" % ", ".join(missing))
    sys.exit(1)
print(f"{len(codes)} recommended rules promoted to error")
PY
