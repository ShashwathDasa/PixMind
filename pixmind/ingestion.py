from pixmind.scanner import find_images
from pixmind.metadata import extract_metadata
from pixmind.image_processor import validate_image, extract_image_properties, extract_exif_metadata


def ingest_directory(directory):
    images = find_images(directory)
    results = []

    for image in images:
        file_metadata = extract_metadata(image)

        try:
            is_valid = validate_image(image)

            if not is_valid:
                results.append({**file_metadata, "is_valid_image": False, "error": "Invalid or corrupted image"})
                continue

            image_properties = extract_image_properties(image)
            exif_metadata = extract_exif_metadata(image)

            results.append({**file_metadata, "is_valid_image": True, **image_properties, **exif_metadata,
                            "error": None})

        except (OSError, ValueError) as error:
            results.append({**file_metadata, "is_valid_image": False, "error": str(error)})

    return results
