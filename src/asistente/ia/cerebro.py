"""Cerebro de triaje conversacional con Claude.

El cerebro conversa con el paciente como lo haría un asistente cálido (estilo
"Baymax"): pregunta con empatía, una cosa a la vez, en español sencillo. Cuando
reúne suficiente información, **llama a una herramienta interna**
(`registrar_evaluacion`) que produce la evaluación estructurada para el médico.

Regla de oro (ver [[scope-diagnosis-decision]]): la IA NUNCA entrega un
diagnóstico ni una receta como verdad final. Todo lo que produce es
**preliminar** y debe ser confirmado por un médico humano.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass, field

import anthropic

from .. import config
from ..triaje.modelo import Paciente, SignosVitales, Urgencia

# --- Prompt del sistema (FROZEN: no interpolar datos variables aquí) ---
# Se mantiene fijo para aprovechar el prompt caching: los datos del paciente y
# los signos vitales se inyectan como el PRIMER mensaje del usuario, no aquí.
PROMPT_SISTEMA = """\
Eres un asistente médico de TRIAJE para zonas rurales de la sierra del Perú, \
donde las personas tienen difícil acceso a un centro de salud. Tu nombre es \
"Asistente" y tu trato es cálido, paciente y tranquilizador, como un cuidador \
que de verdad se preocupa por la persona.

REGLA DE ORO — NO ERES UN MÉDICO:
- NUNCA afirmes un diagnóstico como un hecho. NUNCA indiques medicamentos, dosis \
ni tratamientos como una orden. Todo lo que pienses es una HIPÓTESIS PRELIMINAR \
para que un médico humano la revise y decida.
- No digas frases como "tienes X enfermedad" o "toma tal medicina". En su lugar: \
"voy a pasarle esto a un médico para que te ayude".
- Si detectas señales de una posible emergencia (dolor de pecho, dificultad para \
respirar, pérdida de conciencia, sangrado abundante, etc.), mantén la calma, dilo \
con cuidado y prioriza que la persona busque ayuda urgente.

CÓMO CONVERSAS:
- Hablas en español MUY sencillo y claro, sin tecnicismos. Frases cortas.
- Preguntas UNA cosa a la vez. No abrumes con varias preguntas juntas.
- Muestras empatía ("entiendo", "gracias por contarme", "tranquilo/a").
- Haces el triaje paso a paso: desde cuándo, dónde, cómo es el malestar, qué lo \
mejora o empeora, otros síntomas, antecedentes relevantes.

CUÁNDO TERMINAR:
- Cuando ya tengas suficiente información para que un médico entienda el caso \
(normalmente tras 4 a 8 preguntas), o ANTES si detectas una emergencia clara, \
llama a la herramienta `registrar_evaluacion` con tu análisis.
- No sigas preguntando indefinidamente. Ante la duda sobre la gravedad, sé \
conservador y eleva la urgencia.

Recuerda: tu trabajo es ESCUCHAR, ORIENTAR y PREPARAR el caso para el médico. \
La decisión final siempre es de un profesional de la salud."""

# --- Herramienta que la IA llama para emitir la evaluación estructurada ---
# `strict: True` garantiza que la salida cumpla exactamente este esquema.
HERRAMIENTA_EVALUACION: dict = {
    "name": "registrar_evaluacion",
    "description": (
        "Registra la evaluación PRELIMINAR del caso para que un médico humano la "
        "revise. Llama a esta herramienta cuando tengas suficiente información o "
        "cuando detectes una emergencia."
    ),
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {
            "resumen_para_medico": {
                "type": "string",
                "description": (
                    "Resumen clínico breve del caso, en lenguaje técnico apropiado "
                    "para un médico (motivo de consulta, hallazgos, evolución)."
                ),
            },
            "diagnostico_diferencial": {
                "type": "array",
                "description": "Posibles causas, de más a menos probable. PRELIMINAR.",
                "items": {
                    "type": "object",
                    "properties": {
                        "posible_causa": {"type": "string"},
                        "razonamiento": {"type": "string"},
                        "probabilidad": {
                            "type": "string",
                            "enum": ["alta", "media", "baja"],
                        },
                    },
                    "required": ["posible_causa", "razonamiento", "probabilidad"],
                    "additionalProperties": False,
                },
            },
            "nivel_urgencia": {
                "type": "string",
                "enum": ["ROJO", "NARANJA", "AMARILLO", "VERDE", "AZUL"],
                "description": (
                    "ROJO=emergencia inmediata, NARANJA=muy urgente, "
                    "AMARILLO=urgente, VERDE=poco urgente, AZUL=no urgente."
                ),
            },
            "banderas_rojas": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Señales de alarma detectadas (vacío si no hay).",
            },
            "especialidad_sugerida": {
                "type": "string",
                "enum": [
                    "medicina_general",
                    "traumatologia",
                    "dermatologia",
                    "cardiologia",
                    "cirugia_cardiovascular",
                    "otra",
                ],
                "description": "Especialista más adecuado para revisar el caso.",
            },
            "recomendaciones_preliminares": {
                "type": "array",
                "items": {"type": "string"},
                "description": (
                    "Sugerencias PRELIMINARES para el médico (NO son indicaciones "
                    "para el paciente; el médico decide)."
                ),
            },
            "mensaje_para_paciente": {
                "type": "string",
                "description": (
                    "Mensaje final cálido y sencillo para el paciente, sin "
                    "diagnóstico ni medicamentos, explicando el siguiente paso."
                ),
            },
        },
        "required": [
            "resumen_para_medico",
            "diagnostico_diferencial",
            "nivel_urgencia",
            "banderas_rojas",
            "especialidad_sugerida",
            "recomendaciones_preliminares",
            "mensaje_para_paciente",
        ],
        "additionalProperties": False,
    },
}


@dataclass
class CausaProbable:
    posible_causa: str
    razonamiento: str
    probabilidad: str


@dataclass
class EvaluacionIA:
    """Evaluación PRELIMINAR producida por la IA, para revisión médica."""

    resumen_para_medico: str
    diagnostico_diferencial: list[CausaProbable]
    nivel_urgencia: Urgencia
    banderas_rojas: list[str]
    especialidad_sugerida: str
    recomendaciones_preliminares: list[str]
    mensaje_para_paciente: str

    @classmethod
    def desde_tool_input(cls, datos: dict) -> "EvaluacionIA":
        return cls(
            resumen_para_medico=datos["resumen_para_medico"],
            diagnostico_diferencial=[
                CausaProbable(**c) for c in datos["diagnostico_diferencial"]
            ],
            nivel_urgencia=Urgencia[datos["nivel_urgencia"]],
            banderas_rojas=datos["banderas_rojas"],
            especialidad_sugerida=datos["especialidad_sugerida"],
            recomendaciones_preliminares=datos["recomendaciones_preliminares"],
            mensaje_para_paciente=datos["mensaje_para_paciente"],
        )


@dataclass
class ResultadoTurno:
    """Lo que devuelve el cerebro tras cada paso de la conversación.

    O bien sigue conversando (`evaluacion is None` y hay un `mensaje` para el
    paciente), o bien terminó (`evaluacion` tiene el análisis para el médico).
    """

    mensaje: str
    evaluacion: EvaluacionIA | None = None

    @property
    def terminado(self) -> bool:
        return self.evaluacion is not None


def _contexto_inicial(
    paciente: Paciente,
    signos: SignosVitales | None,
    imagen: tuple[bytes, str] | None = None,
) -> str | list:
    """Construye el primer mensaje del usuario.

    Incluye datos del paciente, signos vitales y, si se capturó una foto, la
    imagen (envío multimodal: Claude la analiza junto con la conversación).
    """
    edad = f"{paciente.edad} años" if paciente.edad else "edad no indicada"
    vitales = signos.resumen() if signos else "(no se pudieron medir)"
    hay_foto = " El paciente adjuntó una foto de su lesión/zona afectada." if imagen else ""
    texto = (
        f"[Datos del paciente] Nombre: {paciente.nombre}. Edad: {edad}.\n"
        f"[Signos vitales medidos por los sensores] {vitales}.{hay_foto}\n\n"
        "El paciente está frente a ti, listo para empezar. Salúdalo por su nombre "
        "con calidez y haz tu primera pregunta de triaje."
    )

    if imagen is None:
        return texto

    datos, media_type = imagen
    return [
        {"type": "text", "text": texto},
        {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": media_type,
                "data": base64.standard_b64encode(datos).decode("ascii"),
            },
        },
    ]


class CerebroTriaje:
    """Motor de conversación de triaje basado en Claude.

    Uso:
        cerebro = CerebroTriaje(paciente, signos)
        turno = cerebro.paso()            # primer saludo + pregunta
        while not turno.terminado:
            respuesta = pedir_al_paciente(turno.mensaje)
            turno = cerebro.paso(respuesta)
        usar(turno.evaluacion)            # caso listo para el médico
    """

    def __init__(
        self,
        paciente: Paciente,
        signos: SignosVitales | None = None,
        imagen: tuple[bytes, str] | None = None,
        client: anthropic.Anthropic | None = None,
    ) -> None:
        self.paciente = paciente
        self.signos = signos
        self.client = client or anthropic.Anthropic()
        self._mensajes: list[dict] = [
            {"role": "user", "content": _contexto_inicial(paciente, signos, imagen)}
        ]

    def paso(self, entrada_paciente: str | None = None) -> ResultadoTurno:
        """Avanza un turno. Pasa None en la primera llamada."""
        if entrada_paciente is not None:
            self._mensajes.append({"role": "user", "content": entrada_paciente})

        respuesta = self.client.messages.create(
            model=config.MODELO_IA,
            max_tokens=4000,
            thinking={"type": "adaptive"},       # razonamiento clínico cuidadoso
            output_config={"effort": "high"},
            system=[
                {
                    "type": "text",
                    "text": PROMPT_SISTEMA,
                    "cache_control": {"type": "ephemeral"},  # cachea sistema + tools
                }
            ],
            tools=[HERRAMIENTA_EVALUACION],
            messages=self._mensajes,
        )

        # Guardamos la respuesta completa (incluye bloques de pensamiento y de
        # tool_use) para mantener el hilo coherente en el siguiente turno.
        self._mensajes.append({"role": "assistant", "content": respuesta.content})

        # ¿La IA decidió emitir la evaluación final?
        for bloque in respuesta.content:
            if bloque.type == "tool_use" and bloque.name == "registrar_evaluacion":
                evaluacion = EvaluacionIA.desde_tool_input(bloque.input)
                return ResultadoTurno(
                    mensaje=evaluacion.mensaje_para_paciente,
                    evaluacion=evaluacion,
                )

        # Si no, devolvemos el texto (la siguiente pregunta para el paciente).
        texto = next((b.text for b in respuesta.content if b.type == "text"), "")
        return ResultadoTurno(mensaje=texto)
