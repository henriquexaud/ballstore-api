import time

_timestamps = {
    "products": 0,
    "orders": 0,
    "stock": 0,
    "financial": 0,
}


def notify(entity):
    _timestamps[entity] = time.time()


def get_timestamps():
    return dict(_timestamps)
