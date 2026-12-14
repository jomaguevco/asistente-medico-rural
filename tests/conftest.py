"""Fixtures compartidas para las pruebas."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.asistente.backend import almacen
from src.asistente.ia.cerebro import EvaluacionIA
from src.asistente.triaje.modelo import Paciente, SignosVitales


@pytest.fixture
def bd_temporal(tmp_path, monkeypatch):
    """Aísla la base de datos de cada prueba en un archivo temporal.

    Parchea `almacen.RUTA_BD` para que ni las pruebas ni la API toquen la base
    real del proyecto.
    """
    ruta = tmp_path / "casos_test.db"
    monkeypatch.setattr(almacen, "RUTA_BD", ruta)
    almacen.inicializar()
    return ruta


@pytest.fixture
def paciente():
    return Paciente(nombre="Paciente Prueba", edad=40)


@pytest.fixture
def signos_normales():
    return SignosVitales(frecuencia_cardiaca=72, saturacion_oxigeno=98, temperatura=36.6)


def datos_evaluacion(nivel: str = "VERDE", especialidad: str = "medicina_general") -> dict:
    """Devuelve un dict con la forma que produce la herramienta de la IA."""
    return {
        "resumen_para_medico": "Resumen de prueba.",
        "diagnostico_diferencial": [
            {"posible_causa": "Causa A", "razonamiento": "porque sí", "probabilidad": "media"}
        ],
        "nivel_urgencia": nivel,
        "banderas_rojas": [],
        "especialidad_sugerida": especialidad,
        "recomendaciones_preliminares": ["Sugerencia de prueba"],
        "mensaje_para_paciente": "Mensaje cálido de prueba.",
    }


@pytest.fixture
def evaluacion():
    return EvaluacionIA.desde_tool_input(datos_evaluacion())


# --- Cliente de Claude FALSO (no hace llamadas reales) ---
def bloque_texto(texto: str) -> SimpleNamespace:
    return SimpleNamespace(type="text", text=texto)


def bloque_tool(entrada: dict) -> SimpleNamespace:
    return SimpleNamespace(
        type="tool_use", name="registrar_evaluacion", input=entrada
    )


class _FakeMessages:
    def __init__(self, respuestas):
        self._respuestas = list(respuestas)
        self.llamadas = []

    def create(self, **kwargs):
        self.llamadas.append(kwargs)
        contenido = self._respuestas.pop(0)
        return SimpleNamespace(content=contenido)


def fake_client(respuestas):
    """Crea un cliente falso que devuelve, en orden, las listas de bloques dadas."""
    return SimpleNamespace(messages=_FakeMessages(respuestas))
