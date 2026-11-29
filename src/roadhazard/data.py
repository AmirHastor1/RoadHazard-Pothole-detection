"""Prepare versioned RDD2022 manifests from the authors' annotated archives."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
from io import BytesIO
from pathlib import Path, PurePosixPath
import random
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import imagehash
from PIL import Image

from .io import sha256, write_csv, write_json


def parse_voc(xml, width, height):
    root = ET.fromstring(xml)
    if root.tag != "annotation":
        raise ValueError("unexpected XML root")
    if (int(root.findtext("size/width")), int(root.findtext("size/height"))) != (width, height):
        raise ValueError("XML and decoded dimensions differ")
    boxes, classes = [], []
    for obj in root.findall("object"):
        name = obj.findtext("name", "").strip()
        if not name:
            raise ValueError("missing class")
        classes.append(name)
        box = obj.find("bndbox")
        if box is None:
            raise ValueError("missing box")
        # Pascal VOC uses one-based inclusive corners.
        x1, y1, x2, y2 = (int(box.findtext(key)) for key in ("xmin", "ymin", "xmax", "ymax"))
        x1, y1, x2, y2 = max(x1 - 1, 0), max(y1 - 1, 0), min(x2, width), min(y2, height)
        if x2 <= x1 or y2 <= y1:
            raise ValueError(f"empty box for {name}")
        if name == "D40":
            boxes.append([x1, y1, x2, y2])
    return boxes, sorted(set(classes))


def inspect_image(payload, xml):
    with Image.open(BytesIO(payload)) as im:
        im.load()
        width, height = im.size
        visual = str(imagehash.phash(im))
    boxes, classes = parse_voc(xml, width, height)
    return dict(width=width, height=height, phash=visual, boxes=boxes, source_classes=classes,
                sha256=hashlib.sha256(payload).hexdigest())


def import_archive(path, root, existing, rejected):
    with ZipFile(path) as archive:
        members = {name.lower(): name for name in archive.namelist()}
        images = sorted(name for name in members if "/train/images/" in "/" + name
                        and PurePosixPath(name).suffix in {".jpg", ".jpeg", ".png"})
        if not images:
            raise ValueError(f"{path}: no annotated train directories")

        def inspect(member):
            source = PurePosixPath(members[member])
            # The ID includes a country prefix in the official archive.
            identifier = source.stem
            try:
                before, filename = member.rsplit("/images/", 1)
                label = f"{before}/annotations/xmls/{PurePosixPath(filename).stem}.xml"
                label = next((key for key in (label, label.replace("/annotations/xmls/", "/annotations/"))
                              if key in members), None)
                if label is None:
                    raise ValueError("missing XML")
                payload = archive.read(members[member])
                row = inspect_image(payload, archive.read(members[label]))
                prefix, number = re.fullmatch(r"(.+?)_?(\d+)", identifier).groups()
                name = identifier + source.suffix.lower()
                row.update(source_id=identifier, source=prefix.rstrip("_"), sequence=int(number) // 25,
                           path=f"images/{name}")
                (root / row["path"]).write_bytes(payload)
                return row, None
            except (AttributeError, OSError, TypeError, ValueError, ET.ParseError) as err:
                return None, {"source_id": identifier, "reason": str(err)}

        with ThreadPoolExecutor(max_workers=4) as pool:
            for row, error in pool.map(inspect, images):
                if error:
                    rejected.append(error)
                elif row["source_id"] in existing:
                    raise ValueError(f"repeated source ID: {row['source_id']}")
                else:
                    existing[row["source_id"]] = row


def group_images(rows):
    parent = list(range(len(rows)))

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def join(left, right):
        left, right = sorted((find(left), find(right)))
        parent[right] = left

    sequences, hashes = {}, {}
    buckets = defaultdict(list)
    visual = [int(row["phash"], 16) for row in rows]
    near = []
    for index, row in enumerate(rows):
        seq = row["source"], row["sequence"]
        join(index, sequences.setdefault(seq, index))
        join(index, hashes.setdefault(row["sha256"], index))
        candidates = set()
        for band in range(4):
            key = band, (visual[index] >> (16 * band)) & 0xffff
            candidates.update(buckets[key])
            buckets[key].append(index)
        for other in sorted(candidates):
            distance = (visual[index] ^ visual[other]).bit_count()
            if distance <= 3:
                join(index, other)
                if row["sha256"] != rows[other]["sha256"]:
                    near.append({"left": rows[other]["source_id"], "right": row["source_id"],
                                 "distance": distance})
    for index, row in enumerate(rows):
        row["group_id"] = rows[find(index)]["source_id"]
    return near


def assign_splits(rows, seed):
    groups = defaultdict(list)
    for row in rows:
        groups[row["group_id"]].append(row)
    random.Random(seed).shuffle(order := list(groups))
    order.sort(key=lambda group: -len(groups[group]))
    targets = {"train": 0.7 * len(rows), "val": 0.15 * len(rows), "test": 0.15 * len(rows)}
    remaining = targets.copy()
    for group in order:
        split = max(remaining, key=lambda name: remaining[name] / targets[name])
        for row in groups[group]:
            row["split"] = split
        remaining[split] -= len(groups[group])
    verify_split(rows)
    for split in targets:
        if not any(row["boxes"] for row in rows if row["split"] == split):
            raise ValueError(f"{split} has no annotated potholes")


def verify_split(rows):
    for field in ("group_id", "sha256", "phash"):
        seen = {}
        for row in rows:
            if seen.setdefault(row[field], row["split"]) != row["split"]:
                raise ValueError(f"{field} crosses splits: {row[field]}")


def split_stats(rows):
    return [{
        "split": split,
        "images": len(subset),
        "groups": len({row["group_id"] for row in subset}),
        "objects": sum(len(row["boxes"]) for row in subset),
        "negative_images": sum(not row["boxes"] for row in subset),
    } for split in sorted({row["split"] for row in rows})
        for subset in [[row for row in rows if row["split"] == split]]]


def remove_duplicates(rows, rejected):
    by_hash = defaultdict(list)
    for row in rows:
        by_hash[row["sha256"]].append(row)
    removed = set()
    for copies in by_hash.values():
        canonical, *duplicates = copies
        if not duplicates:
            continue
        conflict = any(sorted(row["boxes"]) != sorted(canonical["boxes"]) for row in duplicates)
        for row in copies if conflict else duplicates:
            removed.add(row["source_id"])
            rejected.append({"source_id": row["source_id"], "reason": "conflicting duplicate labels" if conflict
                             else f"exact duplicate of {canonical['source_id']}"})
    return [row for row in rows if row["source_id"] not in removed]


def prepare(archives, root, output, seed):
    if output.exists():
        raise FileExistsError(f"Manifest is frozen: {output}")
    (root / "images").mkdir(parents=True, exist_ok=True)
    rows, rejected = {}, []
    fingerprints = []
    for archive in archives:
        fingerprints.append({"archive": archive.name, "sha256": sha256(archive)})
        import_archive(archive, root, rows, rejected)
    rows = sorted(rows.values(), key=lambda row: row["source_id"])
    near = group_images(rows)
    rows = remove_duplicates(rows, rejected)
    kept = {row["source_id"] for row in rows}
    near = [pair for pair in near if pair["left"] in kept and pair["right"] in kept]
    assign_splits(rows, seed)
    for index, row in enumerate(rows, 1):
        row["id"] = index
    development = [row["id"] for row in rows if row["split"] == "train"]
    random.Random(seed).shuffle(development)
    write_json(output, {"version": output.stem, "dataset": "RDD2022 v1", "seed": seed,
                        "classes": {"1": "pothole"}, "archives": fingerprints,
                        "development_ids": development[:128], "images": rows})
    write_csv(output.with_suffix(".stats.csv"), split_stats(rows))
    write_csv(output.with_suffix(".rejected.csv"), rejected, ["source_id", "reason"])
    write_csv(output.with_suffix(".near.csv"), near, ["left", "right", "distance"])
    print(split_stats(rows))
    print("Source labels:", dict(Counter(cls for row in rows for cls in row["source_classes"])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", nargs="+", type=Path)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=17)
    args = parser.parse_args()
    prepare(args.archives, args.root, args.output, args.seed)


if __name__ == "__main__":
    main()
