import subprocess
import sys
import unittest


class TestCompatAlias(unittest.TestCase):
    """Scripts written for the old package name keep working."""

    def _run(self, code):
        res = subprocess.run([sys.executable, "-W", "error::ImportWarning", "-c", code], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_old_name_first(self):
        self._run("from mtkclient.config.brom_config import hwconfig as a\n"
                  "from flashkit.config.brom_config import hwconfig as b\n"
                  "import flashkit.config.brom_config as m\n"
                  "assert a is b and m.__spec__.name == m.__name__ == 'flashkit.config.brom_config'")

    def test_new_name_first(self):
        self._run("from flashkit.Library.mtk_class import Mtk as a\n"
                  "from mtkclient.Library.mtk_class import Mtk as b\n"
                  "from mtkclient import config\n"
                  "assert a is b and config.__name__ == 'flashkit.config'")

    def test_missing_module(self):
        self._run("try:\n    import mtkclient.nothing_here\nexcept ModuleNotFoundError:\n    pass\n"
                  "else:\n    raise SystemExit(1)")


if __name__ == "__main__":
    unittest.main()
