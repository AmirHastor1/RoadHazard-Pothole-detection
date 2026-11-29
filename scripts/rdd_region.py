"""Extract selected country ZIPs from the official RDD2022 archive."""

import argparse
from pathlib import Path
import struct
from zipfile import BadZipFile, ZipFile
from zlib import crc32


def export_country(stream, count, checksum, target):
    temporary = target.with_suffix(".partial")
    crc = 0
    with temporary.open("wb") as output:
        while count:
            block = stream.read(min(count, 4 * 2**20))
            if not block:
                raise EOFError(f"Download has not reached the end of {target.name}")
            count -= len(block)
            crc = crc32(block, crc)
            output.write(block)
    if crc != checksum:
        raise BadZipFile(f"CRC mismatch for {target.name}")
    temporary.replace(target)
    print(target, flush=True)


def extract(archive, output, regions):
    pending = set(regions)
    output.mkdir(parents=True, exist_ok=True)
    # The release stores each country ZIP as an uncompressed member, so a
    # country can be extracted as soon as that part of the download is complete.
    with archive.open("rb") as source:
        while pending:
            header = source.read(30)
            if len(header) < 30 or not header.startswith(b"PK\x03\x04"):
                raise ValueError(f"No complete local entry for {', '.join(sorted(pending))}")
            _, _, flags, method, _, _, checksum, length, _, name_length, extra_length = struct.unpack(
                "<4s5H3I2H", header)
            name = source.read(name_length).decode("utf-8")
            extra = source.read(extra_length)
            if method or flags & 8:
                raise ValueError(f"Unsupported entry format for {name}")
            if length == 0xffffffff:
                kind, size, _, length = struct.unpack_from("<HHQQ", extra)
                if kind != 1 or size < 16:
                    raise ValueError(f"Missing ZIP64 length for {name}")
            region = Path(name).stem
            if region in pending:
                export_country(source, length, checksum, output / f"{region}.zip")
                pending.remove(region)
            else:
                source.seek(length, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("regions", nargs="+")
    args = parser.parse_args()
    try:
        with ZipFile(args.archive) as archive:
            names = {Path(name).stem: name for name in archive.namelist()}
            args.output.mkdir(parents=True, exist_ok=True)
            for region in args.regions:
                info = archive.getinfo(names[region])
                with archive.open(info) as source:
                    export_country(source, info.file_size, info.CRC, args.output / f"{region}.zip")
    except BadZipFile:
        extract(args.archive, args.output, args.regions)


if __name__ == "__main__":
    main()
