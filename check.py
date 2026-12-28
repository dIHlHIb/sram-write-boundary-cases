"""Audit the saved arithmetic or score a fresh CSV. Standard library, offline.
dIHlHIb · AI-generated, no human review. MIT.
"""
import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal as D
from hashlib import sha256
import json
from pathlib import Path
import random
import runpy
import sys

ROOT = Path(__file__).resolve().parent
P = json.loads((ROOT / "protocol.json").read_text(encoding="utf-8"))
PAIRS = P["pairs"]
DIAGNOSTICS = frozenset(P["diagnostic_ids"])
TIME = D(P["decision_ps"])
GAP = D(P["max_q_gap_V"])
MODES = {"D", *(m for pair in PAIRS.values() for m in pair)}
INPUTS = [*P["nominal"], "wl_V"]


def require(ok, why):
    if not ok:
        raise ValueError(why)


def read(path):
    with (ROOT / path).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def index(rows, key="id"):
    result = {}
    for row in rows:
        name = row[key]
        require(name and name not in result, f"Missing or duplicate {key} {name}")
        result[name] = row
    return result


def files():
    seen = set()
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        expected, name = line.split("  ")
        require(name not in seen and Path(name).name == name, "Invalid manifest")
        path = ROOT / name
        require(not path.is_symlink() and sha256(path.read_bytes()).hexdigest() == expected,
                f"Hash mismatch in {name}")
        seen.add(name)
    listed = {line.split("|")[1].strip() for line in
              (ROOT / "PROVENANCE.md").read_text(encoding="utf-8").splitlines()
              if line.startswith("| ") and not line.startswith("| File ")}
    require(seen | {"SHA256SUMS"} == listed, "Inventory differs from manifest")
    return len(seen)


def regenerate_draw():
    """The fixed local access count consumes no random variate."""
    rng = random.Random(P["seed"])
    expected = []
    for group in P["groups"]:
        for _ in range(group["count"]):
            row = {"id": str(len(expected)+1), "group": group["name"]}
            for name, limits in zip(P["draw_order"], group["ranges"], strict=True):
                value = limits if isinstance(limits, int) else rng.randint(*limits)
                row[name] = str(value)
            expected.append(row)
    require(read("draw.csv") == expected, "Draw differs from seed and ranges")
    require(sha256((ROOT / "draw.csv").read_bytes()).hexdigest() == P["draw_sha256"],
            "Draw differs from the original freeze")
    data = (ROOT / "endpoints.csv").read_bytes().splitlines(keepends=True)
    blind = data[:1] + [r for r in data if r.split(b",")[0].isdigit()]
    require(sha256(b"".join(blind)).hexdigest() == P["blind_endpoints_sha256"],
            "Blind endpoints differ from the original freeze")
    return index(expected)


def as_volts(row):
    return (D(row["vdd_uV"])*D("1e-6"), D(row["width_as"])*D("1e-6"),
            D(row["load_zF"])*D("1e-21"), D(row["access_each"]), D(row["wl_uV"])*D("1e-6"))


def inputs(row):
    return tuple(D(row[k]) for k in INPUTS)


def bounds(row, pad=True):
    values = []
    for node in ("q", "qb"):
        center = D(row[node + "_V"])
        radius = D(row[node + "_radius_V"])
        require(radius >= 0 and center.is_finite(), "Bad enclosure")
        if pad:
            radius = radius * D(P["radius_scale"]) + D(P["radius_extra_V"])
        values.extend((center-radius, center+radius))
    return tuple(values)


def reference(row):
    """Classify from two intervals, without consulting a simulated bit."""
    if row["status"] != "complete":
        return "?"
    low, high, other_low, other_high = bounds(row)
    threshold = D(row["supply_V"]) / 2
    if high < threshold < other_low:
        return "0"
    if other_high < threshold < low:
        return "1"
    return "?"


def enclosures(draw):
    src = index(read("enclosures.csv"))
    fixtures = index(read("fixtures.csv"))
    require(list(fixtures) == P["trials"], "Fixture list")
    for key, row in src.items():
        end = D(row["time_s"]) * D("1e12")
        require(int(row["steps"]) > 0 and D(row["start_s"]) < D("1e-14"), key)
        require(abs(D(row["start_q_V"])) < D(".001") and
                abs(D(row["start_qb_V"])-D(row["supply_V"])) < D(".001"), key)
        if row["status"] == "complete":
            require(abs(end-TIME) < D("1e-10"), f"Short enclosure {key}")
        else:
            require(row["status"] == "refused" and end < TIME, f"Bad status {key}")
        if key in draw:
            require(inputs(row) == as_volts(draw[key]), f"Draw input mismatch {key}")
        else:
            require(all(D(row[k]) == D(v) for k,v in P["nominal"].items()), key)
    for key, f in fixtures.items():
        row = src[key]
        require(inputs(row) == inputs(f) and reference(row) == f["bit"] != "?", key)
        names = ("q_min_V", "q_max_V", "qb_min_V", "qb_max_V")
        require(bounds(row) == tuple(D(f[k]) for k in names), f"Bounds {key}")
    return src, fixtures


def voltage_bit(q, qb, supply):
    threshold = supply / 2
    if not (q.is_finite() and qb.is_finite()):
        return "?"
    if q < threshold < qb:
        return "0"
    if qb < threshold < q:
        return "1"
    return "?"


def single(row, supply):
    if not row["q_V"]:
        require(not row["qb_V"], "Partial result")
        return "-"
    return voltage_bit(D(row["q_V"]), D(row["qb_V"]), supply)


def pair(table, name, supply):
    a, b = (table[m] for m in PAIRS[name])
    x, y = single(a, supply), single(b, supply)
    if "-" in (x,y):
        return "-"
    if x == y and abs(D(a["q_V"])-D(b["q_V"])) <= GAP:
        return x
    return "?"


def by_setting(filename, column):
    groups = defaultdict(list)
    for row in read(filename):
        groups[row[column]].append(row)
    return {key:index(rows, "mode") for key, rows in groups.items()}


def ordinary(draw, src, fixtures):
    records = by_setting("endpoints.csv", "id")
    published = index(read("blind.csv"))
    require(draw.keys() == published.keys(), "Blind table membership")
    require(set(records) == set(draw) | set(fixtures), "Endpoint membership")
    counts = defaultdict(Counter)
    errors = defaultdict(list)
    results = {}
    for key, table in records.items():
        supply = D(src[key]["supply_V"])
        require(MODES <= table.keys(), f"Missing attempt {key}")
        for m, z in table.items():
            if z["q_V"]:
                require(abs(D(z["q0_V"])) < D(".001") and
                        abs(D(z["qb0_V"])-supply) < D(".001"), f"DC branch {key} {m}")
            else:
                require(z["warnings_or_last_update_V"].startswith("aborted@"), key)
        bits = {m:single(table[m],supply) for m in MODES}
        bits.update({m:pair(table,m,supply) for m in PAIRS})
        results[key] = bits
        if key not in draw:
            continue
        require(table.keys() == MODES, f"Extra attempt {key}")
        truth = reference(src[key])
        saved = published[key]
        for field, value in (draw[key] | bits | {"bit":truth}).items():
            require(value == saved[field], f"Blind row {key} field {field}")
        names = ("lo_q", "hi_q", "lo_qb", "hi_qb")
        require(bounds(src[key]) == tuple(D(saved[k]) for k in names), key)
        for m, answer in bits.items():
            if truth == "?":
                label = "undecided"
            elif answer == "-":
                label = "missing"
            elif answer == "?":
                label = "split"
            elif answer == truth:
                label = "right"
            else:
                label = "wrong"
                errors[m].append(key)
            counts[m][label] += 1
    return counts, errors, results, records


def numerical(src):
    seen = set()
    for row in read("high.csv"):
        if D(row["time_ps"]) != TIME:
            continue
        key = row["id"]
        tag = (key,row["method"],int(row["max_fs"]))
        require(tag not in seen and D(src[key]["wl_V"]) == D(row["wl_V"]), key)
        seen.add(tag)
        l,h,p,q = bounds(src[key], pad=False)
        require(l <= D(row["q_V"]) <= h and p <= D(row["qb_V"]) <= q,
                f"Numerical endpoint outside recorded interval {tag}")
    expected = {(k,m,s) for k,steps in P["high_steps_fs"].items()
                for s in steps for m in P["methods"]}
    require(seen == expected, "Numerical endpoint set")
    return len(seen)


def window(src):
    """Use opposite ends of the two brackets. Check ordering on the grid."""
    grid = by_setting("window.csv", "wl_nV")
    edge = []
    for key,row in src.items():
        if row["status"] == "refused":
            retry = src[key+"_tight"]
            require(inputs(retry) == inputs(row) and D(retry["tol"]) < D(row["tol"]), key)
            edge.append((D(retry["wl_V"])*D("1e9"),reference(retry)))
    edge.sort()
    require([b for _,b in edge] == ["0","1"], "Missing transition bracket")
    supply = D(P["nominal"]["supply_V"])
    widths = {}
    # A single T25 run can go high before the 50/25 pair agrees to 1 µV.
    quick = PAIRS["ng_fine"][-1]
    for test, settings in {**PAIRS, quick:[quick]}.items():
        samples = []
        for n,table in grid.items():
            if not set(settings) <= table.keys():
                continue
            bit = single(table[quick], supply) if test == quick else pair(table, test, supply)
            require(bit in ("0", "1") if test == quick else bit != "-", f"Incomplete sweep {test}")
            samples.append((D(n), bit))
        below = max(n for n,b in samples if b != "1")
        above = min(n for n,b in samples if b == "1")
        require(below < above < edge[0][0], f"Unordered switch {test}")
        widths[test] = ((edge[0][0]-above)/D("1e6"), (edge[1][0]-below)/D("1e6"))
    lo, hi = edge[0][0], edge[1][0]
    distances = {}
    for key in DIAGNOSTICS:
        amplitude = D(src[key]["wl_V"]) * D("1e9")
        require(amplitude < lo or amplitude > hi, f"Inside transition bracket {key}")
        delta = sorted(abs(amplitude-v) / D("1e6") for v in (lo, hi))
        distances[key] = tuple(delta)
    return widths, distances


def finer_runs(fixtures, records):
    """Check the new diagnostic runs independently of the original sweep."""
    deck = runpy.run_path(str(ROOT / "run.py"))["deck"]
    replay = by_setting("refinement.csv", "id")
    require(replay.keys() == DIAGNOSTICS, "Diagnostic run IDs")
    for key, table in replay.items():
        require(table.keys() == {"T10","T5"}, f"Refinement modes {key}")
        f = fixtures[key]
        supply = D(f["supply_V"])
        for mode, row in table.items():
            tag = f"{key} {mode}"
            digest = sha256(deck(f, mode).encode("ascii")).hexdigest()
            require(row["deck_sha256"] == digest and row["ngspice"] == P["ngspice"], tag)
            require(int(row["points"]) > 0 and abs(D(row["q0_V"])) < D(".001")
                    and abs(D(row["qb0_V"])-supply) < D(".001"), tag)
            stop = D(row["stop_ps"])
            if row["status"] == "complete":
                require(row["exit_code"] == "0" and not row["reason"] and stop == TIME, tag)
                require(single(row, supply) in ("0","1"), tag)
            else:
                require(row["status"] == "aborted" and int(row["exit_code"]) != 0
                        and row["reason"] == "timestep too small" and 0 < stop < TIME
                        and not row["q_V"] and not row["qb_V"], tag)
            # Compare decisions only. The regenerated decks use different node names.
            require(single(row, supply) == single(records[key][mode], supply), tag)
    return replay


def score(path, fixtures):
    with path.open(newline="", encoding="utf-8") as f:
        rows = index(csv.DictReader(f))
    require(rows.keys() == fixtures.keys(), "Supply exactly one row per fixture")
    bad = 0
    for key, f in fixtures.items():
        row = rows[key]
        require(D(row["time_ps"]) == TIME, f"Wrong endpoint for {key}")
        answer = single(row, D(f["supply_V"]))
        if key in DIAGNOSTICS:
            print(key, "DIAGNOSTIC", "Q", answer, "reference", f["bit"])
            continue
        ok = answer == f["bit"]
        print(key, "PASS" if ok else "FAIL", "Q", answer, "expected", f["bit"])
        bad += int(not ok)
    return int(bad != 0)


def report(draw, src, fixtures, counts, errors, bits, records, widths, checks, distances, replay):
    """Render every result in README from the inputs and recomputed decisions."""
    def finished(mode):
        return len(draw) - counts[mode]["missing"]

    def pair_name(mode):
        return "/".join(x[1:] for x in PAIRS[mode]) + " fs"

    def short(value):
        return format(value.normalize(), "f")

    def interval(mode):
        return "–".join(map(short,widths[mode]))

    coarse = pair_name("ng")
    fine = pair_name("ng_fine")
    last = PAIRS["ng_fine"][-1]
    ceiling = D(1).scaleb(widths["ng_fine"][1].adjusted()+1)
    rounded = sum(widths["ng"])/2
    bad = errors["ng"]
    require(len(bad) == 1 and errors["same"] == bad, "Unexpected coarse misses")
    require(not any(errors[m] for m in ("ng_fine","same_fine",*PAIRS["ng_fine"],
                                       *PAIRS["same_fine"])), "Refinement miss")
    require(all(counts[m]["right"] == finished(m) for m in ("ng_fine","same_fine")),
            "Incomplete decisions")
    miss = bad[0]
    a,b = PAIRS["ng"]
    gap = abs(D(records[miss][a]["q_V"]) - D(records[miss][b]["q_V"])) * D("1e9")
    n = len(draw)
    wide = sum(r["group"]=="wide" for r in draw.values())
    require(draw[miss]["group"] == "local", "Group")
    missing = sum(counts[m]["missing"] for m in MODES)
    resolved = sum(reference(src[k])!="?" for k in draw)
    scored = fixtures.keys() - DIAGNOSTICS
    require(all(bits[k][last] == reference(src[k]) for k in scored), "Quick run example")
    require(bits["wlow"][last] == bits["whigh"][last] == "1", "Quick diagnostics")
    require(reference(src["wlow"]) == "0" and reference(src["whigh"]) == "1", "Reference bits")
    require(distances["wlow"] == distances["whigh"], "Asymmetric diagnostic cases")
    near, far = map(short, distances["wlow"])
    require(widths[last][0] > widths["ng_fine"][1], "Quick run window")
    require(all(single(replay[k]["T10"], D(fixtures[k]["supply_V"])) == "1"
                and replay[k]["T5"]["status"] == "aborted" for k in DIAGNOSTICS),
            "Diagnostic replay")
    stops = {D(replay[k]["T5"]["stop_ps"]) for k in DIAGNOSTICS}
    require(len(stops) == 1, "Different abort times")
    stop = short(stops.pop())
    finer, finest = sorted((int(m[1:]) for m in replay["wlow"]), reverse=True)
    labels = {"hard":"original miss","ctrl":"original control",miss:"blind miss",
              "wlow":"refined miss","whigh":"nearby control"}
    rows = []
    for k, row in fixtures.items():
        amplitude = short(D(row["wl_V"]) * 1000)
        rows.append(f'| {k} | {labels[k]} | {amplitude} | {reference(src[k])} | '
                    f'{bits[k]["ng"]} | {bits[k]["ng_fine"]} |')
    tests = {"D":"ngspice default", "ng":f"ngspice {coarse}", "ng_fine":f"ngspice {fine}",
             "same":f"Export {coarse}", "same_fine":f"Export {fine}"}
    blind = []
    for m, name in tests.items():
        c = counts[m]
        require(c["split"] == 0, "Unreported split")
        blind.append(f'| {name} | {c["right"]} | {c["wrong"]} | {c["missing"]} | {c["undecided"]} |')
    case_table = "\n".join(rows)
    blind_table = "\n".join(blind)
    ng = P["ngspice"]
    py = "python3"
    card = "45nm_HP.pm"
    return f"""# SRAM write boundary · {len(fixtures)} regression cases

## What this does not show

A routine voltage sweep would usually skip these windows. On the nominal cell the ordinary pair could accept the wrong bit over about **{rounded:.3f} mV** at {coarse} and **less than {short(ceiling)} mV** at {fine}. These estimates assume one local transition. They say nothing about silicon or a fault in any particular simulator.

The expected bits hold only for the exported device equations. Another implementation of the same card may switch at a slightly different voltage, so one failure here may mean different equations, not an integration error. Refine your own time step first. A bit that changes under refinement is the useful signal. The enclosure generator is absent. `check.py` checks that the saved intervals imply the reported bits. It cannot regenerate the intervals or prove that the circuit trajectories stay inside them.

**Every completed {fine} pair in the blind draw was right.** For ngspice that was {finished("ng_fine")} of {n} attempted pairs, with {counts["ng_fine"]["missing"]} incomplete. A separate solver using the exported device functions got {finished("same_fine")} of {n} right. The refined miss below came from a separate search.

## What to test

Two cross-coupled inverters store a bit. A word-line pulse tries to change Q from low to high. Near the write limit a tiny voltage difference can decide which node rises. Use these cases when checking a solver change or searching for that limit.

At **{TIME} ps**, Q above half supply means high and QB must be low. Reverse both for a failed write. Score the bit. The voltage intervals are for diagnosis. An interval enclosure program bounded both node voltages independently of the ordinary runs. The bounds apply to the stated equations and starting point. [Circuit and method](MODEL.md)

| ID | Why keep it | Pulse mV | Expected Q | Saved {coarse} | Saved {fine} |
|---|---|---:|---:|---:|---:|
{case_table}

The last columns show Q from ngspice {ng}. High is {reference(src['ctrl'])} and low is {reference(src['hard'])}. The coarse pair uses {a[1:]} fs trapezoid and {b[1:]} fs Gear. The refined pair uses trapezoid at both steps. Accept a pair only when both give the same bit and their final Q voltages differ by at most {short(GAP*D("1e6"))} µV. In blind case {miss} the coarse pair differed by only {gap:.0f} nV.

## Quick run with your simulator

From this folder, check the saved evidence offline with `{py} check.py`. It needs only Python {P["minimum_python"]} or newer. It compares the recomputed results with this whole page. The exported device functions were generated locally from the BSIM4 Verilog-A and are not published. A simulator with its own device implementation can use the public card below.

With Python and a compatible simulator installed, allow about five minutes. Save [the public model example](https://raw.githubusercontent.com/ngspice/ngspice/ngspice-{ng}/examples/klu/Circuits/technology/{card}) as `../{card}`. The script checks the input and prepares the exact card locally. Choose a fresh output folder.

```sh
{py} run.py ../{card} ../trial --mode {last} --ngspice
{py} check.py ../trial/results.csv
```

For another simulator omit `--ngspice`. Run each generated `.cir` from the output folder. Check that Q starts low and QB high. Save one row per ID with header `id,time_ps,q_V,qb_V` in `results.csv`. Use volts.

Assuming one local transition, `wlow` and `whigh` each lie **{near}–{far} mV** from it. At {finer} fs ngspice still gave the wrong `wlow` bit. Both {finest} fs runs aborted at {stop} ps. Treat these two cases as **diagnostic**. [Refinement results](refinement.csv)

The quick run scores a single {last} run. Its estimated wrong-bit window is {interval(last)} mV, wider than the {fine} pair's {interval("ng_fine")} mV. On the saved {last} run expect {len(scored)} passes and {len(DIAGNOSTICS)} diagnostics. Both diagnostics read high. Only a mismatch on a scored case affects the bit-check exit status.

## Blind draw and separate sweep

Seed {P["seed"]} gave {wide} broad and {n-wide} deliberately near-boundary cases. The program resolved {resolved} of {n}. The coarse ngspice pair was wrong on **{len(bad)} of {n} drawn**, or **{len(bad)} of {finished("ng")} completed**. The misses in the two coarse rows refer to the same case. There were {missing} aborted individual runs. A pair with either run missing counts once as incomplete.

| Test | Right | Wrong | Incomplete | Reference undecided |
|---|---:|---:|---:|---:|
{blind_table}

Assuming one local transition, the nominal sweep gave {interval("ng")} mV for the coarse ngspice pair, {interval("same")} mV for the coarse export pair and {interval("ng_fine")} mV for either refined pair. Only individual amplitudes have enclosures. The draw gives no production failure rate. All {checks} high-precision runs on the selected fixtures put both nodes inside the recorded intervals.

[Blind table](blind.csv) · [Inputs and reference bits](fixtures.csv) · [Provenance and licences](PROVENANCE.md)

dIHlHIb · AI generated the code and text and ran the tests. No human review.
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--readme", action="store_true", help="print the recomputed page")
    args = parser.parse_args()
    if not args.readme:
        files()
    draw = regenerate_draw()
    src, fixtures = enclosures(draw)
    counts, errors, results, records = ordinary(draw, src, fixtures)
    widths, distances = window(src)
    replay = finer_runs(fixtures, records)
    require(widths["same_fine"] == widths["ng_fine"], "Distinct refined widths")
    checks = numerical(src)
    page = report(draw, src, fixtures, counts, errors, results, records, widths, checks,
                  distances, replay)
    if args.readme:
        sys.stdout.write(page)
        return 0
    require((ROOT / "README.md").read_text(encoding="utf-8") == page, "README differs")
    print(f"Saved checks passed for {len(fixtures)} fixtures, {len(draw)} draws and "
          f"{checks} high-precision results. README matches.")
    for m in ("D","ng","ng_fine","same","same_fine"):
        c = counts[m]
        print(f'{m:10} {c["right"]} right, {c["wrong"]} wrong, {c["missing"]} missing',
              "width mV " + " to ".join(map(str,widths[m])) if m in widths else "")
    quick = PAIRS["ng_fine"][-1]
    print(quick, "single-run width mV", " to ".join(map(str,widths[quick])))
    if args.candidate is None:
        for key in P["diagnostic_ids"]:
            print(key, "DIAGNOSTIC", "saved", quick, "Q", results[key][quick],
                  "reference", reference(src[key]))
    if args.candidate is not None:
        return score(args.candidate.resolve(), fixtures)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, OSError, KeyError, ValueError, csv.Error) as exc:
        sys.exit(f"Check failed — {exc}")
