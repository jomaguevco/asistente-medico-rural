"""Demo conversacional por consola del Asistente Médico.

Flujo:
  1. Saluda y registra al paciente.
  2. Mide signos vitales (sensores simulados en PC, reales en la Pi).
  3. Pregunta por los síntomas.
  4. Calcula urgencia y detecta banderas rojas.
  5. Arma el "paquete del caso" que se enviaría al médico.

Ejecutar:  python -m src.asistente.app.cli

IMPORTANTE: este demo NO diagnostica ni receta. Solo orienta y prepara el caso
para que un médico humano lo revise (principio de "médico en el bucle").
"""

from __future__ import annotations

import sys

# La consola de Windows suele usar cp1252 y no puede imprimir cajas/emojis.
# Forzamos UTF-8 (con 'replace' como red de seguridad) para no fallar nunca.
for _flujo in (sys.stdout, sys.stdin):
    if hasattr(_flujo, "reconfigure"):
        _flujo.reconfigure(encoding="utf-8", errors="replace")

from .. import config
from ..sensores import obtener_sensores
from ..triaje import banderas_rojas
from ..triaje.modelo import Caso, Paciente, Urgencia


def _preguntar(texto: str) -> str:
    """Pregunta al paciente y devuelve la respuesta sin espacios sobrantes.

    Quita también el BOM (\\ufeff) que algunos terminales/redirecciones meten
    al inicio de la primera línea.
    """
    return input(f"  {texto} ").strip().lstrip("﻿")


def _registrar_paciente() -> Paciente:
    print("\n— Primero, cuéntame quién eres —")
    nombre = _preguntar("¿Cómo te llamas?") or "Paciente"
    edad_txt = _preguntar("¿Cuántos años tienes? (Enter si no sabes)")
    edad = int(edad_txt) if edad_txt.isdigit() else None
    return Paciente(nombre=nombre, edad=edad)


def _recoger_sintomas() -> list[str]:
    print("\n— Cuéntame qué sientes —")
    print("  (escribe un síntoma y Enter; deja vacío y Enter para terminar)")
    sintomas: list[str] = []
    while True:
        sintoma = _preguntar(f"Síntoma {len(sintomas) + 1}:")
        if not sintoma:
            break
        sintomas.append(sintoma)
    return sintomas


def _construir_caso(paciente: Paciente) -> Caso:
    caso = Caso(paciente=paciente)

    # 1) Signos vitales
    print("\n— Voy a medir tus signos vitales, quédate quieto un momento... —")
    sensores = obtener_sensores()
    try:
        caso.signos_vitales = sensores.medir()
    finally:
        sensores.cerrar()
    print(f"  Listo: {caso.signos_vitales.resumen()}")

    # 2) Síntomas
    caso.sintomas = _recoger_sintomas()

    # 3) Evaluación (signos + síntomas) -> urgencia + banderas rojas
    urg_signos, banderas_signos = banderas_rojas.evaluar_signos_vitales(
        caso.signos_vitales
    )
    urg_sintomas, banderas_sintomas = banderas_rojas.evaluar_sintomas(caso.sintomas)

    caso.banderas_rojas = banderas_signos + banderas_sintomas
    # La urgencia final es la más alta (número más bajo) de ambas evaluaciones.
    caso.urgencia = Urgencia(min(urg_signos, urg_sintomas))
    return caso


def _mostrar_paquete(caso: Caso) -> None:
    print("\n" + "=" * 60)
    print("  PAQUETE DEL CASO  (esto es lo que recibiría el médico)")
    print("=" * 60)
    edad = f"{caso.paciente.edad} años" if caso.paciente.edad else "edad no indicada"
    print(f"  Paciente : {caso.paciente.nombre} ({edad})")
    print(f"  Fecha    : {caso.creado:%Y-%m-%d %H:%M}")
    print(f"  Signos   : {caso.signos_vitales.resumen()}")
    print(f"  Síntomas : {', '.join(caso.sintomas) or '(ninguno reportado)'}")
    print(f"  Urgencia : {caso.urgencia.etiqueta}")
    if caso.banderas_rojas:
        print("  Banderas rojas:")
        for bandera in caso.banderas_rojas:
            print(f"    - {bandera}")
    print("=" * 60)


def _mensaje_para_paciente(caso: Caso) -> None:
    print()
    if caso.urgencia <= Urgencia.NARANJA:
        print("  ⚠️  Tu caso parece URGENTE. Estoy avisando a un médico de inmediato.")
        print("     Si puedes, busca ayuda en el centro de salud más cercano YA.")
    elif caso.urgencia == Urgencia.AMARILLO:
        print("  Tu caso necesita revisión médica pronto. Voy a enviarlo a un médico.")
    else:
        print("  Por lo que me cuentas, no parece urgente. Igual enviaré tu caso a un")
        print("  médico para que lo revise y te dé una recomendación.")
    print("\n  Recuerda: yo solo te oriento. Quien decide siempre es un médico. 💙")


def main() -> None:
    modo = "REALES (Raspberry Pi)" if config.USAR_SENSORES_REALES else "SIMULADOS (PC)"
    print("\n╔══════════════════════════════════════════════════════════╗")
    print("║   Asistente Médico Rural  —  demo de triaje                ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print(f"  [sensores: {modo}]")

    paciente = _registrar_paciente()
    print(f"\n  Hola, {paciente.nombre}. Estoy aquí para ayudarte. 🤍")

    caso = _construir_caso(paciente)
    _mostrar_paquete(caso)
    _mensaje_para_paciente(caso)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n\n  (sesión interrumpida)")
