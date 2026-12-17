"""Distances in metres. Only address coordinates locate an office."""
from math import asin, cos, radians, sin, sqrt
from threading import Lock
from time import monotonic
from collections import OrderedDict
import logging

from app.services import hh_service

_catalog = OrderedDict()
_lock = Lock()


def point(data):
    if not isinstance(data, dict):
        return None
    try:
        lat, lon = (float(data[k]) for k in ('lat', 'lng'))
    except (TypeError, ValueError, KeyError, OverflowError):
        return None
    if -90 <= lat <= 90 and -180 <= lon <= 180 and (lat or lon):
        return lat, lon


def haversine(a, b):
    lat, lon = map(radians, a)
    y, x = map(radians, b)
    h = sin((y-lat)/2)**2 + cos(lat)*cos(y)*sin((x-lon)/2)**2
    return 12742000 * asin(sqrt(min(1, h)))


def stations(city):
    if not city or not str(city).isdigit():
        return []
    key = str(city)
    with _lock:
        expiry, rows = _catalog.get(key, (0, []))
        if monotonic() < expiry:
            return rows
    try:
        rows = hh_service.get_metro_stations(key)
        ttl = 86400 if rows else 3600
    except (hh_service.HHServiceError, ValueError, TypeError, KeyError, AttributeError):
        logging.getLogger('uvicorn.error').warning('Metro catalog unavailable for city %s', key)
        ttl = 60
    with _lock:
        _catalog[key] = monotonic()+ttl, rows
        _catalog.move_to_end(key)
        if len(_catalog) > 64:
            _catalog.popitem(last=False)
    return rows


def locate(address, catalog, wanted, radius):
    office = point(address)
    result = dict(coordinates=None, nearby=[], selected=[], radius_m=radius, factor=None)
    if not office:
        return result
    result['coordinates'] = dict(lat=office[0], lng=office[1])
    distances = []
    for station in catalog:
        pos = point(station)
        if pos and station.get('id') and station.get('name'):
            distances.append((haversine(office, pos), station))
    distances.sort(key=lambda pair: pair[0])
    known = set()
    for metres, station in distances:
        sid = str(station['id'])
        if sid in known:
            continue
        known.add(sid)
        row = dict(id=sid, name=station['name'], distance_m=round(metres),
                   line=station.get('line_name'), within=metres <= radius)
        if row['within']:
            result['nearby'].append(row)
        if sid in wanted:
            result['selected'].append(row)
            if result['factor'] is None:
                result['factor'] = 1 - 0.8*metres/radius if row['within'] else 0
    return result
