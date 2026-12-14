# Diagramas (Anexo A)

Diagramas en formato **Mermaid**. Se renderizan automáticamente en GitHub y en
muchos editores Markdown. Para exportarlos como imagen (para el documento Word),
puedes usar https://mermaid.live (pegar el código y descargar PNG/SVG).

---

## A.1. Arquitectura general (tres capas)

```mermaid
flowchart LR
    subgraph DISPOSITIVO["Dispositivo — Raspberry Pi 4B (en el pueblo)"]
        S["Sensores<br/>FC · SpO2 · Temperatura"]
        C["Cámara<br/>lesiones / heridas"]
        T["Triaje con IA (LLM)<br/>conversación multimodal"]
        Q["Cola local<br/>(funciona offline)"]
        S --> T
        C --> T
        T --> Q
    end

    subgraph BACKEND["Backend (servidor / nube)"]
        API["API REST (FastAPI)"]
        DB[("Base de datos<br/>SQLite — casos")]
        API --> DB
    end

    subgraph PORTAL["Portal médico (web)"]
        L["Lista de casos<br/>ordenada por urgencia"]
        V["Validación del médico<br/>confirma Dx · autoriza Tx"]
        L --> V
    end

    Q -->|"store-and-forward<br/>(cuando hay señal)"| API
    API --> L
    V -->|"respuesta del médico"| API
    API -->|"vuelve al paciente"| Q
```

---

## A.2. Flujo de un caso (diagrama de secuencia)

```mermaid
sequenceDiagram
    actor P as Paciente
    participant D as Dispositivo (Pi)
    participant IA as Claude (LLM)
    participant B as Backend
    participant M as Médico

    P->>D: Llega con un malestar
    D->>D: Mide signos vitales
    D->>P: ¿Tienes una lesión que mostrar?
    P->>D: Toma una foto
    D->>IA: Signos + foto + inicio de conversación
    loop Triaje conversacional
        IA->>P: Pregunta (empática, sencilla)
        P->>IA: Responde
    end
    IA->>D: registrar_evaluacion (diferencial, urgencia,<br/>especialidad — PRELIMINAR)
    IA->>P: Mensaje cálido (sin diagnóstico)
    D->>B: Envía el "paquete del caso"
    B->>M: Notifica caso según especialidad/urgencia
    M->>B: Confirma diagnóstico y autoriza tratamiento
    B->>D: Devuelve la indicación validada
    D->>P: Entrega la respuesta del médico
```

---

## A.3. Modelo de datos (clases principales)

```mermaid
classDiagram
    class CasoClinico {
        +str id
        +datetime creado
        +str estado
        +list~str~ sintomas
        +dict imagen
    }
    class Paciente {
        +str nombre
        +int edad
    }
    class SignosVitales {
        +int frecuencia_cardiaca
        +int saturacion_oxigeno
        +float temperatura
        +datetime momento
    }
    class EvaluacionIA {
        +str resumen_para_medico
        +Urgencia nivel_urgencia
        +str especialidad_sugerida
        +list~str~ banderas_rojas
        +list~str~ recomendaciones_preliminares
        +str mensaje_para_paciente
    }
    class CausaProbable {
        +str posible_causa
        +str razonamiento
        +str probabilidad
    }
    class RespuestaMedico {
        +str medico
        +str diagnostico_confirmado
        +str tratamiento_autorizado
        +str notas_para_paciente
        +datetime fecha
    }

    CasoClinico --> Paciente
    CasoClinico --> SignosVitales
    CasoClinico --> EvaluacionIA
    CasoClinico --> RespuestaMedico
    EvaluacionIA --> "1..*" CausaProbable
```

---

## A.4. Clasificación de urgencia (triaje de 5 niveles)

```mermaid
flowchart TD
    A["Caso evaluado<br/>(signos + síntomas + imagen)"] --> B{¿Banderas rojas<br/>críticas?}
    B -->|Sí| ROJO["🔴 ROJO<br/>Emergencia — atención inmediata"]
    B -->|No| C{¿Signos vitales<br/>peligrosos?}
    C -->|Sí| NARANJA["🟠 NARANJA<br/>Muy urgente"]
    C -->|No| D{¿Alteración<br/>moderada / fiebre?}
    D -->|Sí| AMARILLO["🟡 AMARILLO<br/>Urgente"]
    D -->|No| E{¿Requiere<br/>valoración médica?}
    E -->|Sí| VERDE["🟢 VERDE<br/>Poco urgente"]
    E -->|No| AZUL["🔵 AZUL<br/>No urgente / orientación"]
```

---

## A.5. Capa de abstracción de hardware

```mermaid
flowchart TD
    APP["Aplicación de triaje"] --> FAB["obtener_sensores() / obtener_camara()"]
    FAB --> Q{"¿Corre en<br/>Raspberry Pi?"}
    Q -->|"No (PC)"| MOCK["Implementación SIMULADA<br/>(desarrollo y pruebas)"]
    Q -->|"Sí (Pi)"| REAL["Implementación REAL<br/>(sensores / cámara físicos)"]
    MOCK -.implementan.-> IFACE["Interfaz común<br/>(LectorSignosVitales / Camara)"]
    REAL -.implementan.-> IFACE
```
