"""Optional per-machine hooks, for whatever else on the machine has to be kept out of the way during a run
(another model server sharing the GPU, scheduled jobs, ...). Point MACBENCH_HOOKS at a Python file that defines any of:

  before_load(key)        before a local model server starts (e.g. unload other models)
  watch(key)              a context manager held while the server is up (e.g. evict anything else that loads)
  before_turn(model)      before each agent run
  after_turn(model)       after each agent run; may return a dict merged into that run's row

Undefined hooks do nothing. With MACBENCH_HOOKS unset, none run."""
import contextlib, importlib.util

from util import cfg

_mod = None
_path = cfg("MACBENCH_HOOKS")
if _path:
    _spec = importlib.util.spec_from_file_location("macbench_hooks", _path)
    _mod = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_mod)


def _get(name):
    return getattr(_mod, name, None) if _mod else None


def before_load(key):
    if (f := _get("before_load")):
        f(key)


def watch(key):
    f = _get("watch")
    return f(key) if f else contextlib.nullcontext()


def before_turn(model):
    if (f := _get("before_turn")):
        f(model)


def after_turn(model):
    f = _get("after_turn")
    return (f(model) or {}) if f else {}
