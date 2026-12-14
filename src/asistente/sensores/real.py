"""Sensores reales de la Raspberry Pi (lectura por I²C).

Este archivo SOLO se importa cuando el programa corre sobre una Raspberry Pi
(ver `obtener_sensores`). En tu PC nunca se carga, así que no necesitas instalar
las librerías de hardware para desarrollar.

Hardware esperado (ambos por el bus I²C):
  - MAX30102  -> frecuencia cardíaca (FC) y saturación de oxígeno (SpO2)
  - MLX90614  -> temperatura corporal sin contacto

Instalación en la Pi (con el bus I²C habilitado vía `raspi-config`):
    pip install adafruit-circuitpython-mlx90614 max30102

NOTA IMPORTANTE: el MAX30102 entrega señales crudas; la FC y la SpO2 reales
requieren un algoritmo de procesamiento y CALIBRACIÓN con un equipo de
referencia (un pulsioxímetro comercial). Los valores de este archivo son un
punto de partida y deben validarse antes de cualquier uso clínico.
"""

from __future__ import annotations

from ..triaje.modelo import SignosVitales
from .base import LectorSignosVitales


class SensoresRaspberry(LectorSignosVitales):
    """Lee signos vitales de los sensores físicos conectados a la Raspberry Pi."""

    def __init__(self) -> None:
        # Los imports van aquí dentro: estas librerías solo existen en la Pi.
        import board
        import busio
        import adafruit_mlx90614
        from max30102 import MAX30102

        self._i2c = busio.I2C(board.SCL, board.SDA)
        self._termometro = adafruit_mlx90614.MLX90614(self._i2c)
        self._pulsioximetro = MAX30102()

    def medir(self) -> SignosVitales:
        return SignosVitales(
            frecuencia_cardiaca=self._leer_frecuencia_cardiaca(),
            saturacion_oxigeno=self._leer_saturacion(),
            temperatura=self._leer_temperatura(),
        )

    def _leer_temperatura(self) -> float | None:
        """Temperatura del objeto (corporal) en °C, redondeada."""
        try:
            return round(self._termometro.object_temperature, 1)
        except Exception:  # noqa: BLE001 — un sensor que falla no debe tumbar el triaje
            return None

    def _leer_frecuencia_cardiaca(self) -> int | None:
        """FC en latidos por minuto. Requiere el algoritmo del MAX30102.

        Placeholder: aquí va la lectura de muestras y el cálculo (p. ej. con
        `heartrate_monitor` o el algoritmo de Maxim). Devuelve None si no se
        pudo obtener una lectura estable.
        """
        try:
            # red, ir = self._pulsioximetro.read_sequential()
            # fc, _, _, _ = calcular_fc_spo2(red, ir)  # algoritmo a integrar
            # return int(fc)
            raise NotImplementedError
        except Exception:  # noqa: BLE001
            return None

    def _leer_saturacion(self) -> int | None:
        """SpO2 en %. Requiere el mismo procesamiento que la FC (ver arriba)."""
        try:
            raise NotImplementedError
        except Exception:  # noqa: BLE001
            return None

    def cerrar(self) -> None:
        try:
            self._pulsioximetro.shutdown()
        except Exception:  # noqa: BLE001
            pass
