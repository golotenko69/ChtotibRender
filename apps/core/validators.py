"""Reusable validators for user-uploaded files.

Applied to every FileField / ImageField that accepts client uploads
(product images excluded — those are managed by staff in the admin).
"""
import os
import re
import uuid
import zipfile

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.deconstruct import deconstructible
from PIL import Image

# Extensions that are explicitly forbidden, even if somehow whitelisted
# elsewhere. Defence in depth against executable / script uploads.
DANGEROUS_EXTENSIONS = {
    ".exe", ".bat", ".cmd", ".sh", ".ps1", ".msi", ".com", ".scr",
    ".js", ".jar", ".py", ".php", ".phtml", ".pl", ".rb", ".cgi",
    ".dll", ".apk", ".app", ".vbs", ".wsf", ".html", ".htm",
}

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
IMAGE_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}

MODEL_EXTENSIONS = {".stl", ".obj", ".3mf", ".step", ".stp"}
# MIME types are unreliable for CAD formats (many browsers send
# application/octet-stream), so model files are validated primarily by
# extension + magic-byte sniffing in validate_model_file_content below.
MODEL_MIME_TYPES = {
    "application/sla",
    "application/vnd.ms-pki.stl",
    "model/stl",
    "model/obj",
    "text/plain",
    "application/octet-stream",
    "application/step",
    "model/step",
}

MAX_IMAGE_SIZE_MB = getattr(settings, "MAX_IMAGE_UPLOAD_MB", 10)
MAX_MODEL_SIZE_MB = getattr(settings, "MAX_MODEL_UPLOAD_MB", 100)


def _ext(filename: str) -> str:
    return os.path.splitext(filename)[1].lower()


@deconstructible
class ExtensionAllowlistValidator:
    """Only allow a fixed set of extensions; always reject dangerous ones."""

    def __init__(self, allowed_extensions, max_size_mb):
        self.allowed_extensions = {e.lower() for e in allowed_extensions}
        self.max_size_mb = max_size_mb

    def __call__(self, value):
        ext = _ext(value.name)

        if ext in DANGEROUS_EXTENSIONS:
            raise ValidationError("Загрузка исполняемых или скриптовых файлов запрещена.")

        if ext not in self.allowed_extensions:
            raise ValidationError(
                f"Недопустимый формат файла '{ext}'. "
                f"Разрешены: {', '.join(sorted(self.allowed_extensions))}."
            )

        max_bytes = self.max_size_mb * 1024 * 1024
        if value.size > max_bytes:
            raise ValidationError(f"Файл слишком большой. Максимум {self.max_size_mb} МБ.")

    def __eq__(self, other):
        return (
            isinstance(other, ExtensionAllowlistValidator)
            and self.allowed_extensions == other.allowed_extensions
            and self.max_size_mb == other.max_size_mb
        )


validate_image_upload = ExtensionAllowlistValidator(IMAGE_EXTENSIONS, MAX_IMAGE_SIZE_MB)
validate_model_upload = ExtensionAllowlistValidator(MODEL_EXTENSIONS, MAX_MODEL_SIZE_MB)


def validate_model_file_content(upload):
    """Check format markers without loading a large model into memory."""
    upload.seek(0)
    try:
        header = upload.read(65536)
        ext = _ext(upload.name)
        if ext == ".stl":
            faces = int.from_bytes(header[80:84], "little")
            valid = (faces > 0 and 84 + 50 * faces == upload.size) or (
                header.lstrip().lower().startswith(b"solid") and b"facet" in header.lower()
            )
        elif ext == ".obj":
            valid = any(re.match(rb"^\s*v\s+[-+.\d]", line) for line in header.splitlines())
        elif ext in {".stp", ".step"}:
            valid = b"ISO-10303-21;" in header.upper()
        elif ext == ".3mf":
            try:
                upload.seek(0)
                with zipfile.ZipFile(upload) as archive:
                    valid = any(
                        name.lower().startswith("3d/") and name.lower().endswith(".model")
                        for name in archive.namelist()
                    )
            except (zipfile.BadZipFile, ValueError, OSError, NotImplementedError):
                valid = False
        else:
            valid = False
        if not valid:
            raise ValidationError("Формат модели не распознан. Проверьте файл или приложите ссылку.")
    finally:
        upload.seek(0)


def validate_image_content(upload):
    formats = {".jpeg": "JPEG", ".jpg": "JPEG", ".png": "PNG", ".webp": "WEBP"}
    try:
        upload.seek(0)
        with Image.open(upload, formats=[formats[_ext(upload.name)]]) as image:
            if image.width * image.height > 32_000_000 or getattr(image, "is_animated", False):
                raise ValidationError("Загрузите неподвижное фото до 32 мегапикселей.")
            image.verify()
        upload.seek(0)
        with Image.open(upload) as image:
            image.load()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValidationError("Проверьте формат и целостность фотографии.") from exc
    finally:
        upload.seek(0)


def safe_upload_filename(instance, filename, subdir):
    """Generate a random, collision-free filename to avoid path traversal
    and to strip any client-supplied path or characters."""
    ext = _ext(filename)
    new_name = f"{uuid.uuid4().hex}{ext}"
    return os.path.join(subdir, new_name)


def product_image_upload_path(instance, filename):
    return safe_upload_filename(instance, filename, "product_images")


def print_model_upload_path(instance, filename):
    return safe_upload_filename(instance, filename, "print_requests/models")


def print_photo_upload_path(instance, filename):
    return safe_upload_filename(instance, filename, "print_requests/photos")


def scanning_photo_upload_path(instance, filename):
    return safe_upload_filename(instance, filename, "scanning_requests")
