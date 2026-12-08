from __future__ import annotations

import io
import zipfile
from pathlib import Path
from urllib.request import urlretrieve

import numpy as np

from config.settings import CHANNELS, DATA_DIRECTORY, UCI_HAR_URL


def download_and_extract(
    destination: Path = DATA_DIRECTORY,
    url: str = UCI_HAR_URL,
) -> Path:
    """Download and extract UCI HAR if the extracted dataset is absent."""
    destination = Path(destination)
    dataset_directory = destination / "UCI HAR Dataset"
    if dataset_directory.exists():
        return dataset_directory

    destination.mkdir(parents=True, exist_ok=True)
    archive_path = destination / "uci_har_download.zip"
    if not archive_path.exists():
        urlretrieve(url, archive_path)

    with zipfile.ZipFile(archive_path) as outer_archive:
        inner_bytes = outer_archive.read("UCI HAR Dataset.zip")
    with zipfile.ZipFile(io.BytesIO(inner_bytes)) as inner_archive:
        inner_archive.extractall(destination)

    if not dataset_directory.exists():
        raise FileNotFoundError(
            f"Expected extracted dataset at {dataset_directory}"
        )
    return dataset_directory


def load_official_split(base_directory: Path, split: str):
    """Load one official UCI HAR split as (windows, activity, subject)."""
    if split not in {"train", "test"}:
        raise ValueError("split must be 'train' or 'test'")

    signal_directory = Path(base_directory) / split / "Inertial Signals"
    signals = [
        np.loadtxt(signal_directory / f"{channel}_{split}.txt")
        for channel in CHANNELS
    ]
    windows = np.stack(signals, axis=-1).astype(np.float32)
    activities = np.loadtxt(
        Path(base_directory) / split / f"y_{split}.txt"
    ).astype(np.int64)
    subjects = np.loadtxt(
        Path(base_directory) / split / f"subject_{split}.txt"
    ).astype(np.int64)
    return windows, activities, subjects


def load_uci_har(base_directory: Path | None = None):
    """Combine official train and test partitions, preserving their row order."""
    base_directory = (
        Path(base_directory)
        if base_directory is not None
        else download_and_extract()
    )
    train = load_official_split(base_directory, "train")
    test = load_official_split(base_directory, "test")

    windows = np.concatenate((train[0], test[0]), axis=0)
    activities = np.concatenate((train[1], test[1]), axis=0)
    subjects = np.concatenate((train[2], test[2]), axis=0)

    if windows.ndim != 3 or windows.shape[1:] != (128, 6):
        raise ValueError(f"Unexpected sensor tensor shape: {windows.shape}")
    if not (len(windows) == len(activities) == len(subjects)):
        raise ValueError("Signal and label arrays have different lengths")

    original_order = np.arange(len(windows), dtype=np.int64)
    return windows, activities, subjects, original_order
