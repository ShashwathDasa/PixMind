
from pathlib import Path


def find_images(directory):
    folder = Path(directory)

    if not folder.exists():
        raise FileNotFoundError("Directory does not exist")

    if not folder.is_dir():
        raise NotADirectoryError("Provided path is not a directory")

    supported_extensions = {".jpg", ".jpeg", ".png", ".webp"}
    image_files = []

    for item in folder.rglob("*"):
        if item.is_file() and item.suffix.lower() in supported_extensions:
            image_files.append(item)

    return image_files
