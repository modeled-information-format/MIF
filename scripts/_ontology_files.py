"""Which ontology files a folder holds. Shared by the validators."""
import re
from pathlib import Path

# vendor-ontologies.py puts copies of the same ontologies in these folders.
COPIES = re.compile(r"latest|v(\d+)|(\d+)\.(\d+)\.(\d+)(.*)")


def _version(folder_name: str) -> tuple[float, ...] | None:
    """The sort key of a version folder, or None for another folder. `latest` is the newest,
    `v1` is newer than each 1.x.y, because it is a copy of the last one, and a release is
    newer than its pre-releases."""
    match = COPIES.fullmatch(folder_name)
    if match is None:
        return None
    if match[1]:
        return (int(match[1]), float("inf"))
    if match[2]:
        return (int(match[2]), int(match[3]), int(match[4]), not match[5])
    return (float("inf"),)


def ontology_files(folders: list[Path]) -> list[Path]:
    """Every *.ontology.yaml file in the folders and their subfolders, once each. A file
    in a version folder is left out if the same path exists without that folder, or in the
    folder of a newer version, because it is a copy or an older version of that file. To
    read a version, name its folder."""
    newest: dict[Path, tuple[tuple[float, ...], Path]] = {}
    for folder in folders:
        for f in folder.rglob("*.ontology.yaml"):
            parts = f.relative_to(folder).parts
            i = next((i for i, part in enumerate(parts[:-1]) if _version(part)), None)
            if i is None:
                place, version = f, (float("inf"), float("inf"))
            else:
                place, version = folder.joinpath(*parts[:i], *parts[i + 1 :]), _version(parts[i])
            newest[place] = max((version, f), newest.get(place, (version, f)))
    return sorted({f for _, f in newest.values()})
