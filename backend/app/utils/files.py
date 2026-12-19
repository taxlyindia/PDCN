"""Upload validation helpers."""
ALLOWED_EXT = {".pdf", ".jpg", ".jpeg", ".png", ".xls", ".xlsx"}

def _magic_ok(ext: str, data: bytes) -> bool:
    """Cheap content sniffing so a renamed .html/.exe cannot masquerade as a PDF/image."""
    sigs = {".pdf": (b"%PDF",), ".png": (b"\x89PNG",), ".jpg": (b"\xff\xd8\xff",), ".jpeg": (b"\xff\xd8\xff",),
            ".xlsx": (b"PK\x03\x04",), ".xls": (b"\xd0\xcf\x11\xe0", b"PK\x03\x04")}
    return any(data.startswith(sig) for sig in sigs.get(ext, ()))
