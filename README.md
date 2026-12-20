# AeroTrace

[![tests](https://github.com/harshthakur-51/aerotrace/actions/workflows/tests.yml/badge.svg)](https://github.com/harshthakur-51/aerotrace/actions/workflows/tests.yml)

**An evidence-driven debugger for cross-system failures in an Airbus A320 simulation.**

**Problem.** When several aircraft systems fail at once, the warnings show *effects*,
not *causes*. On Qantas Flight 32 an engine failure damaged hydraulic and electrical
systems, and the crew had to work out which warnings shared one origin.
[ATSB report AO-2010-089](https://www.atsb.gov.au/sites/default/files/media/4173625/ao-2010-089_final.pdf)

**Approach.** AeroTrace reads live or recorded telemetry from the FlightGear A320
simulator. It checks every combination of five modelled fault mechanisms against a
dependency graph of the electrical, hydraulic and propulsion systems. A combination
survives if none of its predicted effects contradicts the observations. Fault onset
timing further narrows which histories are possible. When the signals cannot tell two
explanations apart, AeroTrace keeps both and names the measurement that would separate them.

**Result.** In prospective tests on fresh simulator flights, the surviving explanations
matched the predeclared expected sets in all 6 planned episodes. A recorded Engine 2
failure is traced to one shared cause rather than separate generator and pump faults.
Detecting a hidden *physical* common cause (such as debris damage) from timing alone
does not work yet; see [Limitations](#limitations).

**Embedded port.** The same diagnosis also runs in C99, with no dynamic memory
allocation, on an ESP32-P4 microcontroller. Fed live FlightGear telemetry, the board
gave the same result as the Python version on every poll of two flights, one of them
with five staged faults. [Embedded port](#embedded-port-esp32-p4)

**Scope.** Five fault mechanism classes, one simulated aircraft (FlightGear A320-family,
pinned revision 20376), steady airborne flight at about 6,100 to 10,200 ft and 230 to
250 kt. Simulator data only; nothing here is validated against a real aircraft.

[Embedded port (ESP32-P4)](#embedded-port-esp32-p4) · [v1.3 results](results/v1.3-investigation-20261107-01/REPORT.md) · [Architecture](docs/ARCHITECTURE.md) · [Reproduce the results](docs/REPRODUCING.md) · [Connect FlightGear](docs/LIVE-SIMULATOR.md)

## How it works

| Step | What happens | Code |
| --- | --- | --- |
| 1. Observe | Poll simulator properties (generator voltage, bus voltage, hydraulic pressure and quantity, engine core speed, fuel flow, pump outputs). Each reading keeps its own timestamp and validity flag. | [flightgear.py](aircraft_debugger/flightgear.py), [airborne_profile.py](aircraft_debugger/airborne_profile.py) |
| 2. Extract facts | Compare each channel with its reference period. Mark each effect as observed, absent or unknown, and bracket its onset time. Missing data stays unknown and is never treated as healthy. | [diagnostic_features.py](aircraft_debugger/diagnostic_features.py) |
| 3. Test explanations | The five mechanisms give 2^5 = 32 possible fault sets. Each set predicts required and conditional effects through the dependency graph. A set is excluded when an observed fact contradicts a required prediction. | [hypotheses.py](aircraft_debugger/hypotheses.py) |
| 4. Test timing | For the surviving sets, enumerate the possible fault onset orders (1,081 histories over all 31 non-empty sets, counting simultaneous onsets) and keep those consistent with the observed onset brackets. | [sequence_reasoning.py](aircraft_debugger/sequence_reasoning.py) |
| 5. Investigate | Answer "what if this cause is excluded?", flag faults that could be masked by another failure, and rank the measurement that would best split the remaining explanations. | [investigation.py](aircraft_debugger/investigation.py) |

The five mechanism classes are Generator 2 source loss, Blue hydraulic fluid inventory
loss, Blue pressure-supply loss, Engine 2 power loss and local Yellow engine-driven pump
loss. Engine 2 power loss predicts both generator and Yellow pump output loss, so a
single engine failure and two separate local failures are different explanations of the
same symptoms. Engine core speed and fuel flow tell them apart.

Each candidate shows **model checks matched**, for example `7/7 checks`. This is the
fraction of the candidate's predictions that the observations confirm. It is a measure
of evidence coverage, **not** the probability that the candidate is the cause. Two
competing explanations can both reach 7/7.

## Run the recorded demo

From the repository root, with **Python 3.11 or later** and no extra packages:

```sh
python -B -m aircraft_debugger.sim_panel --replay results/pressure-pair-20261106-01/pair/observations.jsonl --model v2 --port 8769
```

Open [the local evidence inspector](http://127.0.0.1:8769). Move from sample **17**
through **22** to watch the candidate set change as hydraulic evidence arrives. Expand
both compatible explanations, then advance to the end to compare recovered readings
with the incident history.

To investigate the Engine 2 cascade instead:

```sh
python -B -m aircraft_debugger.sim_panel --investigate --replay results/engine-drive-20261106-01/engine-auto/observations.jsonl --port 8769
```

Advance to the last sample. The inspector shows which observations support the shared
Engine 2 power-loss path, which local failures could be masked, and the conflicts that
appear when Engine 2 power loss is excluded. Add `--pilot` for the concise view. This
capture starts airborne, so the pilot view has no ground-power clock origin and shows
`--:--:--` timestamps.

To write an inspectable diagnosis report:

```sh
python -B -m aircraft_debugger.diagnosis --observations results/pressure-pair-20261106-01/pair/observations.jsonl --model v2 --mode temporal --output work/paired-replay
```

Run the test suite:

```sh
python -B -m unittest discover -s tests -v
```

## Embedded port (ESP32-P4)

Steps 2 to 4 of the table above are ported to portable C99 and run on an ESP32-P4 microcontroller: fact extraction, the test of all 32 mechanism sets and the timing test of their onset histories. Fed live FlightGear telemetry, the board gave the same result as the Python version on every poll of two flights. In the second flight all five modelled faults were added one after another.

Every figure in this section comes from a file in this repository, linked where it is used. [Evidence index](results/embedded-port-20261220-01/README.md) · [Two-fault live run](results/board-live-20261116-01/RESULT.md) · [Five-fault live run](results/board-live-20261117-01/RESULT.md)

### What was ported and what was left out

| Part | Code | State |
| --- | --- | --- |
| Fact extraction (step 2) | [aerotrace_extract.c](embedded/core/aerotrace_extract.c) | Ported. Runs on the board. |
| Mechanism sets and onset histories (steps 3 and 4) | [aerotrace_core.c](embedded/core/aerotrace_core.c) | Ported. Runs on the board. |
| Model tables and detector thresholds | [aerotrace_model.c](embedded/core/aerotrace_model.c) | Generated from the Python model. A test fails when the two differ. |
| Text link between the PC and the board | [at_text_link.c](embedded/link/at_text_link.c) | Written for the port. The firmware and the PC test harness share it. |
| Diagnosis screen, 128 x 64 pixels | [at_screen.c](embedded/display/at_screen.c) | Drawn on the board and read back over the link. No display driver. |
| Firmware | [embedded/firmware](embedded/firmware) | ESP-IDF project for the ESP32-P4. |
| Observe (step 1) | | Left on the PC. The board has no connection of its own to the simulator. |
| Investigate (step 5) | | Not ported. Python only. |
| Closing an incident after the readings recover | | Not ported. The board keeps showing the incident's explanation. |

### No dynamic memory allocation

The C sources never call `malloc`, `calloc`, `realloc` or `free` and use no variable-length arrays. The extractor state, one poll, the evidence frame, the response bounds, the result and the screen buffer are fields of one static structure, [`at_text_link_t`](embedded/link/at_text_link.h). Its size is fixed when the firmware is compiled and does not depend on the length of the flight.

Three checks support this:

- The undefined symbols of the compiled AeroTrace objects name no allocation function. [undefined-symbols.txt](results/embedded-port-20261220-01/undefined-symbols.txt)
- [A test](tests/test_embedded_sources.py) scans every embedded source file for allocation calls on each CI run.
- The firmware component is compiled with `-Werror=vla` and the PC harness with `-Wvla -Werror`, so a variable-length array does not build.

This covers AeroTrace's own code. ESP-IDF allocates memory when it starts and when the firmware installs the USB driver, and the C library's `stdio`, which only the text link uses, may allocate internally. The core and the screen code include neither `stdio.h` nor `stdlib.h`.

### Build and flash

| | |
| --- | --- |
| Framework | ESP-IDF v5.5.3 |
| Compiler | riscv32-esp-elf-gcc 14.2.0 (crosstool-NG esp-14.2.0_20251107) |
| Target | `esp32p4`, ESP-IDF's default debug optimisation level (`-Og`) |
| Board | Waveshare ESP32-P4-WIFI6-DEV-KIT, one USB-C cable from the PC to the chip's USB Serial/JTAG port |

```sh
idf.py -C embedded/firmware -B embedded/firmware/build-usbjtag -D SDKCONFIG=build-usbjtag/sdkconfig -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;sdkconfig.defaults.usbjtag" build
idf.py -C embedded/firmware -B embedded/firmware/build-usbjtag -D SDKCONFIG=build-usbjtag/sdkconfig -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;sdkconfig.defaults.usbjtag" -p COM3 flash
```

Replace `COM3` with the board's serial port. This build puts the text link on the USB Serial/JTAG port and needs chip revision 3.1 or later, the ESP-IDF default. It is the build that ran on the board. [Build settings](results/embedded-port-20261220-01/build-config.txt)

Two other variants exist. `idf.py -C embedded/firmware build` puts the link on the console UART. Adding `sdkconfig.defaults.rev1` in place of `sdkconfig.defaults.usbjtag` targets chip revisions below 3.0. [CI](.github/workflows/tests.yml) compiles all three on every pull request; these two have not run on a board.

### Flash and RAM

Measured on 20 December 2026 with `idf.py size`, `idf.py size-components` and `idf.py size-files` on the USB console build.

| AeroTrace object | Flash, bytes |
| --- | ---: |
| Model tables | 7,098 |
| Fact extraction | 5,882 |
| Text link | 3,473 |
| Fit of mechanism sets and onset histories | 2,994 |
| Screen | 2,372 |
| Firmware entry point | 303 |
| **All AeroTrace code and tables** | **22,122** |

AeroTrace's static RAM is **5,624 bytes**, all of it the one static structure. [Per-object sizes](results/embedded-port-20261220-01/size-files-aerotrace.csv) · [Per-library sizes](results/embedded-port-20261220-01/size-components.csv)

The whole application, including ESP-IDF, FreeRTOS and the C library, uses 145,184 bytes of flash for code and constants and 85,270 bytes (13.01%) of the chip's internal RAM. [Size summary](results/embedded-port-20261220-01/size.txt)

The 22,122 bytes do not include the 64-bit floating-point routines that the core calls, such as `__subdf3`. No compiler-library archive appears in the per-library table, so their flash cost in this build is not established here. Stack use was not measured; the firmware's main task has an 8,192-byte stack.

### Checked against Python

```sh
python -B -m aircraft_debugger.c_port --write-model
python -B -m aircraft_debugger.c_port --check results/timed-pair-20261106-01/observations.jsonl --response-bounds configs/sequence-pair-response-bounds.json
```

The first command regenerates the C model tables from the Python model. The second compiles a PC harness with gcc, clang or MSVC and, after every telemetry poll, compares the evidence frame and the fit computed in C with those computed in Python. All 1,768 polls of the 29 airborne recordings in this repository are identical. [Comparison output](results/embedded-port-20261220-01/pc-harness-check.txt)

The test suite repeats the comparison on ten recordings, on 2,400 generated polls with clock resets, dropped polls and stale or invalid readings, on 247 scripted polls for detector edge cases and on 7,220 synthetic evidence frames. Of 159 deliberate bugs planted in the C code, including the screen code, the tests detect 151. The other eight cannot change the output, for reasons the output lists. [Bug-planting script](scripts/mutate_embedded_core.py) · [Its output](results/embedded-port-20261220-01/deliberate-bug-check.txt)

### Timing on the board

After each poll the firmware reports two durations, read from ESP-IDF's microsecond timer (`esp_timer_get_time`). Extraction covers updating the detectors with one poll and building the evidence frame. The fit covers testing the 32 mechanism sets and the 1,082 onset histories against that frame. The figures below are from the two live flights; every poll's values are in the linked logs.

| Live flight | Polls | Fact extraction: median, 95th percentile, maximum | Fit: median, 95th percentile, maximum |
| --- | ---: | --- | --- |
| 16 November, two faults | 58 | 46 µs, 57 µs, 352 µs | 150.5 µs, 162 µs, 3,172 µs |
| 17 November, five staged faults | 101 | 45 µs, 50 µs, 353 µs | 190 µs, 2,822 µs, 3,183 µs |

[Summary](results/board-live-20261116-01/run/board-check.json) and [per-poll log](results/board-live-20261116-01/run/board-replies.jsonl) of the first flight · [Summary](results/board-live-20261117-01/run/board-check.json) and [per-poll log](results/board-live-20261117-01/run/board-replies.jsonl) of the second

The fit is slowest when many mechanism sets survive the dependency check, because each survivor has its onset histories tested for timing. The core's 64-bit arithmetic runs in software: the compiled objects call the compiler's routines for it. The build's CPU clock setting is 400 MHz. A round trip from the PC, including the text reply and the screen read-back, had a median of 93 ms in the first flight and 90 ms in the second; the text reply dominates it.

`python -B -m aircraft_debugger.device_check --port COM3 --check <recordings> --log <file>` replays recordings through a board and saves one line per poll. A replay of the earlier recordings on 16 November was not logged, so it is not used as evidence here.

### Hardware-in-the-loop with FlightGear

```mermaid
flowchart LR
    FG["FlightGear A320<br/>on the PC"] -- "property server,<br/>HTTP on 127.0.0.1:8088" --> EC["Experiment controller<br/>airborne_experiment.py"]
    EC -- "sets and clears<br/>failure inputs" --> FG
    EC -- "public observations only,<br/>about one poll per second" --> BL["board_live.py"]
    BL -- "text link over USB:<br/>one poll" --> P4["ESP32-P4<br/>extract, fit, draw"]
    P4 -- "result, timing,<br/>screen image" --> BL
    BL --> LOG["board-replies.jsonl,<br/>compared with Python"]
```

The simulator and the board are connected only through the PC. The [experiment controller](aircraft_debugger/airborne_experiment.py) polls the simulator's property server, checks that the aircraft is in stable flight, sets the failure inputs and records each poll. [board_live.py](aircraft_debugger/board_live.py) sends every recorded poll to the board as text lines over the USB cable and saves the board's reply, its two timings and its screen image. The board receives sensor readings only. It never receives a fault command or a failure flag, and nothing it computes goes back to the simulator. After the flight the saved replies are compared with the Python fit of the same recording.

The only wiring is the USB-C cable, which also powers the board.

```sh
python -B -m aircraft_debugger.board_live --output work/board-live --board-port COM3 --schedule configs/board-live-five-mechanisms.json --ptu auto --config results/pressure-v2-protocol-20261106-01/qualification-B.json --recovery-seconds 10 --maximum-postfault-local-seconds 180
```

| Live flight | Failure inputs | Polls | Board replies identical to Python |
| --- | --- | ---: | ---: |
| [16 November 2026](results/board-live-20261116-01/RESULT.md) | Generator 2 and the Yellow engine-driven pump, together | 58 | 58 |
| [17 November 2026](results/board-live-20261117-01/RESULT.md) | All five, one at a time (below) | 101 | 101 |

![The board's screen after five staged faults: one cause, all five mechanisms](docs/figures/embedded-screen-live-five.png)

**The five staged faults.** The expected outcome was stated before the faults were injected. [Declared test](results/board-live-20261117-01/PROTOCOL.md) · [Schedule](configs/board-live-five-mechanisms.json)

| Step | Failure input added | Added at poll | Board's explanation afterwards | From poll |
| ---: | --- | ---: | --- | ---: |
| 1 | Generator 2 | 18 | Generator 2 source path | 19 |
| 2 | Blue electric pump | 28 | plus Blue pressure supply | 32 |
| 3 | Yellow engine-driven pump | 40 | plus Yellow engine-driven pump | 40 |
| 4 | Blue hydraulic leak | 52 | plus Blue fluid loss | 54 |
| 5 | Engine 2 fuel cutoff | 69 | plus Engine 2 power loss: all five mechanisms, the only fit | 73 |

The Blue pressure effect took four polls to appear because pressure decayed slowly after the pump input. At poll 53 the board listed two unconfirmed candidates for one poll. At polls 71 and 72 nothing fitted, because Engine 2 fuel flow had fallen below its threshold and core speed had not yet; Python gave the same answer on those polls. The order of the faults was chosen so that each left separate evidence.

The saved replies carry the board's own microsecond timings for every poll. The two runs above did not save the name of the serial port they used; later runs write it to `board-link.json`.

### Screen

![Screen for the Engine 2 drive-loss recording: one cause, ENG2](docs/figures/embedded-screen-engine.png) ![Screen for the staggered generator and Blue pump recording: two unconfirmed causes](docs/figures/embedded-screen-pair.png)

[at_screen.c](embedded/display/at_screen.c) draws the diagnosis for a 128 x 64 monochrome display. The images above are its output for two recorded flights. The top bar gives the overall state. Below it are the smallest mechanism sets that fit, then the number of compatible (C) and unconfirmed (U) onset histories. The bottom two rows show the eight effects in fixed positions: a boxed label is an observed effect, and "?" marks an effect that was not read or an explanation that is still unconfirmed. In the right image the engine and Yellow channels were not recorded, so both explanations stay unconfirmed.

```sh
python -B -m aircraft_debugger.screen --observations results/engine-drive-20261106-01/engine-auto/observations.jsonl --output work/screen.png
```

![Screen during a two-poll gap: CHECKING, with the previous four mechanisms marked "?"](docs/figures/embedded-screen-checking.png)

Effects of one mechanism can cross their thresholds a poll or two apart, and until the last one arrives no modelled cause fits. In a telemetry stream the screen then keeps the previous mechanism sets for up to 3 simulator seconds, each marked "?", under the state CHECKING. After that it shows NO FIT. The fit and the link's reply are not changed by this. The 3 seconds are a display choice of this project with no external validation; they equal the longest observation gap the fact extraction bridges.

The command renders a recording's last poll through the C code and the PC harness. The tests compare every pixel with a Python reference of the layout on about 4,000 screens. The frame buffer uses the SSD1306 page layout and the firmware reports it over the text link, but the code that sends it to a display over I2C is not written, so nothing has been shown on a real panel.

### Limitations of the port

- **The PC is part of the loop, and the loop is open.** The PC polls the simulator and relays
  each poll to the board over USB at about one poll per second. The board reads no sensor or
  aircraft data bus itself, and its diagnosis does not feed back into the simulator. The
  tests show the target hardware computing on live simulator data, not a closed control loop.
- **One board, one build, two live flights.** A single ESP32-P4 board ran the USB console
  build on 159 live polls in one operating condition. The UART console build and the build
  for chip revisions below 3.0 are only compiled.
- **Timing is observed, not bounded.** The slowest fit seen was 3.2 ms. No worst-case
  execution time was derived, and stack use was not measured.
- **Agreement with Python is not validation of the model.** Identical replies show that the
  C code reproduces the Python implementation. The limits of the model itself, listed
  under [Limitations](#limitations), apply unchanged.
- **Parts are missing.** The investigation step and incident closing are not ported. The
  screen has never been shown on a real display, because no display driver is written.
- **The five-fault order was chosen.** Each fault was added so that it left separate
  evidence. Other orders can leave several explanations standing.

## What the experiments showed

![Generator 2 output and Blue hydraulic pressure fall while bus voltage and indicated quantity are retained](docs/figures/pressure-pair-observed.png)

In this recorded airborne run, Generator 2 output dropped to zero while the monitored
buses stayed near **115 V**, because another source picked up the load. Blue hydraulic
pressure fell from **3,000 psi** to zero while the reservoir indication stayed at
**8 raw model units**, which points to a pressure-supply fault rather than fluid loss. Both
"two independent faults" and "one shared event" fit these observations, and AeroTrace
reports both. [Recording, diagnosis and operator evidence](results/pressure-pair-20261106-01/RESULT.md)

| Check | Result |
| --- | --- |
| **Prospective evaluation** | All **6** planned episodes matched their sealed expected candidate sets across **2** fresh simulator flights (276 complete polls). The expected sets were fixed before each flight. |
| **Live vs. replay** | Live and offline results agreed on candidate sets, evidence and observed impact for all six episodes. |
| **Engine 2 drive-loss study** | All **4** planned contrasts matched. Fuel flow and core speed separated an engine loss from separate generator and pump failures. |
| **Timed study** | A staggered generator-then-pump intervention ruled out a shared trigger within the declared response limits. Near-simultaneous effects left both explanations open. |
| **Five-fault sequence study** | 1,081 onset histories across all mechanism sets. The expected history was retained in every synthetic case. |
| **v1.3 investigation** | All 444 counterfactual answers agreed with the executable model. The true mechanism set was retained in 10 of 12 cases; the 2 misses are an inconsistent test fixture and a deliberately unmodelled fault. |
| **Update cost** | 95th-percentile live update of **80 ms** over a 1,200-poll session (was 490 ms before context reuse). |
| **Software** | **265** automated tests, run by CI on Linux and Windows with Python 3.11 and 3.13. |

[Engine drive results](results/engine-drive-20261106-01/REPORT.md) · [Prospective evaluation](results/pressure-v2-prospective-20261106-01/REPORT.md) · [Timed fault study](docs/TEMPORAL-STUDY.md) · [Five-fault sequences](docs/FAULT-SEQUENCE-STUDY.md) · [Quantity stress test](results/quantity-indication-stress-20261106-01/README.md) · [Load measurements](results/pressure-v2-load-optimized-20261106-01/REPORT.md) · [Release review](results/v1.3-release-review-20261107-01/REPORT.md) · [Initial validation report (PDF)](output/pdf/AeroTrace-Engineering-Report.pdf)

## Limitations

- **Hidden common causes are not yet detected reliably.** The common-origin screen
  groups effects whose onsets fall within a 3-simulator-second window. In the
  v1.3 comparison it raised a possible shared origin on both independent control
  cases whose faults began close together (2 of 6 independent controls overall).
  Timing alone cannot separate one physical event from coincident independent faults,
  and the telemetry has no channel that observes physical damage.
  [Details](results/v1.3-investigation-20261107-01/REPORT.md)
- **Small, hand-built model.** Five mechanism classes and their dependency graph were
  written by the developer from the simulator's source files. The model has no failure
  probabilities, so it cannot rank equally compatible explanations.
- **Agreement with expected sets is not accuracy on real aircraft.** The expected sets
  come from the same model and the same developer. The evaluation checks that the
  software does what it was specified to do under the tested simulator conditions.
- **Narrow operating envelope.** Steady level flight in one simulated aircraft. Climb,
  descent, approach and other aircraft are untested.

## Related work

AeroTrace is a small instance of **consistency-based (model-based) diagnosis**: a
system model predicts behaviour, and a diagnosis is a set of faulty components that
makes the predictions consistent with the observations.

- R. Reiter, "A theory of diagnosis from first principles," *Artificial Intelligence*, 32(1), 57–95, 1987.
- J. de Kleer and B. C. Williams, "Diagnosing multiple faults," *Artificial Intelligence*, 32(1), 97–130, 1987.
- R. Isermann, *Fault-Diagnosis Systems: An Introduction from Fault Detection to Fault Tolerance*, Springer, 2006.

Unlike probabilistic approaches such as Bayesian networks, AeroTrace does not assign
prior failure rates; it keeps every consistent explanation. A comparison against a
probabilistic baseline is a natural next step.

## Project map

| Path | Contents |
| --- | --- |
| [aircraft_debugger/](aircraft_debugger/) | Telemetry validation, evidence extraction, causal models, live and replay panels |
| [embedded/](embedded/) | Portable C99 core, generated model tables, text link, PC comparison harness and ESP32-P4 firmware |
| [configs/](configs/) | Aircraft setup, fault mappings, qualification rules and pinned simulator assets |
| [results/](results/) | Observation streams, expected profiles, saved diagnoses and experiment provenance |
| [tests/](tests/) | Automated checks and regressions using recorded observations |
| [docs/](docs/) | Engineering report, architecture, reproduction and simulator setup |

## License

Original AeroTrace work is licensed under the [MIT License](LICENSE).
Copyright 2026 Harsh Thakur.

Archived FlightGear A320-family model source keeps its GNU General Public License
version 2 terms. See [third-party notices](THIRD_PARTY_NOTICES.md) for the covered
files, original copyright statements and license text.
