# FlashKit architecture

This document describes how the code is organised and how a command flows
through it. It reflects the current layout; see the [README](README.md) for
installation and usage, and [README-USAGE.md](README-USAGE.md) for the full
command reference.

FlashKit is a desktop tool for MediaTek devices. It talks to a phone over USB
(or serial) while the phone is in BootROM or preloader mode, uploads a Download
Agent (DA), and then reads, writes, or erases flash and runs hardware-crypto
operations. It began as, and stays import-compatible with, MTKClient.

## Top-level layout

```
flashkit/            The installable package (all application code).
  Library/           Core logic: protocol, exploits, hardware, connections.
  config/            Chip tables, USB IDs, and asset-path resolution.
  gui/               PySide6 desktop UI.
  Loader/            Stock MediaTek DA binaries (data).
  payloads/          BootROM/DA exploit payloads (data).
  Windows/           Bundled libusb DLLs (data).
mtkclient/           Compatibility shim: re-exports flashkit.* under the old name.
mtk.py               CLI entry point        -> flashkit.Library.mtk_main.Main
mtk_gui.py           GUI entry point        -> flashkit.gui + Library
stage2.py            Standalone stage-2 USB client (used after `mtk stage`).
mtk_api.py           Minimal scripting example over the DA handler.
mtk_tcpip_server.py  Example: expose register read/write over TCP.
Tools/               Offline, standalone scripts (parsing, emulation). Not
                     imported by the package; run directly.
tests/               Pytest/unittest suite (runs without a device).
```

Data folders (`Loader`, `payloads`, `Windows`, `gui/icons`, `gui/i18n`) ship
inside the wheel. `config/payloads.py` resolves their paths relative to the
package, so the code must not assume a particular working directory.

## Module layers

Dependencies flow in one direction, roughly top to bottom. `Library/gui_utils`
sits beside everything as the shared logging/base-class helper.

```
 Entry points      mtk.py        mtk_gui.py        stage2.py
                      |               |                 |
 Orchestration   Library/mtk_main  gui/ (MainWindow,    |
                  (Main, ArgHandler) DeviceHandler)     |
                      |               |                 |
 Command layer    Library/DA/mtk_da_handler (DaHandler) |
                      |                                 |
 Device facade    Library/mtk_class (Mtk) --------------+
                   /        |            \
 Transport     Library/   Library/      Library/DA/mtk_daloader
   & exploit   Port +     mtk_preloader   (picks a DA backend)
               Connection/ pltools +        |
               (usblib,    Exploit/     legacy | xflash | xmlflash
                seriallib)                     + extensions
                                               |
 Hardware                               Library/Hardware/
                                        (hwcrypto_*, seccfg)
 Config/data   config/ (brom_config, mtk_config, usb_ids, payloads)
```

- **Entry points** parse arguments and build a `MtkConfig`, then hand off.
- **`mtk_main.Main`** is the CLI command dispatcher. `ArgHandler` turns parsed
  arguments into config (including the `override_chip_value` path for
  `--da_addr`, `--wdt`, etc.).
- **`DaHandler`** implements each flash/erase/dump command (`r`, `wo`, `es`, …)
  and the `da` subcommands.
- **`Mtk`** is the device facade: it owns the `Port`, the `Preloader`, the
  exploit tools (`pltools`), and the `DaLoader`.
- **`mtk_daloader`** chooses the protocol backend at runtime — `legacy`,
  `xflash`, or `xmlflash` (V6) — behind one interface. Each backend has an
  `extension` module for higher-level operations (keys, seccfg, RPMB).
- **`Hardware/`** drives the on-chip crypto engines (DXCC, GCPU, SEJ, SSR).
- **`config/`** holds the chip database (`brom_config.py`), per-run state
  (`mtk_config.py`), USB IDs for autodetection, and asset-path helpers.

### The GUI

`mtk_gui.py` does not re-implement the logic. `DeviceHandler` wraps a
`DaHandler` and runs connection/flash work on a worker thread, emitting Qt
signals back to `MainWindow`. The UI layer (`gui/`) never talks to the device
directly — it goes through the same `DaHandler` the CLI uses.

## Request flow (example: `mtk wo boot.img 0x0 0x100000`)

1. `mtk.py` parses arguments. Numeric arguments are validated here
   (`flashkit/Library/utils.py`), so a typo fails before any device I/O.
2. `Main.run` builds `MtkConfig`, connects via `DaHandler.connect`, which brings
   the phone up through BootROM/preloader, runs the needed exploit, and uploads
   the DA.
3. `DaHandler.handle_da_cmds` dispatches `wo` to `da_wo`, which calls
   `mtk_daloader.writeflash`.
4. `mtk_daloader` forwards to the active backend (`xflash`/`xmlflash`/`legacy`),
   which streams the data to the phone.

## Conventions

- **Backward compatibility:** `mtkclient.<X>` is the same module object as
  `flashkit.<X>`. Keep imports working; add new code under `flashkit`.
- **No device in CI:** tests mock the transport. Anything that only works with a
  phone attached must stay out of the default test path.
- **"Unused" code:** many hardware/protocol helpers are intentionally kept as
  reference even when not currently called. Do not delete them on a dead-code
  scan alone.
- **Device data never gets committed:** dumps and identifiers (`.state`,
  `hwparam.json`, `gpt*.bin`, `frp.bin`, `USERDATA/`, `logs/`) are gitignored.

## Tooling

- **Lint:** `ruff check .` locally (config in `pyproject.toml`); CI gates on
  `flake8` (`.flake8`).
- **Tests:** `python -m pytest` (config in `pyproject.toml`).
- **Standalone builds:** `mtk_console.spec` (CLI) and `mtk_standalone.spec`
  (GUI) are PyInstaller specs; they hardcode the data-folder paths above.
