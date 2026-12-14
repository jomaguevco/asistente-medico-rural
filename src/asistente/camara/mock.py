"""Cámara simulada para desarrollar en PC sin la cámara de la Raspberry.

Por defecto genera una imagen sintética (piel con una "lesión" oscura al centro)
usando solo la librería estándar, así que no hace falta instalar nada.

Si defines la variable de entorno IMAGEN_DEMO con la ruta a una foto real, la
usa en su lugar — útil para probar el análisis de imágenes de Claude con una
foto de verdad.
"""

from __future__ import annotations

import os
import struct
import zlib
from pathlib import Path

from .base import Camara

# media_types soportados según la extensión del archivo.
_MEDIA_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
}


def _png(width: int, height: int, filas_rgb: list[bytes]) -> bytes:
    """Codifica filas RGB a PNG usando solo la librería estándar."""
    crudo = b"".join(b"\x00" + fila for fila in filas_rgb)  # filtro 0 por fila
    comprimido = zlib.compress(crudo, 9)

    def _chunk(tipo: bytes, datos: bytes) -> bytes:
        cuerpo = tipo + datos
        crc = zlib.crc32(cuerpo) & 0xFFFFFFFF
        return struct.pack(">I", len(datos)) + cuerpo + struct.pack(">I", crc)

    firma = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # 8-bit RGB
    return firma + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", comprimido) + _chunk(b"IEND", b"")


def _imagen_sintetica() -> bytes:
    """Genera una imagen de piel con una mancha oscura al centro (lesión simulada)."""
    w = h = 96
    cx = cy = 48
    radio2 = 22 * 22
    filas = []
    for y in range(h):
        fila = bytearray()
        for x in range(w):
            if (x - cx) ** 2 + (y - cy) ** 2 <= radio2:
                fila += bytes((120, 70, 50))    # lesión (marrón oscuro)
            else:
                fila += bytes((222, 184, 150))  # tono de piel
        filas.append(bytes(fila))
    return _png(w, h, filas)


class CamaraSimulada(Camara):
    def capturar(self) -> tuple[bytes, str]:
        ruta_env = os.environ.get("IMAGEN_DEMO")
        if ruta_env:
            ruta = Path(ruta_env)
            media_type = _MEDIA_TYPES.get(ruta.suffix.lower(), "image/png")
            return ruta.read_bytes(), media_type
        return _imagen_sintetica(), "image/png"
