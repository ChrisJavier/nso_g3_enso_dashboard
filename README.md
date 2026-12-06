# Dashboard ENSO

Frontend de Streamlit para pronosticar el precio mayorista mensual de papa superchola. Permite elegir Random Forest o XGBoost y consultar las variantes con ENSO y sin ENSO por separado o compararlas para un mismo mercado y mes.

En los resultados, indica la cantidad a comprar en kilos o quintales de 100 libras para ver el costo estimado en USD según cada precio pronosticado. La cantidad se aplica a los resultados de la consulta actual.

## Estructura del proyecto

```text
.
├── .streamlit/
│   └── config.toml
├── config/
│   ├── dashboard.ini
│   └── render.example.ini
├── pyproject.toml
├── render.yaml
└── src/
    ├── streamlit_app.py
    └── enso_dashboard/
        ├── domain/
        │   ├── catalog.py
        │   ├── prediction.py
        │   └── purchase.py
        ├── application/
        │   ├── ports/
        │   │   └── prediction_gateway.py
        │   └── use_cases/
        │       └── request_prediction.py
        ├── infrastructure/
        │   └── repositories/
        │       ├── demo_prediction_gateway.py
        │       ├── prediction_api.py
        │       └── sqlite_catalog.py
        └── presentation/
            ├── components/
            │   ├── enso_inputs.py
            │   ├── prediction_results.py
            │   └── purchase_estimate.py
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

Los selectores leen la base SQLite de la tesis en modo de solo lectura. El catálogo obtiene los mercados y la cobertura de precios directamente de `dom_market_prices` para la serie piloto SIPA de papa superchola, quintal de 100 libras. Cruza los códigos con `dom_dim_province` y `dom_dim_canton` y consulta los meses en `dom_dim_time`. El formulario muestra los cantones que identifican un solo mercado, porque la API recibe el código de cantón. Los meses de consulta abarcan desde el mes posterior al primer precio hasta el mes posterior al último precio de cada mercado. La API confirma si admite el mercado y si existe un modelo para el corte solicitado.

La configuración del dashboard vive en `config/dashboard.ini`. En la sección `[data]`, `sqlite_path` indica la ruta del archivo SQLite. Las rutas relativas se resuelven desde el directorio de ese INI. La configuración incluida funciona con ambos repositorios en el mismo directorio.

Al seleccionar **Con ENSO** o **Comparar ambas variantes**, la aplicación calcula los dos meses de observación a partir del mes objetivo. Para cada mes se ingresan los índices Niño 1+2 y Niño 3.4, en °C, y la fecha en que ambos valores ya estaban disponibles. El catálogo SQLite actual contiene RONI y carece de fechas de disponibilidad, por lo que la consulta real espera el ingreso de los índices requeridos. La demostración permite probar el flujo con valores ficticios.

En la sección `[prediction]`, asigna a `api_url` la URL base del servicio Flask, sin `/api/v1/predictions`. La URL base vacía activa la demostración.

## Ejecución local

Con Python 3.12 instalado, ejecuta desde la raíz del repositorio en PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run src/streamlit_app.py
```

Abre [localhost:8501](http://localhost:8501).

Para usar una configuración ubicada fuera del repositorio, agrega `-- --config "ruta/al/dashboard.ini"` al comando de arranque.

El punto de entrada está en `src/`, junto al paquete `enso_dashboard`, para que Streamlit encuentre el código tras instalar las dependencias. Si necesitas instalar también el paquete en tu entorno de desarrollo, ejecuta `python -m pip install -e .` con Python 3.12 o superior. Render instala el paquete y lee las mismas dependencias de `requirements.txt` mediante `pyproject.toml`.

## Despliegue en Render

1. Sube el repositorio con `render.yaml` a un proveedor Git conectado a Render.
2. En Render, selecciona **New → Blueprint**, elige el repositorio y aplica la configuración.
3. En **Environment → Secret Files** del servicio del dashboard, agrega `dashboard.ini` basado en `config/render.example.ini`. Render lo monta en `/etc/secrets/dashboard.ini`.
4. En ese `dashboard.ini`, configura `api_url` con la URL base de Flask. La plantilla incluye en `sqlite_url` el enlace al archivo SQLite de la última publicación de GitHub Releases. Puedes cambiarlo ahí para usar una publicación concreta. En cada arranque, Render descarga el archivo y valida el catálogo antes de iniciar Streamlit. Si la base ya está disponible en el servicio, deja `sqlite_url` vacío y apunta `sqlite_path` al archivo existente. [Base SQLite publicada por el backend](https://github.com/ChrisJavier/enso_g3_enso_data_clean/releases/latest/download/fp_pg3_medallon.sqlite)
5. Vuelve a desplegar tras guardar los archivos y abre la URL que asigna Render.

El Blueprint usa un servicio web Python en el plan gratuito, instala las dependencias, escucha en el puerto que asigna Render y verifica `/_stcore/health`. Consulta la [referencia de Blueprints de Render](https://render.com/docs/blueprint-spec).

Si creas el servicio manualmente, usa la raíz del repositorio y copia estos comandos en los campos correspondientes.

**Build Command**

```bash
python -m pip install .
```

**Start Command**

```bash
PYTHONPATH=src python -m enso_dashboard.infrastructure.render_start --config /etc/secrets/dashboard.ini --port "$PORT"
```
