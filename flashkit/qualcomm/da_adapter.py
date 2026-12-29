"""Adapt a QualcommClient to the GUI's DA-handler interface.

The GUI's read/write/erase panels were written against the MediaTek
``DaHandler``: they call ``da_handler.handle_da_cmds(mtk, cmd, variables)`` and
read ``da_handler.mtk``. This adapter presents that same surface over a
:class:`~flashkit.qualcomm.client.QualcommClient`, so the panels drive a
Qualcomm device without changes.

Supported commands: ``r`` (read partition), ``w`` (write partition), ``e``
(erase partition), ``gpt`` (dump the partition table). Full-flash ``rf``/``wf``
and ``rpmb`` have no Qualcomm equivalent here and report as unsupported.
"""
import os


class _DaConfigStub:
    storage = None  # GUI flash-size helper treats None as "unknown" (0 bytes)


class _DaLoaderStub:
    def __init__(self):
        self.daconfig = _DaConfigStub()

    # These MediaTek-only operations have no EDL equivalent here; the
    # corresponding GUI panels fail cleanly rather than crashing if opened.
    def read_rpmb(self, *a, **k):
        return False

    def write_rpmb(self, *a, **k):
        return False

    def erase_rpmb(self, *a, **k):
        return False

    def keys(self, *a, **k):
        return False

    def seccfg(self, *a, **k):
        return False


class _MtkStub:
    """Minimal stand-in for ``da_handler.mtk`` that the panels read."""

    def __init__(self):
        self.daloader = _DaLoaderStub()


class QualcommDaAdapter:
    def __init__(self, client, sendlog=None, lun=None, progress=None):
        self.client = client
        self.sendlog = sendlog or (lambda *_: None)
        # Called with cumulative bytes done during a read/write, for the UI bar.
        self.progress = progress
        # Default None: the client resolves each partition to its own LUN from
        # the scanned GPT map. A concrete value forces every operation onto it.
        self.lun = lun
        self.mtk = _MtkStub()
        # The panels replace this to intercept the DA handler's normal exit;
        # we call it at the end of a command to mirror that behaviour.
        self.close = lambda: None

    def _lun(self, args):
        value = getattr(args, "lun", None)
        return self.lun if value is None else value

    def handle_da_cmds(self, mtk, cmd, args):
        try:
            if cmd == "r":
                ok = self._read(args)
            elif cmd == "w":
                ok = self._write(args)
            elif cmd == "e":
                ok = self._erase(args)
            elif cmd == "gpt":
                ok = self._gpt(args)
            else:
                self.sendlog("Qualcomm: command %r is not supported yet" % cmd)
                ok = False
        except Exception as err:
            self.sendlog("Qualcomm %s failed: %s" % (cmd, err))
            ok = False
        self.close()
        return ok

    def _read(self, args):
        data = self.client.read_partition(args.partitionname, self._lun(args),
                                          progress=self.progress)
        with open(args.filename, "wb") as fh:
            fh.write(data)
        self.sendlog("Read %s (%d bytes)" % (args.partitionname, len(data)))
        return True

    def _write(self, args):
        with open(args.filename, "rb") as fh:
            data = fh.read()
        self.client.write_partition(args.partitionname, data, self._lun(args),
                                    progress=self.progress)
        self.sendlog("Wrote %s -> %s" % (args.filename, args.partitionname))
        return True

    def _erase(self, args):
        self.client.erase_partition(args.partitionname, self._lun(args))
        self.sendlog("Erased %s" % args.partitionname)
        return True

    def _gpt(self, args):
        lun = self._lun(args)
        if lun is None:
            lun = 0  # a raw GPT dump needs a concrete LUN; default to the first
        data = self.client.read(lun, 0, 34)  # protective MBR + header + entries
        path = os.path.join(args.directory, "gpt_main%d.bin" % lun)
        with open(path, "wb") as fh:
            fh.write(data)
        self.sendlog("Dumped GPT of LUN %d -> %s" % (lun, path))
        return True
