from PIL import Image, UnidentifiedImageError, ExifTags


def validate_image(file_path):
    try:
        with Image.open(file_path) as img:
            img.verify()
        return True

    except FileNotFoundError:
        raise

    except (UnidentifiedImageError, OSError):
        return False


def extract_image_properties(file_path):
    with Image.open(file_path) as img:
        return {
            "width": img.width,
            "height": img.height,
            "format": img.format,
            "aspect_ratio": img.width / img.height,
            'mode': img.mode,
        }


def extract_exif_metadata(file_path):
    with Image.open(file_path) as img:
        exif_data = img.getexif()

        if not exif_data:
            return {
                "date_taken": None,
                "camera_make": None,
                "camera_model": None,
                "orientation": None,
                "latitude": None,
                "longitude": None
            }

        nested_exif = exif_data.get_ifd(ExifTags.IFD.Exif)

        gps_data = exif_data.get_ifd(ExifTags.IFD.GPSInfo)

        gps = {
            ExifTags.GPSTAGS.get(tag_id, tag_id): value
            for tag_id, value in gps_data.items()
        }

        latitude = None
        longitude = None

        if "GPSLatitude" in gps and "GPSLatitudeRef" in gps:
            latitude = convert_gps_coordinate(
                gps["GPSLatitude"],
                gps["GPSLatitudeRef"]
            )

        if "GPSLongitude" in gps and "GPSLongitudeRef" in gps:
            longitude = convert_gps_coordinate(
                gps["GPSLongitude"],
                gps["GPSLongitudeRef"]
            )

        return {
            "date_taken": (
                    nested_exif.get(ExifTags.Base.DateTimeOriginal)
                    or exif_data.get(ExifTags.Base.DateTime)
            ),
            "camera_make": exif_data.get(ExifTags.Base.Make),
            "camera_model": exif_data.get(ExifTags.Base.Model),
            "orientation": exif_data.get(ExifTags.Base.Orientation),
            "latitude": latitude,
            "longitude": longitude
        }


def convert_gps_coordinate(coordinate, direction):
    """
    Convert GPS degrees/minutes/seconds to decimal coordinates.
    """
    degrees, minutes, seconds = [float(value) for value in coordinate]

    decimal = degrees + (minutes / 60) + (seconds / 3600)

    if direction in ("S", "W"):
        decimal = -decimal

    return decimal
