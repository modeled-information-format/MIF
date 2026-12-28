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

case "$MODE" in
yaml2json)
	OUTPUT="${OUTPUT:-$BASE.json}"
	yq -o=json '.' "$INPUT" | jq '.' >"$TMP/out"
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
	# The converter of the MIF checkout that this skill is in. Never one that lies near the
	# input: that file can come from someone else, and its folder must not run code here.
	MIF_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd -P)"
	if [[ -f "$MIF_ROOT/scripts/yaml2jsonld.py" && -d "$MIF_ROOT/schema/ontology" ]]; then
		python3 "$MIF_ROOT/scripts/yaml2jsonld.py" "$INPUT" "$TMP/out" >/dev/null
	else
		echo "Warning: this skill is not in a MIF checkout, using a simple conversion" >&2
		yq -o=json '.' "$INPUT" | jq '{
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
