"""Interfaz abstracta de los sensores.

Cualquier implementación (simulada o real) debe cumplir este contrato. Así el
resto del programa depende de la *interfaz*, no de un hardware concreto: ese es
el corazón de la "capa de abstracción de hardware".
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from ..triaje.modelo import SignosVitales


class LectorSignosVitales(ABC):
    """Contrato que todo lector de signos vitales debe cumplir."""

    @abstractmethod
    def medir(self) -> SignosVitales:
        """Toma una medición de todos los signos vitales disponibles.

        Debe bloquear el tiempo que dure la medición y devolver un objeto
        `SignosVitales` completo.
        """
        raise NotImplementedError

    def cerrar(self) -> None:
        """Libera recursos de hardware (puertos I2C, cámara, etc.).

        Por defecto no hace nada; las implementaciones reales lo sobrescriben.
        """
