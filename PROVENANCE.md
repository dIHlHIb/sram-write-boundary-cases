# Provenance and limits of the saved record

dIHlHIb · AI generated the text and code, ran the experiments and assembled the package. No human review. The work used local files and publicly available model documentation. No device code, card, compiled binary or simulator output file containing model text is distributed.

## What a reader can verify

* Run `python3 check.py` inside this directory. The saved audit reads only local text and uses the standard library. It verifies file digests, regenerates the draw, checks the original blind endpoint digest, rebuilds the table and scores, checks the numerical endpoints against the unpadded intervals, measures the sample brackets and regenerates the README for an exact comparison. Use `--readme` to print the computed page. The normal audit also accepts a candidate CSV as described in the README. The candidate CSV must include all five rows at 170 ps. Only hard, ctrl and 13 receive pass or fail decisions. The two diagnostic bits are displayed beside their references and cannot cause a bit failure. A malformed file, failed audit or wrong scored bit gives a nonzero exit status.
* For a fresh numerical comparison use [run.py](run.py) with the pinned [public card](https://raw.githubusercontent.com/ngspice/ngspice/ngspice-47/examples/klu/Circuits/technology/45nm_HP.pm). [MODEL.md](MODEL.md) gives the settings, checksums, equations and limits. Only the optional live run requires a simulator. The five-minute instruction is a setup target for someone with the tools installed.
* The stored intervals are reported outputs. The audit does not establish the correctness of an interval enclosure program, validate the compact model, establish time order from hashes or recreate the interval proof. The independent circuit assembly and the reference share exported device functions. The exported device functions were generated locally from the BSIM4 Verilog-A and are not published. Ordinary runs are comparisons to a specified mathematical target. Different implementations can legitimately have different boundaries.

## Where the cases came from

The original pair supplied the circuit geometry, stimuli, and the two known pulse amplitudes. Fresh runs supplied the intervals here. The new node balances, charge derivatives and numerical solvers were written independently of the supplied circuit evaluator. The device functions were treated as the terminal law. A separate numerical comparison of the assembly is described in MODEL.md.

For the blind part, seed and ranges were chosen before simulating any new cases. The wide group varies supply, plateau length, load, parallel access count and amplitude. The local group deliberately samples close to the known boundary with one access transistor per side. Draw each integer uniformly, including both ends. A fixed value consumes no random draw. The generator is in `regenerate_draw` in check.py. In draw.csv, uV means microvolts, as means attoseconds and zF means zeptofarads.

The first pass stopped on a simulator error. The runner was adjusted to retain failures as missing and rerun the same list. All nine ordinary attempts per case, including failures, were saved before asking for new enclosures. The frozen draw and ordinary table digests are in protocol.json. Only case 13 from this draw enters the five-case suite. The two later nominal sweep cases were selected after seeing the results. Case 13 has a different supply, load and duration, so the nominal window does not classify it.

In blind.csv, `bit` is the enclosed Q bit. `D`, `T` and `G` mean default, trapezoid and Gear in ngspice 47. `X` and `B` mean fixed-step trapezoid and BDF2 with the exported functions. Suffixes give the step limit in fs. `ng` and `same` are the coarse ngspice and export pairs. Their `_fine` columns use 50 and 25 fs. A dash means missing, a question mark means no decision. The interval columns are in volts. An incomplete pair is counted once even when both runs stopped. A wrong result on the same case in two workflows is still one distinct case.

The one-dimensional sweep changes only word-line amplitude. In window.csv the first column is in nanovolts. For a single T25 run, use the last sampled low and the first sampled high. For each pair, find the last sampled amplitude without an accepted high and the first with one. Take the tight low and high reference points as a second bracket. Subtract the later ordinary endpoint from the earlier reference endpoint for the smaller width. Reverse the endpoint choices for the larger width. This is an estimate under a single-switch assumption. Individual certified amplitudes cannot prove monotonicity or continuity. The two refused enclosure attempts are included to show why tighter settings were used.

The tighter reference points give low at 742.35379 mV and high at 742.35381 mV. The two diagnostics are each 0.00004 mV from the nearer endpoint and 0.00006 mV from the farther one. The transition itself has not been located more precisely.

The new 10 and 5 fs replays used ngspice 47 with startup files disabled and individual decks from run.py. The card matched the prepared checksum. In refinement.csv, the deck digest covers the emitted ASCII deck, and stop_ps gives the endpoint time or the simulator's reported abort time. Empty voltage fields mark incomplete runs. These replays are separate from the original blind measurements. The original Python version and the minimum version for this package are recorded separately in protocol.json.

## File inventory

The licence identifiers refer to [LICENSE.md](LICENSE.md). All code and prose are original to this experiment. Measurements and hashes describe local runs. All listed file names are relative to this directory.

| File | Origin and content | Licence |
|---|---|---|
| README.md | Plain-language guide rendered by check.py using the saved evidence | CC BY 4.0 |
| MODEL.md | Circuit description from the topology and measured settings, model acquisition and method notes | CC BY 4.0 |
| PROVENANCE.md | This record of selection, processing and rights | CC BY 4.0 |
| LICENSE.md | Original notices and links, with the standard MIT permission text | CC BY 4.0 for notices, MIT for permission text |
| SHA256SUMS | SHA-256 of every other distributed file in filename order | CC BY 4.0 |
| protocol.json | Transcribed frozen draw rules, scoring conventions, input digests, methods and fixture selection | CC BY 4.0 |
| fixtures.csv | Five selected circuit settings and rounded-out bounds derived from fresh interval runs | CC BY 4.0 |
| draw.csv | Original seeded draw, saved before the new simulations | CC BY 4.0 |
| blind.csv | Complete draw joined to all individual and paired decisions and endpoint bounds | CC BY 4.0 |
| enclosures.csv | Inputs, status, first and last recorded points and final radii from local interval runs. Refused rows stop early | CC BY 4.0 |
| endpoints.csv | Original ordinary measurements for the draw and selected cases. Includes starts, endpoints, counts, diagnostics and elapsed seconds | CC BY 4.0 |
| high.csv | Numerical runs at the stimulus corners and endpoint. Printed digits are diagnostic | CC BY 4.0 |
| refinement.csv | Fresh diagnostic runs at 10 and 5 fs with deck hashes, starts, exit codes, stop times and completed endpoints | CC BY 4.0 |
| window.csv | Distinct amplitude and setting combinations in the separate sweep with Q and QB voltages. Blank means incomplete | CC BY 4.0 |
| check.py | Original offline verification, page rendering and optional candidate scoring | MIT |
| run.py | Original card preparation, new model-free circuit statements and optional native trace reader | MIT |
| cell.hpp | Independent balances and derivatives, with a separate device interface | MIT |
| terminals.hpp | Original adapter to an external terminal API. Contains no device equations | MIT |
| fixed.cc | Original charge-based trapezoid and BDF2 solver | MIT |
| high.cc | Original Taylor and Runge–Kutta solver and charge correction | MIT |
| series.hpp | Original truncated power-series arithmetic | MIT |
| wide.hpp | Original double-double arithmetic for this input range | MIT |
