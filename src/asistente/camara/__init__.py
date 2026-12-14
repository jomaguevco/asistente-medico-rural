"""Capa de cámara (misma idea que la de sensores).

`obtener_camara()` devuelve la implementación correcta según el entorno:
simulada en tu PC, real en la Raspberry Pi.
"""

from __future__ import annotations

from .. import config
from .base import Camara


def obtener_camara() -> Camara:
    if config.USAR_SENSORES_REALES:
        from .real import CamaraRaspberry  # noqa: WPS433 (import local intencional)

        return CamaraRaspberry()

    from .mock import CamaraSimulada

    return CamaraSimulada()
