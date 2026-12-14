"""Capa de sensores.

`obtener_sensores()` devuelve la implementación correcta según el entorno:
simulada en tu PC, real en la Raspberry Pi. El resto del programa no necesita
saber cuál está usando.
"""

from __future__ import annotations

from .. import config
from .base import LectorSignosVitales


def obtener_sensores() -> LectorSignosVitales:
    """Fábrica que elige la implementación de sensores apropiada."""
    if config.USAR_SENSORES_REALES:
        # La importación va aquí dentro a propósito: las librerías de la Pi
        # no se pueden importar en Windows, así que solo las cargamos cuando
        # de verdad estamos sobre una Raspberry.
        from .real import SensoresRaspberry  # noqa: WPS433 (import local intencional)

        return SensoresRaspberry()

    from .mock import SensoresSimulados

    return SensoresSimulados()
