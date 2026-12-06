# Dashboard ENSO

Frontend de Streamlit para pronosticar el precio mayorista mensual de papa superchola. Permite elegir Random Forest o XGBoost y consultar las variantes con ENSO y sin ENSO por separado o compararlas para un mismo mercado y mes.

## Estructura del proyecto

```text
.
├── .streamlit/
│   └── config.toml
├── pyproject.toml
├── render.yaml
└── src/
    ├── streamlit_app.py
    └── enso_dashboard/
        ├── domain/
        │   └── prediction.py
        ├── application/
        │   ├── ports/
        │   │   └── prediction_gateway.py
        │   └── use_cases/
        │       └── request_prediction.py
        ├── infrastructure/
        │   └── repositories/
        │       ├── demo_prediction_gateway.py
        │       └── prediction_api.py
        └── presentation/
            ├── components/
            │   ├── enso_inputs.py
            │   └── prediction_results.py
            └── views/
                └── forecast.py
```

| Ubicación | Qué va aquí |
| --- | --- |
| `domain/` | Entidades, unidades y reglas propias del dominio ENSO. |
| `application/ports/` | Contratos para las fuentes que consultan los casos de uso. |
| `application/use_cases/` | Consultas y cálculos que puede usar cualquier vista. |
| `infrastructure/repositories/` | Cliente HTTP del servicio SIPA y adaptador de demostración. |
| `presentation/views/` | Pantalla que organiza la consulta y sus resultados. |
| `presentation/components/` | Formulario ENSO y presentación de precios y detalles del modelo. |
| `streamlit_app.py` | Punto de entrada que configura Streamlit y conecta las capas. |

La presentación llama a los casos de uso. Los casos de uso operan con entidades del dominio a través de los contratos de aplicación. La infraestructura implementa esos contratos y el punto de entrada selecciona el adaptador.

## Datos de El Niño y conexión con SIPA

Al seleccionar **Con ENSO** o **Comparar ambas variantes**, la aplicación calcula los dos meses de observación a partir del mes objetivo. Para cada mes se ingresan los índices Niño 1+2 y Niño 3.4, en °C, y la fecha en que ambos valores ya estaban disponibles. La demostración permite probar el flujo con valores ficticios.

Configura `PREDICTION_API_URL` con la URL base del servicio Flask, sin `/api/v1/predictions`, antes de iniciar el frontend. En Render se configura en **Environment**. Con esa variable, la interfaz envía el formulario al endpoint `POST /api/v1/predictions` y usa los valores climáticos ingresados por el usuario. La URL base vacía activa la demostración.

## Ejecución local

Con Python 3.12 instalado, ejecuta desde la raíz del repositorio en PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run src/streamlit_app.py
```

Abre [localhost:8501](http://localhost:8501).

El punto de entrada está en `src/`, junto al paquete `enso_dashboard`, para que Streamlit encuentre el código tras instalar las dependencias. Si necesitas instalar también el paquete en tu entorno de desarrollo, ejecuta `python -m pip install -e .` con Python 3.12 o superior. Render instala el paquete y lee las mismas dependencias de `requirements.txt` mediante `pyproject.toml`.

## Despliegue en Render

1. Sube el repositorio con `render.yaml` a un proveedor Git conectado a Render.
2. En Render, selecciona **New → Blueprint**, elige el repositorio y aplica la configuración.
3. Cuando el servicio esté activo, abre la URL que asigna Render.

El Blueprint usa un servicio web Python en el plan gratuito, instala las dependencias, escucha en el puerto que asigna Render y verifica `/_stcore/health`. Consulta la [referencia de Blueprints de Render](https://render.com/docs/blueprint-spec).
