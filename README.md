# Gestor Ahorro IA

Gestor Ahorro IA (Savings AI Platform) es una aplicación web académica para la gestión y el análisis del ahorro personal. Permite importar movimientos financieros, clasificarlos, consultar un dashboard, generar previsiones mensuales y recibir recomendaciones financieras explicables.

Proyecto desarrollado como Trabajo Fin de Máster (TFM) del Máster en Data Science.

## Estado del proyecto

MVP funcional completado.

El backend, el frontend y la infraestructura Docker permiten completar el flujo principal con autenticación, cuentas, movimientos, importación, dashboard, previsiones y recomendaciones.

## Funcionalidades

### Autenticación

- Registro e inicio de sesión.
- Sesión mediante JWT.
- Rutas frontend protegidas.
- Perfil de usuario de solo lectura.
- Cierre de sesión.

### Cuentas

- Creación, consulta y modificación del nombre.
- Activación o desactivación de cuentas.
- Alta con nombre, banco, tipo, moneda y saldo inicial.
- Saldo actualizado mediante movimientos.
- Eliminación lógica.
- Las monedas no se convierten automáticamente.

El frontend no permite modificar el banco, tipo, moneda ni saldo inicial después del alta.

### Movimientos

- Consulta por cuenta.
- Creación manual.
- Edición de movimientos manuales.
- Eliminación de movimientos manuales.
- Los movimientos importados se identifican en la interfaz.
- Los movimientos importados permiten editar las notas, pero no pueden eliminarse desde el frontend.
- El saldo de la cuenta se actualiza al crear, modificar o eliminar movimientos manuales.

### Importación

- Archivos CSV, XLS y XLSX.
- Selección manual o arrastrar y soltar.
- Validación de extensión y estructura.
- Archivos temporales seguros que se eliminan al finalizar.
- HTTP 400 para archivos ilegibles o malformados.
- HTTP 422 para columnas requeridas ausentes o estructura incompatible.
- Comprobación de propiedad de la cuenta antes de procesar.
- Detección de duplicados basada en la identificación existente.

La compatibilidad depende de la estructura de columnas admitida por el importador: fecha, descripción/concepto e importe. No se garantiza soporte universal para cualquier extracto bancario.

### Categorización y clasificación

- Normalización inicial de descripciones.
- Motor de reglas.
- Fallback de inferencia ML para resultados de baja confianza.
- Categorías compatibles con etiquetas INE en metadatos.
- Estados y fuentes de clasificación gestionados en el backend.
- Corrección administrativa disponible en herramientas internas.

El usuario no corrige categorías desde el frontend.

### Machine Learning

La plataforma ML dispone de módulos separados para:

- Preparación y ampliación de datasets.
- Entrenamiento y evaluación de clasificadores.
- Exportación de artefactos de inferencia.
- Inferencia de clasificación en el backend.

El pipeline puede utilizar TF-IDF y clasificación supervisada con scikit-learn, incluyendo Logistic Regression. El entrenamiento final y las métricas definitivas deben documentarse una vez ampliados y revisados los datos autorizados.

### Forecast

- Previsión mensual de ingresos, gastos, flujo neto y saldo.
- Horizonte de 12 meses.
- Resúmenes acumulados a 3, 6 y 12 meses.
- Método estacional `seasonal_naive_monthly`.
- Necesidad de histórico suficiente y consecutivo.
- Una cuenta por consulta; las monedas no se agregan entre sí.

Las previsiones son estimaciones y no garantizan resultados futuros.

### Recomendaciones

- Análisis por moneda y cuentas activas del usuario.
- Ventana temporal basada en los meses naturales completos disponibles.
- Ingresos, gastos, flujo neto y tasa de ahorro.
- Cobertura de categorización.
- Distribución del gasto por categoría.
- Reglas deterministas para ahorro, concentración de gasto y gasto discrecional.
- Metadatos de clasificación INE sin comparación poblacional.

Las recomendaciones no constituyen asesoramiento financiero.

## Frontend

El frontend está organizado en las siguientes áreas:

- Autenticación y navegación protegida.
- Cuentas.
- Movimientos e importación.
- Dashboard.
- Forecast.
- Recomendaciones.
- Perfil de solo lectura.

Stack:

- React 18
- Vite 6
- React Router 7
- Axios
- Recharts
- Vitest
- React Testing Library
- CSS propio

Las versiones anteriores corresponden a las versiones declaradas en `frontend/package.json`.

## Backend

Tecnologías utilizadas:

- FastAPI
- SQLAlchemy async
- PostgreSQL
- Pydantic
- python-jose
- passlib/bcrypt
- pandas
- openpyxl y xlrd
- scikit-learn
- Docker y Docker Compose

## Arquitectura

```text
Frontend React
    -> API REST FastAPI
    -> Services
    -> Repositories
    -> PostgreSQL

ml-platform
    -> entrenamiento y evaluación
    -> artefactos exportados
    -> inferencia desde el backend
```

## Estructura principal

```text
backend/       API, servicios, repositorios y tests
frontend/      aplicación React
ml-platform/   entrenamiento, evaluación y artefactos ML
docs/          documentación técnica e histórica
data/          directorios de datos
docker/        archivos auxiliares de contenedores
docker-compose.yml
README.md
```

## Puesta en marcha

Desde la raíz del repositorio, con Docker Desktop y Docker Compose:

```powershell
docker compose up -d --build
```

Puertos locales:

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000`
- PostgreSQL: `5432`

La configuración local sensible se proporciona mediante `.env`. No se incluyen valores de producción ni secretos en el repositorio.

## Tests

Backend:

```powershell
docker compose exec -T backend python -m unittest discover -s app/tests -v
docker compose exec -T backend python -m compileall -q app
```

Frontend:

```powershell
docker compose exec -T frontend npm test
docker compose exec -T frontend npm run build
```

En las últimas validaciones del MVP se contabilizaron 88 pruebas backend y 78 frontend. Estas cifras son informativas y pueden cambiar al añadir cobertura.

## Seguridad y privacidad

- JWT requerido en endpoints protegidos.
- Aislamiento de usuarios en cuentas, movimientos e importaciones.
- Respuestas neutrales 404 para recursos ajenos.
- Restricción de extensiones y limpieza de temporales.
- Eliminación lógica para cuentas y movimientos.
- Documentación pública anonimizada mediante el proceso R01.

El MVP no debe considerarse production-ready sin una revisión adicional de secretos, despliegue, autenticación y almacenamiento de datos.

## Limitaciones deliberadas del MVP

- Sin conversión automática entre divisas.
- Forecast limitado por la disponibilidad de al menos 24 meses completos y consecutivos.
- Recomendaciones basadas en reglas internas, no en asesoramiento financiero.
- Importación dependiente de una estructura compatible.
- Perfil de solo lectura.
- El frontend no expone entrenamiento ni datasets.
- El frontend no permite corregir categorías.
- Los movimientos importados no pueden eliminarse desde el frontend.
- Sin modo oscuro.

## Próximos pasos

- Obtener o ampliar ejemplos de movimientos autorizados y anonimizados.
- Regenerar el dataset definitivo.
- Ejecutar el entrenamiento y la evaluación final de M05.
- Consolidar métricas y documentación académica final.
- Revisar autenticación, configuración y secretos para una eventual versión de producción.

## Documentación

- `docs/CONTEXTO_COPILOT.md`: continuidad técnica y decisiones vigentes.
- `docs/MVP_SESSION_*.md`: registro histórico de sesiones.
