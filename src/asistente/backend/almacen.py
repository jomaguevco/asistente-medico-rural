"""Almacenamiento de casos en SQLite.

Un solo archivo de base de datos, sin servidor aparte: ideal para la Raspberry
Pi y para el modelo store-and-forward (el caso queda guardado hasta que un
médico lo revise). Guardamos el caso completo como JSON, y replicamos urgencia y
estado en columnas para poder ordenar y filtrar rápido.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .. import config
from .modelo_caso import PENDIENTE, RESPONDIDO, CasoClinico, RespuestaMedico

# Por defecto la base vive junto a la carpeta de casos del proyecto.
RUTA_BD = config.DIRECTORIO_CASOS / "casos.db"


def _conectar(ruta: Path | None = None) -> sqlite3.Connection:
    ruta = ruta or RUTA_BD
    ruta.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(ruta)
    con.row_factory = sqlite3.Row
    return con


def inicializar(ruta: Path | None = None) -> None:
    """Crea la tabla si no existe."""
    with _conectar(ruta) as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS casos (
                id        TEXT PRIMARY KEY,
                creado    TEXT NOT NULL,
                urgencia  INTEGER NOT NULL,   -- 1=ROJO .. 5=AZUL (menor = más urgente)
                estado    TEXT NOT NULL,
                datos     TEXT NOT NULL        -- JSON del caso completo
            )
            """
        )


def guardar(caso: CasoClinico, ruta: Path | None = None) -> str:
    """Inserta o actualiza un caso. Devuelve su id."""
    inicializar(ruta)
    with _conectar(ruta) as con:
        con.execute(
            "INSERT OR REPLACE INTO casos (id, creado, urgencia, estado, datos) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                caso.id,
                caso.creado.isoformat(),
                int(caso.urgencia),
                caso.estado,
                json.dumps(caso.a_dict(), ensure_ascii=False),
            ),
        )
    return caso.id


def obtener(caso_id: str, ruta: Path | None = None) -> CasoClinico | None:
    inicializar(ruta)
    with _conectar(ruta) as con:
        fila = con.execute(
            "SELECT datos FROM casos WHERE id = ?", (caso_id,)
        ).fetchone()
    return CasoClinico.de_dict(json.loads(fila["datos"])) if fila else None


def listar(
    estado: str | None = None, ruta: Path | None = None
) -> list[CasoClinico]:
    """Lista casos ordenados por urgencia (más urgente primero), luego por fecha.

    Si se pasa `estado`, filtra por él (p. ej. solo PENDIENTE).
    """
    inicializar(ruta)
    consulta = "SELECT datos FROM casos"
    params: tuple = ()
    if estado is not None:
        consulta += " WHERE estado = ?"
        params = (estado,)
    consulta += " ORDER BY urgencia ASC, creado DESC"
    with _conectar(ruta) as con:
        filas = con.execute(consulta, params).fetchall()
    return [CasoClinico.de_dict(json.loads(f["datos"])) for f in filas]


def responder(
    caso_id: str, respuesta: RespuestaMedico, ruta: Path | None = None
) -> CasoClinico | None:
    """Adjunta la respuesta del médico y marca el caso como respondido."""
    caso = obtener(caso_id, ruta)
    if caso is None:
        return None
    caso.respuesta_medico = respuesta
    caso.estado = RESPONDIDO
    guardar(caso, ruta)
    return caso
