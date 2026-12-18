"""Local Pascal VOC annotation editor. Run with Python 3.10 or later."""

import argparse
import hashlib
import json
import mimetypes
from pathlib import Path
import re
import secrets
import shutil
import struct
import subprocess
import sys
import tempfile
from threading import RLock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import webbrowser
from xml.etree import ElementTree as ET


APP = Path(__file__).resolve().parent
PHOTO_EXTENSIONS = {".jpg", ".jpeg", ".png"}
COORDINATES = ("xmin", "ymin", "xmax", "ymax")
POTHOLE_CLASS = "D40"
STATIC = {"/": ("index.html", "text/html"), "/editor.css": ("editor.css", "text/css"),
          "/editor.js": ("editor.js", "text/javascript")}
TOKEN = secrets.token_urlsafe(24)


class Conflict(ValueError):
    pass


def is_pothole(name):
    return name.strip() in {POTHOLE_CLASS, "sunken manhole", "road hazard"}


def natural_order(path):
    return tuple(int(part) if part.isdigit() else part.casefold()
                 for part in re.split(r"(\d+)", path.name))


def photo_size(path):
    with path.open("rb") as stream:
        header = stream.read(24)
        if header.startswith(b"\x89PNG\r\n\x1a\n") and header[12:16] == b"IHDR":
            return (*struct.unpack(">II", header[16:24]), 3)
        if header.startswith(b"\xff\xd8"):
            stream.seek(2)
            while stream.read(1) == b"\xff":
                marker = stream.read(1)
                while marker == b"\xff":
                    marker = stream.read(1)
                length = int.from_bytes(stream.read(2), "big")
                if marker and marker[0] in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                                             0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF} and length >= 8:
                    _, height, width, depth = struct.unpack(">BHHB", stream.read(6))
                    return width, height, depth
                if length < 2:
                    break
                stream.seek(length - 2, 1)
    raise ValueError(f"Could not read image dimensions for {path.name}.")


def set_field(root, tag, value):
    element = root.find(tag)
    if element is None:
        element = ET.SubElement(root, tag)
    element.text = str(value)


def new_document(photo):
    root = ET.Element("annotation")
    set_field(root, "folder", "images")
    set_field(root, "filename", photo.name)
    set_field(ET.SubElement(root, "source"), "database", "Unknown")
    size = ET.SubElement(root, "size")
    for tag, value in zip(("width", "height", "depth"), photo_size(photo)):
        set_field(size, tag, value)
    set_field(root, "segmented", 0)
    return root


def write_document(path, root):
    path.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(root, space="  ")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        ET.ElementTree(root).write(temporary, encoding="utf-8")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


class Dataset:
    def __init__(self, folder):
        folder = Path(folder).resolve(strict=True)
        if not folder.is_dir():
            raise ValueError("Choose a directory that contains photos.")
        candidates = (folder / "train" / "images", folder / "images",
                      folder / "JPEGImages", folder)
        for directory in candidates:
            if not directory.is_dir():
                continue
            photos = sorted((path for path in directory.iterdir()
                             if path.is_file() and path.suffix.lower() in PHOTO_EXTENSIONS),
                            key=natural_order)
            if photos:
                break
        else:
            raise ValueError("No JPEG or PNG photos were found in that folder.")
        stems = {photo.stem.casefold() for photo in photos}
        if len(stems) != len(photos):
            raise ValueError("Each photo needs a unique filename stem for its XML annotation.")
        if directory.name.casefold() in {"images", "jpegimages"}:
            base = directory.parent
            locations = [base / "annotations" / "xmls", base / "annotations",
                         base / "Annotations", directory]
            default = next((loc for loc in locations[:-1] if loc.is_dir()), locations[0])
        else:
            locations = [directory / "annotations" / "xmls", directory / "annotations", directory]
            default = next(loc for loc in locations if loc.is_dir())
        if directory.name.casefold() == "images" and directory.parent.name.casefold() == "train":
            self.folder = directory.parent.parent
        elif directory == folder and directory.name.casefold() in {"images", "jpegimages"}:
            self.folder = directory.parent
        else:
            self.folder = folder
        self.photos = photos
        self.xml_paths = []
        for photo in photos:
            matches = [loc / (photo.stem + ".xml") for loc in locations
                       if (loc / (photo.stem + ".xml")).is_file()]
            # Annotations and annotations can refer to the same file on Windows.
            unique = {str(path.resolve()).casefold() if sys.platform == "win32" else str(path.resolve()): path
                      for path in matches}
            if len(unique) > 1:
                raise ValueError(f"Multiple XML files match {photo.name}.")
            self.xml_paths.append(next(iter(unique.values()), default / (photo.stem + ".xml")))
        self.id = secrets.token_urlsafe(12)

    def photo(self, index):
        if type(index) is not int or not 0 <= index < len(self.photos):
            raise ValueError("Invalid photo number.")
        return self.photos[index]

    def summary(self):
        return {"dataset": self.id, "folder": str(self.folder),
                "photos": [{"name": photo.name, "hasXml": path.is_file()}
                           for photo, path in zip(self.photos, self.xml_paths)]}

    def read(self, index):
        photo = self.photo(index)
        path = self.xml_paths[index]
        try:
            data = path.read_bytes()
        except FileNotFoundError:
            return new_document(photo), None
        try:
            root = ET.fromstring(data)
        except ET.ParseError as exc:
            raise ValueError(f"Invalid XML in {path.name}: {exc}") from exc
        if root.tag != "annotation":
            raise ValueError(f"{path.name} is missing its Pascal VOC annotation element.")
        return root, hashlib.sha256(data).hexdigest()

    def details(self, index):
        photo = self.photo(index)
        root, revision = self.read(index)
        width, height, _ = photo_size(photo)
        boxes = []
        for number, item in enumerate(root.findall("object")):
            if not is_pothole(item.findtext("name", "")):
                continue
            try:
                coords = [int(item.findtext(f"bndbox/{tag}", "")) for tag in COORDINATES]
                self.check_box(coords, width, height)
            except ValueError as exc:
                raise ValueError(f"Invalid bounding box {number + 1} in {self.xml_paths[index].name}.") from exc
            boxes.append({"ref": number, "name": POTHOLE_CLASS, "coords": coords,
                          "difficult": item.findtext("difficult") == "1"})
        return {"width": width, "height": height, "boxes": boxes, "revision": revision}

    @staticmethod
    def check_box(coords, width, height):
        if type(coords) is not list or len(coords) != 4 or any(type(n) is not int for n in coords):
            raise ValueError("Bounding boxes need four integer coordinates.")
        left, top, right, bottom = coords
        if not (0 <= left < right <= width and 0 <= top < bottom <= height):
            raise ValueError("A bounding box extends outside the photo or has no area.")

    def save(self, index, edits, base_revision):
        photo = self.photo(index)
        root, revision = self.read(index)
        if revision != base_revision:
            raise Conflict("This XML changed on disk. Reload the photo before editing it again.")
        existing = root.findall("object")
        width, height, depth = photo_size(photo)
        if not isinstance(edits, list):
            raise ValueError("Expected a list of bounding boxes.")
        used = set()
        items = []
        for edit in edits:
            if not isinstance(edit, dict):
                raise ValueError("Invalid annotation.")
            name, coords, ref = edit.get("name"), edit.get("coords"), edit.get("ref")
            if name != POTHOLE_CLASS:
                raise ValueError("The only supported classification is Pothole (D40).")
            self.check_box(coords, width, height)
            if ref is None:
                item = ET.Element("object")
                set_field(item, "pose", "Unspecified")
                prior_coords = []
            else:
                if (type(ref) is not int or not 0 <= ref < len(existing) or ref in used
                        or not is_pothole(existing[ref].findtext("name", ""))):
                    raise ValueError("Invalid reference to an existing box.")
                used.add(ref)
                item = existing[ref]
                prior_coords = [int(item.findtext(f"bndbox/{tag}")) for tag in COORDINATES]
            if coords != prior_coords:
                set_field(item, "truncated", int(coords[0] <= 1 or coords[1] <= 1
                                               or coords[2] >= width or coords[3] >= height))
            set_field(item, "name", POTHOLE_CLASS)
            set_field(item, "difficult", int(edit.get("difficult") is True))
            bounds = item.find("bndbox")
            if bounds is None:
                bounds = ET.SubElement(item, "bndbox")
            for tag, value in zip(COORDINATES, coords):
                set_field(bounds, tag, value)
            items.append(item)
        for item in existing:
            root.remove(item)
        root.extend(items)
        set_field(root, "filename", photo.name)
        size = root.find("size")
        if size is None:
            size = ET.SubElement(root, "size")
        for tag, value in zip(("width", "height", "depth"), (width, height, depth)):
            set_field(size, tag, value)
        write_document(self.xml_paths[index], root)
        return self.details(index)

    def export(self, parent):
        parent = Path(parent)
        base = parent / (self.folder.name + "_export")
        target = base
        suffix = 2
        while target.exists():
            target = parent / f"{base.name}_{suffix}"
            suffix += 1
        with tempfile.TemporaryDirectory(dir=parent) as temp:
            output = Path(temp) / target.name
            images = output / "train" / "images"
            images.mkdir(parents=True)
            xmls = output / "train" / "annotations" / "xmls"
            for index, photo in enumerate(self.photos):
                self.details(index)
                root, _ = self.read(index)
                for item in root.findall("object"):
                    if is_pothole(item.findtext("name", "")):
                        set_field(item, "name", POTHOLE_CLASS)
                    else:
                        root.remove(item)
                set_field(root, "filename", photo.name)
                set_field(root, "folder", "images")
                if root.find("path") is not None:
                    set_field(root, "path", target / "train" / "images" / photo.name)
                size = root.find("size")
                if size is None:
                    size = ET.SubElement(root, "size")
                for tag, value in zip(("width", "height", "depth"), photo_size(photo)):
                    set_field(size, tag, value)
                shutil.copy2(photo, images / photo.name)
                write_document(xmls / (photo.stem + ".xml"), root)
            output.rename(target)
        return {"folder": str(target), "count": len(self.photos)}


def directory_dialog(title, initial):
    result = subprocess.run([sys.executable, str(APP / "editor.py"), "--pick", title, str(initial)],
                            capture_output=True, encoding="utf-8")
    if result.returncode:
        raise ValueError("Could not open the folder picker. You can enter a folder path in the editor.")
    return json.loads(result.stdout)


class EditorHandler(BaseHTTPRequestHandler):
    def respond(self, status, data, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def json(self, data, status=200):
        self.respond(status, json.dumps(data).encode("utf-8"), "application/json; charset=utf-8")

    def valid_host(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        if not self.valid_host():
            self.json({"error": "Invalid host."}, 403)
            return
        if self.path in STATIC:
            name, content_type = STATIC[self.path]
            self.respond(200, (APP / name).read_bytes(), content_type + "; charset=utf-8")
            return
        with self.server.lock:
            dataset = self.server.dataset
            if self.path == "/api/session":
                self.json({"token": TOKEN, "data": dataset.summary() if dataset else None})
                return
            photo = re.fullmatch(r"/api/([\w-]+)/photo/(\d+)/(image|labels)", self.path)
            if dataset and photo and photo[1] == dataset.id:
                try:
                    index = int(photo[2])
                    if photo[3] == "labels":
                        self.json(dataset.details(index))
                    else:
                        path = dataset.photo(index)
                        self.respond(200, path.read_bytes(), mimetypes.guess_type(path.name)[0])
                except (ValueError, OSError, struct.error) as exc:
                    self.json({"error": str(exc)}, 400)
                return
        self.json({"error": "This photo or dataset is no longer open."}, 404)

    def do_POST(self):
        if not self.valid_host() or self.headers.get("X-Editor-Token") != TOKEN:
            self.json({"error": "Invalid editor session. Reload the page."}, 403)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 2_000_000:
                raise ValueError("Invalid request size.")
            args = json.loads(self.rfile.read(size))
            if not isinstance(args, dict):
                raise ValueError("Expected a request object.")
            with self.server.lock:
                self.json(self.post(args))
        except Conflict as exc:
            self.json({"error": str(exc)}, 409)
        except (ValueError, OSError, struct.error) as exc:
            self.json({"error": str(exc)}, 400)

    def post(self, args):
        dataset = self.server.dataset
        if self.path == "/api/open":
            folder = args.get("path") or directory_dialog(
                "Open a dataset or image folder", dataset.folder if dataset else APP.parent)
            if not folder:
                return None
            self.server.dataset = Dataset(folder)
            return self.server.dataset.summary()
        if not dataset or args.get("dataset") != dataset.id:
            raise Conflict("The active dataset changed. Reload the page.")
        if self.path == "/api/save":
            return dataset.save(args.get("index"), args.get("boxes"), args.get("revision"))
        if self.path == "/api/export":
            parent = args.get("path") or directory_dialog("Choose where to export the dataset", dataset.folder.parent)
            return dataset.export(parent) if parent else None
        raise ValueError("Unknown action.")

    def log_message(self, *_):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", help="Dataset folder to open")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--pick", nargs=2, metavar=("TITLE", "INITIAL"), help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.pick:
        import tkinter as tk
        from tkinter.filedialog import askdirectory
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        print(json.dumps(askdirectory(parent=root, title=args.pick[0], initialdir=args.pick[1], mustexist=True)))
        root.destroy()
        return

    initial = APP.parent / "RDD2022_Sarajevo"
    with ThreadingHTTPServer(("127.0.0.1", 0), EditorHandler) as server:
        server.lock = RLock()
        server.dataset = Dataset(args.folder) if args.folder else Dataset(initial) if initial.is_dir() else None
        url = f"http://127.0.0.1:{server.server_port}"
        print(f"Road annotation editor: {url}", flush=True)
        print("Keep this window open while editing. Press Ctrl+C to quit.", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
