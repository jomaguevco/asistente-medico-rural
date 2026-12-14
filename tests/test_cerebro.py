"""Pruebas del cerebro de triaje, usando un cliente de Claude falso.

No se hace ninguna llamada real a la API: el cliente falso devuelve respuestas
predefinidas, así probamos la LÓGICA de conducción de la conversación.
"""

from __future__ import annotations

from src.asistente import config
from src.asistente.ia.cerebro import CerebroTriaje, EvaluacionIA
from src.asistente.triaje.modelo import Urgencia

from .conftest import bloque_texto, bloque_tool, datos_evaluacion, fake_client


def test_evaluacion_desde_tool_input():
    ev = EvaluacionIA.desde_tool_input(datos_evaluacion(nivel="ROJO", especialidad="cardiologia"))
    assert ev.nivel_urgencia == Urgencia.ROJO
    assert ev.especialidad_sugerida == "cardiologia"
    assert ev.diagnostico_diferencial[0].probabilidad == "media"


def test_primer_paso_devuelve_pregunta(paciente, signos_normales):
    client = fake_client([[bloque_texto("¿Desde cuándo te sientes así?")]])
    cerebro = CerebroTriaje(paciente, signos_normales, client=client)
    turno = cerebro.paso()
    assert not turno.terminado
    assert turno.evaluacion is None
    assert "Desde cuándo" in turno.mensaje


def test_conversacion_hasta_evaluacion(paciente, signos_normales):
    client = fake_client(
        [
            [bloque_texto("¿Desde cuándo te sientes así?")],
            [bloque_tool(datos_evaluacion(nivel="AMARILLO"))],
        ]
    )
    cerebro = CerebroTriaje(paciente, signos_normales, client=client)

    turno1 = cerebro.paso()
    assert not turno1.terminado

    turno2 = cerebro.paso("Desde ayer en la tarde")
    assert turno2.terminado
    assert turno2.evaluacion is not None
    assert turno2.evaluacion.nivel_urgencia == Urgencia.AMARILLO
    # El mensaje final para el paciente es el de la evaluación.
    assert turno2.mensaje == turno2.evaluacion.mensaje_para_paciente


def test_usa_el_modelo_y_caching_configurados(paciente, signos_normales):
    client = fake_client([[bloque_texto("hola")]])
    cerebro = CerebroTriaje(paciente, signos_normales, client=client)
    cerebro.paso()

    kwargs = client.messages.llamadas[0]
    assert kwargs["model"] == config.MODELO_IA
    # El prompt de sistema debe estar cacheado (prompt caching).
    assert kwargs["system"][0]["cache_control"]["type"] == "ephemeral"
    # La herramienta de evaluación debe estar disponible.
    assert any(t["name"] == "registrar_evaluacion" for t in kwargs["tools"])


def test_mensaje_inicial_sin_imagen_es_texto(paciente, signos_normales):
    client = fake_client([[bloque_texto("hola")]])
    cerebro = CerebroTriaje(paciente, signos_normales, client=client)
    contenido = cerebro._mensajes[0]["content"]
    assert isinstance(contenido, str)


def test_mensaje_inicial_con_imagen_es_multimodal(paciente, signos_normales):
    client = fake_client([[bloque_texto("hola")]])
    imagen = (b"\x89PNG_falso", "image/png")
    cerebro = CerebroTriaje(paciente, signos_normales, imagen=imagen, client=client)
    contenido = cerebro._mensajes[0]["content"]
    assert isinstance(contenido, list)
    tipos = [b["type"] for b in contenido]
    assert tipos == ["text", "image"]
    assert contenido[1]["source"]["type"] == "base64"
    assert contenido[1]["source"]["media_type"] == "image/png"
