import hashlib
import json
from typing import Any

import fcntl

from msprobe.core.common.file_check import FileOpen

CHECK_FIELDS = ['Max', 'Min', 'Mean']
OVERFLOW_VALUES = ['inf', '-inf', 'nan']


def singleton(cls):
    """
    :param cls: any class
    :return: singleton handle
    """
    _instance = {}

    def _singleton(*args: any, **kw: any) -> any:
        if cls not in _instance:
            _instance[cls] = cls(*args, **kw)
        return _instance.get(cls)

    return _singleton


def has_nan_inf(value: Any) -> bool:
    """检查值是否包含NaN或Inf"""
    if isinstance(value, dict):
        for k, v in value.items():
            if k in CHECK_FIELDS and str(v).lower() in OVERFLOW_VALUES:
                return True
    return False


def generate_hash(input_string):
    sha256_hash = hashlib.sha256()
    sha256_hash.update(input_string.encode('utf-8'))
    return sha256_hash.hexdigest()


def load_json(json_path):
    try:
        with FileOpen(json_path, "r") as f:
            fcntl.flock(f, fcntl.LOCK_SH)
            data = json.load(f)
            fcntl.flock(f, fcntl.LOCK_UN)
    except Exception as e:
        raise RuntimeError(f"Load json file {json_path} failed.") from e
    return data
