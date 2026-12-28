# Circuit, model and method

dIHlHIb · AI generated this text and the accompanying code and ran the tests. No human review.

## Get the input for an ordinary simulator

Download [45nm_HP.pm at the ngspice-47 tag](https://raw.githubusercontent.com/ngspice/ngspice/ngspice-47/examples/klu/Circuits/technology/45nm_HP.pm). It is the PTM high-performance 45 nm example in [the ngspice 47 source release](https://sourceforge.net/projects/ngspice/files/ng-spice-rework/old-releases/47/), under `examples/klu/Circuits/technology/`. Save the raw text. No model is in this package. Use only a copy you may run locally.

[run.py](run.py) accepts that file or the exact prepared card. It works offline. The source fingerprint ignores blank lines, line endings and trailing whitespace. Strip trailing whitespace from each ASCII line, skip empty lines and append one LF after each retained line. Keep all other spaces and tabs. The prepared fingerprint covers the exact bytes, including CRLF endings.

| SHA-256 input | Digest |
|---|---|
| Normalized public example | `30ff85559065e0d0ce2a360ff9b7afc2d92ba58cf37ac5b29a25f468c75ea71f` |
| Prepared card used for ordinary runs | `42f411f1a4b2ba5871a7a0fa68448073c0c2bdc01a6a69c20e03e3f20e7689c2` |

For both polarities, change the BSIM4 version selector from 4.7.0 to 4.8.0, add `cvchargemod=1`, and set both `rbodymod` and `rgatemod` to zero. Keep `capmod=2` and `rdsmod=0`. The script also restores whitespace to verify byte identity. Its output directory contains your local card. Keep it out of any redistributed copy.

## Build the cell

The five rows of [fixtures.csv](fixtures.csv) specify supply, word-line plateau duration, load per node, access count per side and write amplitude. Read amplitude as volts. Time zero is the DC solution near Q at ground and QB at supply. Use 27 °C. Keep the rail fixed. Each transistor has L = 45 nm, W = 1 µm, drain and source areas of 0.10 and 0.11 µm² and drain and source perimeters of 1.3 and 1.2 µm. Preserve the drain and source order even if the device is conducting in reverse.

| Device | Drain | Gate | Source | Body |
|---|---|---|---|---|
| Left pull-down n | Q | QB | ground | ground |
| Left pull-up p | Q | QB | supply | supply |
| Right pull-down n | QB | Q | ground | ground |
| Right pull-up p | QB | Q | supply | supply |
| Left access n | data | word | Q | ground |
| Right access n | bar | word | QB | ground |

Connect each load from its storage node to ground. Repeat each access device in parallel according to `access_each`. This scales both its current and its charge. The selected five all use one per side. The broad draw also includes two per side.

* Hold the word line at supply through 20 ps. Fall to zero by 30 ps. Stay there through 70 ps. Rise to `wl_V` by 80 ps, hold for `plateau_ps`, then fall to zero in 10 ps.
* Start data at zero and bar at supply. From 40 to 50 ps move data to supply and bar to zero. Keep both steady thereafter.
* Interpolate all ramps linearly. End at 170 ps. Preserve the input digits and use the actual endpoint. Read Q and QB in volts. A node exactly at half supply or two nodes on the same side leave the bit undecided. This fails a scored case. The two diagnostic cases are reported without a pass or fail.

The generator writes a new SPICE description from these numbers. `D` uses a 1 ps print request with default integration options. `T100`, `T50`, `T25`, `T10`, `T5` select trapezoid and `G50` selects Gear. The suffix is both the requested print step and the maximum step in femtoseconds. These tight runs use reltol 1e-6, abstol 1e-14, vntol 1e-9, chgtol 1e-18 and gmin 1e-15. Some settings stop early. Treat these as missing. A simulator can take smaller internal steps. For a different simulator translate options and output syntax, and record any differences.

For a separate replay of the diagnostic cases, generate the decks with `--mode T10` or `--mode T5` in a fresh output directory per setting. Omit `--ngspice` to run individual cases even when another case aborts. From each output directory, run these commands separately.

```sh
ngspice -n -b -r wlow.raw wlow.cir
ngspice -n -b -r whigh.raw whigh.cir
```

Compare the final recorded voltages or early stop time with [refinement.csv](refinement.csv). A partial trace supplies no endpoint bit.

## What sets the bit

For either node, add the currents into its two inverter drains, the opposite inverter's gates and its access source. The source contribution is minus the sum of drain, gate and body contributions. Repeat for terminal charges and add the load times node voltage. At each node the current sum plus the time derivative of the charge sum is zero. [cell.hpp](cell.hpp) implements these balances and differentiates them with respect to both states and the changing inputs. The exported circuit has no added shunt.

An interval enclosure program first isolated a local DC solution. It advanced an approximate path in short segments, bounded the residual of the charge equations over each segment and propagated a region containing the possible voltages. It checked device branches and reduced or rejected steps when a bound failed. The final centers and radii for both probes are in [enclosures.csv](enclosures.csv). A complete result covers the specified equations from that DC point for locally bounded voltages, continuous or with constant-charge jumps of at most 10⁻¹⁵ V. Other starting branches and larger jumps are outside the claim.

Only a complete interval ending at 170 ps can set a bit. For the tables, expand each printed radius by multiplying by 1.001 and adding 10⁻¹⁵ V for recording precision. Require both entire intervals on opposite sides of half supply. A refusal carries no bit, even if the last voltage seems decisive. The two refused runs in the separate sweep were repeated at tighter tolerance. The program, its device translation and its interval arithmetic have not undergone independent verification. The package omits the enclosure generator. The saved check starts with the reported intervals and tests the bit decisions. It does not establish containment of the trajectories.

## Independent numerical work

The circuit assembly was written before reading the comparison evaluator. It shares terminal functions with the reference workflow. In the earlier assembly test, all 10,000 random states and input slopes passed the recorded tolerances. The maximum discrepancy in the full current balance was 8.7 × 10⁻¹⁹ A. Those are historical measurements. The raw state comparisons are outside this package.

[fixed.cc](fixed.cc) applies implicit trapezoid (X) or second-order backward differentiation (B) to stored charge, using Newton iteration. Each straight input segment has evenly spaced steps at or below the given maximum. B restarts with trapezoid at corners. These runs test the exported functions directly.

[high.cc](high.cc) uses double-double arithmetic. The Taylor method solves the charge balance one series coefficient at a time, through order six. The Runge–Kutta method uses four stages on voltage, including drive slopes, with a second integration of charge. Both compare predicted and integrated charge, halve steps locally and correct endpoint voltages. After 25 subdivisions the correction can exceed its target. Check the peak column. Numerical agreement does not prove an enclosure. The two methods share device functions, arithmetic and the charge correction.

## Device code needed only to rebuild the numerical comparison

The exported device functions were generated locally from the BSIM4 Verilog-A and are not published. The example card cannot recreate them on its own. These SHA-256 values identify the frozen build at 300.15 K. Readers who already hold authorized copies can check them. Everyone can run the ordinary decks and the saved audit without these headers.

| External dependency | SHA-256 |
|---|---|
| `b4n.h` | `8f4a09d0a4e18a780597e3b2623f416eb33778495b58db0dbb907828fec9c0ab` |
| `b4p.h` | `c28943999a393b14884fd023b6ac7c1c986737e2b540ddbf107f824e97350648` |
| `va_rt.h` | `8d0623a23dfd5c47d77419610c1a5d57a0e7d6f8cb033c4445fe75141eadd453` |

From this directory, with `HEADERS` pointing at the files, build with a C++17 compiler. The first invocation below uses supply in volts, hold in ps, load in farads, access count, write amplitude in volts and step in fs. Negative steps select B. The other invocations use amplitude, T or R, maximum step in fs and correction target in volts. Extra arguments for case 13 are supply, load, count and the absolute start and end of the falling edge in seconds.

```sh
c++ -std=c++17 -O2 -ffp-contract=off -I "$HEADERS" fixed.cc -o ../fixed
c++ -std=c++17 -O2 -ffp-contract=off -I "$HEADERS" high.cc -o ../high
../fixed 1 10 2e-16 1 0.74235 -50
../high 0.74235375 T 25 1e-14
../high 0.742346 R 25 1e-14 1.000001 2.00001e-16 1 9.0000461e-11 1.00000461e-10
```

An alternative for developers is to supply your own header with `-DSRAM_DEVICE_HEADER='"adapter.hpp"'`. It replaces [terminals.hpp](terminals.hpp) inside the circuit namespace. Define a default-constructible `template<class R> struct DeviceModel` with the following member.

```cpp
template<class T>
Terminals<T> device(bool p_channel, T vds, T vgs, T vbs) const;
```

Return currents in A and charges in C into drain, gate and body in that order. Use the scalar type T throughout so that derivatives and series propagate. Different models can move the boundary. A disagreement warrants checking that the same equations were used before drawing conclusions about integration.
