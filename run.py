"""Local deck writer and optional ngspice runner. No network access.
dIHlHIb · AI-generated, no human review. MIT.
"""
import argparse
import csv
import hashlib
import math
import os
from decimal import Decimal
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SOURCE_SHA = "30ff85559065e0d0ce2a360ff9b7afc2d92ba58cf37ac5b29a25f468c75ea71f"
USED_SHA = "42f411f1a4b2ba5871a7a0fa68448073c0c2bdc01a6a69c20e03e3f20e7689c2"
MODES = ("D", "T100", "G50", "T50", "T25", "T10", "T5")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def prepare(data):
    """Require a user-supplied file. Verify both input and output."""
    if sha(data) == USED_SHA:
        return data
    lines = [s.rstrip() for s in data.decode("ascii").splitlines() if s.strip()]
    if sha(("\n".join(lines) + "\n").encode("ascii")) != SOURCE_SHA:
        raise ValueError("Unexpected card. See MODEL.md for the pinned source.")

    # Four electrical edits on both polarities. All device parameters
    # other than these selections come from the reader's own file.
    edited = []
    for s in lines:
        width = 26 * s.count("=") - 1 if s.startswith("+") and "\t" not in s else 0
        if s.startswith("+version"):
            s = s.replace("4.7.0", "4.8.0")
        elif s.startswith("+capmod"):
            s = s.replace("+capmod  ", "+cvchargemod = 1 capmod ")
            width += 15
        elif s.startswith("+diomod"):
            s = s.replace("rbodymod= 1", "rbodymod = 0")
            s = s.replace("rgatemod= 1", "rgatemod = 0")
            s = s.replace("rdsmod  =", "rdsmod =")
            width += 1
        edited.append(s.ljust(width))
    # Restore blank lines and trailing padding only to match the recorded bytes.
    for index in (2, 4, 9, 10, 15, 18, 44, 47, 48, 53, 55, 56, 70, 73,
                  74, 75, 77, 82, 83, 90, 98, 103, 108, 119, 126, 128, 129, 130):
        edited.insert(index, "")
    card = ("\r\n".join(edited) + "\r\n").encode("ascii")
    if sha(card) != USED_SHA:
        raise ValueError("Prepared card did not pass the recorded checksum.")
    return card


def deck(row, mode):
    """Write the storage-node test directly from the fixture inputs."""
    high, word = row["supply_V"], row["wl_V"]
    end = Decimal(80) + Decimal(row["plateau_ps"])
    start_fall, end_fall = (x * Decimal("1e-12") for x in (end, end + 10))
    wl = (f"0 {high} 2e-11 {high} 3e-11 0 7e-11 0 8e-11 {word} "
          f"{start_fall} {word} {end_fall} 0")
    lines = [
        "* SRAM write " + row["id"] + " | dIHlHIb | AI-generated, no human review",
        ".include device.inc",
        f"Vrail supply 0 dc {high}",
        f"Vwrite word 0 dc {high} pwl({wl})",
        f"Vdata data 0 dc 0 pwl(0 0 4e-11 0 5e-11 {high})",
        f"Vbar bar 0 dc {high} pwl(0 {high} 4e-11 {high} 5e-11 0)",
        f"Cleft q 0 {row['load_F']}",
        f"Cright qb 0 {row['load_F']}",
    ]
    geometry = " L=45n W=1u AD=1e-13 AS=1.1e-13 PS=1.2e-6 PD=1.3e-6"
    for node, other in (("q", "qb"), ("qb", "q")):
        lines.append(f"Mlow{node} {node} {other} 0 0 nmos" + geometry)
        lines.append(f"Mhigh{node} {node} {other} supply supply pmos" + geometry)
    for index in range(int(row["access_each"])):
        lines.append(f"Mleft{index} data word q 0 nmos" + geometry)
        lines.append(f"Mright{index} bar word qb 0 nmos" + geometry)
    if mode == "D":
        lines.append(".tran 1p 170p")
    else:
        method = "gear" if mode.startswith("G") else "trap"
        step = str(Decimal(mode[1:]) / 1000) + "p"
        lines.append(f".options method={method} reltol=1e-6 abstol=1e-14 "
                     "vntol=1e-9 chgtol=1e-18 gmin=1e-15")
        lines.append(f".tran {step} 170p 0 {step}")
    return "\n".join(lines + [".save v(q) v(qb)", ".end", ""])


def read_raw(path, supply):
    """Read the initial and last native points of a real binary ngspice trace."""
    header, data = path.read_bytes().split(b"Binary:\n", 1)
    names = [r.split()[1] for r in header.split(b"Variables:\n")[1].splitlines()]
    if len(names) != 3 or not data or len(data) % 24:
        raise ValueError("Expected three real columns and complete rows")
    initial = dict(zip(names, struct.unpack_from("3d", data)))
    last = dict(zip(names, struct.unpack_from("3d", data, len(data)-24)))
    if not (initial[b"time"] == 0 and abs(initial[b"v(q)"]) < .001
            and abs(initial[b"v(qb)"] - float(supply)) < .001):
        raise ValueError("Unexpected initial state")
    if not math.isclose(last[b"time"], 170e-12, rel_tol=1e-12):
        raise ValueError("Incomplete trace")
    return last[b"v(q)"], last[b"v(qb)"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("card", type=Path, help="local 45nm_HP.pm or prepared input")
    parser.add_argument("output", type=Path, help="new local directory outside the package")
    parser.add_argument("--mode", choices=MODES, default="T25")
    parser.add_argument("--ngspice", action="store_true", help="also run ngspice and save results")
    args = parser.parse_args()
    card = prepare(args.card.read_bytes())
    folder = args.output.resolve()
    if folder.is_relative_to(ROOT):
        raise ValueError("Choose a new directory outside this package")
    folder.mkdir()
    (folder / "device.inc").write_bytes(card)
    with (ROOT / "fixtures.csv").open(newline="") as f:
        cases = list(csv.DictReader(f))
    for row in cases:
        (folder / (row["id"] + ".cir")).write_text(deck(row, args.mode), encoding="ascii")
    print("Created decks with setting", args.mode, "and verified card", sha(card))
    if not args.ngspice:
        return

    results = []
    for row in cases:
        key = row["id"]
        log = folder / (key + ".log")
        with log.open("wb") as f:
            job = subprocess.run(["ngspice", "-n", "-b", "-r", key + ".raw", key + ".cir"],
                                 cwd=folder, stdout=f, stderr=subprocess.STDOUT, timeout=45,
                                 env=dict(os.environ, OMP_NUM_THREADS="1", TMPDIR=str(folder)))
        if job.returncode:
            sys.exit(f"{key} stopped. Inspect {key}.log. No complete results file.")
        q, qb = read_raw(folder / (key + ".raw"), row["supply_V"])
        results.append((key, 170, q, qb))
    with (folder / "results.csv").open("x", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("id", "time_ps", "q_V", "qb_V"))
        writer.writerows(results)
    print("Wrote results.csv. Use check.py with this file to score the bits.")


if __name__ == "__main__":
    main()
