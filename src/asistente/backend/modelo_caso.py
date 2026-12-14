"""El 'caso clínico' completo: lo que viaja del dispositivo al portal médico.

Reúne todo lo que el especialista necesita para revisar a distancia (paciente,
signos vitales, síntomas, evaluación preliminar de la IA) más la respuesta del
médico. Incluye serialización a/desde dict para guardarlo en la base de datos y
enviarlo por la red (store-and-forward).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime

from ..ia.cerebro import CausaProbable, EvaluacionIA
from ..triaje.modelo import Paciente, SignosVitales, Urgencia


# --- Conversores auxiliares (mantienen la (de)serialización en un solo lugar) ---
def _paciente_a_dict(p: Paciente) -> dict:
    return {"nombre": p.nombre, "edad": p.edad}


def _signos_a_dict(s: SignosVitales | None) -> dict | None:
    if s is None:
        return None
    return {
        "frecuencia_cardiaca": s.frecuencia_cardiaca,
        "saturacion_oxigeno": s.saturacion_oxigeno,
        "temperatura": s.temperatura,
        "momento": s.momento.isoformat(),
    }


def _signos_de_dict(d: dict | None) -> SignosVitales | None:
    if d is None:
        return None
    return SignosVitales(
        frecuencia_cardiaca=d.get("frecuencia_cardiaca"),
        saturacion_oxigeno=d.get("saturacion_oxigeno"),
        temperatura=d.get("temperatura"),
        momento=datetime.fromisoformat(d["momento"]),
    )


def _evaluacion_a_dict(ev: EvaluacionIA) -> dict:
    # Misma forma que espera EvaluacionIA.desde_tool_input (simétrico).
    return {
        "resumen_para_medico": ev.resumen_para_medico,
        "diagnostico_diferencial": [
            {
                "posible_causa": c.posible_causa,
                "razonamiento": c.razonamiento,
                "probabilidad": c.probabilidad,
            }
            for c in ev.diagnostico_diferencial
        ],
        "nivel_urgencia": ev.nivel_urgencia.name,
        "banderas_rojas": ev.banderas_rojas,
        "especialidad_sugerida": ev.especialidad_sugerida,
        "recomendaciones_preliminares": ev.recomendaciones_preliminares,
        "mensaje_para_paciente": ev.mensaje_para_paciente,
    }


@dataclass
class RespuestaMedico:
    """Lo que el médico responde tras revisar el caso."""

    medico: str
    diagnostico_confirmado: str
    tratamiento_autorizado: str
    notas_para_paciente: str
    fecha: datetime = field(default_factory=datetime.now)

    def a_dict(self) -> dict:
        return {
            "medico": self.medico,
            "diagnostico_confirmado": self.diagnostico_confirmado,
            "tratamiento_autorizado": self.tratamiento_autorizado,
            "notas_para_paciente": self.notas_para_paciente,
            "fecha": self.fecha.isoformat(),
        }

    @classmethod
    def de_dict(cls, d: dict) -> "RespuestaMedico":
        return cls(
            medico=d["medico"],
            diagnostico_confirmado=d["diagnostico_confirmado"],
            tratamiento_autorizado=d["tratamiento_autorizado"],
            notas_para_paciente=d["notas_para_paciente"],
            fecha=datetime.fromisoformat(d["fecha"]),
        )


# Estados del caso en el flujo store-and-forward.
PENDIENTE = "pendiente"      # esperando revisión médica
RESPONDIDO = "respondido"    # el médico ya respondió


@dataclass
class CasoClinico:
    """Paquete completo del caso, identificado por un id corto."""

    paciente: Paciente
    evaluacion: EvaluacionIA
    signos_vitales: SignosVitales | None = None
    sintomas: list[str] = field(default_factory=list)
    # Foto opcional de la lesión/herida: {"media_type": ..., "datos_b64": ...}
    imagen: dict | None = None
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    creado: datetime = field(default_factory=datetime.now)
    estado: str = PENDIENTE
    respuesta_medico: RespuestaMedico | None = None

    @classmethod
    def con_imagen_bytes(
        cls, datos: bytes, media_type: str, **kwargs
    ) -> "CasoClinico":
        """Crea un caso codificando una imagen en bytes a base64."""
        import base64

        imagen = {
            "media_type": media_type,
            "datos_b64": base64.standard_b64encode(datos).decode("ascii"),
        }
        return cls(imagen=imagen, **kwargs)

    @property
    def urgencia(self) -> Urgencia:
        return self.evaluacion.nivel_urgencia

    def a_dict(self) -> dict:
        return {
            "id": self.id,
            "creado": self.creado.isoformat(),
            "estado": self.estado,
            "paciente": _paciente_a_dict(self.paciente),
            "signos_vitales": _signos_a_dict(self.signos_vitales),
            "sintomas": self.sintomas,
            "imagen": self.imagen,
            "evaluacion": _evaluacion_a_dict(self.evaluacion),
            "respuesta_medico": (
                self.respuesta_medico.a_dict() if self.respuesta_medico else None
            ),
        }

    @classmethod
    def de_dict(cls, d: dict) -> "CasoClinico":
        respuesta = d.get("respuesta_medico")
        return cls(
            id=d["id"],
            creado=datetime.fromisoformat(d["creado"]),
            estado=d.get("estado", PENDIENTE),
            paciente=Paciente(
                nombre=d["paciente"]["nombre"], edad=d["paciente"].get("edad")
            ),
            signos_vitales=_signos_de_dict(d.get("signos_vitales")),
            sintomas=d.get("sintomas", []),
            imagen=d.get("imagen"),
            evaluacion=EvaluacionIA.desde_tool_input(d["evaluacion"]),
            respuesta_medico=RespuestaMedico.de_dict(respuesta) if respuesta else None,
        )
