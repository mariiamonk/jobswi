"""Only cache provider pages. Decisions and permissions are always read from DB."""
from collections import OrderedDict
from copy import deepcopy
from threading import Lock
from time import monotonic

from app.services import hh_service

_cache = OrderedDict()
_lock = Lock()
_stripes = [Lock() for _ in range(32)]


def search_vacancies(**params):
    key = tuple(sorted(params.items()))
    with _stripes[hash(key) % len(_stripes)]:
        with _lock:
            expires, data = _cache.get(key, (0, None))
            if expires > monotonic():
                _cache.move_to_end(key)
            else:
                data = None
        if data is None:
            data = hh_service.search_vacancies(**params)
            with _lock:
                _cache[key] = (monotonic() + 120, data)
                _cache.move_to_end(key)
                if len(_cache) > 128:
                    _cache.popitem(last=False)
        return deepcopy(data)
