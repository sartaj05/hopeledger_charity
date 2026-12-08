from pathlib import Path

from PIL import Image, UnidentifiedImageError


ALLOWED_DOCUMENT_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}
EXPECTED_IMAGE_FORMATS = {
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".png": "PNG",
}
EXPECTED_PROFILE_IMAGE_FORMATS = {
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".png": "PNG",
    ".webp": "WEBP",
}


def validate_image_file(uploaded_file, max_size_mb):
    if uploaded_file.size > max_size_mb * 1024 * 1024:
        raise ValueError(f"File size cannot be greater than {max_size_mb} MB.")

    extension = Path(uploaded_file.name).suffix.lower()
    expected_format = EXPECTED_PROFILE_IMAGE_FORMATS.get(extension)
    if not expected_format:
        raise ValueError("Only JPG, JPEG, PNG, and WEBP images are allowed.")

    try:
        uploaded_file.seek(0)
        image = Image.open(uploaded_file)
        image.verify()
        if image.format != expected_format:
            raise ValueError("The image content does not match its file extension.")
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise ValueError("The uploaded image file is not valid.") from None
    finally:
        uploaded_file.seek(0)

    return uploaded_file


def validate_document_file(uploaded_file, max_size_mb):
    if uploaded_file.size > max_size_mb * 1024 * 1024:
        raise ValueError(f"File size cannot be greater than {max_size_mb} MB.")

    extension = Path(uploaded_file.name).suffix.lower()
    if extension not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise ValueError("Only PDF, JPG, JPEG, and PNG files are allowed.")

    try:
        uploaded_file.seek(0)

        if extension == ".pdf":
            if uploaded_file.read(5) != b"%PDF-":
                raise ValueError("The uploaded PDF file is not valid.")
        else:
            image = Image.open(uploaded_file)
            image.verify()
            if image.format != EXPECTED_IMAGE_FORMATS[extension]:
                raise ValueError("The image content does not match its file extension.")
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise ValueError("The uploaded image file is not valid.") from None
    finally:
        uploaded_file.seek(0)

    return uploaded_file
