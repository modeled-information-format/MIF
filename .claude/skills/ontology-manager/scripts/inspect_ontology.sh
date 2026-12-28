#!/usr/bin/env bash
# inspect_ontology.sh - Introspect an MIF ontology
#
# Usage:
#   inspect_ontology.sh <file.yaml>
#   inspect_ontology.sh <file.yaml> --section entities
#   inspect_ontology.sh <file.yaml> --section namespaces
#   inspect_ontology.sh <file.yaml> --section traits
#   inspect_ontology.sh <file.yaml> --section relationships
#   inspect_ontology.sh <file.yaml> --section discovery
#   inspect_ontology.sh <file.yaml> --json
set -euo pipefail

FILE="${1:?Usage: inspect_ontology.sh <file.yaml> [--section X] [--json]}"
shift
SECTION="all"
JSON=false

while [[ $# -gt 0 ]]; do
	case "$1" in
	--section)
		SECTION="$2"
		shift 2
		;;
	--json)
		JSON=true
		shift
		;;
	*)
		echo "Unknown flag: $1" >&2
		exit 1
		;;
	esac
done

if [[ ! -f "$FILE" ]]; then
	echo "Error: File not found: $FILE" >&2
	exit 1
fi

case "$SECTION" in
all | entities | namespaces | traits | relationships | discovery) ;;
*)
	echo "Error: Unknown section '$SECTION' (all, entities, namespaces, traits, relationships, discovery)" >&2
	exit 1
	;;
esac

if [[ "$(yq ea '[.] | length' "$FILE")" -gt 1 ]]; then
	echo "Error: $FILE holds more than one YAML document" >&2
	exit 1
fi
# A key beside a merge key (<<) wins. An older yq has no option for this rule of YAML, and
# would give another value, so it does not get a file with merge keys.
if command yq --yaml-fix-merge-anchor-to-spec --version >/dev/null 2>&1; then
	yq() { command yq --yaml-fix-merge-anchor-to-spec "$@"; }
elif yq '.' "$FILE" >/dev/null 2>&1 && [[ "$(yq ea '[... | select(tag == "!!merge")] | length' "$FILE" 2>/dev/null)" != 0 ]]; then
	echo "Error: $FILE has merge keys (<<), which this version of yq reads wrongly. Update yq" >&2
	exit 1
fi
DATA=$(yq -o=json '.' "$FILE")
query() { jq -r "$1" <<<"$DATA"; }

show_header() {
	local id ver ext et_c tr_c rel_c ns_c ch_c dp_c
	id=$(query '.ontology.id // "?"')
	ver=$(query '.ontology.version // "?"')
	ext=$(query '.ontology.extends // [] | join(", ")')
	et_c=$(query '.entity_types // [] | length')
	tr_c=$(query '.traits // {} | length')
	rel_c=$(query '.relationships // {} | length')
	ns_c=$(query '.namespaces // {} | length')
	ch_c=$(query '[.namespaces // {} | .[] | .. | objects | .children? // empty | keys[]] | length')
	dp_c=$(query '.discovery // {} | [.content_patterns, .file_patterns, .patterns] | map(. // [] | length) | add')

	echo "Ontology: $id v$ver"
	[[ -n "$ext" ]] && echo "Extends:  $ext"
	echo "Entities: $et_c | Traits: $tr_c | Relationships: $rel_c"
	echo "Namespaces: $ns_c ($ch_c children) | Discovery: $dp_c patterns"
	echo "---"
}

show_namespaces() {
	echo "NAMESPACES:"
	query '
    def children(indent):
      (.children? // {}) | to_entries[] |
      indent + .key + " - " + (.value.description? // "no description"),
      (.value | children(indent + "  "));
    .namespaces // {} | to_entries[] |
    "  " + .key + " (" + (.value.type_hint? // "?") + ")",
    (.value | children("    "))
  '
}

show_entities() {
	echo "ENTITY TYPES:"
	query '
    .entity_types // [] | .[] |
    "  " + (.name // "?") + " [" + (.base // "?") + "]" +
    (if .traits then " traits=" + (.traits | join(",")) else "" end) +
    (if .description then "\n    " + .description else "" end)
  '
}

show_traits() {
	echo "TRAITS:"
	query '
    .traits // {} | to_entries[] |
    "  " + .key +
    (if (.value.fields? // null) then " fields=" + (.value.fields | keys | join(",")) else "" end) +
    ((.value.description? // (.value | strings) // null) | if . then "\n    " + . else "" end)
  '
}

show_relationships() {
	echo "RELATIONSHIPS:"
	query '
    .relationships // {} | to_entries[] |
    "  " + .key +
    (if (.value.symmetric? // false) then " [symmetric]" else " [directed]" end) +
    (if (.value.from? // [] | length) > 0 then " from=" + (.value.from | join(",")) else "" end) +
    (if (.value.to? // [] | length) > 0 then " to=" + (.value.to | join(",")) else "" end)
  '
}

show_discovery() {
	echo "DISCOVERY PATTERNS:"
	query '
    "  enabled: \(.discovery.enabled // false)  threshold: \(.discovery.confidence_threshold // 0.8)"
  '
	echo "  Content patterns:"
	query '
    .discovery.content_patterns // [] | .[] |
    "    " + ([.suggest_entity, .namespace, (.namespaces // [])[]] | map(select(.)) | join(", ")) + " <- /" + (.pattern // "?") + "/"
  '
	echo "  File patterns:"
	query '
    .discovery.file_patterns // [] | .[] |
    "    " + ([.suggest_entity, (.namespaces // [])[]] | map(select(.)) | join(", ")) + " <- /" + (.pattern // "?") + "/"
  '
	echo "  Unified patterns:"
	query '
    .discovery.patterns // [] | .[] |
    "    " + ([.suggest_entity, .suggest_namespace] | map(select(.)) | join(", ")) +
    (if .content_pattern then " <- content /" + .content_pattern + "/" else "" end) +
    (if .file_pattern then " <- file " + .file_pattern else "" end)
  '
}

# JSON output mode
if $JSON; then
	case "$SECTION" in
	entities)
		query '.entity_types'
		;;
	namespaces)
		query '.namespaces'
		;;
	traits)
		query '.traits'
		;;
	relationships)
		query '.relationships'
		;;
	discovery)
		query '.discovery'
		;;
	all)
		query '.'
		;;
	esac
	exit 0
fi

# Text output
case "$SECTION" in
entities)
	show_header
	show_entities
	;;
namespaces)
	show_header
	show_namespaces
	;;
traits)
	show_header
	show_traits
	;;
relationships)
	show_header
	show_relationships
	;;
discovery)
	show_header
	show_discovery
	;;
all)
	show_header
	show_namespaces
	echo
	show_entities
	echo
	show_traits
	echo
	show_relationships
	echo
	show_discovery
	;;
esac
