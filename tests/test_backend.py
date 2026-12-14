"""Pruebas del backend: serialización del caso y almacenamiento (store-and-forward)."""

from __future__ import annotations

from src.asistente.backend import almacen
from src.asistente.backend.modelo_caso import (
    PENDIENTE,
    RESPONDIDO,
    CasoClinico,
    RespuestaMedico,
)
from src.asistente.triaje.modelo import Urgencia

from .conftest import datos_evaluacion


def _caso(paciente, evaluacion, **kwargs) -> CasoClinico:
    return CasoClinico(paciente=paciente, evaluacion=evaluacion, **kwargs)


def test_caso_serializacion_round_trip(paciente, signos_normales, evaluacion):
    caso = _caso(paciente, evaluacion, signos_vitales=signos_normales, sintomas=["tos"])
    copia = CasoClinico.de_dict(caso.a_dict())
    assert copia.id == caso.id
    assert copia.paciente.nombre == caso.paciente.nombre
    assert copia.urgencia == caso.urgencia
    assert copia.sintomas == ["tos"]
    assert copia.signos_vitales.frecuencia_cardiaca == 72


def test_caso_con_imagen_round_trip(paciente, evaluacion):
    caso = CasoClinico.con_imagen_bytes(
        datos=b"bytes-de-imagen", media_type="image/png",
        paciente=paciente, evaluacion=evaluacion,
    )
    assert caso.imagen["media_type"] == "image/png"
    copia = CasoClinico.de_dict(caso.a_dict())
    assert copia.imagen == caso.imagen


def test_guardar_y_obtener(bd_temporal, paciente, evaluacion):
    caso = _caso(paciente, evaluacion)
    almacen.guardar(caso)
    recuperado = almacen.obtener(caso.id)
    assert recuperado is not None
    assert recuperado.id == caso.id
    assert recuperado.estado == PENDIENTE


def test_obtener_inexistente_devuelve_none(bd_temporal):
    assert almacen.obtener("no-existe") is None


def test_listar_ordena_por_urgencia(bd_temporal, paciente):
    from src.asistente.ia.cerebro import EvaluacionIA

    almacen.guardar(_caso(paciente, EvaluacionIA.desde_tool_input(datos_evaluacion("VERDE"))))
    almacen.guardar(_caso(paciente, EvaluacionIA.desde_tool_input(datos_evaluacion("ROJO"))))
    almacen.guardar(_caso(paciente, EvaluacionIA.desde_tool_input(datos_evaluacion("AMARILLO"))))

    casos = almacen.listar()
    urgencias = [c.urgencia for c in casos]
    assert urgencias == [Urgencia.ROJO, Urgencia.AMARILLO, Urgencia.VERDE]


def test_responder_marca_respondido(bd_temporal, paciente, evaluacion):
    caso = _caso(paciente, evaluacion)
    almacen.guardar(caso)

    respuesta = RespuestaMedico(
        medico="Dra. Prueba",
        diagnostico_confirmado="Dx confirmado",
        tratamiento_autorizado="Tratamiento X",
        notas_para_paciente="Cuídese.",
    )
    actualizado = almacen.responder(caso.id, respuesta)
    assert actualizado.estado == RESPONDIDO
    assert actualizado.respuesta_medico.medico == "Dra. Prueba"

    # El filtro por estado debe reflejar el cambio.
    assert len(almacen.listar(estado=PENDIENTE)) == 0
    assert len(almacen.listar(estado=RESPONDIDO)) == 1
