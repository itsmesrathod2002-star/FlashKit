import json
import logging
import os
import tempfile
import threading
import time
import unittest
from types import SimpleNamespace
from unittest import mock

import usb.core

from flashkit.Library.Connection import seriallib, usblib
from flashkit.Library.Connection.devicehandler import (
    ConnectProblem, DeviceDisconnectedError, OperationCancelled, normalize_portconfig)
from flashkit.Library.Connection.seriallib import SerialClass
from flashkit.Library.Connection.usblib import UsbClass
from flashkit.Library.mtk_class import Mtk
from flashkit.config.mtk_config import MtkConfig
from flashkit.config.usb_ids import default_ids


class FakeEndpoint:
    def __init__(self, address, bus):
        self.bEndpointAddress = address
        self.wMaxPacketSize = 512
        self._bus = bus

    def write(self, data, timeout=None):
        return self._bus.on_write(bytes(data))

    def read(self, size, timeout=None):
        return self._bus.on_read()


class FakePhone:
    """Simulated phone which answers the BROM handshake."""

    def __init__(self, vid=0x0E8D, pid=0x0003, address=5, interfaces=((2, False), (10, True)),
                 open_error=None, claim_error=None, answers=True):
        self.idVendor, self.idProduct, self.bus, self.address = vid, pid, 1, address
        self.open_error, self.claim_error, self.answers = open_error, claim_error, answers
        self.rx = []
        self.io_error = None
        self.interfaces = [
            SimpleNamespace(bInterfaceClass=cls, bInterfaceNumber=num,
                            eps=[FakeEndpoint(0x81, self), FakeEndpoint(0x01, self)] if has_eps else [])
            for num, (cls, has_eps) in enumerate(interfaces)]

    def on_write(self, data):
        if self.io_error:
            raise self.io_error
        if self.answers:
            self.rx.append(bytes(~b & 0xFF for b in data))
        return len(data)

    def on_read(self):
        if self.io_error:
            raise self.io_error
        if not self.rx:
            raise usb.core.USBError("Operation timed out", -7, 110)
        return self.rx.pop(0)

    def get_active_configuration(self):
        if self.open_error:
            raise self.open_error
        return SimpleNamespace(bNumInterfaces=len(self.interfaces), interfaces=self.interfaces)

    def set_configuration(self):
        pass

    def is_kernel_driver_active(self, _):
        return False

    def ctrl_transfer(self, **_):
        return b"\x00\x00"


class SimulatedUsb(unittest.TestCase):
    def setUp(self):
        self.bus = []
        self.fallback = {}

        def find(find_all=False, backend=None, idVendor=None, idProduct=None, **_):
            devices = self.fallback.get(backend, self.bus)
            if find_all:
                return iter(list(devices))
            return next((d for d in devices if (d.idVendor, d.idProduct) == (idVendor, idProduct)), None)

        def find_descriptor(desc, custom_match=None, bInterfaceNumber=None):
            if bInterfaceNumber is not None:
                return next((i for i in desc.interfaces if i.bInterfaceNumber == bInterfaceNumber), None)
            return next((e for e in desc.eps if custom_match(e)), None)

        def claim(dev, _):
            if dev.claim_error:
                raise dev.claim_error

        for target, name, func in ((usblib.usb.core, "find", find),
                                   (usblib.usb.util, "find_descriptor", find_descriptor),
                                   (usblib.usb.util, "claim_interface", claim),
                                   (usblib.usb.util, "dispose_resources", lambda dev: None)):
            patcher = mock.patch.object(target, name, func)
            patcher.start()
            self.addCleanup(patcher.stop)

    def usb(self, portconfig=default_ids, fallbacks=()):
        cdc = UsbClass(portconfig=portconfig, devclass=10)
        cdc._fallback_backends = list(fallbacks)
        return cdc

    @staticmethod
    def mtk(**options):
        config = MtkConfig(loglevel=logging.INFO)
        config.cancel_event = threading.Event()
        config.connection_state = mock.Mock()
        serialport = options.pop("serialportname", None)
        for key, value in options.items():
            setattr(config, key, value)
        mtk = Mtk(config=config, loglevel=logging.INFO, serialportname=serialport)
        if isinstance(mtk.port.cdc, UsbClass):
            mtk.port.cdc._fallback_backends = []
        return mtk

    @staticmethod
    def states(mtk):
        return [call.args[0] for call in mtk.config.connection_state.emit.call_args_list]


class DetectionTest(SimulatedUsb):
    def test_all_listed_phones_are_detected(self):
        for vid, pids in default_ids.items():
            self.assertIsInstance(pids, dict)
            for pid in pids:
                self.bus[:] = [FakePhone(vid, pid)]
                is_adapter = vid in (0x0403, 0x1a86, 0x4348, 0x10C4, 0x11CA)
                self.assertEqual(self.usb().connect(), not is_adapter, f"{vid:04x}:{pid:04x}")

    def test_custom_vid_pid(self):
        self.bus[:] = [FakePhone(0x1234, 0x5678)]
        self.assertTrue(self.usb([[0x1234, 0x5678, -1]]).connect())
        self.assertFalse(self.usb().connect())
        mtk = self.mtk(vid=0x0E8D, pid=0x6000)
        self.assertEqual(mtk.port.cdc.portconfig, {0x0E8D: {0x6000: 2}})

    def test_normalize_portconfig(self):
        self.assertEqual(normalize_portconfig([1, 2, 3]), {1: {2: 3}})
        self.assertEqual(normalize_portconfig([[1, 2, 3], [1, 4, -1]]), {1: {2: 3, 4: -1}})
        self.assertEqual(normalize_portconfig(None), {})
        self.assertEqual(normalize_portconfig([None, None, -1]), {None: {None: -1}})

    def test_two_phones_are_refused(self):
        self.bus[:] = [FakePhone(address=1), FakePhone(address=2)]
        cdc = self.usb()
        self.assertFalse(cdc.connect())
        self.assertEqual(cdc.problem, ConnectProblem.MULTIPLE)
        self.bus.pop()
        self.assertTrue(cdc.connect())
        self.assertIsNone(cdc.problem)

    def test_powered_on_phone_is_reported_but_not_dongles(self):
        cdc = self.usb()
        self.bus[:] = [FakePhone(0x0E8D, 0x7961)]  # WiFi/BT chip
        self.assertFalse(cdc.connect())
        self.assertIsNone(cdc.problem)
        self.bus[:] = [FakePhone(0x0E8D, 0x2008)]
        self.assertFalse(cdc.connect())
        self.assertEqual(cdc.problem, ConnectProblem.ANDROID)

    def test_interface_selection(self):
        self.bus[:] = [FakePhone(pid=0x6000)]  # configured interface 2 doesn't exist
        cdc = self.usb()
        self.assertTrue(cdc.connect())
        self.assertEqual(cdc.interface, 1)
        self.bus[:] = [FakePhone(interfaces=((0xFF, True),))]
        self.assertTrue(cdc.connect())
        self.assertEqual(cdc.interface, 0)
        self.bus[:] = [FakePhone(interfaces=((10, False),))]
        self.assertFalse(cdc.connect())
        self.assertEqual(cdc.problem, ConnectProblem.INTERFACE)

    def test_port_in_use(self):
        self.bus[:] = [FakePhone(claim_error=usb.core.USBError("Resource busy", -6, 16))]
        cdc = self.usb()
        self.assertFalse(cdc.connect())
        self.assertFalse(cdc.connected)
        self.assertEqual(cdc.problem, ConnectProblem.BUSY)

    def test_wrong_driver_uses_fallback_on_every_connection_but_scans_with_default(self):
        self.bus[:] = [FakePhone(open_error=NotImplementedError("not supported"))]
        self.fallback = {"empty": [], "usbdk": [FakePhone()]}
        cdc = self.usb(fallbacks=("empty", "usbdk"))
        default_backend = cdc.backend
        for _ in range(3):
            self.assertTrue(cdc.connect())
            self.assertIs(cdc.backend, default_backend)
            self.assertIs(cdc.device, self.fallback["usbdk"][0])
            cdc.close()
        cdc = self.usb()
        self.assertFalse(cdc.connect())
        self.assertEqual(cdc.problem, ConnectProblem.DRIVER)


class DisconnectTest(SimulatedUsb):
    def test_presence_follows_the_same_connection(self):
        phone = FakePhone(address=5)
        self.bus[:] = [phone]
        cdc = self.usb()
        self.assertFalse(cdc.is_present())
        cdc.connect()
        self.assertTrue(cdc.is_present())
        self.bus[:] = [FakePhone(address=6)]  # quickly replugged
        self.assertFalse(cdc.is_present())

    def test_unplug_while_reading_and_writing(self):
        phone = FakePhone()
        self.bus[:] = [phone]
        cdc = self.usb()
        cdc.connect()
        phone.io_error = usb.core.USBError("Input/Output Error", -1, 5)
        self.assertEqual(cdc.usbread(4), b"")  # exploits rely on this
        cdc.raise_on_disconnect = True
        self.assertEqual(cdc.usbread(4), b"")  # still plugged in
        self.bus.clear()
        for action in (lambda: cdc.usbread(4), lambda: cdc.usbwrite(b"1234"), cdc.usbxmlread):
            with self.assertRaises(DeviceDisconnectedError) as ctx:
                action()
            self.assertEqual(ctx.exception.code, 1)  # exit code of the command line tools

    def test_read_timeout_limit_and_cancel(self):
        phone = FakePhone(answers=False)
        phone.on_read = mock.Mock(side_effect=usb.core.USBError("Operation timed out", -7, 110))
        self.bus[:] = [phone]
        cdc = self.usb()
        cdc.connect()
        cdc.max_read_timeouts = 10
        self.assertEqual(cdc.usbread(4), b"")
        self.assertEqual(phone.on_read.call_count, 11)
        cdc.cancel_event = threading.Event()
        cdc.cancel_event.set()
        for action in (lambda: cdc.usbread(4), lambda: cdc.usbwrite(b"1"), cdc.connect):
            self.assertRaises(OperationCancelled, action)


class HandshakeTest(SimulatedUsb):
    def test_phone_plugged_in_before_start(self):
        self.bus[:] = [FakePhone()]
        mtk = self.mtk()
        self.assertTrue(mtk.port.wait_for_device(max_attempts=1, wait=False))
        self.assertTrue(mtk.port.handshake(maxtries=1))

    def test_phone_plugged_in_later(self):
        mtk = self.mtk()
        timer = threading.Timer(0.3, lambda: self.bus.append(FakePhone()))
        timer.start()
        self.assertTrue(mtk.port.handshake(maxtries=50))
        self.assertEqual(self.states(mtk), ["waiting", "detected"])

    def test_no_phone_is_not_a_failed_handshake(self):
        mtk = self.mtk()
        self.assertFalse(mtk.port.handshake(maxtries=2))
        self.assertFalse(mtk.port.handshake_failed)

    def test_silent_phone_gets_advice_once_until_replugged(self):
        self.bus[:] = [FakePhone(answers=False)]
        mtk = self.mtk()
        for _ in range(5):
            self.assertFalse(mtk.port.handshake(maxtries=1))
            self.assertTrue(mtk.port.handshake_failed)
            mtk.port.close()
        self.assertEqual(self.states(mtk), ["detected", "problem"])
        self.bus.clear()
        mtk.port.handshake(maxtries=1)
        self.bus[:] = [FakePhone()]
        self.assertTrue(mtk.port.handshake(maxtries=1))
        self.assertEqual(self.states(mtk), ["detected", "problem", "waiting", "detected"])

    def test_cancel_ends_waiting(self):
        mtk = self.mtk()
        threading.Timer(0.2, mtk.config.cancel_event.set).start()
        started = time.monotonic()
        with tempfile.TemporaryDirectory() as directory:
            self.assertRaises(OperationCancelled, mtk.preloader.init, True, directory)
        self.assertLess(time.monotonic() - started, 2)

    def test_driver_problems_reach_the_gui_log(self):
        self.bus[:] = [FakePhone(open_error=NotImplementedError())]
        gui = mock.Mock()
        mtk = self.mtk(gui=gui)
        for _ in range(4):
            mtk.port.handshake(maxtries=1)
        lines = [c.args[0] for c in gui.emit.call_args_list if "USB driver problem" in c.args[0]]
        self.assertEqual(len(lines), 1)


class SerialTest(SimulatedUsb):
    def test_port_name_is_kept_and_unknown_adapters_are_accepted(self):
        mtk = self.mtk(serialportname="COM9")
        self.assertIsInstance(mtk.port.cdc, SerialClass)
        self.assertEqual(mtk.port.serialportname, "COM9")
        port = SimpleNamespace(device="COM9", vid=0x9999, pid=1)
        with mock.patch.object(seriallib.serial.tools.list_ports, "comports", return_value=[port]) as comports, \
                mock.patch.object(seriallib.serial, "Serial") as serial_port:
            self.assertTrue(mtk.port.cdc.connect())
            self.assertTrue(mtk.port.cdc.is_present())
            comports.return_value = []
            self.assertFalse(mtk.port.cdc.is_present())
            self.assertFalse(mtk.port.cdc.connect())
            self.assertEqual(mtk.port.cdc.problem, ConnectProblem.PORT_MISSING)
            comports.return_value = [port]
            serial_port.side_effect = seriallib.serial.SerialException("Access is denied")
            self.assertFalse(mtk.port.cdc.connect())
            self.assertEqual(mtk.port.cdc.problem, ConnectProblem.BUSY)

    def test_lost_adapter_ends_handshake(self):
        mtk = self.mtk(serialportname="COM9")
        cdc = mtk.port.cdc
        cdc.device, cdc.connected = mock.Mock(), True
        cdc.device.write.side_effect = seriallib.serial.SerialException("gone")
        self.assertFalse(mtk.port.run_serial_handshake())
        self.assertFalse(cdc.connected)


class SavedSessionTest(SimulatedUsb):
    def _resume(self, state, reinit=True):
        self.bus[:] = [FakePhone(address=5)]
        with tempfile.TemporaryDirectory() as directory:
            mtk = self.mtk(hwparam_path=directory)
            mtk.port.cdc.connect()
            path = os.path.join(directory, ".state")
            with open(path, "w") as wf:
                wf.write(state)
            with mock.patch.object(mtk.daloader, "reinit", side_effect=[reinit]) as func:
                result = mtk.daloader.resume_session()
            return result, func.called, os.path.exists(path), mtk

    def test_same_connection_is_resumed(self):
        state = json.dumps({"usb": [0x0E8D, 3, 1, 5]})
        self.assertEqual(self._resume(state)[:3], (True, True, True))

    def test_other_phone_is_not_touched(self):
        result, called, exists, mtk = self._resume(json.dumps({"usb": [0x0E8D, 3, 1, 4], "hwcode": 1}))
        self.assertEqual((result, called, exists), (False, False, False))
        self.assertIsNone(mtk.config.target_config)
        self.assertIsNone(mtk.port.cdc.max_read_timeouts)

    def test_damaged_or_dead_sessions_are_dropped(self):
        self.assertEqual(self._resume("{broken")[:3], (False, False, False))
        self.assertEqual(self._resume("{}", reinit=False)[:3], (False, True, False))
        self.assertEqual(self._resume("{}", reinit=ValueError("x"))[:3], (False, True, False))


if __name__ == "__main__":
    unittest.main()
