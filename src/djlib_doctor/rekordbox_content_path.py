"""How Rekordbox 6/7 records a track's file in ``djmdContent``.

``FolderPath`` holds the full path to the audio file, file name included, and
``FileNameL`` repeats the file name. Writing only the folder into ``FolderPath``
makes Rekordbox report the track as missing and ask to relocate it.
"""

from __future__ import annotations

from pathlib import PurePosixPath, PureWindowsPath
from typing import Any

# djmdContent.FileType codes, by file extension.
FILE_TYPE_BY_EXTENSION = {
    ".mp3": 1,
    ".m4a": 4,
    ".mp4": 4,
    ".aac": 4,
    ".flac": 5,
    ".wav": 11,
    ".aif": 12,
    ".aiff": 12,
}


def content_location_values(path: str) -> dict[str, str]:
    """``FolderPath`` / ``FileNameL`` values for an audio file at ``path``."""
    text = str(path)
    name = PureWindowsPath(text).name if "\\" in text and "/" not in text else PurePosixPath(text).name
    return {"FolderPath": text, "FileNameL": name}


def content_file_type(path: str) -> int | None:
    """The ``FileType`` code for ``path``'s extension, or None when unknown."""
    return FILE_TYPE_BY_EXTENSION.get(PurePosixPath(str(path).replace("\\", "/")).suffix.lower())


def content_full_path(folder: Any, name: Any) -> str:
    """Full file path from a stored row, whether ``FolderPath`` has the file name or not."""
    folder_text, name_text = str(folder or ""), str(name or "")
    if not folder_text or not name_text or content_location_values(folder_text)["FileNameL"] == name_text:
        return folder_text
    separator = "\\" if "\\" in folder_text and "/" not in folder_text else "/"
    return folder_text.rstrip("/\\") + separator + name_text
