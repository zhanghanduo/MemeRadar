"""
Source adapters for meme ingestion.
"""

from .zh_happydict import HappyDictSource
from .zh_dailyhot import DailyHotApiSource
from .zh_moyudict import MoyuDictSource
from .zh_yougeng import YouGengBaikeSource
from .en_kym import KnowYourMemeSource
from .en_reddit import RedditMemeSource
from .en_imgflip import ImgflipTemplateSource
from .en_urbandict import UrbanDictionarySource

__all__ = [
    "HappyDictSource",
    "DailyHotApiSource",
]


def register_default_sources(registry):
    registry.register("happy_dict", HappyDictSource)
    registry.register("daily_hot_api_memes", DailyHotApiSource)
    registry.register("moyudict", MoyuDictSource)
    registry.register("yougeng_baike", YouGengBaikeSource)
    registry.register("know_your_meme", KnowYourMemeSource)
    registry.register("reddit_meme_feed", RedditMemeSource)
    registry.register("imgflip_templates", ImgflipTemplateSource)
    registry.register("urban_dictionary", UrbanDictionarySource)
