import unittest
from unittest.mock import MagicMock

from flashkit.Library.DA.mtk_da_handler import DaHandler


def _make_mtk(connected, target_config, serialportname=None):
    mtk = MagicMock()
    mtk.port.cdc.connected = connected
    mtk.config.target_config = target_config
    mtk.config.internal_flash = False
    mtk.config.iot = False
    mtk.config.hwparam_path = None
    mtk.serialportname = serialportname
    return mtk


class DaHandlerConnectTest(unittest.TestCase):
    def test_reuses_connected_initialized_session(self):
        mtk = _make_mtk(connected=True, target_config={"sbc": True, "daa": True})
        handler = DaHandler(mtk, loglevel=20)

        result = handler.connect(mtk, directory="custom_dir")

        self.assertIs(result, mtk)
        self.assertEqual(mtk.config.hwparam_path, "custom_dir")
        mtk.port.wait_for_device.assert_not_called()
        mtk.preloader.init.assert_not_called()

    def test_fresh_session_waits_and_inits_preloader(self):
        mtk = _make_mtk(connected=False, target_config=None)

        def fake_init(directory=None):
            mtk.config.target_config = {"sbc": False, "daa": False}
            mtk.port.cdc.connected = True
            return True

        mtk.preloader.init.side_effect = fake_init
        handler = DaHandler(mtk, loglevel=20)

        result = handler.connect(mtk, directory="work_dir")

        self.assertIs(result, mtk)
        mtk.port.wait_for_device.assert_called_once_with(max_attempts=1, wait=False)
        mtk.preloader.init.assert_called_once_with(directory="work_dir")

    def test_connected_without_target_config_still_runs_connect_flow(self):
        mtk = _make_mtk(connected=True, target_config=None)

        def fake_init(directory=None):
            mtk.config.target_config = {"sbc": False, "daa": False}
            return True

        mtk.preloader.init.side_effect = fake_init
        handler = DaHandler(mtk, loglevel=20)

        result = handler.connect(mtk, directory="work_dir")

        self.assertIs(result, mtk)
        mtk.port.wait_for_device.assert_called_once_with(max_attempts=1, wait=False)
        mtk.preloader.init.assert_called_once_with(directory="work_dir")

    def test_reuses_connected_initialized_serial_session(self):
        mtk = _make_mtk(connected=True, target_config={"sbc": False, "daa": False}, serialportname="COM3")
        handler = DaHandler(mtk, loglevel=20)

        result = handler.connect(mtk, directory="serial_dir")

        self.assertIs(result, mtk)
        self.assertEqual(mtk.config.hwparam_path, "serial_dir")
        mtk.port.wait_for_device.assert_not_called()
        mtk.preloader.init.assert_not_called()

    def test_configure_da_returns_none_when_upload_fails(self):
        mtk = _make_mtk(connected=True, target_config={"sbc": False, "sla": False, "daa": False})
        mtk.reinited = False
        mtk.config.is_brom = True
        mtk.config.preloader = b"preloader"
        mtk.config.iot = True
        mtk.daloader.upload_da.return_value = False
        handler = DaHandler(mtk, loglevel=20)

        result = handler.configure_da(mtk)

        self.assertIsNone(result)
        mtk.daloader.upload_da.assert_called_once_with(preloader=b"preloader")


if __name__ == "__main__":
    unittest.main()
