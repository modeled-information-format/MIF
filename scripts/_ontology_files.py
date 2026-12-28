"""Which ontology files a folder holds. Shared by the validators."""
import re
from pathlib import Path

# vendor-ontologies.py puts copies of the same ontologies in these folders.
COPIES = re.compile(r"latest|v(\d+)|(\d+)\.(\d+)\.(\d+).*")


def _version(path: Path) -> tuple[float, ...] | None:
    """The version folder that a path lies in, as a sort key, or None. `latest` is the
    newest, and `v1` is newer than each 1.x.y, because it is a copy of the last one."""
    match = next((m for part in path.parts[:-1] if (m := COPIES.fullmatch(part))), None)
    if match is None:
        return None
    if match[1]:
        return (int(match[1]), float("inf"))
    return tuple(int(n) for n in match.groups()[1:]) if match[2] else (float("inf"),)


def ontology_files(folders: list[Path]) -> list[Path]:
    """Every *.ontology.yaml file in the folders and their subfolders, once each. A file
    in a version folder is left out if a file outside, or one in a newer version folder, has
    the same name, because it is a copy or an older version of that one. To read a version,
    name its folder."""
    found: set[Path] = set()
    versioned: dict[str, tuple[tuple[float, ...], Path]] = {}
    for folder in folders:
        for f in folder.rglob("*.ontology.yaml"):
            version = _version(f.relative_to(folder))
            if version is None:
                found.add(f)
            else:
                versioned[f.name] = max((version, f), versioned.get(f.name, (version, f)))
    names = {f.name for f in found}
    return sorted(found | {f for name, (_, f) in versioned.items() if name not in names})
