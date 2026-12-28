"""Which ontology files a folder holds. Shared by the validators."""
import re
from pathlib import Path

# vendor-ontologies.py puts copies of the same ontologies in these folders.
COPIES = re.compile(r"latest|v\d+|\d+\.\d+\.\d+.*")


def ontology_files(folders: list[Path]) -> list[Path]:
    """Every *.ontology.yaml file in the folders and their subfolders, once each. A file
    in a version folder is left out if a file outside has the same name, because it is a
    copy or an older version of that one. To read a version, name its folder."""
    found, versioned = set(), set()
    for folder in folders:
        for f in folder.rglob("*.ontology.yaml"):
            in_version = any(COPIES.fullmatch(part) for part in f.relative_to(folder).parts[:-1])
            (versioned if in_version else found).add(f)
    names = {f.name for f in found}
    return sorted(found | {f for f in versioned if f.name not in names})
