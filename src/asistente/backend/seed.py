"""Genera casos de ejemplo para probar el portal médico sin necesitar la IA.

Ejecutar:  python -m src.asistente.backend.seed
"""

from __future__ import annotations

from ..ia.cerebro import EvaluacionIA
from ..triaje.modelo import Paciente, SignosVitales
from . import almacen
from .modelo_caso import CasoClinico

_EJEMPLOS = [
    {
        "paciente": Paciente("Don Justo Mamani", 68),
        "signos": SignosVitales(frecuencia_cardiaca=104, saturacion_oxigeno=93, temperatura=36.8),
        "sintomas": ["dolor de pecho opresivo", "se me va el aire al caminar"],
        "eval": {
            "resumen_para_medico": "Varón 68a con dolor torácico opresivo de ~1h, disnea de esfuerzo, FC 104, SpO2 93%. Sospecha de síndrome coronario agudo.",
            "diagnostico_diferencial": [
                {"posible_causa": "Síndrome coronario agudo", "razonamiento": "Dolor opresivo, edad, disnea y taquicardia.", "probabilidad": "alta"},
                {"posible_causa": "Angina estable", "razonamiento": "Posible si el dolor cede con reposo.", "probabilidad": "media"},
            ],
            "nivel_urgencia": "ROJO",
            "banderas_rojas": ["Dolor torácico opresivo", "Disnea de esfuerzo", "SpO2 93%"],
            "especialidad_sugerida": "cardiologia",
            "recomendaciones_preliminares": ["Considerar ECG urgente", "Evaluar traslado inmediato a centro con capacidad cardiológica"],
            "mensaje_para_paciente": "Don Justo, su caso es urgente. Ya estoy avisando a un médico y conviene buscar ayuda lo antes posible. Tranquilo, no está solo.",
        },
    },
    {
        "paciente": Paciente("Rosa Quispe", 34),
        "signos": SignosVitales(frecuencia_cardiaca=78, saturacion_oxigeno=98, temperatura=37.0),
        "sintomas": ["mancha en la piel del brazo que crece", "pica a veces"],
        "eval": {
            "resumen_para_medico": "Mujer 34a con lesión cutánea en antebrazo de crecimiento progresivo, prurito intermitente. Signos vitales normales. Requiere valoración dermatológica con imagen.",
            "diagnostico_diferencial": [
                {"posible_causa": "Dermatitis/eccema", "razonamiento": "Prurito y lesión localizada.", "probabilidad": "media"},
                {"posible_causa": "Lesión pigmentada a vigilar", "razonamiento": "Crecimiento progresivo justifica revisión por imagen.", "probabilidad": "media"},
            ],
            "nivel_urgencia": "VERDE",
            "banderas_rojas": [],
            "especialidad_sugerida": "dermatologia",
            "recomendaciones_preliminares": ["Solicitar foto de la lesión con regla de referencia", "Valorar regla ABCDE"],
            "mensaje_para_paciente": "Rosa, no parece urgente. Voy a enviar tu caso, con una foto, a un dermatólogo para que lo revise con calma y te oriente.",
        },
    },
    {
        "paciente": Paciente("Mateo Huamán", 9),
        "signos": SignosVitales(frecuencia_cardiaca=110, saturacion_oxigeno=97, temperatura=39.1),
        "sintomas": ["fiebre alta desde ayer", "dolor de garganta"],
        "eval": {
            "resumen_para_medico": "Niño 9a con fiebre 39.1°C de ~1 día y odinofagia. SpO2 normal. Probable faringitis; vigilar evolución e hidratación.",
            "diagnostico_diferencial": [
                {"posible_causa": "Faringitis (viral o bacteriana)", "razonamiento": "Fiebre + dolor de garganta.", "probabilidad": "alta"},
            ],
            "nivel_urgencia": "AMARILLO",
            "banderas_rojas": ["Fiebre 39.1°C"],
            "especialidad_sugerida": "medicina_general",
            "recomendaciones_preliminares": ["Valorar examen de garganta", "Vigilar signos de alarma e hidratación"],
            "mensaje_para_paciente": "El caso de Mateo necesita que lo vea un médico pronto. Voy a enviarlo ahora mismo.",
        },
    },
]


def sembrar() -> None:
    almacen.inicializar()
    for e in _EJEMPLOS:
        caso = CasoClinico(
            paciente=e["paciente"],
            evaluacion=EvaluacionIA.desde_tool_input(e["eval"]),
            signos_vitales=e["signos"],
            sintomas=e["sintomas"],
        )
        almacen.guardar(caso)
        print(f"  Caso {caso.id}: {caso.paciente.nombre} [{caso.urgencia.name}]")
    print(f"\n  Listo. {len(_EJEMPLOS)} casos en {almacen.RUTA_BD}")
    print("  Inicia el portal con:")
    print("    python -m uvicorn src.asistente.backend.api:app")


if __name__ == "__main__":
    sembrar()
