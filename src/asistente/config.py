"""Configuración global y detección del entorno de ejecución.

Permite que el MISMO código corra en tu PC (con sensores simulados) y en la
Raspberry Pi (con sensores reales) sin cambios manuales: detectamos si estamos
sobre una Raspberry leyendo el modelo del sistema.
"""

from __future__ import annotations

import os
from pathlib import Path


def es_raspberry_pi() -> bool:
    """Devuelve True si el programa corre sobre una Raspberry Pi.

    Las Raspberry exponen su modelo en /proc/device-tree/model
    (p. ej. "Raspberry Pi 4 Model B Rev 1.4"). En Windows ese archivo
    no existe, así que devolvemos False.
    """
    modelo = Path("/proc/device-tree/model")
    try:
        return "raspberry pi" in modelo.read_text(errors="ignore").lower()
    except OSError:
        return False


# Si USAR_SENSORES_SIMULADOS=1 en el entorno, forzamos simulación aunque
# estuviéramos en una Pi (útil para probar sin tener los sensores conectados).
FORZAR_SIMULACION = os.environ.get("USAR_SENSORES_SIMULADOS") == "1"

USAR_SENSORES_REALES = es_raspberry_pi() and not FORZAR_SIMULACION

# Carpeta donde se guardan los "paquetes de caso" antes de enviarlos al médico.
DIRECTORIO_CASOS = Path(__file__).resolve().parents[2] / "casos"

# --- Configuración de la IA (Claude) ---
# Modelo usado para el triaje conversacional. Opus 4.7 es el más capaz para el
# razonamiento clínico; se puede bajar a "claude-sonnet-4-6" para reducir costos.
MODELO_IA = "claude-opus-4-7"

# La API key se lee de la variable de entorno ANTHROPIC_API_KEY (no se guarda
# en el código). Sirve para saber, antes de llamar, si está configurada.
HAY_API_KEY = bool(os.environ.get("ANTHROPIC_API_KEY"))
