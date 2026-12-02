from pathlib import Path

from pixmind.scanner import find_images
from pixmind.metadata import extract_metadata
from pixmind.checksum import calculate_checksum

from pixmind.image_processor import validate_image, extract_image_properties, extract_exif_metadata

from pixmind.database.repository import create_photo, register_file, get_photo_id_by_checksum, update_file_status


def ingest_directory(directory, drive_id):
    images = find_images(directory)
    results = []

    for image in images:
        file_path = str(Path(image).resolve())

        file_size = None
        checksum = None
        photo_id = None
        error = None
        status = "unreadable"

        # Step 1: Extract filesystem metadata
        try:
            file_metadata = extract_metadata(image)
            file_size = file_metadata["file_size"]
        except OSError as exc:
            error = str(exc)

        # Step 2: Calculate checksum
        if error is None:
            try:
                checksum = calculate_checksum(image)
            except OSError as exc:
                error = str(exc)

        # Step 3: Validate image
        if error is None:
            try:
                is_valid = validate_image(image)
                if not is_valid:
                    status = "invalid"
                    error = "Invalid or corrupted image"
                else:
                    status = "valid"
            except (OSError, ValueError) as exc:
                status = "unreadable"
                error = str(exc)

        # Step 4: Extract image metadata and identify duplicates
        if status == "valid":
            try:
                image_properties = extract_image_properties(image)
                exif_metadata = extract_exif_metadata(image)
                photo_metadata = {**image_properties, **exif_metadata}
                existing_photo_id = get_photo_id_by_checksum(checksum)
                if existing_photo_id:
                    photo_id = existing_photo_id
                else:
                    photo_id = create_photo(photo_metadata)
            except (OSError, ValueError) as exc:
                status = "invalid"
                error = str(exc)
                photo_id = None

        # Step 5: Register the physical file
        file_id = register_file(photo_id=photo_id, drive_id=drive_id, file_path=file_path, file_size=file_size,
                                checksum=checksum)

        # Step 6: Update validation status
        update_file_status(file_id=file_id, status=status, error=error)

        results.append({
            "file_id": file_id,
            "photo_id": photo_id,
            "file_path": file_path,
            "checksum": checksum,
            "validation_status": status,
            "error": error
        })

    return results
