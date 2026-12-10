from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings

from app.api.auth.routes import (
    router as auth_router
)

from app.api.transactions.import_routes import (
    router as import_router
)

from app.api.accounts.routes import (
    router as accounts_router
)

from app.api.users.routes import (
    router as users_router
)
from app.api.categories.routes import (
    router as categories_router
)
from app.api.training_datasets.routes import (
    router as training_datasets_router
)
from app.api.predictions import (
    router as predictions_router,
)
from app.api.recommendations import (
    router as recommendations_router,
)
from app.database.base import Base
from app.database.session import engine
from app.database.seed import (
    seed_categories,
)
from sqlalchemy.ext.asyncio import (
    AsyncSession,
)

import app.models

from app.api.transactions.routes import (
    router as transactions_router
)

async def init_database():

    async with engine.begin() as conn:

        await conn.run_sync(
            Base.metadata.create_all
        )

async def seed_database():

    from app.database.session import (
        AsyncSessionLocal
    )


    async with AsyncSessionLocal() as db:

        await seed_categories(db)

# ==================================================
# API CONFIGURATION
# ==================================================

API_PREFIX = "/api/v1"

# ==================================================
# APPLICATION LIFECYCLE
# ==================================================


@asynccontextmanager
async def lifespan(
    app: FastAPI
) -> AsyncIterator[None]:

    print(
        f"Starting {settings.APP_NAME}"
    )

    #
    # FUTURE:
    #
    # MLModelRegistry.initialize()
    #
    await init_database()
    await seed_database()

    yield

    print(
        f"Stopping {settings.APP_NAME}"
    )


# ==================================================
# FASTAPI
# ==================================================

app = FastAPI(
    title=settings.APP_NAME,
    description="Savings AI Platform API",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# ==================================================
# CORS
# ==================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    origin.strip()
    for origin in settings.BACKEND_CORS_ORIGINS.split(",")
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================================================
# HEALTH CHECK
# ==================================================


@app.get(
    "/health",
    tags=["Health"],
)
async def health():

    return {
        "status": "healthy",
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    }


# ==================================================
# AUTH ROUTES
# ==================================================

app.include_router(
    auth_router,
    prefix=API_PREFIX,
)

# ==================================================
# USERS ROUTES
# ==================================================

app.include_router(
    users_router,
    prefix=API_PREFIX,
)

app.include_router(
    categories_router,
    prefix=API_PREFIX,
)

app.include_router(
    training_datasets_router,
    prefix=API_PREFIX,
)

# ==================================================
# API ROUTERS
# ==================================================

#
app.include_router(
    accounts_router,
    prefix=API_PREFIX
)
#
app.include_router(
    transactions_router,
    prefix=API_PREFIX
)

app.include_router(
    import_router,
    prefix=API_PREFIX
)
app.include_router(
    predictions_router,
    prefix=API_PREFIX,
)
app.include_router(
    recommendations_router,
    prefix=API_PREFIX,
)
#
# app.include_router(
#     goals_router,
#     prefix=API_PREFIX
# )
#