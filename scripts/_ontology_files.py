"""Which ontology files a folder holds, and what a file says. Shared by the validators."""
import re
from pathlib import Path

import yaml

import mif_convert

# vendor-ontologies.py puts copies of the same ontologies in these folders.
COPIES = re.compile(r"latest|v(\d+)|(\d+)\.(\d+)\.(\d+)(.*)")


def _version(folder_name: str) -> tuple | None:
    """The sort key of a version folder, or None for another folder. `latest` is the newest,
    `v1` is newer than each 1.x.y, because it is a copy of the last one, and a release is
    newer than its pre-releases. These have the order of Semantic Versioning: rc.10 is newer
    than rc.9, and the text after "+" does not count."""
    match = COPIES.fullmatch(folder_name)
    if match is None:
        return None
    if match[1]:
        return (int(match[1]), float("inf"))
    if match[2]:
        pre = match[5].split("+")[0].removeprefix("-")
        names = [(0, int(n), "") if n.isdecimal() else (1, 0, n) for n in pre.split(".")]
        return (int(match[2]), int(match[3]), int(match[4]), not pre, names)
    return (float("inf"),)


def ontology_files(folders: list[Path]) -> list[Path]:
    """Every *.ontology.yaml file in the folders and their subfolders, once each. A file
    in a version folder is left out if the same path exists without that folder, or in the
    folder of a newer version, because it is a copy or an older version of that file. To
    read a version, name its folder."""
    newest: dict[Path, tuple[tuple, Path]] = {}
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


def read(path: Path) -> object:
    """The YAML of a file, with every key as text, as in JSON: a namespace can have the name
    2024. A key that is there twice raises ValueError."""
    loader = yaml.SafeLoader(path.read_text(encoding="utf-8"))
    try:
        root = loader.get_single_node()
        todo, done = [root], set()
        while todo:
            node = todo.pop()
            if id(node) in done:
                continue
            done.add(id(node))
            if isinstance(node, yaml.MappingNode):
                for key, value in node.value:
                    if isinstance(key, yaml.ScalarNode) and key.tag != "tag:yaml.org,2002:merge":
                        key.tag = "tag:yaml.org,2002:str"
                    todo.append(value)
            elif isinstance(node, yaml.SequenceNode):
                todo += node.value
        mif_convert.refuse_repeated_keys(loader, root, lines_before=0)  # it reads the tags
        return mif_convert.stringify_datetimes(loader.construct_document(root)) if root else None
    finally:
        loader.dispose()
