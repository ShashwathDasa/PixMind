from pixmind.scanner import find_images
from pixmind.metadata import extract_metadata


def ingest_directory(directory):
    images = find_images(directory)

    results = []

    for image in images:
        results.append(extract_metadata(image))

    return results
