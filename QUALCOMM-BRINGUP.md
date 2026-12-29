# Qualcomm EDL — Hardware Bring-Up Checklist

The Qualcomm EDL path (Sahara + Firehose) has been built and tested against
mocks only. This checklist is for the first validation on a **real device**.
Work top to bottom: each stage depends on the one before it. Stop at the first
failure and use the troubleshooting table at the end — a later stage can't pass
if an earlier one didn't.

> ⚠️ **Flashing is destructive.** Writing or erasing the wrong partition can
> brick a device or wipe user data permanently. Do the entire **read-only**
> column first (detect → Sahara → configure → printgpt → read) and only move to
> write/erase on a **sacrificial test device** you can afford to lose. Keep a
> known-good firmware package for that exact model on hand before you erase
> anything.

---

## 0. Prerequisites — gather before you start

- [ ] A **test device** whose firmware you have (so you can recover it), ideally
      one you don't mind bricking.
- [ ] The device's **signed Firehose programmer** — the `prog_firehose_*.mbn` /
      `prog_emmc_firehose_*.mbn` / `.elf` that ships in that model's firmware
      package. **It must match the SoC**; a programmer from another chip will be
      rejected by Sahara or hang. FlashKit does **not** supply this.
- [ ] Know the device's **storage type** (`ufs` or `emmc`) and **sector size**
      (UFS is usually **4096**, eMMC **512**). Guess wrong and reads return
      garbage or the wrong length.
- [ ] A USB cable and port known to be reliable (prefer a rear USB-2 port on a
      desktop; USB-3 hubs are a common source of flakiness).
- [ ] A way to put the device into **EDL mode** (test points / EDL cable /
      `adb reboot edl` / vendor key combo — model-specific).

### Windows driver (do this once)

EDL enumerates as a vendor-specific interface under **VID `0x05C6`**, PID
**`0x9008`** (Firehose). Windows needs the right driver bound to it:

- [ ] Install the **Qualcomm QDLoader HS-USB** driver, **or** bind **WinUSB** to
      the `9008` interface with [Zadig](https://zadig.akeo.ie/).
- [ ] If the device shows up as PID **`0x900E`** instead, it's in **crash-dump**
      mode, not Firehose — see troubleshooting.

---

## 1. EDL mode + detection

- [ ] Put the device in EDL mode and plug it in.
- [ ] Confirm the OS sees **`05C6:9008`**:
  - Windows: Device Manager → *Ports* or *Universal Serial Bus devices* →
    "Qualcomm HS-USB QDLoader 9008".
  - Or run `python edl.py printgpt --loader <prog.mbn>` (next stage) — it fails
    fast with a clear USB error if the port isn't found.
- [ ] **CLI:** detection is by VID. `python edl.py` with **no loader** should
      report that it found a Qualcomm device but needs a programmer.
- [ ] **GUI:** launch `python mtk_gui.py`. With no loader selected it must show
      the **"select a Firehose loader"** hint (`QUALCOMM_NO_LOADER_HINT`),
      **not** a MediaTek waiting screen, and detection must not crash.

## 2. Select the loader

- [ ] **GUI:** *File → "Select Qualcomm EDL loader…"*, pick the `.mbn`/`.elf`.
      Set *File → Qualcomm storage* to `ufs` or `emmc` to match the device.
- [ ] **CLI:** pass `--loader <path>` and `--storage ufs|emmc`
      (`--sectorsize 4096` for UFS).

## 3. Sahara handshake (programmer upload)

This is the first real protocol exchange. On connect, the client does the Sahara
HELLO → image-request → upload-programmer → done sequence.

- [ ] Connecting (GUI) or any CLI command uploads the programmer **without**
      a Sahara error (`no response from device during Sahara`,
      `unexpected HELLO length`, `device reported end-of-image error`).
- [ ] After upload the device re-enumerates / the programmer starts; the next
      stage (Firehose) begins. A hang here almost always means a **wrong or
      unsigned programmer** for this SoC.

## 4. Firehose configure

- [ ] `configure` is ACKed — no `FirehoseError: ... was NAKed`,
      `no response from programmer`, or `unparseable Firehose response`.
- [ ] The negotiated **storage** and **MaxPayloadSize** look sane in the log.
- [ ] If you see `unknown storage type` — your `--storage` value is wrong.

## 5. Read the partition table (read-only — safe)

- [ ] **CLI:** `python edl.py printgpt --loader <prog> --storage ufs --sectorsize 4096`
      lists partitions for **LUN 0**.
- [ ] For UFS, repeat `--lun 1`, `--lun 2`, … Confirm each populated LUN lists
      its partitions and empty LUNs give `no valid GPT on LUN N` (expected, not
      a bug).
- [ ] **GUI:** after connect, the **Read/Write/Erase** lists populate with
      partitions **from every LUN**, each row tagged **`· LUN n`**. Partition
      names and sizes look plausible against the known layout.

## 6. Read a partition (read-only — safe)

Start with something small and non-critical.

- [ ] **CLI:** `python edl.py r modem modem.bin --loader <prog> --storage ufs --sectorsize 4096`
      (pick a small partition name from printgpt, e.g. `modem`, `fsg`, `cdt`).
- [ ] File size == `sectors × sector_size` for that partition (cross-check
      against printgpt).
- [ ] Read a partition that lives on a **non-zero LUN** (e.g. a UFS `modem` on
      LUN 4) **without** passing `--lun` — it must resolve to the correct LUN
      automatically and return the right data (per-partition LUN resolution).
- [ ] **GUI:** select one partition on the **Read** page and run it — the
      **progress bar fills live** and stops at 100%, the file is written, the
      byte count matches.
- [ ] **Verify integrity:** read the *same* partition twice and compare
      (`certutil -hashfile a.bin SHA256` on Windows / `sha256sum`). The two
      dumps must be identical.
- [ ] **GPT dump:** the GUI "dump GPT" option / `gpt` writes `gpt_main0.bin`
      (and per-LUN files); the raw bytes start with the protective MBR / `EFI
      PART` signature at the expected offset.

## 7. Write a partition (DESTRUCTIVE — test device only)

> Do not do this on a device you care about. Have the correct stock image ready.

- [ ] Pick a **safely re-flashable** partition (e.g. a logo/splash, or restore a
      partition from the exact image you just dumped in stage 6).
- [ ] Image size is a **multiple of the sector size** (otherwise Firehose rejects
      it: `data length N is not a multiple of sector size`).
- [ ] **CLI:** `python edl.py w <partition> <image.bin> --loader <prog> --storage ufs --sectorsize 4096`.
- [ ] **GUI:** choose the file on the **Write** page, run it — progress bar
      fills, no `program failed` NAK.
- [ ] **Round-trip proof:** write back the stage-6 dump, then **read it again**
      and confirm the SHA-256 matches the original. This proves write + read are
      both correct and byte-accurate.
- [ ] Confirm the device still boots / the written partition behaves as expected.

## 8. Erase a partition (DESTRUCTIVE — test device only)

- [ ] Pick a partition that is safe to clear (e.g. `misc`, `frp` on a test
      device, or one you can immediately re-flash).
- [ ] **CLI:** `python edl.py e <partition> --loader <prog> --storage ufs --sectorsize 4096`.
- [ ] **GUI:** select it on the **Erase** page and run.
- [ ] Read it back — it should be zeroed / the device treats it as empty.

## 9. Reset

- [ ] `python edl.py reset --loader <prog>` (or `--reset` after a command)
      reboots the device out of EDL into normal boot.

## 10. GUI capability gating (sanity, any device)

With a Qualcomm device connected, confirm the MediaTek-only controls are
correctly **disabled** (they have no EDL equivalent and must not look live):

- [ ] The **Keys** page is **off the nav** (nav button disabled).
- [ ] On Read/Write/Erase pages, the **full-flash user read/write**, **RPMB**,
      and **preloader/boot2** buttons are greyed out with the tooltip
      *"Not available for Qualcomm EDL devices."*
- [ ] **Generate keys / Lock / Unlock / Copy-all-keys** are disabled.
- [ ] Partition **read / write / erase** and **GPT dump** remain enabled.
- [ ] Plug in a **MediaTek** device afterwards (or reconnect) and confirm every
      control is **enabled again** — the gate must only apply to Qualcomm.

---

## Troubleshooting — symptom → likely cause

| Symptom | Likely cause / fix |
|---|---|
| Port `05C6:9008` never appears | Device not in EDL; or Windows driver not bound — install QDLoader or WinUSB (Zadig) on the `9008` interface. |
| Enumerates as `05C6:900E` | Crash-dump mode, not Firehose. Re-enter EDL cleanly; the device may have rejected the previous programmer. |
| `no response from device during Sahara` | Wrong USB driver, bad cable/port, or device left EDL. Re-seat, try a USB-2 port. |
| Sahara starts then hangs / `device reported end-of-image error` | **Wrong or unsigned programmer** for this SoC — the #1 cause. Use the `.mbn`/`.elf` from this exact model's firmware. |
| `FirehoseError: configure was NAKed` / `no response from programmer` | Programmer loaded but rejected the storage/config. Check `--storage` matches the device; try the vendor's own programmer. |
| `unknown storage type` | `--storage` value not one of `ufs`/`emmc`/`nvme`/`spinor`/`nand`/`sata`. |
| `no valid GPT on LUN N` | Expected for empty LUNs on UFS. Only a problem if it happens on **LUN 0**, which means wrong sector size or a non-GPT device. |
| Reads wrong length or garbage | **Wrong `--sectorsize`** (UFS=4096, eMMC=512), or wrong `--storage`. |
| `device did not enter rawmode for read` / `read failed after data` | Programmer/transport issue mid-transfer — retry on a better port; some programmers cap payload size. |
| `data length N is not a multiple of sector size` (write) | Pad/trim the image to a whole number of sectors, or the sector size is wrong. |
| `program failed: ... NAK` | Partition is write-protected, too small for the image, or the programmer forbids writing it. |
| GUI shows MediaTek waiting screen for a `9008` device | Detection didn't classify it as Qualcomm — capture the USB ids and check `flashkit/chipset/registry.py` / `flashkit/qualcomm/usb.py`. |

## What to capture on any failure

Run the CLI with `--debug` and save the full output. Record: device model, SoC,
storage type, the exact programmer filename, the USB VID:PID as the OS showed it,
and which stage above failed. That's enough to diagnose almost any bring-up
problem without the device in hand.
