import hashlib


def calculate_checksum(file_path):
    h = hashlib.sha256()

    with open(file_path, "rb") as file:
        while True:
            chunk = file.read(1024 * 1024)

            if not chunk:
                break

            h.update(chunk)

    return h.hexdigest()
