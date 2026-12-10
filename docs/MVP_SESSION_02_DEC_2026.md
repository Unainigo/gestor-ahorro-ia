# Comandos para Retomar el Proyecto

## 1. Situarse en la raíz del proyecto

```powershell
cd "C:\ruta\al\proyecto\Gestor_Ahorro_IA"
```

---

## 2. Revisar estructura actual

```powershell
tree backend /F
```

---

## 3. Comprobar archivos Python

```powershell
Get-ChildItem backend -Recurse -Filter *.py
```

---

## 4. Revisar posibles imports rotos

```powershell
Get-ChildItem backend -Recurse -Filter *.py |
Select-String "from app\."
```

---

## 5. Revisar requirements

```powershell
Get-Content backend\requirements.txt
```

---

## 6. Estado actual del MVP

Modelos completados:

- User
- UserPreference
- Account
- Category
- Transaction
- TransactionClassification
- MLModel
- Prediction
- SavingGoal

Autenticación completada:

- JWTService
- AuthService
- Auth Routes
- Users Routes
- get_current_user()

Archivos principales completados:

- config.py
- dependencies.py
- session.py
- base.py
- main.py

---

# Primer trabajo de la siguiente sesión

Generar módulo Account completo.

Archivos:

```text
backend/app/schemas/account.py

backend/app/repositories/account_repository.py

backend/app/services/account_service.py

backend/app/api/accounts/routes.py
```

Endpoints a implementar:

```http
GET    /api/v1/accounts

POST   /api/v1/accounts

PUT    /api/v1/accounts/{id}

DELETE /api/v1/accounts/{id}
```

---

# Segundo trabajo

CRUD Transactions.

Archivos:

```text
backend/app/schemas/transaction.py

backend/app/repositories/transaction_repository.py

backend/app/services/transaction_service.py

backend/app/api/transactions/routes.py
```

---

# Tercer trabajo

Importación CSV.

Endpoint:

```http
POST /api/v1/transactions/import
```

Formato:

```csv
fecha,descripcion,importe
```

Ejemplo:

```csv
2026-01-01,MERCADONA,-54.23
2026-01-02,NOMINA,2200
2026-01-03,NETFLIX,-12.99
```

---

# Cuarto trabajo

Integración BERT.

Flujo:

Transaction
↓
ClassificationService
↓
BETO
↓
Category
↓
TransactionClassification

---

# Quinto trabajo

Forecasting MVP.

Tecnología:

```python
LinearRegression
```

Endpoints:

```http
GET /api/v1/predictions/3m

GET /api/v1/predictions/6m

GET /api/v1/predictions/12m
```

---

# Cómo continuar mañana con Copilot

Pegar este documento y escribir:

"Continuamos Savings AI Platform MVP. Hemos terminado la auditoría, los modelos, JWT y autentificación. Empezamos por Account CRUD."

Con esa frase podremos continuar exactamente desde este punto.