#!/usr/bin/env bash
# validate_ontology.sh - Validate MIF ontology YAML
#
# Usage: validate_ontology.sh <ontology.yaml> [schema.json]
#
# Validates:
#   - YAML syntax (yq)
#   - Required fields: ontology.id, ontology.version
#   - ID format: ^[a-z][a-z0-9-]*$
#   - Version format: semver (X.Y.Z)
#   - Base types: semantic|episodic|procedural
#   - Trait references resolve
#   - Entity type name format
#   - Discovery pattern regex validity
#   - JSON Schema compliance (if schema provided)
set -euo pipefail

FILE="${1:?Usage: validate_ontology.sh <file.yaml> [schema.json]}"
SCHEMA="${2:-}"
ERRORS=0
WARNINGS=0

err() {
	echo "  ERROR: $1"
	ERRORS=$((ERRORS + 1))
}
warn() {
	echo "  WARN:  $1"
	WARNINGS=$((WARNINGS + 1))
}
ok() { echo "  OK:    $1"; }

echo "Validating: $FILE"
echo "---"

# 1. File exists
if [[ ! -f "$FILE" ]]; then
	err "File not found: $FILE"
	exit 1
fi

for tool in yq jq; do
	if ! command -v "$tool" >/dev/null 2>&1; then
		err "$tool is missing, so nothing was checked"
		exit 1
	fi
done

# 2. Valid YAML
if ! yq '.' "$FILE" >/dev/null 2>&1; then
	err "Invalid YAML syntax"
	yq '.' "$FILE" 2>&1 | head -5
	exit 1
fi
if [[ "$(yq ea '[.] | length' "$FILE")" -gt 1 ]]; then
	err "The file holds more than one YAML document"
	exit 1
fi
# A key beside a merge key (<<) wins. An older yq has no option for this rule of YAML, and
# would give another value, so it does not get a file with merge keys.
if command yq --yaml-fix-merge-anchor-to-spec --version >/dev/null 2>&1; then
	yq() { command yq --yaml-fix-merge-anchor-to-spec "$@"; }
elif [[ "$(yq ea '[... | select(tag == "!!merge")] | length' "$FILE" 2>/dev/null)" != 0 ]]; then
	err "The file has merge keys (<<), which this version of yq reads wrongly. Update yq"
	exit 1
fi
ok "Valid YAML syntax"
JSON=$(yq -o=json '.' "$FILE")
# query <filter> <what it reads>: puts the result in OUT. A query that fails is an error in
# the file. It must not look like a check that passed, so READ is then false.
query() {
	READ=true
	if ! OUT=$(jq -r "$1" <<<"$JSON" 2>&1); then
		err "$2 cannot be read (${OUT##*$'\n'})"
		OUT=""
		READ=false
	fi
}

# 3. Required: ontology.id
ID=$(yq -r '.ontology.id // ""' "$FILE")
if [[ -z "$ID" ]]; then
	err "Missing required field: ontology.id"
else
	if [[ "$ID" =~ ^[a-z][a-z0-9-]*$ ]]; then
		ok "ontology.id: $ID"
	else
		err "ontology.id '$ID' must match ^[a-z][a-z0-9-]*$"
	fi
fi

# 4. Required: ontology.version
VER=$(yq -r '.ontology.version // ""' "$FILE")
if [[ -z "$VER" ]]; then
	err "Missing required field: ontology.version"
else
	if [[ "$VER" =~ ^[0-9]+\.[0-9]+\.[0-9]+ ]]; then
		ok "ontology.version: $VER"
	else
		err "ontology.version '$VER' is not valid semver"
	fi
fi

# 5. Namespace type_hint values
query '.namespaces | .. | objects | .type_hint? // empty | scalars' "Namespaces"
while read -r hint; do
	case "$hint" in
	"" | semantic | episodic | procedural) ;;
	*) err "Invalid type_hint: '$hint' (must be semantic|episodic|procedural)" ;;
	esac
done <<<"$OUT"
if $READ; then ok "Namespace type_hints validated"; fi

# 6. Entity type checks
ET_COUNT=$(yq -r '.entity_types | length' "$FILE" 2>/dev/null || echo 0)
if [[ "$ET_COUNT" -gt 0 ]]; then
	# Check each entity name format
	# The loops read from <<<, not from a pipe: a loop behind a pipe runs in a
	# subshell, and the errors it counts are lost.
	# In their JSON form, so that a line break or a space in a name stays visible.
	query '.entity_types[] | .name // "" | tostring | select(test("\\A[a-z][a-z0-9-]*\\z") | not) | @json' "Entity types"
	while IFS= read -r name; do
		case "$name" in
		"") ;;
		'""') err "An entity type has no name" ;;
		*) err "Entity name '${name:1:${#name}-2}' must match ^[a-z][a-z0-9-]*$" ;;
		esac
	done <<<"$OUT"
	# Check base types
	while read -r base; do
		case "$base" in
		semantic | episodic | procedural) ;;
		*) err "Entity base '$base' invalid (must be semantic|episodic|procedural)" ;;
		esac
	done <<<"$(yq -r '.entity_types[].base' "$FILE" 2>/dev/null || true)"
	ok "Entity types: $ET_COUNT defined"
fi

# 7. Trait reference check
DEFINED_TRAITS=$(yq -r '.traits | keys | .[]' "$FILE" 2>/dev/null || true)
HAS_EXTENDS=$(yq -r '.ontology.extends | length' "$FILE" 2>/dev/null || echo 0)

query '(.entity_types // [] | .[] | .traits // [] | .[]), (.traits // {} | .[] | objects | .extends // [] | .[])' "Trait references"
INHERITED=""
while read -r trait; do
	if [[ -n "$trait" ]] && ! grep -qxF -- "$trait" <<<"$DEFINED_TRAITS"; then
		if [[ "$HAS_EXTENDS" -eq 0 ]]; then
			err "Trait '$trait' referenced but not defined"
		else
			INHERITED+="${INHERITED:+, }$trait"
		fi
	fi
done <<<"$(sort -u <<<"$OUT")"
if $READ; then ok "Trait references checked"; fi
if [[ -n "$INHERITED" ]]; then
	echo "  NOTE:  Not defined here, so a parent ontology must define: $INHERITED"
fi

# 8. Discovery pattern regex validation
# Each pattern stays in its JSON form, and goes to Python as an argument. It must never
# become a part of the program text: the ontology can come from someone else. For the same
# reason Python must not load modules from the current folder (-I).
PAT_COUNT=0
PAT_ERR=0
query '.discovery | (.content_patterns[]?.pattern, .file_patterns[]?.pattern, .patterns[]?.content_pattern) // empty | @json' "Discovery patterns"
if [[ -n "$OUT" ]] && ! command -v python3 >/dev/null 2>&1; then
	warn "discovery patterns were not checked, because python3 is missing"
	OUT=""
fi
while IFS= read -r pat; do
	[[ -z "$pat" || "$pat" == '""' ]] && continue
	PAT_COUNT=$((PAT_COUNT + 1))
	if ! python3 -I -c 'import json, re, sys; re.compile(json.loads(sys.argv[1]))' "$pat" 2>/dev/null; then
		err "Invalid regex in discovery pattern: $pat"
		PAT_ERR=$((PAT_ERR + 1))
	fi
done <<<"$OUT"
if [[ "$PAT_COUNT" -gt 0 ]]; then
	ok "Discovery patterns: $PAT_COUNT checked, $PAT_ERR invalid"
fi

# 9. JSON Schema validation (optional)
if [[ -n "$SCHEMA" && ! -f "$SCHEMA" ]]; then
	err "Schema not found: $SCHEMA"
elif [[ -n "$SCHEMA" ]]; then
	echo "---"
	echo "JSON Schema validation against: $SCHEMA"
	# Convert YAML to JSON then validate
	# A folder, because macOS does not fill in XXXXXX before ".json".
	TMPDIR_ONT=$(mktemp -d)
	trap 'rm -rf "$TMPDIR_ONT"' EXIT
	TMPJSON="$TMPDIR_ONT/ontology.json"
	printf '%s\n' "$JSON" >"$TMPJSON"
	# Prefer python3+jsonschema (supports draft 2020-12)
	VALIDATED=false
	if command -v python3 >/dev/null 2>&1; then
		# Without the current folder on its path, but with the packages of the user.
		if python3 -c "
import sys
sys.path[:] = [p for p in sys.path if p]
import json
try:
    from jsonschema import FormatChecker, ValidationError, validate
except ImportError:
    sys.exit(2)
try:
    with open(sys.argv[1]) as s, open(sys.argv[2]) as d:
        checker = FormatChecker()
        validate(json.load(d), json.load(s), format_checker=checker)
    print('  OK:    JSON Schema validation passed')
    if 'uri' not in checker.checkers:
        sys.exit(3)
except ValidationError as e:
    print(f'  ERROR: {e.message}')
    sys.exit(1)
" "$SCHEMA" "$TMPJSON" 2>&1; then
			VALIDATED=true
		else
			RC=$?
			if [[ "$RC" -eq 3 ]]; then
				warn "addresses were not checked (pip install rfc3987)"
				VALIDATED=true
			elif [[ "$RC" -eq 1 ]]; then
				ERRORS=$((ERRORS + 1))
				VALIDATED=true
			fi
		fi
	fi
	if ! $VALIDATED && command -v ajv >/dev/null 2>&1; then
		if AJV_OUT=$(ajv validate -s "$SCHEMA" -d "$TMPJSON" --spec=draft2020 --strict=false -c ajv-formats 2>&1); then
			ok "JSON Schema validation passed"
			VALIDATED=true
		elif [[ "$AJV_OUT" != *"Cannot find module"* ]]; then
			# Without the package ajv-formats, ajv checks nothing: not an error in the file.
			echo "$AJV_OUT"
			err "JSON Schema validation failed"
			VALIDATED=true
		fi
	fi
	if ! $VALIDATED; then
		warn "NOT checked against the JSON Schema: no validator (pip install jsonschema, or npm install -g ajv-cli ajv-formats)"
	fi
fi

# Summary
echo "---"
echo "Result: $ERRORS error(s), $WARNINGS warning(s)"
if [[ "$ERRORS" -gt 0 ]]; then
	echo "Status: INVALID"
	exit 1
else
	echo "Status: VALID"
	exit 0
fi
