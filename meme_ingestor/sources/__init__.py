"""
Source adapters for meme ingestion.
"""

from .zh_happydict import HappyDictSource
from .zh_dailyhot import DailyHotApiSource
from .zh_moyudict import MoyuDictSource
from .zh_yougeng import YouGengBaikeSource

__all__ = [
    "HappyDictSource",
    "DailyHotApiSource",
]


def register_default_sources(registry):
    registry.register("happy_dict", HappyDictSource)
    registry.register("daily_hot_api_memes", DailyHotApiSource)
    registry.register("moyudict", MoyuDictSource)
    registry.register("yougeng_baike", YouGengBaikeSource)
