"""Gaia DR3 data ingestion module."""

from .gaia_downloader import GaiaDownloader, DownloadConfig

__all__ = ["GaiaDownloader", "DownloadConfig"]
