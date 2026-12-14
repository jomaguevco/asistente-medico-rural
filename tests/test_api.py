"""Pruebas de la API y el portal (FastAPI TestClient, sin levantar servidor real)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.asistente.backend import api

from .conftest import datos_evaluacion


@pytest.fixture
def client(bd_temporal):
    # bd_temporal aísla la base; api usa almacen, que ya quedó parcheado.
    return TestClient(api.app)


def _payload(nombre="Juan Pérez", nivel="VERDE"):
    return {
        "paciente": {"nombre": nombre, "edad": 50},
        "signos_vitales": {
            "frecuencia_cardiaca": 80,
            "saturacion_oxigeno": 97,
            "temperatura": 37.0,
            "momento": "2026-05-27T17:00:00",
        },
        "sintomas": ["dolor leve"],
        "evaluacion": datos_evaluacion(nivel=nivel),
    }


def test_dispositivo_crea_caso(client):
    r = client.post("/api/casos", json=_payload())
    assert r.status_code == 201
    cuerpo = r.json()
    assert "id" in cuerpo
    assert cuerpo["estado"] == "pendiente"


def test_listar_casos_por_api(client):
    client.post("/api/casos", json=_payload(nombre="A", nivel="VERDE"))
    client.post("/api/casos", json=_payload(nombre="B", nivel="ROJO"))
    r = client.get("/api/casos")
    assert r.status_code == 200
    casos = r.json()
    assert len(casos) == 2
    # El primero debe ser el ROJO (ordenado por urgencia).
    assert casos[0]["paciente"]["nombre"] == "B"


def test_obtener_caso_inexistente_404(client):
    r = client.get("/api/casos/no-existe")
    assert r.status_code == 404


def test_medico_responde_por_api(client):
    cid = client.post("/api/casos", json=_payload()).json()["id"]
    r = client.post(
        f"/api/casos/{cid}/respuesta",
        json={
            "medico": "Dr. Test",
            "diagnostico_confirmado": "Dx",
            "tratamiento_autorizado": "Tx",
            "notas_para_paciente": "Notas",
        },
    )
    assert r.status_code == 200
    assert r.json()["estado"] == "respondido"
    assert r.json()["respuesta_medico"]["medico"] == "Dr. Test"


def test_portal_inicio_html(client):
    client.post("/api/casos", json=_payload(nombre="María López"))
    r = client.get("/")
    assert r.status_code == 200
    assert "María López" in r.text
    assert "Portal médico" in r.text


def test_portal_detalle_html(client):
    cid = client.post("/api/casos", json=_payload(nombre="Pedro Ríos")).json()["id"]
    r = client.get(f"/caso/{cid}")
    assert r.status_code == 200
    assert "Pedro Ríos" in r.text
    # Debe mostrar el formulario de respuesta del médico.
    assert "Tratamiento autorizado" in r.text


def test_portal_responder_por_formulario(client):
    cid = client.post("/api/casos", json=_payload()).json()["id"]
    r = client.post(
        f"/caso/{cid}/responder",
        data={
            "medico": "Dra. Formulario",
            "diagnostico_confirmado": "Dx form",
            "tratamiento_autorizado": "Tx form",
            "notas_para_paciente": "Notas form",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303  # redirige tras responder
    detalle = client.get(f"/caso/{cid}").text
    assert "Respondido por" in detalle
    assert "Dra. Formulario" in detalle
