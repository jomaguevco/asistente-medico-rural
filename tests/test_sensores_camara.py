"""Pruebas de los sensores y la cámara simulados."""

from __future__ import annotations

from src.asistente.camara.mock import CamaraSimulada
from src.asistente.sensores.mock import SensoresSimulados
from src.asistente.triaje.modelo import SignosVitales


def test_sensores_simulados_rango_plausible():
    signos = SensoresSimulados(simular_demora=False).medir()
    assert 50 <= signos.frecuencia_cardiaca <= 120
    assert 90 <= signos.saturacion_oxigeno <= 100
    assert 35.0 <= signos.temperatura <= 38.0


def test_sensores_escenario_fijo():
    escenario = SignosVitales(frecuencia_cardiaca=40, saturacion_oxigeno=85, temperatura=39.9)
    medido = SensoresSimulados(escenario=escenario, simular_demora=False).medir()
    assert medido is escenario


def test_camara_genera_png_valido():
    datos, media_type = CamaraSimulada().capturar()
    assert media_type == "image/png"
    assert datos[:8] == b"\x89PNG\r\n\x1a\n"   # firma PNG
    assert datos[-8:] == b"IEND\xaeB`\x82"      # chunk de cierre IEND
    assert len(datos) > 50


def test_camara_usa_imagen_demo(tmp_path, monkeypatch):
    archivo = tmp_path / "foto.jpg"
    archivo.write_bytes(b"contenido jpeg falso")
    monkeypatch.setenv("IMAGEN_DEMO", str(archivo))
    datos, media_type = CamaraSimulada().capturar()
    assert media_type == "image/jpeg"
    assert datos == b"contenido jpeg falso"
