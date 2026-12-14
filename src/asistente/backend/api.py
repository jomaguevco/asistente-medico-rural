"""Portal médico y API del backend (FastAPI).

Dos caras:
- **API (JSON)** para el dispositivo: enviar casos y consultar respuestas.
- **Portal (HTML)** para los médicos: ver la cola de casos por urgencia, abrir un
  caso y responder (confirmar diagnóstico, autorizar tratamiento).

Ejecutar:
    python -m uvicorn src.asistente.backend.api:app --reload
Luego abre http://127.0.0.1:8000 en el navegador.
"""

from __future__ import annotations

import html

from fastapi import Body, FastAPI, Form
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from ..ia.cerebro import EvaluacionIA
from ..triaje.modelo import Paciente, Urgencia
from . import almacen
from .modelo_caso import CasoClinico, RespuestaMedico, _signos_de_dict

app = FastAPI(title="Asistente Médico Rural — Portal médico")

# Color por nivel de urgencia (para el portal).
_COLOR_URGENCIA = {
    Urgencia.ROJO: "#c0392b",
    Urgencia.NARANJA: "#e67e22",
    Urgencia.AMARILLO: "#d4ac0d",
    Urgencia.VERDE: "#27ae60",
    Urgencia.AZUL: "#2980b9",
}


def _esc(texto: object) -> str:
    return html.escape(str(texto))


# ----------------------------- API (JSON) -----------------------------
@app.post("/api/casos")
def crear_caso(payload: dict = Body(...)) -> JSONResponse:
    """El dispositivo envía un caso nuevo. Devuelve el id asignado."""
    caso = CasoClinico(
        paciente=Paciente(
            nombre=payload["paciente"]["nombre"],
            edad=payload["paciente"].get("edad"),
        ),
        evaluacion=EvaluacionIA.desde_tool_input(payload["evaluacion"]),
        signos_vitales=_signos_de_dict(payload.get("signos_vitales")),
        sintomas=payload.get("sintomas", []),
    )
    almacen.guardar(caso)
    return JSONResponse({"id": caso.id, "estado": caso.estado}, status_code=201)


@app.get("/api/casos")
def api_listar(estado: str | None = None) -> list[dict]:
    return [c.a_dict() for c in almacen.listar(estado=estado)]


@app.get("/api/casos/{caso_id}")
def api_obtener(caso_id: str) -> JSONResponse:
    caso = almacen.obtener(caso_id)
    if caso is None:
        return JSONResponse({"error": "no encontrado"}, status_code=404)
    return JSONResponse(caso.a_dict())


@app.post("/api/casos/{caso_id}/respuesta")
def api_responder(caso_id: str, payload: dict = Body(...)) -> JSONResponse:
    caso = almacen.responder(caso_id, RespuestaMedico(**payload))
    if caso is None:
        return JSONResponse({"error": "no encontrado"}, status_code=404)
    return JSONResponse(caso.a_dict())


# ----------------------------- Portal (HTML) -----------------------------
_ESTILO = """
<style>
  body { font-family: system-ui, sans-serif; max-width: 880px; margin: 1.5rem auto;
         padding: 0 1rem; color: #222; }
  h1 { font-size: 1.4rem; } a { color: #2980b9; text-decoration: none; }
  .caso { border: 1px solid #ddd; border-radius: 8px; padding: .8rem 1rem;
          margin: .6rem 0; display: flex; justify-content: space-between; align-items: center; }
  .badge { color: #fff; padding: .15rem .6rem; border-radius: 999px; font-size: .8rem;
           font-weight: 600; white-space: nowrap; }
  .resp { background: #eafaf1; border-left: 4px solid #27ae60; padding: .6rem 1rem;
          border-radius: 6px; }
  .box { background: #f7f9fa; border-radius: 8px; padding: .8rem 1rem; margin: .8rem 0; }
  label { display:block; margin-top:.6rem; font-weight:600; font-size:.9rem; }
  input, textarea { width:100%; padding:.5rem; border:1px solid #ccc; border-radius:6px;
                    font-family:inherit; box-sizing:border-box; }
  button { margin-top:.8rem; background:#27ae60; color:#fff; border:0; padding:.6rem 1.2rem;
           border-radius:6px; font-size:1rem; cursor:pointer; }
  .aviso { font-size:.85rem; color:#666; }
</style>
"""


def _pagina(titulo: str, cuerpo: str) -> HTMLResponse:
    return HTMLResponse(
        f"<!doctype html><html lang='es'><head><meta charset='utf-8'>"
        f"<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>{_esc(titulo)}</title>{_ESTILO}</head><body>{cuerpo}</body></html>"
    )


def _badge(urg: Urgencia) -> str:
    return (
        f"<span class='badge' style='background:{_COLOR_URGENCIA[urg]}'>"
        f"{_esc(urg.name)}</span>"
    )


@app.get("/", response_class=HTMLResponse)
def portal_inicio() -> HTMLResponse:
    casos = almacen.listar()
    if not casos:
        cuerpo = (
            "<h1>🩺 Portal médico</h1><p>No hay casos todavía.</p>"
            "<p class='aviso'>Sugerencia: genera casos de ejemplo con "
            "<code>python -m src.asistente.backend.seed</code></p>"
        )
        return _pagina("Portal médico", cuerpo)

    filas = []
    for c in casos:
        edad = f"{c.paciente.edad} años" if c.paciente.edad else "—"
        marca = " ✅" if c.estado == "respondido" else ""
        filas.append(
            f"<div class='caso'><div><a href='/caso/{c.id}'>"
            f"<b>{_esc(c.paciente.nombre)}</b></a> ({edad}) · "
            f"{_esc(c.evaluacion.especialidad_sugerida.replace('_', ' '))}"
            f"<br><span class='aviso'>{_esc(c.evaluacion.resumen_para_medico[:90])}…{marca}</span>"
            f"</div>{_badge(c.urgencia)}</div>"
        )
    cuerpo = (
        "<h1>🩺 Portal médico — casos</h1>"
        "<p class='aviso'>Ordenados por urgencia. Toda evaluación es PRELIMINAR; "
        "tú confirmas el diagnóstico y autorizas el tratamiento.</p>"
        + "".join(filas)
    )
    return _pagina("Portal médico", cuerpo)


@app.get("/caso/{caso_id}", response_class=HTMLResponse)
def portal_caso(caso_id: str) -> HTMLResponse:
    c = almacen.obtener(caso_id)
    if c is None:
        return _pagina("No encontrado", "<h1>Caso no encontrado</h1><a href='/'>Volver</a>")

    ev = c.evaluacion
    edad = f"{c.paciente.edad} años" if c.paciente.edad else "edad no indicada"
    signos = c.signos_vitales.resumen() if c.signos_vitales else "—"

    dif = "".join(
        f"<li><b>[{_esc(x.probabilidad)}]</b> {_esc(x.posible_causa)}"
        f"<br><span class='aviso'>{_esc(x.razonamiento)}</span></li>"
        for x in ev.diagnostico_diferencial
    )
    banderas = (
        "<ul>" + "".join(f"<li>{_esc(b)}</li>" for b in ev.banderas_rojas) + "</ul>"
        if ev.banderas_rojas
        else "<p class='aviso'>Ninguna.</p>"
    )
    recs = (
        "<ul>" + "".join(f"<li>{_esc(r)}</li>" for r in ev.recomendaciones_preliminares) + "</ul>"
        if ev.recomendaciones_preliminares
        else "<p class='aviso'>Ninguna.</p>"
    )

    encabezado = (
        f"<a href='/'>← Volver</a><h1>{_esc(c.paciente.nombre)} ({edad}) {_badge(c.urgencia)}</h1>"
        f"<p class='aviso'>Caso {c.id} · {c.creado:%Y-%m-%d %H:%M} · "
        f"sugerido para {_esc(ev.especialidad_sugerida.replace('_',' '))}</p>"
    )

    if c.imagen:
        foto = (
            "<div class='box'><b>Foto enviada por el paciente:</b><br>"
            f"<img alt='foto del paciente' style='max-width:320px;border-radius:8px;margin-top:.5rem' "
            f"src='data:{_esc(c.imagen['media_type'])};base64,{c.imagen['datos_b64']}'></div>"
        )
    else:
        foto = ""

    detalle = (
        foto
        + f"<div class='box'><b>Signos vitales:</b> {_esc(signos)}<br>"
        f"<b>Síntomas referidos:</b> {_esc(', '.join(c.sintomas) or '—')}</div>"
        f"<div class='box'><b>Resumen (IA, preliminar):</b><br>{_esc(ev.resumen_para_medico)}</div>"
        f"<div class='box'><b>Diagnóstico diferencial (PRELIMINAR):</b><ul>{dif}</ul></div>"
        f"<div class='box'><b>Banderas rojas:</b>{banderas}</div>"
        f"<div class='box'><b>Sugerencias para el médico (PRELIMINARES):</b>{recs}</div>"
    )

    if c.respuesta_medico:
        r = c.respuesta_medico
        cuerpo_resp = (
            f"<div class='resp'><b>✅ Respondido por {_esc(r.medico)}</b> "
            f"({r.fecha:%Y-%m-%d %H:%M})<br>"
            f"<b>Diagnóstico confirmado:</b> {_esc(r.diagnostico_confirmado)}<br>"
            f"<b>Tratamiento autorizado:</b> {_esc(r.tratamiento_autorizado)}<br>"
            f"<b>Notas para el paciente:</b> {_esc(r.notas_para_paciente)}</div>"
        )
    else:
        cuerpo_resp = (
            f"<h2>Tu respuesta</h2>"
            f"<form method='post' action='/caso/{c.id}/responder'>"
            "<label>Tu nombre<input name='medico' required></label>"
            "<label>Diagnóstico confirmado<input name='diagnostico_confirmado' required></label>"
            "<label>Tratamiento autorizado<textarea name='tratamiento_autorizado' rows='3' required></textarea></label>"
            "<label>Notas para el paciente<textarea name='notas_para_paciente' rows='2' required></textarea></label>"
            "<button type='submit'>Confirmar y enviar al paciente</button></form>"
        )

    return _pagina(f"Caso {c.id}", encabezado + detalle + cuerpo_resp)


@app.post("/caso/{caso_id}/responder")
def portal_responder(
    caso_id: str,
    medico: str = Form(...),
    diagnostico_confirmado: str = Form(...),
    tratamiento_autorizado: str = Form(...),
    notas_para_paciente: str = Form(...),
) -> RedirectResponse:
    almacen.responder(
        caso_id,
        RespuestaMedico(
            medico=medico,
            diagnostico_confirmado=diagnostico_confirmado,
            tratamiento_autorizado=tratamiento_autorizado,
            notas_para_paciente=notas_para_paciente,
        ),
    )
    return RedirectResponse(url=f"/caso/{caso_id}", status_code=303)
