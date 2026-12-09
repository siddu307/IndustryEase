"""Private supporting-document paths and file-type checks."""

import re
from pathlib import Path
from uuid import uuid4

from flask import current_app
from werkzeug.utils import secure_filename

from portal_data import Problem

EXTENSIONS = {"pdf": "PDF", "png": "PNG", "jpg": "JPEG", "jpeg": "JPEG"}


def upload_root():
    root = Path(current_app.config.get("UPLOAD_DIR", Path(current_app.instance_path) / "uploads")).resolve()
    static = current_app.static_folder
    if static and root.is_relative_to(Path(static).resolve()):
        raise Problem("Upload storage must be outside the public static directory.", 500)
    return root


def stored_file(reference):
    if not reference or not re.fullmatch(r"[0-9a-f]{32}\.(?:pdf|png|jpe?g)", reference):
        return None
    root = upload_root()
    path = (root / reference).resolve()
    return path if path.is_relative_to(root) and path.is_file() else None


def inspect_upload(upload):
    filename = secure_filename(upload.filename or "")[:180]
    extension = filename.rpartition(".")[2].lower()
    kind = EXTENSIONS.get(extension)
    if not kind:
        raise Problem("Use a PDF, PNG or JPEG document.")
    limit = current_app.config.get("MAX_DOCUMENT_BYTES", 4 * 1024 * 1024)
    content = upload.stream.read(limit + 1)
    if len(content) > limit:
        raise Problem("A supporting document exceeds the per-file limit.", 413)
    if kind == "PDF":
        valid = bool(re.match(rb"%PDF-[12]\.[0-9]", content)) and content.rstrip().endswith(b"%%EOF")
    elif kind == "PNG":
        valid = (len(content) >= 45 and content.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
                 and content.endswith(b"\x00\x00\x00\x00IEND\xaeB\x60\x82"))
    else:
        valid = len(content) >= 8 and content.startswith(b"\xff\xd8\xff") and content.endswith(b"\xff\xd9")
    if not valid:
        raise Problem("The file content does not match a supported document type.")
    return filename, kind, extension, content


def write_file(item, created):
    filename, kind, extension, content = item
    root = upload_root()
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"{uuid4().hex}.{extension}"
    with path.open("xb") as target:
        created.append(path)
        target.write(content)
    return filename, kind, path.name


def remove_files(paths):
    for path in paths:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            current_app.logger.warning("Could not remove an unused private upload.", exc_info=True)
