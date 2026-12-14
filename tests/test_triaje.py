"""Pruebas de la lógica de triaje: niveles de urgencia y banderas rojas."""

from __future__ import annotations

from src.asistente.triaje import banderas_rojas
from src.asistente.triaje.modelo import SignosVitales, Urgencia


def test_urgencia_orden():
    # Menor número = más urgente.
    assert Urgencia.ROJO < Urgencia.NARANJA < Urgencia.AMARILLO
    assert Urgencia.AMARILLO < Urgencia.VERDE < Urgencia.AZUL
    assert min(Urgencia.ROJO, Urgencia.VERDE) == Urgencia.ROJO


def test_signos_normales_son_azul():
    signos = SignosVitales(frecuencia_cardiaca=72, saturacion_oxigeno=98, temperatura=36.6)
    urgencia, banderas = banderas_rojas.evaluar_signos_vitales(signos)
    assert urgencia == Urgencia.AZUL
    assert banderas == []


def test_saturacion_muy_baja_es_rojo():
    signos = SignosVitales(saturacion_oxigeno=85)
    urgencia, banderas = banderas_rojas.evaluar_signos_vitales(signos)
    assert urgencia == Urgencia.ROJO
    assert any("oxígeno" in b.lower() for b in banderas)


def test_fiebre_es_amarillo():
    signos = SignosVitales(temperatura=38.5)
    urgencia, banderas = banderas_rojas.evaluar_signos_vitales(signos)
    assert urgencia == Urgencia.AMARILLO
    assert any("fiebre" in b.lower() for b in banderas)


def test_temperatura_peligrosa_es_naranja():
    signos = SignosVitales(temperatura=39.8)
    urgencia, _ = banderas_rojas.evaluar_signos_vitales(signos)
    assert urgencia == Urgencia.NARANJA


def test_se_queda_con_la_urgencia_mas_alta():
    # Fiebre (AMARILLO) + SpO2 baja (NARANJA) -> debe ganar NARANJA.
    signos = SignosVitales(saturacion_oxigeno=92, temperatura=38.2)
    urgencia, banderas = banderas_rojas.evaluar_signos_vitales(signos)
    assert urgencia == Urgencia.NARANJA
    assert len(banderas) >= 2


def test_sintoma_critico_es_rojo():
    urgencia, banderas = banderas_rojas.evaluar_sintomas(
        ["me duele mucho", "no puedo respirar"]
    )
    assert urgencia == Urgencia.ROJO
    assert banderas


def test_sintomas_sin_alarma():
    urgencia, banderas = banderas_rojas.evaluar_sintomas(["dolor de cabeza leve"])
    assert urgencia == Urgencia.AZUL
    assert banderas == []


def test_resumen_signos_omite_faltantes():
    resumen = SignosVitales(frecuencia_cardiaca=80).resumen()
    assert "FC: 80 bpm" in resumen
    assert "SpO2" not in resumen
