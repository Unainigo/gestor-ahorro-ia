# MÓDULO 03
# CATEGORIZACIÓN AUTOMÁTICA COMPATIBLE CON INE

## Instrucciones para Copilot

Lee COMPLETAMENTE el archivo CONTEXTO_COPILOT.md antes de realizar cualquier modificación.

Estamos desarrollando el proyecto Gestor_Ahorro_IA correspondiente a un TFM de Máster en Data Science.

---

# IMPORTANTE

Antes de escribir código:

1. Analiza la arquitectura existente.
2. Revisa los modelos actuales.
3. Revisa los servicios actuales.
4. Revisa los repositorios actuales.
5. Revisa las rutas actuales.
6. Revisa los schemas existentes.
7. Revisa el flujo actual de importación.

No reinventes componentes ya existentes.

Prioriza reutilizar y ampliar código existente.

Respeta estrictamente la arquitectura:

```text
API
↓
Services
↓
Repositories
↓
Database
```

Nunca accedas a base de datos directamente desde rutas.

Mantén compatibilidad con:

- FastAPI
- SQLAlchemy
- PostgreSQL
- Docker
- Arquitectura actual

No generes soluciones acopladas a una entidad bancaria concreta.

Todo debe diseñarse para soportar múltiples bancos.

La clasificación deberá ser compatible con futuras comparativas frente a datos oficiales del INE.

---

# FASE 0 - ANÁLISIS PREVIO

NO escribas código todavía.

Primero analiza:

- Modelos existentes
- Schemas existentes
- Repositorios existentes
- Servicios existentes
- Flujo completo de importación

Entrega inicialmente un documento de diseño técnico que describa:

- Archivos que habrá que modificar.
- Nuevos modelos necesarios.
- Nuevos campos necesarios.
- Migraciones necesarias.
- Estrategia de clasificación.
- Estrategia de confianza.
- Estrategia de corrección manual.
- Compatibilidad futura con Machine Learning.

No implementar hasta que el diseño haya sido revisado.

---

# OBJETIVO GENERAL

Implementar el módulo completo de:

"Categorización automática basada en reglas"

integrado directamente dentro del flujo de importación.

La clasificación debe realizarse antes de persistir cada transacción.

Flujo objetivo:

```text
Importación
↓
Normalización
↓
Clasificación
↓
Persistencia
```

Toda transacción importada debe quedar clasificada automáticamente.

---

# CONTEXTO ACTUAL

Actualmente ya existen:

✅ Gestión de usuarios

✅ Gestión de cuentas

✅ Importación de extractos

✅ Persistencia PostgreSQL

✅ Detección de duplicados

✅ Hash corregido incluyendo account_id

✅ Normalización nivel 1

✅ Arquitectura Machine Learning preparada

✅ Dataset representativo de movimientos importado

✅ Validación con datos bancarios de prueba

---

# REQUISITO CRÍTICO 1
## COMPATIBILIDAD CON INE

La clasificación debe diseñarse para ser compatible con el Instituto Nacional de Estadística (INE).

Se utilizarán dos niveles de clasificación.

### Nivel 1 - Categoría de Usuario

Ejemplos:

- Supermercado
- Gasolinera
- Streaming
- Farmacia
- Restaurante
- Seguros
- Electricidad
- Telefonía

### Nivel 2 - Categoría INE

Ejemplos:

- Alimentación y bebidas no alcohólicas
- Transporte
- Sanidad
- Ocio y cultura
- Comunicaciones
- Vivienda, agua, electricidad y combustibles
- Restaurantes y hoteles

Cada categoría de usuario deberá mapearse de forma inequívoca a una categoría INE.

---

# REQUISITO CRÍTICO 2
## TRAZABILIDAD

La clasificación automática nunca debe sobrescribirse.

El sistema debe conservar:

- clasificación propuesta
- categoría INE propuesta
- confidence_score
- classification_source

Además debe permitir almacenar posteriormente:

- corrección del usuario
- fecha de corrección
- usuario que corrigió
- categoría corregida

---

# REQUISITO CRÍTICO 3
## CONFIDENCE SCORE

Cada clasificación deberá almacenar:

```text
category_id
ine_category
confidence_score
classification_source
```

Fuentes permitidas:

```text
RULE_ENGINE
ML_MODEL
USER_CORRECTION
```

Valores iniciales de confianza:

### Coincidencia exacta

95

### Coincidencia fuerte

85

### Coincidencia parcial

70

### Sin coincidencia

0

---

# REQUISITO CRÍTICO 4
## REVISIÓN MANUAL

Toda clasificación con:

```text
confidence_score < 80
```

deberá marcarse como:

```text
PENDIENTE DE REVISIÓN
```

No implementar todavía la pantalla de usuario.

Preparar únicamente:

- modelos
- schemas
- servicios
- repositorios

para soportar revisiones futuras.

---

# TAREA 1

Analizar:

```text
backend/app/models/category.py
backend/app/models/transaction.py

backend/app/services/import_service.py
backend/app/services/category_service.py
backend/app/services/transaction_classification_service.py

backend/app/repositories/category_repository.py

backend/app/schemas/transaction.py
backend/app/schemas/classification.py
```

Determinar:

- qué existe
- qué falta
- qué debe ampliarse

---

# TAREA 2

Revisar el modelo Category.

Comprobar si soporta:

- nombre
- descripción
- categoría INE
- código INE
- estado activo

Modificar si es necesario.

---

# TAREA 3

Crear catálogo inicial.

Mínimo:

```text
SUPERMERCADO
GASOLINERA
RESTAURANTE
STREAMING
FARMACIA
SEGUROS
ELECTRICIDAD
TELEFONIA
NOMINA
TRANSFERENCIA
OTROS
```

Todas deberán mapear a INE.

---

# TAREA 4

Implementar motor de reglas.

Evitar cadenas largas de if/else.

Utilizar:

- diccionarios
- mapas
- configuración centralizada

Ejemplos:

```text
MERCADONA
LIDL
EROSKI
CARREFOUR
→ SUPERMERCADO

REPSOL
CEPSA
SHELL
→ GASOLINERA

NETFLIX
SPOTIFY
DISNEY
→ STREAMING

MOVISTAR
VODAFONE
ORANGE
→ TELEFONIA

IBERDROLA
ENDESA
NATURGY
→ ELECTRICIDAD
```

---

# TAREA 5

Integrar la clasificación dentro de import_service.py

Nuevo flujo:

```text
leer fila
↓
normalizar concepto
↓
clasificar
↓
calcular confianza
↓
persistir
```

---

# TAREA 6

Gestionar conceptos desconocidos.

Resultado:

```text
Categoría: OTROS
Confidence: 0
Classification Source: RULE_ENGINE
```

---

# TAREA 7

Preparar arquitectura para Machine Learning futuro.

No implementar ML todavía.

Diseñar para permitir:

```text
Reglas
↓
Reglas + ML
↓
ML + Corrección Usuario
```

sin modificar el flujo de importación.

---

# TAREA 8

Actualizar si es necesario:

- Models
- Schemas
- Services
- Repositories
- Endpoints

Manteniendo la arquitectura actual.

---

# TAREA 9

Generar migraciones necesarias.

Explicar claramente:

- qué cambia
- por qué cambia

---

# TAREA 10

Generar ejemplos de validación.

Probar:

```text
MERCADONA
LIDL
REPSOL
CEPSA
NETFLIX
SPOTIFY
MOVISTAR
IBERDROLA
```

Mostrar:

- categoría
- categoría INE
- confidence score

---

# TAREA 11

Actualizar obligatoriamente:

```text
docs/CONTEXTO_COPILOT.md
```

Actualizar:

- Estado funcional actual.
- Próximos pasos.
- Archivos críticos.
- Nuevas decisiones arquitectónicas.

Añadir entrada en:

```markdown
# Historial de implementación
```

---

# TAREA 12

Generar informe final.

Incluir:

1. Archivos modificados.
2. Cambios realizados.
3. Flujo completo de clasificación.
4. Sistema de confianza.
5. Sistema de corrección manual.
6. Integración futura con Machine Learning.
7. Pasos de prueba.
8. Mejoras futuras.

---

# CRITERIO DE ÉXITO

Al finalizar, una transacción importada deberá disponer de:

- categoría usuario
- categoría INE
- confidence_score
- classification_source

y quedar preparada para revisión manual si la confianza es inferior a 80%.