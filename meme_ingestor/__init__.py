"""
Meme ingestion utilities package.

This package will host source adapters, normalization helpers,
and persistence utilities shared by both Chinese and English meme pipelines.
"""

from .registry import MemeSourceRegistry
from .base import BaseMemeSource, MemeRecord

__all__ = ["MemeSourceRegistry", "BaseMemeSource", "MemeRecord"]
