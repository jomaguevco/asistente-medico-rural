"""Demo conversacional CON IA (Claude) del Asistente Médico.

A diferencia de `cli.py` (reglas fijas), aquí Claude conduce la conversación de
triaje y produce una evaluación preliminar para el médico.

Ejecutar:
  1. Consigue una API key en https://console.anthropic.com
  2. En PowerShell:  $env:ANTHROPIC_API_KEY = "sk-ant-..."
  3.  python -m src.asistente.app.cli_ia

IMPORTANTE: la IA orienta y prepara el caso; NO diagnostica ni receta. Un médico
humano siempre revisa y decide.
"""

from __future__ import annotations

import sys

for _flujo in (sys.stdout, sys.stdin):
    if hasattr(_flujo, "reconfigure"):
        _flujo.reconfigure(encoding="utf-8", errors="replace")

from .. import config
from ..camara import obtener_camara
from ..ia import CerebroTriaje, EvaluacionIA
from ..sensores import obtener_sensores
from ..triaje.modelo import Paciente


def _preguntar(texto: str) -> str:
    return input(f"  {texto} ").strip().lstrip("﻿")


def _registrar_paciente() -> Paciente:
    print("\n— Primero, cuéntame quién eres —")
    nombre = _preguntar("¿Cómo te llamas?") or "Paciente"
    edad_txt = _preguntar("¿Cuántos años tienes? (Enter si no sabes)")
    edad = int(edad_txt) if edad_txt.isdigit() else None
    return Paciente(nombre=nombre, edad=edad)


def _mostrar_evaluacion(ev: EvaluacionIA) -> None:
    print("\n" + "=" * 64)
    print("  EVALUACIÓN PRELIMINAR  (para revisión de un médico — NO es definitiva)")
    print("=" * 64)
    print(f"  Urgencia    : {ev.nivel_urgencia.etiqueta}")
    print(f"  Especialidad: {ev.especialidad_sugerida.replace('_', ' ')}")
    print(f"\n  Resumen para el médico:\n    {ev.resumen_para_medico}")

    print("\n  Diagnóstico diferencial (PRELIMINAR):")
    for causa in ev.diagnostico_diferencial:
        print(f"    • [{causa.probabilidad}] {causa.posible_causa}")
        print(f"        {causa.razonamiento}")

    if ev.banderas_rojas:
        print("\n  Banderas rojas:")
        for bandera in ev.banderas_rojas:
            print(f"    - {bandera}")

    if ev.recomendaciones_preliminares:
        print("\n  Sugerencias para el médico (PRELIMINARES, el médico decide):")
        for rec in ev.recomendaciones_preliminares:
            print(f"    - {rec}")
    print("=" * 64)
    print("  Este caso se enviaría ahora a un médico especialista para su revisión.")


def main() -> None:
    print("\n╔══════════════════════════════════════════════════════════╗")
    print("║   Asistente Médico Rural  —  triaje con IA (Claude)       ║")
    print("╚══════════════════════════════════════════════════════════╝")

    if not config.HAY_API_KEY:
        print(
            "\n  ⚠️  No encuentro la API key de Anthropic.\n"
            "     Para usar el cerebro de IA:\n"
            "       1. Consigue una key en https://console.anthropic.com\n"
            '       2. Ejecuta:  $env:ANTHROPIC_API_KEY = "sk-ant-..."\n'
            "       3. Vuelve a correr este programa.\n"
            "     (Mientras tanto, puedes probar la versión sin IA con:\n"
            "       python -m src.asistente.app.cli )"
        )
        return

    paciente = _registrar_paciente()

    print("\n— Midiendo signos vitales, quédate quieto un momento... —")
    sensores = obtener_sensores()
    try:
        signos = sensores.medir()
    finally:
        sensores.cerrar()
    print(f"  Listo: {signos.resumen()}")

    # Foto opcional (lesión de piel, herida, etc.) — entra al triaje multimodal.
    imagen = None
    quiere_foto = _preguntar(
        "¿Tienes alguna lesión, herida o mancha que quieras mostrar con la cámara? (s/n)"
    )
    if quiere_foto.lower().startswith("s"):
        camara = obtener_camara()
        try:
            imagen = camara.capturar()
        finally:
            camara.cerrar()
        print(f"  📷 Foto capturada ({len(imagen[0])} bytes, {imagen[1]}).")

    cerebro = CerebroTriaje(paciente, signos, imagen=imagen)
    print("\n  (Escribe tus respuestas. El asistente irá preguntando.)\n")

    import anthropic

    try:
        turno = cerebro.paso()  # primer saludo + pregunta
        while not turno.terminado:
            print(f"  🤍 {turno.mensaje}")
            respuesta = _preguntar(">")
            if not respuesta:
                respuesta = "(el paciente no respondió)"
            turno = cerebro.paso(respuesta)

        # Mensaje final cálido + evaluación para el médico
        print(f"\n  🤍 {turno.mensaje}")
        _mostrar_evaluacion(turno.evaluacion)

        # Guardar el caso en el portal médico (store-and-forward local).
        from ..backend import almacen
        from ..backend.modelo_caso import CasoClinico

        if imagen is not None:
            caso = CasoClinico.con_imagen_bytes(
                datos=imagen[0],
                media_type=imagen[1],
                paciente=paciente,
                evaluacion=turno.evaluacion,
                signos_vitales=signos,
            )
        else:
            caso = CasoClinico(
                paciente=paciente, evaluacion=turno.evaluacion, signos_vitales=signos
            )
        almacen.guardar(caso)
        print(f"\n  📨 Caso {caso.id} guardado. Los médicos lo verán en el portal:")
        print("       python -m uvicorn src.asistente.backend.api:app")
        print("\n  Recuerda: yo solo te oriento. Quien decide siempre es un médico. 💙")

    except anthropic.AuthenticationError:
        print("\n  ⚠️  La API key no es válida. Revisa ANTHROPIC_API_KEY.")
    except anthropic.APIError as e:
        print(f"\n  ⚠️  Error al hablar con la IA: {e}")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n\n  (sesión interrumpida)")
