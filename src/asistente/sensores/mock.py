"""Sensores simulados para desarrollar en PC sin la Raspberry Pi.

Generan valores plausibles (con algo de aleatoriedad) para que puedas probar
todo el flujo del asistente antes de tener el hardware. Para probar escenarios
de emergencia, puedes pasar valores fijos al constructor.
"""

from __future__ import annotations

import random
import time

from ..triaje.modelo import SignosVitales
from .base import LectorSignosVitales


class SensoresSimulados(LectorSignosVitales):
    """Lector que inventa signos vitales realistas.

    Args:
        escenario: si se pasa un `SignosVitales`, siempre devuelve esos valores
            (útil para probar banderas rojas). Si es None, genera valores
            aleatorios dentro de rangos normales.
        simular_demora: si True, hace una pausa para imitar el tiempo real de
            medición de un sensor.
    """

    def __init__(
        self,
        escenario: SignosVitales | None = None,
        simular_demora: bool = True,
    ) -> None:
        self._escenario = escenario
        self._simular_demora = simular_demora

    def medir(self) -> SignosVitales:
        if self._simular_demora:
            time.sleep(1.5)  # imita la toma real de una lectura

        if self._escenario is not None:
            return self._escenario

        return SignosVitales(
            frecuencia_cardiaca=random.randint(60, 100),     # latidos por minuto
            saturacion_oxigeno=random.randint(95, 99),        # SpO2 en %
            temperatura=round(random.uniform(36.2, 37.2), 1),  # °C
        )
