from sqlalchemy import select

from app.core.enums.category_type import CategoryType
from app.models.category import Category


SYSTEM_CATEGORIES = [
    ("Alimentación", "food", CategoryType.FOOD, "01",
     "Alimentación y bebidas no alcohólicas"),
    ("Transporte", "transport", CategoryType.TRANSPORT, "07",
     "Transporte"),
    ("Ocio y cultura", "leisure", CategoryType.LEISURE, "09",
     "Ocio, deporte y cultura"),
    ("Salud", "health", CategoryType.HEALTH, "06", "Salud"),
    ("Vivienda", "housing", CategoryType.HOUSING, "04",
     "Vivienda, agua, electricidad, gas y otros combustibles"),
    ("Suministros", "supplies", CategoryType.SUPPLIES, "04",
     "Vivienda, agua, electricidad, gas y otros combustibles"),
    ("Suscripciones", "subscriptions", CategoryType.SUBSCRIPTIONS, None, None),
    ("Educación", "education", CategoryType.EDUCATION, "10", "Educación"),
    ("Impuestos", "taxes", CategoryType.TAXES, None, None),
    ("Seguros", "insurance", CategoryType.INSURANCE, "12.5", "Seguros"),
    ("Otros", "other", CategoryType.OTHER, None, None),
    ("Ingresos", "income", CategoryType.INCOME, None, None),
    ("Supermercado", "supermarket", CategoryType.FOOD, "01",
     "Alimentación y bebidas no alcohólicas"),
    ("Gasolinera", "gas_station", CategoryType.TRANSPORT, "07",
     "Transporte"),
    ("Restaurante", "restaurant", CategoryType.FOOD, "11",
     "Restaurantes y servicios de alojamiento"),
    ("Streaming", "streaming", CategoryType.SUBSCRIPTIONS, "09",
     "Ocio, deporte y cultura"),
    ("Farmacia", "pharmacy", CategoryType.HEALTH, "06", "Salud"),
    ("Electricidad", "electricity", CategoryType.SUPPLIES, "04",
     "Vivienda, agua, electricidad, gas y otros combustibles"),
    ("Telefonía", "telephony", CategoryType.SUBSCRIPTIONS, "08",
     "Información y comunicación"),
    ("Nómina", "payroll", CategoryType.INCOME, None, None),
    ("Transferencia", "transfer", CategoryType.OTHER, None, None),
]


async def seed_categories(db) -> None:
    for (
        name,
        training_label,
        category_type,
        ine_code,
        ine_name,
    ) in SYSTEM_CATEGORIES:
        result = await db.execute(
            select(Category).where(
                Category.training_label == training_label
            )
        )
        category = result.scalar_one_or_none()

        if category is None:
            category = Category(
                name=name,
                training_label=training_label,
                category_type=category_type,
                is_system=True,
            )
            db.add(category)

        if category.is_system:
            category.ine_code = ine_code
            category.ine_name = ine_name

    await db.commit()
