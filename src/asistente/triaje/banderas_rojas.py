"""Detección de 'banderas rojas': señales que indican una posible emergencia.

Estas reglas son deliberadamente CONSERVADORAS: ante la duda, elevan la
urgencia. No diagnostican nada — solo dicen "esto necesita atención rápida".
Los umbrales son orientativos y deben ser revisados/ajustados con tus tíos
médicos antes de cualquier uso real.
"""

from __future__ import annotations

from .modelo import SignosVitales, Urgencia

# Palabras/frases en los síntomas que disparan máxima urgencia.
# (En el futuro, la IA hará este análisis de forma mucho más rica.)
SINTOMAS_CRITICOS = (
    "dolor en el pecho",
    "dolor de pecho",
    "no puede respirar",
    "no puedo respirar",
    "me falta el aire",
    "dificultad para respirar",
    "desmayo",
    "me desmaye",
    "inconsciente",
    "convulsion",
    "convulsión",
    "sangrado abundante",
    "labios morados",
)


def evaluar_signos_vitales(signos: SignosVitales) -> tuple[Urgencia, list[str]]:
    """Evalúa los signos vitales y devuelve (urgencia, lista de banderas rojas).

    Devuelve la urgencia MÁS alta justificada por los signos. Si todo está en
    rango normal, devuelve AZUL (no urgente) sin banderas.
    """
    banderas: list[str] = []
    urgencia = Urgencia.AZUL

    def elevar(nuevo: Urgencia) -> None:
        nonlocal urgencia
        # Recordar: menor número = más urgente, por eso usamos min().
        urgencia = Urgencia(min(urgencia, nuevo))

    spo2 = signos.saturacion_oxigeno
    if spo2 is not None:
        if spo2 < 90:
            banderas.append(f"Saturación de oxígeno muy baja ({spo2}%)")
            elevar(Urgencia.ROJO)
        elif spo2 < 94:
            banderas.append(f"Saturación de oxígeno baja ({spo2}%)")
            elevar(Urgencia.NARANJA)

    fc = signos.frecuencia_cardiaca
    if fc is not None:
        if fc < 40 or fc > 130:
            banderas.append(f"Frecuencia cardíaca peligrosa ({fc} bpm)")
            elevar(Urgencia.NARANJA)
        elif fc < 50 or fc > 110:
            banderas.append(f"Frecuencia cardíaca alterada ({fc} bpm)")
            elevar(Urgencia.AMARILLO)

    temp = signos.temperatura
    if temp is not None:
        if temp >= 39.5 or temp <= 35.0:
            banderas.append(f"Temperatura peligrosa ({temp} °C)")
            elevar(Urgencia.NARANJA)
        elif temp >= 38.0:
            banderas.append(f"Fiebre ({temp} °C)")
            elevar(Urgencia.AMARILLO)

    return urgencia, banderas


def evaluar_sintomas(sintomas: list[str]) -> tuple[Urgencia, list[str]]:
    """Busca síntomas críticos en texto libre y eleva la urgencia si los halla."""
    banderas: list[str] = []
    urgencia = Urgencia.AZUL

    texto = " ".join(sintomas).lower()
    for critico in SINTOMAS_CRITICOS:
        if critico in texto:
            banderas.append(f"Síntoma crítico reportado: «{critico}»")
            urgencia = Urgencia.ROJO

    return urgencia, banderas
