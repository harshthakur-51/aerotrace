# Evidence for the embedded port

Captured on 20 December 2026 from the firmware in [embedded/firmware](../../embedded/firmware), USB console build, with ESP-IDF v5.5.3 and riscv32-esp-elf-gcc 14.2.0 (crosstool-NG esp-14.2.0_20251107) on Windows. No board was connected on that day: the size, symbol and PC comparison files below come from the build and the PC, and the on-board figures come from the logs of the two live flights in November.

| Claim | Value | File | How it was produced |
| --- | --- | --- | --- |
| Flash used by AeroTrace code and tables | 22,122 bytes | [size-components.csv](size-components.csv), row `libmain.a`, column `Flash` | `idf.py size-components --format csv` |
| Static RAM used by AeroTrace | 5,624 bytes | same row, column `.bss` | same |
| Flash per AeroTrace object | 7,098, 5,882, 3,473, 2,994, 2,372 and 303 bytes | [size-files-aerotrace.csv](size-files-aerotrace.csv) | `idf.py size-files --format csv`, then only the rows of the AeroTrace objects kept |
| Whole application | 145,184 bytes of flash, 85,270 bytes of internal RAM | [size.txt](size.txt), [size.csv](size.csv) | `idf.py size` |
| No allocation function is linked into the AeroTrace objects | no `malloc`, `calloc`, `realloc` or `free` | [undefined-symbols.txt](undefined-symbols.txt) | `riscv32-esp-elf-nm --undefined-only` on `libmain.a` |
| Target, optimisation, chip revision, CPU clock, stack size | see file | [build-config.txt](build-config.txt) | Lines copied from the build's generated `sdkconfig` |
| C equals Python on every recorded poll, on the PC | 1,768 of 1,768 polls, 29 recordings | [pc-harness-check.txt](pc-harness-check.txt) | `python -B -m aircraft_debugger.c_port --check` on every `observations.jsonl` under `results/` |
| Tests detect deliberately planted bugs | see the last lines of the file | [deliberate-bug-check.txt](deliberate-bug-check.txt) | `python -B scripts/mutate_embedded_core.py` |
| On-board timing, two-fault flight | fit median 150.5 µs, maximum 3,172 µs, 58 polls | [board-check.json](../board-live-20261116-01/run/board-check.json), [board-replies.jsonl](../board-live-20261116-01/run/board-replies.jsonl) | Saved by `aircraft_debugger.board_live` during the flight on 16 November 2026 |
| On-board timing, five-fault flight | fit median 190 µs, maximum 3,183 µs, 101 polls | [board-check.json](../board-live-20261117-01/run/board-check.json), [board-replies.jsonl](../board-live-20261117-01/run/board-replies.jsonl) | Saved during the flight on 17 November 2026 |
| Board replies equal Python in both live flights | 58 of 58 and 101 of 101 | the two `board-check.json` files | `python -B -m aircraft_debugger.board_live --output <run folder> --check-only` recomputes them |

The seven recordings that `pc-harness-check.txt` lists as not usable are in an older recording format without the airborne profile, which the comparison does not read.

## Not recorded

- The serial port and the chip revision reported by the flashing tool were printed during the November sessions and not saved. The build requires chip revision 3.1 or later, and it ran.
- A replay of the 27 earlier recordings through the board on 16 November was not logged. Its figures are not used.
- Stack use on the board was not measured.

## Reproduce the size figures

```sh
idf.py -C embedded/firmware -B embedded/firmware/build-usbjtag -D SDKCONFIG=build-usbjtag/sdkconfig -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;sdkconfig.defaults.usbjtag" build
idf.py -C embedded/firmware -B embedded/firmware/build-usbjtag -D SDKCONFIG=build-usbjtag/sdkconfig -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;sdkconfig.defaults.usbjtag" size-components
```

The CI job that compiles the firmware prints the same tables for a clean Linux build.
