<div align="right">
  Language:
  🇺🇸
  <a title="Chinese" href="./README.zh-CN.md">🇨🇳</a>
</div>

# FlashKit

A multi-chipset reverse engineering and flashing tool. FlashKit is built on and
based on [MTKClient](https://github.com/bkerler/mtkclient) by Bjoern Kerler; today
it targets MediaTek (MTK) devices, with support for additional chipset families
planned.

Just some tool for exploitation, reading/writing flash and doing crazy stuff. 
For windows, you need to install the stock mtk port and the usbdk driver (see instructions below).
For linux, a patched kernel is only needed when using old kamakiri (see Setup folder) (except for read/write flash).

Once the mtk script is running, boot into brom mode by powering off device, press and hold either
vol up + power or vol down + power and connect the phone. Once detected by the tool,
release the buttons.

## MT6781, MT6789, MT6855, MT6886, MT6895, MT6983, MT8985
- These chipsets use a new protocol called V6 and the bootrom is patched. 
You need to use the --loader option and a proper loader from the Loaders/V6 directory. 
Bootrom won't work, you need to use preloader mode (no hw buttons pressed, just connect). 
On some devices, preloader is deactivated, but you can reactivate it by running "adb reboot edl".

## Credits
- kamakiri [xyzz]
- linecode exploit [chimera]
- heapbait exploit [chimera], creds to [R0rt1z2],[Shomy]
- Chaosmaster
- Geert-Jan Kreileman (GUI, design & fixes)
- Qualcomm EDL protocol ported from [qdl](https://github.com/qualcomm/qdl) (BSD-3-Clause, Linaro Ltd. / Bjorn Andersson)
- All contributors

### Installation

[See linux/macos installation hints](README-INSTALL.md)

[See windows installation hints](README-WINDOWS.md)

[See automated Windows installer](https://github.com/codefl0w/mtkclient-windows-installer)

### Usage
[See usage instructions](README-USAGE.md)

### Qualcomm EDL (experimental)

FlashKit is going multi-chipset. Alongside MediaTek, there is early support for
Qualcomm devices in EDL mode (Sahara + Firehose), driven by `edl.py`, which
auto-detects the connected device by its USB vendor id:

```bash
python edl.py --loader prog_firehose_ddr.elf printgpt --lun 0
python edl.py --loader prog_firehose_ddr.elf r boot boot.img
python edl.py --loader prog_firehose_ddr.elf w boot boot.img
python edl.py --loader prog_firehose_ddr.elf --reset e misc
```

Flashing requires a **signed Firehose programmer (`.mbn`/`.elf`) for your exact
device**, passed with `--loader`; FlashKit cannot bypass secure boot. The
protocol code is a Python port of Qualcomm's [`qdl`](https://github.com/qualcomm/qdl)
(BSD-3-Clause) — see [`flashkit/qualcomm/THIRD_PARTY_NOTICES.md`](flashkit/qualcomm/THIRD_PARTY_NOTICES.md).

### Development
See [ARCHITECTURE.md](ARCHITECTURE.md) for the project layout and how a command
flows through the code.

```bash
pip install -r requirements.txt   # full dev install (runtime + build + lint + tools)
python -m pytest                  # run the test suite (no device needed)
ruff check .                      # lint
```

The offline helpers in `Tools/` need the optional extra:
`pip install -e ".[tools]"` (capstone, keystone-engine, unicorn).

Standalone executables are built with PyInstaller from `mtk_console.spec` (CLI)
and `mtk_standalone.spec` (GUI).

### Use Re LiveDVD (everything ready to go, based on Ubuntu):
User: user, Password:user (based on Ubuntu 22.04 LTS)

[Live DVD V6](https://www.androidfilehost.com/?fid=1109791587270922802)

### I have issues ....... please send logs and full console details !

- Run the mtk tool with --debugmode. Log will be written to log.txt (hopefully)

## Rules / Infos

### Chip details / configs
- Go to config/brom_config.py
- Unknown usb vid/pids for autodetection go to config/usb_ids.py

## Other Stuff 
[Learning resources](learning_resources.md)
