"""Compatibility alias for :mod:`coldroute.carrier_appeals`."""
from coldroute.carrier_appeals import *  # noqa: F401,F403
from coldroute.carrier_appeals import __all__ as _core_all
from coldroute.carrier_appeals.engine import *  # noqa: F401,F403
from coldroute.carrier_appeals.service import *  # noqa: F401,F403
from coldroute.carrier_appeals.engine import __getattr__  # noqa: F401

__all__ = list(dict.fromkeys(_core_all + [
    "compile_sample_receipts", "read_appeals", "JsonReceiptStore", "evidence",
]))
