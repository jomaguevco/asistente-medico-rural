"""Estructuras de datos del dominio médico.

Usamos `dataclasses` por claridad: cada clase es un "molde" de datos con tipos.
Los niveles de urgencia siguen un esquema de 5 colores inspirado en el
Manchester Triage System, ampliamente usado en emergencias.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import IntEnum


class Urgencia(IntEnum):
    """Nivel de urgencia del caso (menor número = más urgente).

    El valor entero permite comparar y quedarnos con el más urgente con max().
    """

    ROJO = 1      # Emergencia: atención inmediata
    NARANJA = 2   # Muy urgente: minutos
    AMARILLO = 3  # Urgente: hasta ~1 hora
    VERDE = 4     # Poco urgente: puede esperar / consulta normal
    AZUL = 5      # No urgente: orientación / autocuidado

    @property
    def etiqueta(self) -> str:
        return {
            Urgencia.ROJO: "ROJO — Emergencia (atención inmediata)",
            Urgencia.NARANJA: "NARANJA — Muy urgente",
            Urgencia.AMARILLO: "AMARILLO — Urgente",
            Urgencia.VERDE: "VERDE — Poco urgente",
            Urgencia.AZUL: "AZUL — No urgente",
        }[self]


@dataclass
class SignosVitales:
    """Lectura de signos vitales tomada por los sensores."""

    frecuencia_cardiaca: int | None = None   # latidos por minuto (bpm)
    saturacion_oxigeno: int | None = None    # SpO2 en %
    temperatura: float | None = None         # °C
    momento: datetime = field(default_factory=datetime.now)

    def resumen(self) -> str:
        partes = []
        if self.frecuencia_cardiaca is not None:
            partes.append(f"FC: {self.frecuencia_cardiaca} bpm")
        if self.saturacion_oxigeno is not None:
            partes.append(f"SpO2: {self.saturacion_oxigeno}%")
        if self.temperatura is not None:
            partes.append(f"Temp: {self.temperatura} °C")
        return " | ".join(partes) if partes else "(sin lecturas)"


@dataclass
class Paciente:
    """Datos básicos del paciente."""

    nombre: str
    edad: int | None = None


@dataclass
class Caso:
    """El 'paquete del caso' que se arma localmente y se envía al médico.

    Contiene todo lo que el especialista necesita para revisar a distancia:
    datos del paciente, signos vitales, síntomas reportados, la urgencia
    calculada y las banderas rojas detectadas. NADA aquí es un diagnóstico
    final: es información para que el médico decida.
    """

    paciente: Paciente
    signos_vitales: SignosVitales | None = None
    sintomas: list[str] = field(default_factory=list)
    banderas_rojas: list[str] = field(default_factory=list)
    urgencia: Urgencia = Urgencia.AZUL
    creado: datetime = field(default_factory=datetime.now)
