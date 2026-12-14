"""Cámara real de la Raspberry Pi (usa picamera2).

Este archivo SOLO se importa cuando el programa corre sobre una Raspberry Pi
(ver `obtener_camara`). En tu PC nunca se carga, así que no necesitas instalar
picamera2 para desarrollar.

Instalación en la Pi:  sudo apt install -y python3-picamera2
"""

from __future__ import annotations

import io

from .base import Camara


class CamaraRaspberry(Camara):
    """Captura una foto con la cámara de la Raspberry Pi y la devuelve como JPEG."""

    def __init__(self) -> None:
        from picamera2 import Picamera2  # import local: solo existe en la Pi

        self._cam = Picamera2()
        self._cam.configure(self._cam.create_still_configuration())
        self._cam.start()

    def capturar(self) -> tuple[bytes, str]:
        buffer = io.BytesIO()
        self._cam.capture_file(buffer, format="jpeg")
        return buffer.getvalue(), "image/jpeg"

    def cerrar(self) -> None:
        self._cam.stop()
