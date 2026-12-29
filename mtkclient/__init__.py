"""Old name of the ``flashkit`` package, kept so existing scripts still work.

``mtkclient.X`` is the very same module object as ``flashkit.X``, so classes and
module state are shared. New code should import ``flashkit``.
"""
import importlib
import importlib.abc
import importlib.util
import sys

_OLD = __name__ + "."
_NEW = "flashkit."


class _AliasLoader(importlib.abc.Loader):
    def __init__(self, target):
        self.target = target
        self.spec = None

    def create_module(self, spec):
        module = importlib.import_module(self.target)
        self.spec = module.__spec__
        return module

    def exec_module(self, module):
        module.__spec__ = self.spec  # the import system replaced it with the alias


class _AliasFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if not fullname.startswith(_OLD):
            return None
        real_name = _NEW + fullname[len(_OLD):]
        real = importlib.util.find_spec(real_name)
        if real is None:
            return None
        return importlib.util.spec_from_loader(fullname, _AliasLoader(real_name),
                                               is_package=real.submodule_search_locations is not None)


sys.meta_path.insert(0, _AliasFinder())
