#!/usr/bin/python3
# -*- coding: utf-8 -*-
# (c) B.Kerler 2018-2026 GPLv3 License
import os
import sys
import logging
import time
import threading
from binascii import hexlify
from struct import pack
from flashkit.Library.gui_utils import LogBase, logsetup
from flashkit.Library.Connection.devicehandler import ConnectProblem
from flashkit.Library.Connection.usblib import UsbClass
from flashkit.Library.Connection.seriallib import SerialClass


def _gui_logger(emit):
    """Forward messages to the GUI log, without flooding it with repeated lines."""
    last = [None, 0.0]

    def log(message):
        message = str(message)
        now = time.monotonic()
        if message == last[0] and now - last[1] < 10:
            return
        last[0], last[1] = message, now
        emit(message)

    return log


class Port(metaclass=LogBase):
    # Failed handshakes in a row before the user is asked to reset the phone
    NO_ANSWER_LIMIT = 3
    HINT_AFTER = 2  # seconds

    class DeviceClass:
        vid = 0
        pid = 0

        def __init__(self, vid, pid):
            self.vid = vid
            self.pid = pid

    def __init__(self, mtk, portconfig, serialportname: str = None, loglevel=logging.INFO):
        self.__logger, self.info, self.debug, self.warning, self.error = logsetup(self, self.__logger,
                                                                                  loglevel, mtk.config.gui)
        self.config = mtk.config
        self.mtk = mtk
        if mtk.config.gui and loglevel != logging.DEBUG:
            self.debug = self.__logger.debug  # keep retry details out of the GUI log
        self.serialportname = serialportname if serialportname else None
        self.handshake_failed = False
        self._handshake_failures = 0
        self._last_state = None
        if serialportname is not None and serialportname != "":
            self.cdc = SerialClass(portconfig=portconfig, loglevel=loglevel, devclass=10)
            self.cdc.setportname(serialportname)
        else:
            self.cdc = UsbClass(portconfig=portconfig, loglevel=loglevel, devclass=10)
        if mtk.config.gui:
            self.cdc.info = self.cdc.warning = self.cdc.error = _gui_logger(mtk.config.gui.emit)
        cancel_event = getattr(mtk.config, "cancel_event", None)
        if isinstance(cancel_event, threading.Event):
            self.cdc.cancel_event = cancel_event
        self.usbread = self.cdc.usbread
        self.usbwrite = self.cdc.usbwrite
        self.close = self.cdc.close
        self.rdword = self.cdc.rdword
        self.rword = self.cdc.rword
        self.rbyte = self.cdc.rbyte
        self.detectusbdevices = self.cdc.detectdevices
        self.usbreadwrite = self.cdc.usbreadwrite

        if loglevel == logging.DEBUG:
            logfilename = os.path.join("logs", "log.txt")
            fh = logging.FileHandler(logfilename, encoding='utf-8')
            self.__logger.addHandler(fh)
            self.__logger.setLevel(logging.DEBUG)
        else:
            self.__logger.setLevel(logging.INFO)

    def _report_state(self, state, problem=None):
        """Tell the user about connection progress, but only if something changed."""
        if (state, problem) == self._last_state:
            return
        self._last_state = (state, problem)
        title, text = "", ""
        if problem is not None:
            title, text = ConnectProblem.MESSAGES[problem]
            self.warning(f"{title}: {text}")
        signal = getattr(self.config, "connection_state", None)
        if signal is not None:
            signal.emit(state, title, text)

    def _connect(self) -> bool:
        """Single connection attempt with user feedback, never raises on USB errors."""
        problem = None
        try:
            self.cdc.connected = self.cdc.connect()
            problem = self.cdc.problem
        except Exception as err:
            self.cdc.connected = False
            message = f"USB enumeration error: {str(err)} - retrying..."
            if self._last_state != ("error", message):
                self._last_state = ("error", message)
                self.warning(message)
            return False
        if self.cdc.connected:
            if self.cdc.is_serial is True:
                self._report_state("waiting")  # an open UART adapter says nothing about the phone
            elif self._handshake_failures < self.NO_ANSWER_LIMIT:
                self._report_state("detected")
            return True
        if problem in ConnectProblem.MESSAGES:
            self._report_state("problem", problem)
        else:
            self._handshake_failures = 0
            self._report_state("waiting")
        return False

    def _handshake_result(self, success: bool) -> bool:
        self.handshake_failed = not success
        if success:
            self._handshake_failures = 0
        else:
            self._handshake_failures += 1
            if self._handshake_failures >= self.NO_ANSWER_LIMIT:
                self._report_state("problem", ConnectProblem.NO_ANSWER)
        return success

    def wait_for_device(self, max_attempts=300, interval=2, wait=True):
        # Retry loop - wait for the device to be plugged in (BROM) instead of failing immediately
        for attempt in range(max_attempts):
            if self._connect():
                return True
            if not wait:
                return False
            if attempt == 0:
                self.info("Waiting for device... plug the powered-off phone with USB cable (BROM mode)")
            elif attempt % 15 == 0:
                self.info(f"Still waiting for device... ({attempt * interval}s elapsed)")
            time.sleep(interval)
        return False

    def run_serial_handshake(self):
        try:  # Support for serial port where ep_out is unknown
            if hasattr(self.cdc, 'ep_out'):
                ep_out = self.cdc.EP_OUT.write
                # maxinsize = self.cdc.ep_in.wMaxPacketSize
            else:
                ep_out = self.cdc.write
        except Exception:
            ep_out = self.cdc.write
        try:
            if hasattr(self.cdc, 'ep_in'):
                ep_in = self.cdc.EP_IN.read
            else:
                ep_in = self.cdc.read
        except Exception:
            ep_in = self.cdc.read

        i = 0
        startcmd = b"\xa0\x0a\x50\x05"  # 5F F5 AF FA
        length = len(startcmd)
        try:
            while i < length:
                self.cdc.check_cancelled()
                if not ep_out(int.to_bytes(startcmd[i], 1, 'little')):
                    raise ConnectionError("Couldn't write to the serial port")
                else:
                    v = ep_in(1, timeout=20)  # Do not wait 1 sec, bootloader is only active for 0.3 sec.
                    if len(v) == 1 and v[0] == ~(startcmd[i]) & 0xFF:
                        i += 1
                    else:
                        i = 0
            self.info("Device detected :)")
            return True
        except Exception as serr:
            self.debug(str(serr))
            self.cdc.close()  # adapter unplugged or port lost, reopen it
            time.sleep(0.005)
        return False

    def serial_handshake(self, maxtries=None, loop=0):
        counter = 0
        self.handshake_failed = False
        if not self.cdc.connected:
            self.wait_for_device(max_attempts=1, wait=False)
        while 1:  # Workaround for serial port
            try:
                if not self.cdc.connected:
                    self.wait_for_device(max_attempts=1, wait=False)
                if maxtries is not None and counter == maxtries:
                    break
                counter += 1
                # self.cdc.connected = self.cdc.connect()
                if self.cdc.connected and self.run_serial_handshake():
                    self.info("Handshake successful.")
                    return True
                else:
                    if loop == 5:
                        sys.stdout.write('\n')
                        self.info("Hint:\n\nPower off the phone before connecting.\n" +
                                  "For brom mode, press and hold vol up, vol dwn, or all hw buttons and " +
                                  "connect usb.\n" +
                                  "For preloader mode, don't press any hw button and connect usb.\n"
                                  "If it is already connected and on, hold power for 10 seconds to reset.\n")
                        sys.stdout.write('\n')
                    if loop >= 10:
                        sys.stdout.write('.')
                    if loop >= 20:
                        sys.stdout.write('\n')
                        loop = 0
                    loop += 1
                    time.sleep(0.1)
                    sys.stdout.flush()

            except Exception as serr:
                print(f"Handshake: {str(serr)}")
                if "access denied" in str(serr):
                    self.warning(str(serr))
                self.debug(str(serr))
                pass
        return False

    def run_handshake(self, retries=5):
        ep_out = self.cdc.EP_OUT.write
        ep_in = self.cdc.EP_IN.read
        maxinsize = self.cdc.EP_IN.wMaxPacketSize
        self.cdc.check_cancelled()

        self.cdc.set_line_coding(921600, 0, 8, 1)
        self.cdc.setcontrollinestate(rts=True)

        startcmd = b"\xa0\x0a\x50\x05"
        expected_echo = bytes(~b & 0xFF for b in startcmd)  # Precompute: b'\x5f\xf5\xaf\xfa'

        brom_pids = [0x3, 0xF200, 0xD1E9, 0xD1E2, 0xD1EC, 0xD1DD]
        if self.cdc.pid not in brom_pids:
            try:
                ep_out(b"\xa0")  # Send first byte separately if needed
            except Exception as e:
                self.debug(f"Preloader sync failed: {e}")

        for attempt in range(retries):
            received = b""
            try:
                for byte in startcmd:
                    written = ep_out(bytes([byte]), timeout=500)  # Explicit timeout
                    if written != 1:
                        raise ValueError("Write failed")

                    # Read exactly 1 echo byte (fastest)
                    echo = ep_in(1, timeout=500)
                    if len(echo) != 1 or echo[0] != (~byte & 0xFF):
                        raise ValueError(f"Echo mismatch: got {echo!r}, expected {~byte & 0xFF:02x}")

                    received += echo

                if received == expected_echo:
                    self.info("Device detected :)")
                    return True

            except Exception as e:  # Includes USBError, timeout, pipe error
                self.debug(f"Handshake attempt {attempt + 1} failed: {e}")
                time.sleep(0.01)  # Short backoff

            # Optional: flush input buffer before retry
            try:
                ep_in(maxinsize, timeout=50)  # Discard any stale data
            except Exception:
                pass

        self.debug("Handshake failed after retries")
        return False

    def handshake(self, maxtries=None, loop=0):
        """
        Wait for a device and synchronize with it.
        On False, handshake_failed tells if a device was there but didn't answer.
        """
        counter = 0
        self.handshake_failed = False
        started = time.monotonic()
        hint_shown = loop > 5

        if self.cdc.connected:
            # Port was already opened, e.g. the phone was plugged in before the start
            if self._try_handshake():
                return True
            self.cdc.close()

        while not self.cdc.connected:
            if maxtries is not None and counter == maxtries:
                break
            counter += 1
            if self._connect():
                return self._handshake_result(self._try_handshake())
            if not hint_shown and time.monotonic() - started > self.HINT_AFTER:
                hint_shown = True
                self.info("Hint:\n\nPower off the phone before connecting.\n" +
                          "For brom mode, press and hold vol up, vol dwn, or all hw buttons and " +
                          "connect usb.\n" +
                          "For preloader mode, don't press any hw button and connect usb.\n"
                          "If it is already connected and on, hold power for 10 seconds to reset.\n")
            time.sleep(0.1)  # the preloader only listens for a short time
        return False

    def _try_handshake(self) -> bool:
        try:
            return self.run_handshake()
        except Exception as serr:
            self.debug(str(serr))
            return False

    def mtk_cmd(self, value, bytestoread=0, nocmd=False):
        resp = b""
        dlen = len(value)
        wr = self.usbwrite(value)
        time.sleep(0.05)
        if wr:
            if nocmd:
                cmdrsp = self.usbread(bytestoread)
                return cmdrsp
            else:
                cmdrsp = self.usbread(dlen)
                if cmdrsp[0] is not value[0]:
                    self.error(f"Cmd error :{hexlify(cmdrsp).decode('utf-8')}")
                    return -1
                if bytestoread > 0:
                    resp = self.usbread(bytestoread)
                return resp
        else:
            self.warning(f"Couldn't send :{hexlify(value).decode('utf-8')}")
            return resp

    def echo(self, data):
        if isinstance(data, int):
            data = pack(">I", data)
        if isinstance(data, bytes):
            data = [data]
        for val in data:
            self.usbwrite(val)
            tmp = self.usbread(len(val), maxtimeout=0)
            # print(hexlify(tmp))
            if val != tmp:
                return False
        return True
