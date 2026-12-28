#!/usr/bin/env bash
# convert_format.sh - Convert MIF ontology between formats
#
# Usage:
#   convert_format.sh yaml2json <input.yaml> [output.json]
#   convert_format.sh json2yaml <input.json> [output.yaml]
#   convert_format.sh yaml2jsonld <input.yaml> [output.jsonld]
#
# Requires: yq, jq
# For yaml2jsonld: also requires python3 + pyyaml
set -euo pipefail

MODE="${1:?Usage: convert_format.sh <yaml2json|json2yaml|yaml2jsonld> <input> [output]}"
INPUT="${2:?Usage: convert_format.sh <mode> <input> [output]}"
OUTPUT="${3:-}"

if [[ ! -f "$INPUT" ]]; then
	echo "Error: File not found: $INPUT" >&2
	exit 1
fi

# Each mode writes here first, so that a failure, or an output that is also the input,
# does not destroy a file.
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
BASE="${INPUT%.yaml}"
BASE="${BASE%.yml}"

if [[ "$MODE" != json2yaml && "$(yq ea '[.] | length' "$INPUT")" -gt 1 ]]; then
	echo "Error: $INPUT holds more than one YAML document" >&2
	exit 1
fi
if [[ "$MODE" == json2yaml ]] && ! jq -es 'length == 1' "$INPUT" >/dev/null; then
	echo "Error: $INPUT does not hold exactly one JSON value" >&2
	exit 1
fi
# A key beside a merge key (<<) wins. An older yq has no option for this rule of YAML, and
# would give another value, so it does not get a file with merge keys.
yaml_to_json() {
	local opts=()
	if yq --yaml-fix-merge-anchor-to-spec --version >/dev/null 2>&1; then
		opts=(--yaml-fix-merge-anchor-to-spec)
	elif yq '.' "$INPUT" >/dev/null 2>&1 && [[ "$(yq ea '[... | select(tag == "!!merge")] | length' "$INPUT" 2>/dev/null)" != 0 ]]; then
		echo "Error: $INPUT has merge keys (<<), which this version of yq reads wrongly. Update yq" >&2
		return 1
	fi
	yq ${opts[@]+"${opts[@]}"} -o=json '.' "$INPUT"
}

case "$MODE" in
yaml2json)
	OUTPUT="${OUTPUT:-$BASE.json}"
	yaml_to_json | jq '.' >"$TMP/out"
	;;

json2yaml)
	OUTPUT="${OUTPUT:-${INPUT%.json}.yaml}"
	# With quotes, because YAML 1.1 tools read a plain no, on, or 12:30:00 as something else.
	# A text with line breaks becomes a block, which is always text.
	yq -p=json -o=yaml '
    (.. | select(tag == "!!str" and (test("\n") | not))) style="double" |
    (... | select(is_key and test("(?i)^(y|n|yes|no|on|off|[-+.0-9=<].*)$"))) style="double"
  ' "$INPUT" >"$TMP/out"
	;;

yaml2jsonld)
	OUTPUT="${OUTPUT:-$BASE.jsonld}"
	# The converter of the MIF checkout that this skill is in, also through a symbolic link
	# (-P). Never one that lies near the input: that file can come from someone else, and its
	# folder must not run code here.
	MIF_ROOT="$(cd -P "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
	if [[ -f "$MIF_ROOT/scripts/yaml2jsonld.py" && -d "$MIF_ROOT/schema/ontology" ]]; then
		python3 "$MIF_ROOT/scripts/yaml2jsonld.py" "$INPUT" "$TMP/out" >/dev/null
	else
		echo "Warning: this skill is not in a MIF checkout, using a simple conversion" >&2
		yaml_to_json | jq '{
        "@context": "https://mif-spec.dev/schema/ontology/ontology.context.jsonld",
        "@type": "mif:Ontology"
      } + .' >"$TMP/out"
	fi
	;;

*)
	echo "Error: Unknown mode '$MODE'" >&2
	echo "Modes: yaml2json, json2yaml, yaml2jsonld" >&2
	exit 1
	;;
esac

cat "$TMP/out" >"$OUTPUT"
echo "Converted: $INPUT -> $OUTPUT"
