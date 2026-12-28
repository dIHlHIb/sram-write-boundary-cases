# SRAM write boundary · 5 regression cases

## What this does not show

A routine voltage sweep would usually skip these windows. On the nominal cell the ordinary pair could accept the wrong bit over about **0.005 mV** at 100/50 fs and **less than 0.0001 mV** at 50/25 fs. These estimates assume one local transition. They say nothing about silicon or a fault in any particular simulator.

The expected bits hold only for the exported device equations. Another implementation of the same card may switch at a slightly different voltage, so one failure here may mean different equations, not an integration error. Refine your own time step first. A bit that changes under refinement is the useful signal. The enclosure generator is absent. `check.py` checks that the saved intervals imply the reported bits. It cannot regenerate the intervals or prove that the circuit trajectories stay inside them.

**Every completed 50/25 fs pair in the blind draw was right.** For ngspice that was 22 of 24 attempted pairs, with 2 incomplete. A separate solver using the exported device functions got 24 of 24 right. The refined miss below came from a separate search.

## What to test

Two cross-coupled inverters store a bit. A word-line pulse tries to change Q from low to high. Near the write limit a tiny voltage difference can decide which node rises. Use these cases when checking a solver change or searching for that limit.

At **170 ps**, Q above half supply means high and QB must be low. Reverse both for a failed write. Score the bit. The voltage intervals are for diagnosis. An interval enclosure program bounded both node voltages independently of the ordinary runs. The bounds apply to the stated equations and starting point. [Circuit and method](MODEL.md)

| ID | Why keep it | Pulse mV | Expected Q | Saved 100/50 fs | Saved 50/25 fs |
|---|---|---:|---:|---:|---:|
| hard | original miss | 742.35 | 0 | 1 | 0 |
| ctrl | original control | 742.4 | 1 | 1 | 1 |
| 13 | blind miss | 742.346 | 0 | 1 | 0 |
| wlow | refined miss | 742.35375 | 0 | 1 | 1 |
| whigh | nearby control | 742.35385 | 1 | 1 | 1 |

The last columns show Q from ngspice 47. High is 1 and low is 0. The coarse pair uses 100 fs trapezoid and 50 fs Gear. The refined pair uses trapezoid at both steps. Accept a pair only when both give the same bit and their final Q voltages differ by at most 1 µV. In blind case 13 the coarse pair differed by only 23 nV.

## Quick run with your simulator

From this folder, check the saved evidence offline with `python3 check.py`. It needs only Python 3.11 or newer. It compares the recomputed results with this whole page. The exported device functions were generated locally from the BSIM4 Verilog-A and are not published. A simulator with its own device implementation can use the public card below.

With Python and a compatible simulator installed, allow about five minutes. Save [the public model example](https://raw.githubusercontent.com/ngspice/ngspice/ngspice-47/examples/klu/Circuits/technology/45nm_HP.pm) as `../45nm_HP.pm`. The script checks the input and prepares the exact card locally. Choose a fresh output folder.

```sh
python3 run.py ../45nm_HP.pm ../trial --mode T25 --ngspice
python3 check.py ../trial/results.csv
```

For another simulator omit `--ngspice`. Run each generated `.cir` from the output folder. Check that Q starts low and QB high. Save one row per ID with header `id,time_ps,q_V,qb_V` in `results.csv`. Use volts.

Assuming one local transition, `wlow` and `whigh` each lie **0.00004–0.00006 mV** from it. At 10 fs ngspice still gave the wrong `wlow` bit. Both 5 fs runs aborted at 50 ps. Treat these two cases as **diagnostic**. [Refinement results](refinement.csv)

The quick run scores a single T25 run. Its estimated wrong-bit window is 0.00032–0.00035 mV, wider than the 50/25 fs pair's 0.00006–0.00009 mV. On the saved T25 run expect 3 passes and 2 diagnostics. Both diagnostics read high. Only a mismatch on a scored case affects the bit-check exit status.

## Blind draw and separate sweep

Seed 187 gave 12 broad and 12 deliberately near-boundary cases. The program resolved 24 of 24. The coarse ngspice pair was wrong on **1 of 24 drawn**, or **1 of 20 completed**. The misses in the two coarse rows refer to the same case. There were 7 aborted individual runs. A pair with either run missing counts once as incomplete.

| Test | Right | Wrong | Incomplete | Reference undecided |
|---|---:|---:|---:|---:|
| ngspice default | 19 | 5 | 0 | 0 |
| ngspice 100/50 fs | 19 | 1 | 4 | 0 |
| ngspice 50/25 fs | 22 | 0 | 2 | 0 |
| Export 100/50 fs | 23 | 1 | 0 | 0 |
| Export 50/25 fs | 24 | 0 | 0 | 0 |

Assuming one local transition, the nominal sweep gave 0.00504–0.00507 mV for the coarse ngspice pair, 0.00524–0.00527 mV for the coarse export pair and 0.00006–0.00009 mV for either refined pair. Only individual amplitudes have enclosures. The draw gives no production failure rate. All 16 high-precision runs on the selected fixtures put both nodes inside the recorded intervals.

[Blind table](blind.csv) · [Inputs and reference bits](fixtures.csv) · [Provenance and licences](PROVENANCE.md)

dIHlHIb · AI generated the code and text and ran the tests. No human review.
