import unittest

from flashkit.chipset.registry import MEDIATEK, QUALCOMM, QUALCOMM_VID, identify
from flashkit.config.usb_ids import serial_adapter_vids


class IdentifyTest(unittest.TestCase):
    def test_qualcomm_edl_vid(self):
        self.assertEqual(identify(QUALCOMM_VID), QUALCOMM)
        self.assertEqual(identify(0x05C6), QUALCOMM)

    def test_mediatek_brom(self):
        self.assertEqual(identify(0x0E8D), MEDIATEK)

    def test_mediatek_oem_rebrands(self):
        for vid in (0x1004, 0x22D9, 0x0FCE):  # LG, Oppo, Sony (MTK silicon)
            with self.subTest(vid=hex(vid)):
                self.assertEqual(identify(vid), MEDIATEK)

    def test_serial_adapters_are_not_a_chipset(self):
        # UART bridges can appear during a session but are never a phone.
        for vid in serial_adapter_vids:
            with self.subTest(vid=hex(vid)):
                self.assertIsNone(identify(vid))

    def test_unknown_vid(self):
        self.assertIsNone(identify(0x1234))


if __name__ == "__main__":
    unittest.main()
