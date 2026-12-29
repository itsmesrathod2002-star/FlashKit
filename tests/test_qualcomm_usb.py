import unittest
from unittest.mock import MagicMock

from flashkit.chipset.registry import QUALCOMM_VID
from flashkit.chipset.transport import transport_for_family, transport_for_vid
from flashkit.qualcomm.usb import EDL_INTERFACE_CLASS, EdlUsb, edl_portconfig


class PortConfigTest(unittest.TestCase):
    def test_targets_qualcomm_vendor_and_known_pids(self):
        cfg = edl_portconfig()
        self.assertEqual(set(cfg), {QUALCOMM_VID})
        self.assertIn(0x9008, cfg[QUALCOMM_VID])  # Firehose
        self.assertIn(0x900E, cfg[QUALCOMM_VID])  # crash dump
        # -1 means "auto select the interface by class".
        self.assertTrue(all(v == -1 for v in cfg[QUALCOMM_VID].values()))

    def test_edl_is_a_vendor_specific_interface(self):
        self.assertEqual(EDL_INTERFACE_CLASS, 0xFF)


class EdlUsbTest(unittest.TestCase):
    def _usb(self):
        cdc = MagicMock()
        return EdlUsb(cdc=cdc), cdc

    def test_connect_delegates_and_tracks_state(self):
        usb, cdc = self._usb()
        cdc.connect.return_value = True
        self.assertTrue(usb.connect())
        self.assertTrue(usb.connected)
        cdc.connect.assert_called_once()

    def test_failed_connect_stays_disconnected(self):
        usb, cdc = self._usb()
        cdc.connect.return_value = False
        self.assertFalse(usb.connect())
        self.assertFalse(usb.connected)

    def test_read_write_delegate_to_the_pipe(self):
        usb, cdc = self._usb()
        cdc.usbread.return_value = b"\x01\x02"
        cdc.usbwrite.return_value = 3
        self.assertEqual(usb.read(2, timeout=50), b"\x01\x02")
        cdc.usbread.assert_called_once_with(2, 50)
        self.assertEqual(usb.write(b"\xaa\xbb\xcc"), 3)
        cdc.usbwrite.assert_called_once_with(b"\xaa\xbb\xcc")

    def test_max_packet_size_from_in_endpoint(self):
        usb, cdc = self._usb()
        cdc.EP_IN.wMaxPacketSize = 512
        self.assertEqual(usb.max_packet_size, 512)

    def test_close_resets_state(self):
        usb, cdc = self._usb()
        usb.connected = True
        usb.close()
        cdc.close.assert_called_once()
        self.assertFalse(usb.connected)


class RoutingTest(unittest.TestCase):
    def test_qualcomm_vid_routes_to_edl_transport(self):
        self.assertIsInstance(transport_for_vid(QUALCOMM_VID), EdlUsb)

    def test_mediatek_has_no_standalone_transport_here(self):
        self.assertIsNone(transport_for_vid(0x0E8D))

    def test_unknown_vid_has_no_transport(self):
        self.assertIsNone(transport_for_vid(0x1234))

    def test_family_routing(self):
        self.assertIsInstance(transport_for_family("qualcomm"), EdlUsb)
        self.assertIsNone(transport_for_family("mediatek"))
        self.assertIsNone(transport_for_family(None))


if __name__ == "__main__":
    unittest.main()
