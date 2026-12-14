<p align="center">
  <img src=".github/banner.svg" alt="Asistente Médico Rural: Triaje y telemedicina con IA, con un médico siempre en el bucle" width="100%">
</p>

# Asistente Médico Rural ("Baymax")

Asistente médico de **triaje y telemedicina** para zonas rurales de la sierra del Perú.
Corre sobre **Raspberry Pi 4B** con sensores (pulso/SpO2, temperatura) y cámara.

> **Principio rector — médico en el bucle (human-in-the-loop):**
> El asistente **mide, conversa, razona y sugiere**, pero **NUNCA da un diagnóstico
> ni una receta como veredicto final**. Toda sugerencia es *preliminar* y debe ser
> **confirmada por un médico humano** antes de llegar al paciente.

## Arquitectura (3 capas)

```
Dispositivo (Raspberry Pi 4B)  ->  Backend con IA (nube)  ->  Portal médico
  sensores + triaje local            resumen + diferencial      los médicos revisan,
  funciona offline, encola           + urgencia + banderas       confirman y autorizan
```

## Estado actual

- [x] Estructura del proyecto
- [x] Capa de abstracción de sensores (simulados — corre en cualquier PC)
- [x] Modelo de datos + niveles de urgencia + banderas rojas
- [x] Demo conversacional por consola
- [x] Integración con IA (Claude API) para el triaje conversacional
- [x] Backend + portal para los médicos (store-and-forward con SQLite)
- [x] Captura y análisis de imágenes (triaje multimodal: Claude ve la foto)
- [ ] Sensores y cámara reales en la Raspberry Pi

## Cómo ejecutar los demos (en tu PC, sin hardware)

**Triaje con reglas fijas** (no necesita internet ni API key):

```powershell
python -m src.asistente.app.cli
```

**Triaje conversacional con IA** (Claude conduce la conversación):

```powershell
$env:ANTHROPIC_API_KEY = "sk-ant-..."   # consíguela en https://console.anthropic.com
python -m src.asistente.app.cli_ia
```

Ambos usan sensores **simulados**, así que funcionan en Windows/Mac/Linux sin la Raspberry.

**Portal médico** (donde los médicos reciben y responden los casos):

```powershell
python -m src.asistente.backend.seed              # casos de ejemplo (no necesita API key)
python -m uvicorn src.asistente.backend.api:app   # abre http://127.0.0.1:8000
```

El demo con IA (`cli_ia`) guarda automáticamente cada caso en este portal, e
incluye la foto del paciente si se capturó una.

> Para probar el análisis de imágenes con una **foto real** en vez de la sintética:
> `$env:IMAGEN_DEMO = "C:\ruta\a\tu\foto.jpg"` antes de correr `cli_ia`.

## Estructura

```
src/asistente/
  config.py              # configuración y detección de entorno (PC vs Raspberry)
  sensores/
    base.py              # interfaz abstracta de un sensor
    mock.py              # sensores simulados (para desarrollo en PC)
    real.py              # sensores reales de la Pi (MAX30102, MLX90614)
  triaje/
    modelo.py            # estructuras: Paciente, SignosVitales, Caso, Urgencia
    banderas_rojas.py    # detección de emergencias a partir de signos/síntomas
  camara/
    base.py              # interfaz abstracta de la cámara
    mock.py              # cámara simulada (genera una imagen, o usa IMAGEN_DEMO)
    # real.py            # cámara de la Raspberry Pi (picamera2)
  ia/
    cerebro.py           # triaje conversacional MULTIMODAL con Claude (ve la foto)
  backend/
    modelo_caso.py       # el "caso clínico" completo + serialización
    almacen.py           # almacenamiento SQLite (cola store-and-forward)
    api.py               # API JSON (dispositivo) + portal HTML (médicos)
    seed.py              # casos de ejemplo para probar el portal
  app/
    cli.py               # demo por consola con reglas fijas
    cli_ia.py            # demo por consola con IA (Claude)
```

## Pruebas automatizadas

```powershell
pip install -r requirements-dev.txt
pytest
```

Cubren la lógica de triaje, los sensores/cámara simulados, el cerebro de IA (con
un cliente de Claude falso, sin gastar API), la serialización, el almacenamiento
y la API/portal. No requieren API key ni hardware.

## Documentación (carpeta `docs/`)

- `diagramas.md` — diagramas de arquitectura, flujo del caso y modelo de datos
- `hardware.md` — lista de materiales, costos referenciales y cableado

## Aviso

Software académico. **No es un dispositivo médico certificado** y no sustituye
la atención de un profesional de la salud.

---

<p align="center">
  <sub>Hecho por <a href="https://github.com/jomaguevco">José Mariano Guevara</a> · Chiclayo, Perú</sub>
</p>
