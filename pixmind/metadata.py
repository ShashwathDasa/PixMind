
from pathlib import Path


def extract_metadata(file_path):
    file = Path(file_path)
    file_info = file.stat()

    return {
        "filename": file.name,
        "full_path": str(file.resolve()),
        "extension": file.suffix.lower(),
        "file_size": file_info.st_size,
        "modified_time": file_info.st_mtime,
    }
