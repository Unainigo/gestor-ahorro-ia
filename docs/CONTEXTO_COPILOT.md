# CONTEXTO_COPILOT.md

# Gestor_Ahorro_IA

Proyecto TFM del Máster en Data Science.

Autor: participante del proyecto

---

# Resumen ejecutivo

Gestor_Ahorro_IA es una plataforma de finanzas personales desarrollada como MVP para el TFM. Permite autenticación, gestión de cuentas y movimientos, importación de extractos compatibles, categorización automática, análisis financiero, previsión mensual y recomendaciones explicables.

Estado actual: MVP funcional completado y publicado. R01, de anonimización de privacidad, y R02, de manejo robusto de errores de importación, están integrados.

Backend terminado:

- M01 importación.
- M02 normalización.
- M03 categorización compatible con INE.
- M04 dataset y exportación.
- M05 infraestructura de entrenamiento/evaluación; la evaluación final todavía requiere ampliar datos autorizados.
- M07 forecast mensual.
- M08 recomendaciones financieras.
- aislamiento por usuario en movimientos e importación.

Frontend terminado:

- F01 autenticación y navegación protegida.
- F02 cuentas, movimientos e importación.
- F03 Dashboard, Forecast, Recomendaciones y Perfil.

---

# Objetivos del TFM

## MVP

Implementar un sistema funcional capaz de:

- Gestionar usuarios.
- Gestionar cuentas bancarias.
- Importar extractos financieros.
- Normalizar movimientos.
- Categorizar gastos.
- Visualizar información financiera.
- Preparar datos para Machine Learning.

## Objetivo avanzado

El proyecto incorpora clasificación automática, forecast mensual y recomendaciones explicables. La comparación con datos oficiales del INE no forma parte del comportamiento actual del MVP: los campos INE se utilizan como metadatos y el aprendizaje continuo no está implementado.

---

# Objetivo diferencial del TFM

El proyecto no pretende ser únicamente un gestor financiero personal.

El objetivo académico es combinar importación, normalización, categorización, previsión y recomendaciones explicables. Una posible evolución académica es comparar posteriormente los patrones del usuario con datos oficiales del Instituto Nacional de Estadística (INE).

El MVP actual no realiza ese benchmark ni afirma que las recomendaciones sean comparaciones poblacionales.

---

# Stack tecnológico

## Backend

- FastAPI
- SQLAlchemy
- PostgreSQL
- Alembic
- Pydantic
- JWT Authentication

## Frontend

- React
- Vite
- JavaScript

## Machine Learning

- Python
- scikit-learn
- TF-IDF
- Logistic Regression
- seasonal naive mensual

## Infraestructura

- Docker
- Docker Compose

---

# Arquitectura general

Gestor_Ahorro_IA/

├── backend/
├── frontend/
├── ml-platform/
├── data/
├── docs/
├── docker/
├── scripts/
└── docker-compose.yml

---

# Estructura real del repositorio

## backend

Backend principal FastAPI.

Responsabilidades:

- API REST
- Autenticación
- Gestión de usuarios
- Gestión de cuentas
- Importación bancaria
- Normalización
- Clasificación
- Predicción
- Recomendaciones

---

## backend/app/api

Contiene los endpoints REST.

### auth

Autenticación.

### users

Gestión de usuarios.

### accounts

Gestión de cuentas bancarias.

### transactions

Gestión de movimientos.

Archivos importantes:

- routes.py
- import_routes.py

### categories

Endpoints de categorías.

### predictions

Endpoints de predicciones.

### recommendations

Endpoints de recomendaciones.

---

## backend/app/services

Contiene la lógica de negocio.

Archivos principales:

### account_service.py

Gestión de cuentas.

### auth_service.py

Servicios de autenticación.

### import_service.py

Importación bancaria.

### transaction_service.py

Operaciones sobre movimientos.

### transaction_classification_service.py

Clasificación automática.

### classification_service.py

Inferencia de clasificación ML.

### forecast_service.py

Predicciones financieras.

### recommendation_service.py

Generación de recomendaciones.

### analytics_service.py

Métricas y explotación de datos.

---

## backend/app/repositories

Patrón Repository.

Encargados de acceder a PostgreSQL.

Repositorios existentes:

- account_repository.py
- category_repository.py
- prediction_repository.py
- recommendation_repository.py
- transaction_repository.py
- user_repository.py

---

## backend/app/models

Modelos SQLAlchemy.

Entidades principales:

- User
- Account
- Transaction
- Category
- Prediction
- Recommendation
- SavingGoal
- MLModel
- UserPreference
- TransactionClassification

---

## backend/app/schemas

Schemas Pydantic para:

- Entrada API
- Salida API
- Validación de datos

---

## backend/app/ml

Inferencia de modelos.

IMPORTANTE:

No realiza entrenamiento.

Únicamente:

- Carga de modelos
- Inferencia
- Predicciones

Todos los modelos se entrenan en ml-platform.

---

# Frontend

## frontend

Proyecto React.

### Páginas principales

- Dashboard.jsx
- Transactions.jsx
- Forecast.jsx
- Goals.jsx
- Profile.jsx
- Login.jsx

---

# Plataforma Machine Learning

## ml-platform

Proyecto independiente para entrenamiento de modelos.

Motivación:

Separar completamente el entrenamiento del backend productivo.

---

## classifiers

Entrenamiento de clasificadores.

Archivos:

- train_classifier.py
- evaluate_classifier.py
- export_classifier.py

---

## forecasting

Entrenamiento de modelos de forecasting.

Archivos:

- train_forecast.py
- evaluate_forecast.py
- export_forecast.py

---

## optimization

Motores financieros avanzados.

Archivos:

- goal_optimizer.py
- recommendation_engine.py
- scoring_engine.py

---

# Datos del proyecto

## data/raw

Datos originales.

Actualmente contiene:

### Movimientos.xls

Archivo bancario de prueba utilizado durante el desarrollo y validación.

Estado:

- Dataset de prueba con una cantidad representativa de movimientos importados.
- Utilizado como dataset principal para pruebas.

IMPORTANTE:

Se ha utilizado un banco de ejemplo únicamente con fines de prueba.

La aplicación debe permanecer desacoplada de cualquier entidad bancaria específica.

---

## Otros datasets

- user_samples.csv
- ine_data.csv

---

## data/processed

Datasets preparados para Machine Learning.

Actualmente:

- bert_training.csv
- forecasting_dataset.csv

---

# Diseño Multi Banco

Restricción arquitectónica obligatoria.

El sistema NO puede depender de una entidad concreta.

Aunque las pruebas actuales utilizan datos procedentes de un banco de ejemplo, toda la lógica debe diseñarse para soportar múltiples entidades financieras.

Entidades previstas:

- Bancos compatibles con el importador
- Otros extractos bancarios de muestra
- CaixaBank
- ING
- Revolut
- OpenBank
- Otras entidades

Toda la lógica de negocio debe permanecer independiente del formato concreto de cada banco.

---

# Estado funcional actual

## Completado

- Arquitectura backend FastAPI y PostgreSQL.
- Docker Compose.
- Autenticación JWT y rutas protegidas.
- Gestión de usuarios y cuentas.
- Importación CSV, XLS y XLSX.
- Validación controlada de archivos con respuestas 400/422.
- Detección de duplicados.
- Normalización y categorización.
- Metadatos de categorías compatibles con INE.
- Frontend F01, F02 y F03.
- Forecast M07.
- Recomendaciones M08.
- Infraestructura M04/M05 de dataset, entrenamiento y evaluación.
- R01 de anonimización y R02 de robustez de importación.

No marcado como finalizado científicamente:

- Entrenamiento final de M05.
- Métricas definitivas tras ampliar y revisar datos autorizados.

🔵 Reentrenamiento automático

🔵 Predicción de ahorro

🔵 Detección de anomalías

🔵 Motor avanzado de recomendaciones

🔵 Comparativas financieras nacionales

---

# Restricción funcional crítica

## Compatibilidad con clasificación del INE

La categorización de transacciones debe diseñarse desde el principio para ser compatible con la clasificación utilizada por el Instituto Nacional de Estadística (INE).

Este requisito es obligatorio.

La finalidad es comparar posteriormente el comportamiento financiero individual con los indicadores oficiales de consumo.

---

## Estrategia de clasificación

Se utilizarán dos niveles.

### Nivel 1

Categoría específica del usuario.

Ejemplos:

- Supermercado
- Gasolinera
- Farmacia
- Restaurante
- Streaming
- Seguro
- Electricidad

---

### Nivel 2

Categoría equivalente INE.

Ejemplos:

- Alimentación y bebidas no alcohólicas
- Transporte
- Sanidad
- Restaurantes y hoteles
- Ocio y cultura
- Comunicaciones
- Educación
- Vivienda, agua, electricidad y combustibles

---

## Ejemplos de mapeo

Mercadona
→ Alimentación y bebidas no alcohólicas

Lidl
→ Alimentación y bebidas no alcohólicas

Repsol
→ Transporte

Iberdrola
→ Vivienda, agua, electricidad y combustibles

Movistar
→ Comunicaciones

Netflix
→ Ocio y cultura

---

## Requisitos del modelo de datos

La arquitectura debe permitir almacenar:

- Categoría personalizada.
- Categoría INE.
- Código INE.
- Nivel de confianza de clasificación.
- Fuente de clasificación (regla, ML o usuario).

---
## Sistema de confianza de clasificación

Todas las clasificaciones deberán incorporar un confidence_score.

Objetivo:

Permitir conocer el nivel de seguridad de cada clasificación realizada por el sistema.

Reglas iniciales previstas:

### Coincidencia exacta

Confidence Score: 95

Ejemplo:

MERCADONA
→ SUPERMERCADO

### Coincidencia fuerte

Confidence Score: 85

Ejemplo:

MERCADONA ONLINE
→ SUPERMERCADO

### Coincidencia parcial

Confidence Score: 70

Ejemplo:

SUPERMERCADO XYZ
→ SUPERMERCADO

### Sin coincidencia

Confidence Score: 0

Ejemplo:

Concepto desconocido
→ OTROS

---

Estas puntuaciones constituyen una primera aproximación y podrán evolucionar en futuras versiones del sistema.

---

# Corrección de clasificaciones

La clasificación automática nunca debe sobrescribirse.

La trazabilidad completa es un requisito obligatorio del proyecto.

El sistema deberá conservar:

- Categoría propuesta por el sistema.
- Categoría INE propuesta.
- Confidence Score.
- Fuente de clasificación.

Y además permitir almacenar:

- Categoría corregida por el usuario.
- Categoría INE corregida.
- Usuario que realizó la corrección.
- Fecha de corrección.
- Motivo de corrección (opcional).

---

## Fuentes de clasificación

El sistema deberá soportar como mínimo las siguientes fuentes:

### RULE_ENGINE

Clasificación basada en reglas.

### ML_MODEL

Clasificación realizada por modelos de Machine Learning.

### USER_CORRECTION

Clasificación corregida manualmente por el usuario.

---

## Objetivos de negocio

Esta trazabilidad permitirá:

- Auditoría de decisiones.
- Explicabilidad del sistema.
- Medición de precisión.
- Generación automática de datasets etiquetados.
- Entrenamiento supervisado.
- Aprendizaje continuo.

---

## Restricción para futuras fases de IA

La clasificación automática inicial debe mantenerse siempre disponible.

Nunca deberá perderse la clasificación original generada por el sistema.

Toda corrección manual deberá quedar registrada como una nueva capa de información.


## Umbral de revisión manual

Toda clasificación con:

confidence_score < 80

deberá considerarse:

PENDIENTE DE REVISIÓN

Estas transacciones deberán poder ser revisadas posteriormente por el usuario.

La interfaz de revisión se implementará en futuras iteraciones.

La arquitectura debe quedar preparada desde esta fase para soportar dicha funcionalidad.

# Archivos críticos del proyecto

## import_service.py

Archivo principal del sistema actualmente.

Responsabilidades:

- Lectura de extractos.
- Procesamiento masivo.
- Limpieza de datos.
- Normalización inicial.
- Categorización automática compatible con INE.
- Corrección de categoría con historial auditable.
- Prevención de duplicados.
- Inserción en PostgreSQL.

### Estado actual

Funcional.

Probado con:

Movimientos.xls

Resultado:

Dataset de prueba procesado correctamente.

### Decisiones implementadas

- Normalización ligera.
- Conservación del nombre del comercio.
- Clasifica antes de persistir, conservando el texto almacenado normalizado y anonimizado.

---

## transaction_repository.py

Encargado del acceso a movimientos.

### Cambio crítico realizado

La lógica del hash fue modificada.

Antes:

Posible colisión entre movimientos pertenecientes a cuentas distintas.

Ahora:

El hash incluye account_id.

Resultado:

Dos movimientos iguales en cuentas diferentes son válidos.

---

## transaction_service.py

Lógica de negocio de movimientos.

Responsabilidades:

- Consultas.
- Reglas de negocio.
- Integración con importaciones.

Estado:

Integrado con import_service.

---

## import_routes.py

Endpoint de carga de extractos.

Responsabilidades:

- Recepción del fichero.
- Validaciones iniciales.
- Delegación al servicio de importación.

Estado:

Funcionando correctamente.

Validado con datos de prueba.

---

## transaction_classification_service.py

Implementado como motor de reglas, independiente de banco y preparado para resultados ML.

Integra:

- Fuente, confidence score y estado de revisión.
- Categoría específica y mapeo INE almacenado en Category.
- Correcciones como nuevos eventos, sin reemplazar la propuesta original.

---

# Próximo objetivo

Evolucionar la categorización y validar el catálogo de códigos INE frente a la taxonomía oficial seleccionada.

## Nivel 1 - Completado

Clasificación por reglas con scores iniciales 95/85/70/0 y revisión por debajo de 80.

## Nivel 2 - Completado

Mapeo automático a categorías INE.

---

## Nivel 3

Entrenamiento supervisado.

Clasificador Machine Learning.

---

## Nivel 4

Aprendizaje continuo mediante correcciones del usuario.

---

## Nivel 5

Comparativa automática con datos oficiales publicados por el INE.

---

# Convenciones obligatorias para cualquier IA

Antes de generar código:

1. Revisar la arquitectura actual.
2. Mantener Repository → Service → API.
3. Mantener tipado Pydantic.
4. Mantener PostgreSQL.
5. Mantener Docker.
6. Evitar dependencias específicas de un banco.
7. Diseñar para múltiples entidades financieras.
8. Priorizar escalabilidad frente a soluciones rápidas.
9. Mantener compatibilidad futura con Machine Learning.
10. Mantener compatibilidad obligatoria con clasificación INE.
11. Documentar cualquier decisión importante.

---

# Situación actual del proyecto

El proyecto dispone actualmente de:

- Arquitectura backend operativa.
- Base de datos funcional.
- Importación validada con datos bancarios de prueba.
- Dataset de prueba representativo cargado.
- Sistema de duplicados corregido.
- Normalización inicial implementada.
- Estructura de Machine Learning preparada.

## MÓDULOS DE MACHINE LEARNING

Estado:

Los Módulos 03 y 04 proporcionan categorización y exportación del dataset.
El Módulo 05 entrena y evalúa el clasificador offline. El Módulo 06 integra el
artefacto 0.2.0 como fallback de baja confianza durante la importación; las
predicciones ML quedan pendientes de revisión manual.

# Historial de implementación

## 2026-12-08

### Estado estable previo a categorización automática

Implementado:

- Arquitectura FastAPI.
- PostgreSQL.
- Docker Compose.
- Autenticación JWT.
- Gestión de usuarios.
- Gestión de cuentas.
- Importación de extractos bancarios.
- Validación con datos bancarios de prueba.
- Detección de duplicados.
- Corrección del hash incluyendo account_id.
- Normalización nivel 1.
- Arquitectura de Machine Learning desacoplada.
- Compatibilidad conceptual con clasificación INE.

Archivos especialmente relevantes:

- import_service.py
- transaction_service.py
- transaction_repository.py
- import_routes.py

Estado:

VALIDADO

Próximos desarrollos:

1. Validar/versionar el catálogo y códigos INE con la nomenclatura oficial objetivo.
2. Construir datasets etiquetados a partir de correcciones aprobadas.
3. Integrar inferencia ML sin sobrescribir correcciones del usuario.
4. Implementar una interfaz de revisión y comparar hábitos con datos oficiales.

### Módulo 03 - Categorización automática (implementado)

### Validación real sobre base de datos existente

Durante la validación del módulo se detectó que una base PostgreSQL persistente no podía arrancar la nueva versión porque las columnas:

- categories.ine_code
- categories.ine_name

no existían todavía en el esquema antiguo.

El backend fallaba durante el seed inicial con:

column categories.ine_code does not exist

La solución fue aplicar manualmente:

backend/app/database/migrations/20261208_module_03_categorization.sql

antes de arrancar la nueva versión.

Una vez aplicada la migración:

- Backend validado.
- PostgreSQL validado.
- API validada.
- Clasificación automática validada con extracto real.

Ejemplos comprobados:

- CARREFOUR → Supermercado → INE 01 → score 85 → NOT_REQUIRED.
- CAJERO RURAL → Otros → score 0 → PENDING_REVIEW.

Estado final del módulo: VALIDADO EN ENTORNO REAL.

Decisiones:

- No se introduce Alembic; se mantiene `Base.metadata.create_all()`.
- La actualización del esquema de una base existente se entrega como SQL manual en `backend/app/database/migrations/20261208_module_03_categorization.sql`.
- En una base PostgreSQL persistente, ejecutar ese SQL antes de iniciar la versión nueva; `create_all()` no altera tablas existentes. En una base nueva, `create_all()` crea el esquema y el arranque siembra el catálogo.
- Category es la fuente del mapeo INE; TransactionClassification no guarda snapshots INE.
- TransactionClassification es un historial de eventos. Las correcciones agregan eventos USER_CORRECTION y no borran la propuesta original.
- Confidence score persistido en escala 0-100; scores menores de 80 quedan PENDING_REVIEW.
- Los ingresos y transferencias no reciben un código de gasto INE.

Archivos principales:

- `backend/app/services/import_service.py`
- `backend/app/services/transaction_classification_service.py`
- `backend/app/services/transaction_service.py`
- `backend/app/repositories/transaction_classification_repository.py`
- `backend/app/models/transaction_classification.py`
- `backend/app/database/seed.py`
- `backend/app/api/transactions/routes.py`

Prueba focalizada: `python -m unittest discover -s app/tests` ejecutado desde `backend`.

### Módulo 04 - Dataset de entrenamiento CSV (MVP implementado)

#### Objetivo

Generar bajo demanda un CSV limpio con ejemplos etiquetados a partir de las
clasificaciones efectivas más recientes, para preparar entrenamiento supervisado
futuro. Este módulo construye y exporta datos; no entrena ni ejecuta modelos.

#### Decisiones arquitectónicas

- Se mantiene Repository → Service → API, con autenticación mediante el
  usuario actual y exportación limitada a sus propias cuentas.
- La clasificación efectiva más reciente se determina por
  `created_at DESC, id DESC`; el evento más reciente debe coincidir con
  `Transaction.category_id`.
- Se excluyen eventos `PENDING_REVIEW`, clasificaciones automáticas con
  `confidence_score < 80`, descripciones vacías, transacciones/cuentas
  eliminadas, categorías inactivas o eliminadas y categorías sin
  `training_label`.
- Se admiten eventos `USER_CORRECTION` aunque el confidence score sea nulo;
  la corrección manual tiene prioridad al elegir un ejemplo representativo.
- Se excluyen descripciones normalizadas que tengan más de una etiqueta
  objetivo. Los ejemplos restantes se agrupan por descripción normalizada
  (ignorando mayúsculas y espacios externos) y `training_label`;
  `occurrence_count` conserva el número de movimientos representados. Si
  varias categorías comparten la misma etiqueta, se conserva la categoría
  representativa elegida por las reglas de prioridad.
- El CSV se produce como stream bajo demanda; no se persiste ningún artefacto.
- No se añaden dependencias, tablas, índices, migraciones ni cambios a modelos.
  Se mantiene el esquema actual y el mecanismo `Base.metadata.create_all()`.
- La etiqueta objetivo es `training_label`; se conserva `category_id` y se
  exportan fuente y confianza para facilitar futuras validaciones ML.

#### Flujo de datos

Solicitud autenticada → API → servicio → repositorio → consulta PostgreSQL
filtrada por usuario y última clasificación → validación de cada fila con
Pydantic → serialización CSV incremental con `csv.writer` → descarga.

Endpoint:

`GET /api/v1/training-datasets/export.csv`

#### Formato CSV

La cabecera y el orden de columnas son:

`normalized_description,category_id,training_label,classification_source,confidence_score,occurrence_count`

Para correcciones manuales sin confidence score, el campo se exporta vacío.
El writer CSV escapa comas y comillas según el formato estándar.

#### Archivos creados y modificados

Creados:

- `backend/app/api/training_datasets/__init__.py`
- `backend/app/api/training_datasets/routes.py`
- `backend/app/repositories/training_dataset_repository.py`
- `backend/app/schemas/training_dataset.py`
- `backend/app/services/training_dataset_service.py`
- `backend/app/tests/test_training_dataset_repository.py`
- `backend/app/tests/test_training_dataset_service.py`

Modificados:

- `backend/app/main.py` — registra el router del endpoint.
- `docs/CONTEXTO_COPILOT.md` — documenta el alcance, decisiones y estado del
  módulo.

#### Estado y validación

Estado final: MVP implementado y validado en Docker. Las pruebas funcionales
usan el backend de Compose y PostgreSQL; incluyen ejecución real de la consulta
para un usuario inexistente sin insertar ni leer datos de usuarios reales,
serialización CSV, compilación Python, configuración de mappers ORM e
inicialización de OpenAPI.

#### Próximos pasos recomendados

1. Probar la descarga autenticada con datos de prueba representativos y revisar
   el dataset resultante antes de entrenar.
2. Medir volumen y tiempo de consulta con datos crecientes; añadir índices
   únicamente cuando las mediciones lo justifiquen.
3. Ejecutar el pipeline del Módulo 05 con un CSV real del Módulo 04 y revisar
   sus métricas por clase antes de usar el artefacto en cualquier integración.

### Módulo 05 - Entrenamiento supervisado inicial (MVP implementado)

#### Objetivo y alcance

Implementar el entrenamiento, evaluación y exportación offline del primer
clasificador de categorías. No se integra inferencia en FastAPI, no se generan
predicciones automáticas, no se registra el artefacto en `ml_models` y no se
modifica el esquema PostgreSQL.

#### Decisiones de diseño

- Las entradas son el CSV del Módulo 04 y, opcionalmente, el CSV de ejemplos
  manuales. `normalized_description` es el único atributo del modelo y
  `training_label` es la etiqueta objetivo.
- `category_id`, `classification_source`, `confidence_score` y
  `occurrence_count` no se utilizan como atributos. Las ocurrencias de M04 no
  se expanden en filas duplicadas.
- El loader acepta los dos esquemas CSV, aplica el mapeo manual aprobado y
  valida etiquetas contra las 21 categorías activas conocidas. No consulta ni
  modifica PostgreSQL.
- Mapeo manual: `benefits -> income`; `cash_withdrawal`, `debt`,
  `debt_collection`, `gifts`, `household_goods`, `household_services`,
  `legal_services`, `miscellaneous` y `reimbursement -> other`;
  `entertainment` y `hobby -> leisure`; `food -> food`; `fuel -> gas_station`;
  `health -> health`; `parking -> transport`; `restaurant -> restaurant`;
  `salary -> payroll`; `subscription -> subscriptions`;
  `supermarket -> supermarket`; `telecommunications -> telephony`;
  `transfer -> transfer`; `utilities -> supplies`.
  Excepciones por descripción: `BLABLACAR -> transport` y
  `CASA RURAL -> leisure`. Las etiquetas manuales que ya coinciden con el
  catálogo activo se conservan.
- Se rechazan descripciones normalizadas duplicadas y conflictos tras aplicar
  el mapeo; también se rechazan etiquetas no activas o ejemplos `travel` sin
  regla aprobada. El hash del dataset combina ambos CSV y el export registra
  la versión del mapeo.
- La canalización principal es TF-IDF de n-gramas de caracteres
  (`char_wb`, 3–5) más Logistic Regression (`class_weight=balanced`,
  `max_iter=1000`). Se compara en el mismo split con un baseline de clase
  mayoritaria y Linear SVM.
- La evaluación usa un split reproducible aproximadamente 80/20 con
  `random_state=42`. Cada clase con al menos dos descripciones tiene al menos
  una muestra en train y otra en test; las clases singleton se mantienen solo
  en train. Las métricas se calculan sobre las categorías presentes en test y
  se informan las categorías no evaluadas y las predicciones hacia ellas.
- Se informan accuracy, precision/recall/F1 macro y weighted, métricas por
  clase, soporte y matriz de confusión. Logistic Regression sigue siendo el
  candidato exportado.
- El export contiene `model.joblib` y `metadata.json` con la versión, hash del
  conjunto de CSV, distribución, etiquetas evaluadas y singleton, split,
  configuración, versiones de librerías y métricas. No se sobrescriben
  exports existentes.
- El entrenamiento se ejecuta en un contenedor puntual del servicio `backend`,
  montando `ml-platform`; no se añade un servicio Docker, no se necesita
  PostgreSQL y el backend no carga el artefacto en ejecución. No se modifica
  M04, el catálogo, la base de datos, migraciones ni configuración Docker.
- Se comprobó dentro de la imagen `backend` la disponibilidad de scikit-learn
  1.9.1, joblib 1.6.0, NumPy 2.5.5, SciPy 1.18.1 y threadpoolctl 3.8.0.
  No se modifican `requirements.txt`, Dockerfiles ni `docker-compose.yml`.

#### Archivos creados y modificados

Creados:

- `ml-platform/classifiers/__init__.py`
- `ml-platform/classifiers/dataset.py`
- `ml-platform/tests/test_classifier_pipeline.py`

Modificados:

- `ml-platform/classifiers/train_classifier.py` — valida, divide, entrena y
  exporta; compara baseline, Logistic Regression y Linear SVM.
- `ml-platform/classifiers/evaluate_classifier.py` — métricas reproducibles y
  evaluación del modelo exportado con el mismo split.
- `ml-platform/classifiers/export_classifier.py` — serialización versionada y
  manifiesto.
- `docs/CONTEXTO_COPILOT.md` — historial, alcance, comandos y resultados.

#### Comandos Docker

Desde PowerShell, con ambos CSV en `ml-platform/datasets`:

```powershell
docker compose run --rm --no-deps --volume "${PWD}\ml-platform:/ml" --workdir /ml backend python -m unittest discover -s tests -v

docker compose run --rm --no-deps --volume "${PWD}\ml-platform:/ml" --workdir /ml backend python -m classifiers.train_classifier --input /ml/datasets/training_dataset.csv --manual-input /ml/datasets/manual_training_examples.csv --output-dir /ml/exported_models/classifier/0.2.0

docker compose run --rm --no-deps --volume "${PWD}\ml-platform:/ml" --workdir /ml backend python -m classifiers.evaluate_classifier --input /ml/datasets/training_dataset.csv --manual-input /ml/datasets/manual_training_examples.csv --model /ml/exported_models/classifier/0.2.0/model.joblib

docker compose run --rm --no-deps --volume "${PWD}\ml-platform:/ml" --workdir /ml backend python -c "import joblib; model = joblib.load('/ml/exported_models/classifier/0.2.0/model.joblib'); print(model.predict(['MERCADONA', 'NETFLIX.COM']).tolist())"
```

#### Validación y estado

Las siete pruebas unitarias, el entrenamiento combinado, la evaluación
independiente y la carga/predicción del artefacto se ejecutaron dentro de
Docker. El dataset validado contiene 100 descripciones: 27 de M04 y 73
manuales. El split produjo 81 ejemplos de entrenamiento y 19 de test. Las diez
categorías evaluadas fueron `food`, `income`, `leisure`, `other`, `pharmacy`,
`restaurant`, `supermarket`, `telephony`, `transfer` y `transport`; las siete
singleton (`gas_station`, `health`, `insurance`, `payroll`, `streaming`,
`subscriptions`, `supplies`) quedaron solo en entrenamiento.

Métricas obtenidas en el holdout combinado:

| Candidato | Accuracy | Macro-F1 | Weighted-F1 |
| --- | ---: | ---: | ---: |
| Baseline de clase mayoritaria | 0.2105 | 0.0348 | 0.0732 |
| Logistic Regression + TF-IDF | 0.3684 | 0.3583 | 0.3553 |
| Linear SVM + TF-IDF | 0.3158 | 0.2944 | 0.2778 |

El evaluador independiente reprodujo las métricas de Logistic Regression.
Joblib cargó el artefacto `0.2.0` en Docker, cuya canalización contiene TF-IDF
y Logistic Regression y reconoce las 17 categorías del entrenamiento. El
holdout solo tiene 19 ejemplos; las métricas son iniciales y no justifican
eliminar la revisión humana de las inferencias. Estado: fusión, entrenamiento,
evaluación y exportación del MVP completados y validados en Docker.

#### Próximos pasos

1. Aumentar ejemplos diversos y de calidad para las siete categorías singleton
   y las clases con bajo soporte antes de interpretar métricas por categoría.
2. Conservar procedencia por usuario en una evolución futura para poder medir
   generalización entre usuarios.
3. Valorar calibración de confianza y ampliar la evaluación antes de relajar la
   revisión manual de las predicciones ML.

### Módulo 06 - Inferencia ML como fallback durante importación (MVP implementado)

#### Objetivo y alcance

Integrar el clasificador supervisado 0.2.0 en el flujo de importación sin
reemplazar el Rule Engine. No se introducen inferencia en otros flujos,
registro de modelos en PostgreSQL, tablas, migraciones ni cambios de esquema.

#### Decisiones de diseño

- La importación conserva la entrada original del Rule Engine para no cambiar
  sus resultados. La descripción normalizada y anonimizada se usa para la
  inferencia TF-IDF y se persiste como `normalized_description`, alineada con
  la característica usada en M05.
- Se conserva el Rule Engine. Solo los resultados con
  `confidence_score < 80` pasan al clasificador ML; los resultados fuertes
  permanecen sin cambios.
- Las descripciones de fallback se infieren en lote con el artefacto
  Logistic Regression + TF-IDF de la versión `0.2.0`, montado desde
  `ml-platform/exported_models/classifier/0.2.0/`.
- El score ML es la probabilidad máxima de `predict_proba`, redondeada a un
  entero en escala 0–100. Cada resultado que interviene ML se guarda como
  `classification_source=ML_MODEL` y `review_status=PENDING_REVIEW`,
  independientemente de su confianza.
- El cargador valida la versión y el tipo de pipeline en `metadata.json`, y
  cachea el artefacto por proceso. Los errores de carga o inferencia se
  propagan; no hay fallback silencioso.
- Se reutilizan `ClassificationCandidate`, `Transaction.category_id` y el
  historial `TransactionClassification` a través de `TransactionService`.
  La resolución de categoría activa sigue usando `training_label`; no se
  almacena un `model_id` porque M05 no registra modelos en base de datos.
- No se modifican modelos ORM, repositorios, schemas, base de datos,
  `docker-compose.yml`, ni dependencias. El endpoint de creación directa de
  transacciones permanece fuera del alcance.

#### Archivos creados y modificados

Creados:

- `backend/app/tests/test_classifier_inference.py` — selección de etiqueta,
  score porcentual y rechazo de probabilidades inválidas.

Modificados:

- `backend/app/core/config.py` — versión configurable del artefacto, por
  defecto `0.2.0`.
- `backend/app/ml/classifier/inference.py` — carga validada y cacheada,
  inferencia batch y cálculo de confianza 0–100.
- `backend/app/services/classification_service.py` — reemplaza el stub
  desconectado de BERT con la coordinación Rule Engine → fallback ML.
- `backend/app/services/import_service.py` — normaliza/anonimiza antes de
  clasificar y prepara todas las predicciones antes de persistir.
- `backend/app/tests/test_transaction_classification_service.py` — cobertura
  de precedencia de reglas, fallback y entrada normalizada.
- `docs/CONTEXTO_COPILOT.md` — alcance, decisiones, comandos y estado del M06.

#### Validación dentro de Docker

Desde la raíz del repositorio:

```powershell
docker compose run --rm --no-deps backend python -m unittest discover -s app/tests -v
docker compose run --rm --no-deps backend python -m compileall -q app
docker compose run --rm --no-deps backend python -c "from app.services.classification_service import ClassificationService; print(ClassificationService.classify_descriptions(['MERCADONA', 'CONCEPTO SIN REGLA']))"
```

El servicio `backend` monta `ml-platform/exported_models` en `/models`; por
tanto, la ruta efectiva del artefacto es
`/models/classifier/0.2.0/model.joblib`. La tercera comprobación verifica desde
el contenedor tanto la precedencia de una regla fuerte como la carga e
inferencia ML real.

#### Estado y limitaciones

El MVP está implementado y validado en Docker. Los resultados ML continúan
siendo sugerencias pendientes de revisión, incluso si su score es alto. La
calidad del artefacto está limitada por el pequeño conjunto de evaluación M05;
las métricas no se interpretan como evidencia suficiente para eliminar la
revisión manual. La categoría predicha se mantiene como categoría efectiva
provisional mediante el flujo existente, y una corrección posterior conserva
el evento original en el historial. Las 13 pruebas unitarias, `compileall` y
una inferencia híbrida con el artefacto real 0.2.0 finalizaron correctamente
dentro de Docker; la comprobación real produjo `supermarket` por regla con
confianza 95 y `other` por ML con confianza 10, en estado `PENDING_REVIEW`.

#### Próximos pasos recomendados

1. Añadir ejemplos etiquetados con revisión humana y aumentar soporte por
   categoría antes de cambiar el umbral o el estado de revisión.
2. Evaluar la calibración del score y la calidad por categoría con un holdout
   mayor y representativo.
3. Considerar inferencia en creación directa de transacciones y registro de
   modelos solo como decisiones de módulos posteriores.

### Módulo 07 - Forecast financiero por cuenta (MVP implementado)

#### Objetivo y alcance

Ofrecer previsiones mensuales de ingresos, gastos, flujo neto y saldo
proyectado para una cuenta seleccionada, con resúmenes acumulados a 3, 6 y 12
meses. Los resultados se calculan bajo demanda y no se persisten.

#### Arquitectura y decisiones

- Se mantiene Repository → Service → API. `TransactionRepository` agrega por
  mes, cuenta y movimientos no eliminados; `ForecastService` valida acceso e
  histórico; la API expone `GET /api/v1/predictions/forecast`.
- El endpoint exige autenticación y `account_id`. La cuenta se consulta junto
  con el `user_id` autenticado; cuentas inexistentes o ajenas responden 404.
- No se agregan cuentas entre sí. `current_balance` se usa como saldo inicial
  de la proyección.
- El baseline `seasonal_naive_monthly` usa para cada periodo el valor del mismo
  mes del año anterior. Si ese mes no está completo/disponible, usa la
  observación completa más reciente del mismo mes calendario. Esto permite
  generar 12 meses futuros aunque el mes actual esté incompleto.
- Se requieren al menos 24 meses completos y consecutivos que terminen en el
  último mes natural completado. Meses ausentes no se imputan como cero; si no
  se cumple el mínimo, la API responde 422.
- El forecast inicia en el siguiente mes natural completo. La respuesta
  contiene `account_id`, `account_name`, `currency`, `current_balance`,
  método, cobertura histórica, 12 `monthly_forecasts` y `horizon_summary` para
  3, 6 y 12 meses. Los importes se calculan como Decimal y se exponen como
  números JSON redondeados a dos decimales.
- El saldo mensual se calcula como saldo actual más el flujo neto previsto
  acumulado. El saldo histórico no se reconstruye ni se entrena un segundo
  modelo para saldo.
- Las entradas y salidas son flujos brutos basados en `is_income`; pueden
  incluir transferencias y no equivalen necesariamente a ingresos o consumo
  neto del usuario.
- No se usa `Prediction`, `PredictionRepository`, `MLModel`, `model.pkl` ni
  persistencia. No se modifican modelos ORM, PostgreSQL, migraciones,
  dependencias o Docker.

#### Archivos creados y modificados

Creados:

- `backend/app/api/predictions/routes.py` — endpoint autenticado y manejo de
  respuestas 404/422.
- `backend/app/tests/test_forecast_inference.py` — estacionalidad, mes fuente
  alternativo y validación de cobertura.
- `backend/app/tests/test_forecast_repository.py` — consulta mensual filtrada
  por cuenta, soft delete y límite temporal.
- `backend/app/tests/test_forecast_routes.py` — autenticación, contrato JSON y
  respuestas 404/422.
- `backend/app/tests/test_forecast_service.py` — acceso por propietario,
  payload, saldo y horizontes.

Modificados:

- `backend/app/repositories/transaction_repository.py` — agregados mensuales
  de ingresos, gastos y flujo neto para una cuenta.
- `backend/app/ml/forecasting/inference.py` — baseline seasonal naive mensual.
- `backend/app/services/forecast_service.py` — validación, coordinación,
  proyección del saldo y resúmenes.
- `backend/app/schemas/forecast.py` — esquemas de salida del endpoint.
- `backend/app/api/predictions/__init__.py` — exporta el router.
- `backend/app/main.py` — registra el router de predicciones.
- `docs/CONTEXTO_COPILOT.md` — alcance, decisiones, contrato y validación M07.

#### Validación y limitaciones

Las 24 pruebas unitarias y `compileall` finalizaron correctamente dentro del
contenedor `backend`. Las pruebas del endpoint verifican el contrato de
respuesta y los estados 401/404/422. Además, `ForecastService` se validó
contra el PostgreSQL actual mediante una consulta de lectura: obtuvo 61 meses
históricos, 12 periodos futuros y los tres horizontes. No se modificaron ni
persistieron datos.

El histórico validado tiene 61 meses por cuenta, aunque se observaron
movimientos replicados entre cuentas; por eso el endpoint requiere una cuenta
individual. El saldo proyectado depende de la exactitud de `current_balance`,
que el flujo actual puede ajustar al importar transacciones históricas. Las
métricas del baseline deben interpretarse como una estimación transparente,
no como garantía de resultados futuros.

#### Comandos de validación Docker

Desde la raíz del repositorio:

```powershell
docker compose run --rm --no-deps backend python -m unittest discover -s app/tests -v
docker compose run --rm --no-deps backend python -m compileall -q app
```

Estado del M07: baseline, endpoint autenticado y pruebas implementados; sin
persistencia ni cambios de esquema.

## M08 - Motor de recomendaciones financieras (MVP implementado)

### Objetivo y alcance

Se implementó un motor de recomendaciones financieras explicable y determinista orientado al usuario autenticado.

A diferencia de M07, que genera previsiones para una cuenta concreta, M08 analiza conjuntamente todas las cuentas activas y no eliminadas pertenecientes al usuario.

No se acepta `user_id` ni `account_id` desde el cliente.

Endpoint:

`GET /api/v1/recommendations`

La identidad se obtiene exclusivamente mediante `get_current_user`.

### Diseño multi-cuenta y multidivisa

El análisis:

- Recupera todas las cuentas del usuario autenticado.
- Excluye cuentas eliminadas.
- Excluye cuentas con `is_active = false`.
- Agrega conjuntamente las cuentas que comparten moneda.
- Mantiene grupos separados para monedas diferentes.
- No realiza conversión entre divisas.

Cada grupo de moneda se analiza independientemente.

### Ventana temporal

El análisis utiliza los 6 últimos meses naturales completos disponibles.

Para cada grupo de moneda:

1. Se obtiene el mes más reciente con movimientos.
2. Ese mes se excluye por considerarse potencialmente incompleto.
3. Se analizan los seis meses naturales completos inmediatamente anteriores.

No se utiliza una aproximación de 180 días.

Cuando todos los grupos de moneda comparten la misma ventana, esta también se informa en `analysis_window` a nivel raíz. Si las ventanas difieren, las fechas raíz quedan vacías y cada grupo informa de su ventana específica.

### Analítica calculada

Para cada moneda se calculan:

- Número de cuentas analizadas.
- Número total de movimientos.
- Movimientos categorizados.
- Movimientos sin categorizar.
- Porcentaje de cobertura de categorización.
- Nivel de cobertura.
- Ingresos totales.
- Gastos totales.
- Flujo neto.
- Tasa de ahorro cuando existen ingresos positivos.
- Distribución del gasto categorizado por categoría.

El desglose por categoría incluye:

- `training_label`
- nombre visible
- `category_type`
- `ine_code`
- `ine_name`
- importe
- número de movimientos
- porcentaje sobre el gasto categorizado

Los campos INE se exponen únicamente como metadatos. M08 no compara todavía el gasto del usuario con estadísticas oficiales del INE.

### Cobertura y calidad de datos

El motor informa del porcentaje de movimientos categorizados dentro de la ventana analizada.

Niveles:

- `HIGH`: cobertura >= 80 %
- `MEDIUM`: cobertura >= 50 % y < 80 %
- `LOW`: cobertura < 50 %

Este valor representa cobertura/calidad de los datos disponibles y NO confianza de un modelo ML.

Las recomendaciones pueden generarse con cobertura baja, pero cada recomendación informa de su `coverage_level` para que el frontend pueda comunicar esta limitación al usuario.

No se imputan categorías a movimientos sin categorizar.

Nota de deuda técnica menor:

La respuesta contiene actualmente `categorization_coverage_pct` y `coverage_pct`, ambos con el mismo valor. Se mantiene temporalmente esta redundancia porque no afecta al funcionamiento y se revisará durante la limpieza final del contrato después de validar el frontend.

### Reglas de recomendación MVP

El motor utiliza exclusivamente reglas deterministas y explicables.

No se utilizan modelos generativos, benchmarks externos ni estadísticas poblacionales.

#### 1. SAVINGS_RATE

Se genera una recomendación cuando:

- el flujo neto del periodo es negativo; o
- existen ingresos positivos y la tasa de ahorro es inferior al 5 %.

Prioridad:

- flujo neto negativo: `HIGH`
- tasa de ahorro positiva pero inferior al 5 %: `MEDIUM`

El 5 % es un umbral interno configurable del MVP y no representa un benchmark externo.

#### 2. CATEGORY_CONCENTRATION

Se genera cuando una categoría representa al menos el 40 % del gasto categorizado del propio usuario.

Se excluyen:

- `transfer`
- `other`
- categorías de tipo `INCOME`

El 40 % es un umbral interno del MVP.

La recomendación no afirma que el gasto sea excesivo frente a ninguna referencia externa; únicamente informa de una concentración elevada dentro del propio gasto categorizado del usuario.

#### 3. DISCRETIONARY_SPENDING

Se consideran exclusivamente:

- `restaurant`
- `leisure`
- `streaming`
- `subscriptions`

Se genera una recomendación cuando alguna representa al menos el 20 % del gasto categorizado.

El mensaje identifica la categoría como área potencial de revisión sin afirmar que el gasto sea incorrecto.

El 20 % es un umbral interno configurable del MVP.

### Persistencia

Las recomendaciones se generan bajo demanda.

M08 NO:

- persiste recomendaciones;
- crea tablas;
- crea migraciones;
- modifica el esquema PostgreSQL;
- utiliza `RecommendationStatus`;
- implementa aceptación o rechazo persistente de recomendaciones.

La persistencia y gestión de estados quedan reservadas para una evolución posterior.

### Arquitectura

Se mantiene:

`Repository -> Service -> API`

Componentes principales:

- `backend/app/repositories/transaction_repository.py`
  - consultas agregadas necesarias para recomendaciones multi-cuenta.

- `backend/app/services/analytics_service.py`
  - ventana temporal, agrupación por moneda, métricas financieras, cobertura y desglose por categorías.

- `backend/app/services/recommendation_service.py`
  - reglas deterministas de recomendaciones.

- `backend/app/schemas/recommendation.py`
  - contrato Pydantic de salida.

- `backend/app/api/recommendations/routes.py`
  - endpoint autenticado.

- `backend/app/api/recommendations/__init__.py`
  - exportación del router.

- `backend/app/main.py`
  - registro del router.

Tests añadidos:

- `backend/app/tests/test_analytics_service.py`
- `backend/app/tests/test_recommendation_service.py`
- `backend/app/tests/test_recommendation_routes.py`

### Validación automatizada

Validaciones ejecutadas dentro del contenedor `backend`:

- Tests específicos de M08.
- Suite completa del backend.
- 66 tests superados.
- `python -m compileall -q app` correcto.
- `git diff --check` correcto.
- OpenAPI contiene `/api/v1/recommendations`.

Durante la suite se observó un `ResourceWarning` relacionado con una conexión en un test existente de datasets. No produjo fallos y no se considera bloqueante para M08.

### Validación funcional con datos de prueba

Se validó el endpoint autenticado con dos usuarios que presentan situaciones muy diferentes.

#### Usuario

Resultado:

- 1 cuenta activa.
- Moneda EUR.
- Ventana: 01/06/2026 - 30/11/2026.
- 116 movimientos.
- 116 categorizados.
- 0 sin categorizar.
- Cobertura: 100 %.
- Nivel: `HIGH`.
- Ingresos: 18.052,95 EUR.
- Gastos: 20.474,03 EUR.
- Flujo neto: -2.421,08 EUR.
- Tasa de ahorro: -13,41 %.

Recomendaciones generadas:

- `SAVINGS_RATE`, prioridad `HIGH`, debido al flujo neto negativo.
- `CATEGORY_CONCENTRATION`, prioridad `MEDIUM`, para vivienda, que representa aproximadamente el 43,8 % del gasto categorizado.

Las categorías `other` y `transfer` no generaron recomendaciones de concentración, conforme al diseño.

#### Usuario histórico

Resultado:

- 7 cuentas activas.
- Moneda EUR.
- Ventana: 01/05/2026 - 31/10/2026.
- 2.216 movimientos.
- 839 categorizados.
- 1.377 sin categorizar.
- Cobertura: 37,86 %.
- Nivel: `LOW`.
- Ingresos: 66.003,12 EUR.
- Gastos: 63.334,06 EUR.
- Flujo neto: 2.669,06 EUR.
- Tasa de ahorro: 4,04 %.

Recomendación generada:

- `SAVINGS_RATE`, prioridad `MEDIUM`, por tasa de ahorro inferior al umbral interno del 5 %.

La recomendación conserva `coverage_level = LOW`, permitiendo que el frontend informe de que el análisis se basa en una cobertura de categorización limitada.

### Estado del módulo

M08 se considera funcionalmente validado para el MVP.

Limitaciones asumidas:

- No existe todavía comparación estadística real con datos oficiales del INE.
- No existe conversión multidivisa.
- No se persisten recomendaciones ni estados.
- La calidad de las recomendaciones depende de la cobertura de categorización.
- Los umbrales 5 %, 40 % y 20 % son parámetros internos del MVP, no referencias poblacionales.
- Existe una redundancia temporal entre `categorization_coverage_pct` y `coverage_pct` que se revisará después de implementar y validar el frontend.

La siguiente prioridad del proyecto pasa a ser la implementación del frontend del MVP.

## 2026-12-09

## M05 - Reclasificación histórica completada (08/12/2026)

### Problema detectado

Durante el análisis de cobertura se detectó que existían:

- 21.932 transacciones activas.
- 3.127 transacciones categorizadas.
- 18.805 transacciones sin categoría.
- 18.805 transacciones sin categoría y sin eventos de clasificación.
- 0 transacciones sin categoría con eventos de clasificación.

La investigación confirmó que una parte importante del histórico nunca había pasado por el pipeline actual de clasificación.

### Solución implementada

Se desarrolló una herramienta de reclasificación histórica:

- `backend/app/services/historical_reclassification_service.py`
- `backend/app/scripts/reclassify_uncategorized.py`

Características:

- Dry-run por defecto.
- Modo `--apply`.
- Procesamiento por lotes.
- Idempotencia.
- Exclusión inicial de la categoría `transfer`.
- Creación de eventos `TransactionClassification`.
- Actualización de `category_id`.
- Actualización de `normalized_description`.
- Validación mediante tests automatizados.

### Validación técnica

Ejecutado correctamente:

- Tests específicos del reclasificador.
- Suite completa de tests.
- `python -m compileall -q app`.
- Dry-run real sobre subconjuntos.
- Apply controlado.
- Apply completo.

No se detectaron problemas de consistencia.

### Resultado obtenido

Antes:

- Categorized: 3.127
- Coverage: 14,26 %

Después:

- Categorized: 5.749
- Coverage: 26,21 %

Incremento:

- +2.622 transacciones categorizadas automáticamente.
- +11,95 puntos porcentuales de cobertura.

Distribución principal:

- supermarket: +2.352
- restaurant: +156
- insurance: +42
- streaming: +36
- pharmacy: +36

La categoría `transfer` se mantuvo excluida deliberadamente del proceso automático.

### Hallazgo importante sobre M05

Se revisó el pipeline de entrenamiento ubicado en:

- `ml-platform/classifiers/train_classifier.py`
- `ml-platform/classifiers/evaluate_classifier.py`
- `ml-platform/classifiers/dataset.py`

Se confirmó que:

- El entrenamiento utiliza TF-IDF + Logistic Regression.
- El dataset elimina descripciones normalizadas duplicadas.
- Cada `normalized_description` aparece una única vez.
- `occurrence_count` no se utiliza para ponderar ejemplos durante el entrenamiento.

Consecuencia:

Aunque existen 5.749 movimientos categorizados, el conjunto efectivo de entrenamiento contiene actualmente un número reducido de ejemplos únicos debido al proceso de deduplicación.

### Decisión técnica actual

NO reentrenar todavía M05.

Antes de entrenar se debe analizar si:

- Conviene modificar el pipeline para aprovechar `occurrence_count`.
- Conviene ampliar el número de conceptos únicos clasificados.
- Conviene revisar la estrategia de generación del dataset de entrenamiento.

La reclasificación histórica se considera completada y validada.

### Reclasificación histórica de movimientos sin categoría

Implementada una herramienta CLI de reclasificación histórica en modo
`--dry-run` por defecto. Solo considera transacciones activas, sin categoría,
sin eventos de clasificación y con descripción válida. Reutiliza la
preparación de descripciones de `ImportService`, `ClassificationService` y
`CategoryRepository`; aplica únicamente resultados con confianza >= 85,
`NOT_REQUIRED` y categoría activa. Excluye `transfer` por defecto.

En modo `--apply`, la categoría efectiva, la descripción normalizada y el
evento `TransactionClassification` se guardan en la misma transacción por
lote. No altera el saldo ni crea movimientos. No se han añadido tablas,
migraciones ni cambios PostgreSQL.

Archivos:

- `backend/app/services/import_service.py` — expone la preparación compartida
  de normalización y anonimización.
- `backend/app/repositories/transaction_repository.py` — selecciona filas
  elegibles en orden estable, con cursor por lote y bloqueo para apply.
- `backend/app/services/historical_reclassification_service.py` — orquesta
  clasificación, filtros, estadísticas y persistencia idempotente.
- `backend/app/scripts/reclassify_uncategorized.py` — CLI con `--dry-run`,
  `--apply`, `--batch-size`, `--max-transactions` y `--exclude-label`.
- `backend/app/tests/test_historical_reclassification_service.py` y
  `backend/app/tests/test_reclassify_uncategorized_script.py` — pruebas del
  servicio, modo no mutante, límites y argumentos.

Validación dentro del contenedor `backend`:

- 9 pruebas unitarias focalizadas: correctas.
- `python -m compileall -q app`: correcto.
- Dry-run real limitado a 500 transacciones: 500 escaneadas y clasificadas;
  114 elegibles para reclasificación, 69 excluidas por `transfer`, 317 por
  debajo del umbral o pendientes de revisión y 0 persistidas.

## M05 - Ampliación del dataset y evaluación experimental (09/12/2026)

### Corrección administrativa de clasificaciones

Durante la revisión del dataset de entrenamiento se detectó una clasificación histórica incorrecta:

- Concepto: `WARHAMMER`
- Clasificación incorrecta detectada: `transfer`
- Clasificación correcta confirmada: `leisure`

El análisis mostró movimientos con `normalized_description = WARHAMMER` pertenecientes a una cuenta histórica de pruebas.

Antes de la corrección:

- 59 movimientos estaban clasificados como `other`, con `RULE_ENGINE`, confianza 0 y `PENDING_REVIEW`.
- 6 movimientos estaban clasificados incorrectamente como `transfer`, con `RULE_ENGINE`, confianza 85 y `NOT_REQUIRED`.

Se amplió la herramienta administrativa de correcciones masivas para soportar planes de corrección explícitamente aprobados por cuenta.

Principios mantenidos:

- Las cuentas autorizadas se definen explícitamente.
- Cada cuenta utiliza exclusivamente su propio mapa de correcciones.
- No se admiten cuentas arbitrarias.
- Se pueden corregir clasificaciones automáticas `PENDING_REVIEW` y `NOT_REQUIRED`.
- Nunca se sobrescriben correcciones cuyo último evento sea `USER_CORRECTION`.
- Nunca se sobrescriben movimientos con `is_user_verified = true`.
- Se mantiene dry-run por defecto.
- Se mantiene idempotencia.
- La corrección reutiliza `TransactionService._apply_classification_correction()`.
- No se realizan modificaciones SQL manuales ni cambios de esquema.

Archivos modificados:

- `backend/app/repositories/transaction_repository.py`
- `backend/app/scripts/apply_classification_corrections.py`
- `backend/app/services/bulk_classification_correction_service.py`
- `backend/app/tests/test_bulk_classification_correction_service.py`

Validación:

- 19 tests específicos superados.
- `python -m compileall -q app` correcto.
- Dry-run previo: 65 encontrados, 65 corregibles, 0 omitidos.
- Apply: 65 encontrados, 65 aplicados, 0 omitidos.

Validación posterior en PostgreSQL:

- 65 movimientos en categoría `leisure`.
- 65 con `classification_source = USER_CORRECTION`.
- 65 con `review_status = REVIEWED`.
- 65 con `is_user_verified = true`.
- 65 con `corrected_by_user_id`.
- 65 enlazados mediante `previous_classification_id`.
- 65 con motivo de corrección.

Un segundo dry-run confirmó la idempotencia:

- 65 encontrados.
- 0 corregibles.
- 65 omitidos por `latest_user_correction`.

Commit asociado:

`52230bb feat: support approved account classification corrections`

### Dataset histórico regenerado

Tras aplicar la corrección se regeneró el dataset del usuario histórico.

Resultado:

- 27 conceptos únicos.
- 7 categorías representadas.
- `WARHAMMER` aparece como:
  - `training_label = leisure`
  - `classification_source = USER_CORRECTION`
  - `confidence_score` vacío
  - `occurrence_count = 65`

La distribución confirmó que el principal problema del dataset no es el número total de movimientos, sino la escasez de conceptos únicos y la baja representación de determinadas categorías.

Se mantiene la decisión de no utilizar `occurrence_count` como peso de entrenamiento por el momento. Su uso directo podría aumentar el desequilibrio haciendo que conceptos muy repetidos dominen el modelo.

### Incorporación del dataset secundario de pruebas

Se confirmó que la cuenta secundaria de pruebas pertenece a un usuario diferente del histórico:

- 440 movimientos activos.
- 440 movimientos categorizados.

Se exportó su dataset mediante el mismo endpoint del Módulo 04 autenticándose como el usuario propietario.

Dataset secundario de pruebas:

- 21 conceptos únicos.
- 421 movimientos representados.
- 11 categorías representadas.

Se comparó con el dataset histórico y únicamente se encontraron dos conceptos compartidos:

- `EROSKI` → `supermarket` en ambos datasets.
- `TRANSFERENCIA PERSONA_PRIVADA` → `transfer` en ambos datasets.

No se detectaron conflictos de etiquetas.

Los conjuntos se combinaron conservando una única fila por `normalized_description`, sumando `occurrence_count` en duplicados compatibles y priorizando una `USER_CORRECTION` como fila representativa cuando existe.

Dataset automático combinado:

- 46 conceptos únicos.
- 14 categorías.
- 3.927 movimientos representados.

Distribución de conceptos únicos:

- `transfer`: 9
- `supermarket`: 7
- `restaurant`: 6
- `housing`: 4
- `pharmacy`: 4
- `insurance`: 3
- `other`: 3
- `gas_station`: 2
- `leisure`: 2
- `telephony`: 2
- `electricity`: 1
- `income`: 1
- `streaming`: 1
- `taxes`: 1

El loader real de M05 validó correctamente el dataset combinado:

- 46 ejemplos.
- 14 categorías.
- Sin duplicados conflictivos.
- Sin etiquetas desconocidas.

SHA-256 observado durante la validación:

`b9509a01925756db692a5371fb7e05097358b3f2b11211b933e73da99881ae7a`

### Evaluación experimental M05

Se realizó un entrenamiento exploratorio utilizando:

- dataset automático combinado;
- `manual_training_examples.csv`;
- pipeline existente del Módulo 05.

El artefacto se exportó de forma separada para no sustituir modelos anteriores:

`ml-platform/exported_models/classifier/0.3.0-experimental`

Resultado del dataset utilizado por el pipeline:

- 119 ejemplos totales.
- 96 ejemplos de entrenamiento.
- 23 ejemplos de prueba.
- 13 etiquetas evaluadas en holdout.

Etiquetas singleton mantenidas únicamente en entrenamiento:

- `electricity`
- `health`
- `payroll`
- `streaming`
- `subscriptions`
- `supplies`
- `taxes`

Resultados:

**Baseline majority**

- Accuracy: 17,39 %
- Macro F1: 2,28 %
- Weighted F1: 5,15 %

**Logistic Regression**

- Accuracy: 56,52 %
- Macro F1: 44,25 %
- Weighted F1: 55,11 %

**Linear SVM**

- Accuracy: 56,52 %
- Macro F1: 44,25 %
- Weighted F1: 55,11 %

El pipeline seleccionó `logistic_regression`.

### Decisión técnica

La evaluación confirma que el pipeline completo de M05 funciona y que los modelos supervisados superan claramente la baseline mayoritaria.

Sin embargo, `0.3.0-experimental` NO se considera todavía un modelo definitivo.

La principal limitación continúa siendo la cantidad y variedad de conceptos únicos por categoría. El conjunto de prueba contiene únicamente 23 ejemplos y siete categorías no disponen todavía de suficientes ejemplos para formar parte del holdout reproducible.

Por tanto:

- No se optimizarán más algoritmos en esta fase.
- No se utilizará `occurrence_count` como peso por ahora.
- No se continuará reclasificando masivamente antes de completar el MVP.
- Se conservará la evaluación `0.3.0-experimental` como evidencia del progreso de M05.
- La mejora de cobertura, revisión de pendientes, ampliación del dataset y entrenamiento definitivo se retomarán después de completar la última funcionalidad del backend y el frontend.

### Orden de trabajo acordado

1. Cerrar documentalmente esta fase de M05.
2. Implementar la última funcionalidad pendiente del backend.
3. Implementar el frontend del MVP.
4. Volver a la revisión de movimientos pendientes.
5. Aumentar cobertura y variedad del dataset.
6. Regenerar el dataset definitivo.
7. Realizar el entrenamiento y evaluación final del modelo.
8. Documentar las métricas finales del TFM.

## Próximos pasos reales

1. Conseguir o ampliar ejemplos de movimientos autorizados y anonimizados.
2. Regenerar el dataset definitivo.
3. Ejecutar el entrenamiento y la evaluación final de M05.
4. Documentar las métricas finales y el estado académico completo del TFM.

El siguiente paso principal no es desarrollar más frontend.

## Deuda técnica conocida

- Existe un `ResourceWarning` asyncpg en el test existente de datasets de entrenamiento; no produce fallos y no forma parte de D01.
- M08 mantiene temporalmente `categorization_coverage_pct` y `coverage_pct` con el mismo valor.
- Docker Compose conserva la clave obsoleta `version: "3.9"`.
- `Goals.jsx` es un placeholder no montado y no pertenece al MVP actual.
- El JWT se almacena en `localStorage`; es apto para el MVP y puede reforzarse para producción mediante una estrategia HTTP-only o mitigaciones adicionales.