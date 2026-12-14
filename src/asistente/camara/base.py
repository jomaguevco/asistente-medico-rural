"""Interfaz abstracta de la cámara.

Toda implementación devuelve una imagen como (bytes, media_type), p. ej.
(b"...", "image/png"), lista para enviarse a Claude o guardarse en el caso.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class Camara(ABC):
    @abstractmethod
    def capturar(self) -> tuple[bytes, str]:
        """Toma una foto. Devuelve (datos_de_la_imagen, media_type)."""
        raise NotImplementedError

    def cerrar(self) -> None:
        """Libera la cámara (las implementaciones reales lo sobrescriben)."""
