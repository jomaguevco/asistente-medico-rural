# Hardware: lista de materiales y conexiones

> ⚠️ **Los precios son REFERENCIALES** (orden de magnitud, ~2026, mercado peruano)
> y varían por proveedor, importación y tipo de cambio. **Cotiza con tiendas
> locales** (p. ej. en Lima: tiendas de electrónica/robótica) antes de poner cifras
> en tu tesis. Úsalos solo para dimensionar el presupuesto.

## Lista de materiales

| # | Componente | Función en el proyecto | Costo ref. (S/) |
|---|------------|------------------------|-----------------|
| 1 | **Raspberry Pi 4B (4 GB)** | Cerebro del dispositivo | 350 – 480 |
| 2 | MicroSD 32 GB (clase 10) | Sistema operativo y datos | 30 – 60 |
| 3 | Fuente USB-C oficial (5V/3A) | Alimentación estable de la Pi | 40 – 70 |
| 4 | **Sensor MAX30102** | Frecuencia cardíaca + SpO₂ | 15 – 35 |
| 5 | **Sensor MLX90614** (sin contacto) | Temperatura corporal | 50 – 100 |
| 6 | **Cámara Raspberry Pi** (Module 3 o v2) | Fotos de piel/heridas | 100 – 190 |
| 7 | Pantalla táctil 7" *(opcional)* | Interfaz para el paciente | 150 – 320 |
| 8 | Cables Dupont + protoboard | Conexiones de prueba | 20 – 45 |
| 9 | Case / caja protectora | Protección del equipo | 30 – 70 |
| 10 | Disipadores / ventilador *(opcional)* | Refrigeración de la Pi | 15 – 40 |
| 11 | Conectividad: módem/datos *(según zona)* | Sincronizar casos | variable |
| 12 | Batería / power bank *(opcional)* | Autonomía sin red eléctrica | 60 – 180 |

**Estimado base (sin opcionales):** ~ S/ 600 – 950.
**Estimado con pantalla y batería:** ~ S/ 850 – 1450.

> Para la sustentación conviene presentar **dos escenarios** (mínimo viable vs.
> completo) y justificar cada componente con su objetivo específico.

## Conexiones (cableado)

Ambos sensores usan el **bus I²C** y comparten los mismos 4 pines de la Pi (cada
sensor tiene una dirección I²C distinta, así que no chocan):

| Pin del sensor | Pin físico de la Pi | Señal |
|----------------|---------------------|-------|
| VIN / VCC | Pin 1 (o Pin 17) | 3.3 V |
| GND | Pin 6 (o Pin 9/14…) | Tierra |
| SDA | **Pin 3** (GPIO 2) | Datos I²C |
| SCL | **Pin 5** (GPIO 3) | Reloj I²C |

Direcciones I²C típicas (para verificar con `i2cdetect -y 1`):
- **MAX30102** → `0x57`
- **MLX90614** → `0x5A`

La **cámara** se conecta al puerto **CSI** (cable plano), no al I²C.

```
        Raspberry Pi 4B (cabecera GPIO)
        ┌───────────────────────────┐
  3.3V ─┤1   2├─ 5V                  │
  SDA ──┤3   4├─ 5V                  │   MAX30102  ─┐
  SCL ──┤5   6├─ GND                 │   MLX90614  ─┼─ comparten SDA/SCL/3.3V/GND
        ┤7  ...│                     │             ─┘
        └───────────────────────────┘
        Puerto CSI ── cable plano ── Cámara
```

## Puesta a punto en la Raspberry Pi

```bash
# 1. Habilitar I²C y la cámara
sudo raspi-config        # Interface Options -> I2C: enable ; Camera/Legacy: enable

# 2. Verificar que el SO ve los sensores
sudo apt install -y i2c-tools
i2cdetect -y 1           # deberían aparecer 0x57 y 0x5a

# 3. Dependencias de hardware (solo en la Pi)
sudo apt install -y python3-picamera2
pip install adafruit-circuitpython-mlx90614 max30102

# 4. Instalar el proyecto y sus dependencias
pip install -r requirements.txt
```

Cuando el programa detecta que corre sobre una Raspberry Pi
(`config.es_raspberry_pi()`), usa automáticamente los sensores y la cámara
**reales** (`sensores/real.py`, `camara/real.py`). En tu PC usa los **simulados**.
Para forzar simulación en la Pi durante pruebas: `export USAR_SENSORES_SIMULADOS=1`.

## Calibración (importante para la tesis)

- La **temperatura** del MLX90614 debe contrastarse con un termómetro clínico.
- La **FC y SpO₂** del MAX30102 requieren un algoritmo de procesamiento de señal
  y **calibración contra un pulsioxímetro comercial**; documenta este proceso y
  su margen de error como parte de los resultados.
