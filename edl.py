#!/usr/bin/env python3
"""FlashKit Qualcomm EDL command-line tool.

Auto-detects a connected device by USB vendor id. If it is a Qualcomm device in
EDL mode it runs the requested operation; if it is a MediaTek device it points
you at mtk.py instead.

Flashing needs a signed Firehose programmer (.mbn/.elf) for your device, passed
with --loader. FlashKit cannot bypass secure boot.
"""
import argparse
import logging
import sys

from flashkit.chipset.detect import detect_family
from flashkit.chipset.registry import MEDIATEK, QUALCOMM


def route(family):
    """Map a detected family to (proceed, exit_code, message)."""
    if family == QUALCOMM:
        return True, 0, None
    if family == MEDIATEK:
        return False, 2, "MediaTek device detected. Use: python mtk.py <command>"
    return False, 1, "No Qualcomm EDL device (USB VID 05c6) detected. Is it connected in EDL mode?"


def build_parser():
    p = argparse.ArgumentParser(description="FlashKit Qualcomm EDL tool")
    p.add_argument("--loader", help="signed Firehose programmer (.mbn/.elf) for your device")
    p.add_argument("--storage", default="ufs", help="storage type: ufs, emmc, nvme, ... (default ufs)")
    p.add_argument("--sectorsize", type=lambda v: int(v, 0), default=None,
                   help="sector size in bytes (default 512; UFS is usually 4096)")
    p.add_argument("--reset", action="store_true", help="reboot the device after the command")
    p.add_argument("--debug", action="store_true", help="verbose logging")
    sub = p.add_subparsers(dest="cmd")

    g = sub.add_parser("printgpt", help="list partitions of a LUN")
    g.add_argument("--lun", type=int, default=0,
                   help="physical partition / LUN number (default 0)")

    r = sub.add_parser("r", help="read a partition by name to a file")
    r.add_argument("partition", help="partition name, as shown by printgpt")
    r.add_argument("outfile", help="destination file for the partition contents")
    r.add_argument("--lun", type=int, default=0,
                   help="physical partition / LUN to read from (default 0)")

    rl = sub.add_parser("rl", help="raw read sectors to a file")
    rl.add_argument("lun", type=int, help="physical partition / LUN number")
    rl.add_argument("start_sector", type=int, help="first sector to read")
    rl.add_argument("num_sectors", type=int, help="number of sectors to read")
    rl.add_argument("outfile", help="destination file for the sector data")

    w = sub.add_parser("w", help="write a file to a partition by name")
    w.add_argument("partition", help="partition name to write to, as shown by printgpt")
    w.add_argument("infile", help="source file to flash (must be a multiple of the sector size)")
    w.add_argument("--lun", type=int, default=0,
                   help="physical partition / LUN to write to (default 0)")

    e = sub.add_parser("e", help="erase a partition by name")
    e.add_argument("partition", help="partition name to erase, as shown by printgpt")
    e.add_argument("--lun", type=int, default=0,
                   help="physical partition / LUN the partition is on (default 0)")

    sub.add_parser("reset", help="reboot the device")
    return p


def run(args, client):
    """Execute one command against an already-set-up client."""
    cmd = args.cmd
    if cmd == "printgpt":
        guid = client.read_gpt(args.lun)
        for part in guid.partentries:
            print("%-28s start=%-10d sectors=%d" % (part.name, part.sector, part.sectors))
    elif cmd == "r":
        with open(args.outfile, "wb") as fh:
            fh.write(client.read_partition(args.partition, args.lun))
        print("Read %s -> %s" % (args.partition, args.outfile))
    elif cmd == "rl":
        with open(args.outfile, "wb") as fh:
            fh.write(client.read(args.lun, args.start_sector, args.num_sectors))
        print("Read LUN %d sectors %d+%d -> %s"
              % (args.lun, args.start_sector, args.num_sectors, args.outfile))
    elif cmd == "w":
        with open(args.infile, "rb") as fh:
            client.write_partition(args.partition, fh.read(), args.lun)
        print("Wrote %s -> %s" % (args.infile, args.partition))
    elif cmd == "e":
        client.erase_partition(args.partition, args.lun)
        print("Erased %s" % args.partition)
    elif cmd == "reset":
        client.reset()
        print("Reset requested")
    if args.reset and cmd != "reset":
        client.reset()
        print("Reset requested")


def main(argv=None):
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO,
                        format="%(levelname)s: %(message)s")
    if not args.cmd:
        build_parser().print_help()
        return 0

    proceed, code, message = route(detect_family())
    if not proceed:
        print(message)
        return code

    if not args.loader:
        print("A Firehose programmer is required: pass --loader <file.mbn/elf>")
        return 1

    from flashkit.qualcomm.client import QualcommClient
    client = QualcommClient(loglevel=logging.DEBUG if args.debug else logging.INFO)
    if not client.connect():
        print("Failed to open the EDL device.")
        return 1
    with open(args.loader, "rb") as fh:
        programmer = fh.read()
    client.setup(programmer, storage=args.storage, sector_size=args.sectorsize)
    run(args, client)
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
