from enum import Enum


class CategoryType(str, Enum):

    INCOME = "income"

    FOOD = "food"

    TRANSPORT = "transport"

    LEISURE = "leisure"

    HEALTH = "health"

    HOUSING = "housing"

    SUPPLIES = "supplies"

    SUBSCRIPTIONS = "subscriptions"

    EDUCATION = "education"

    TAXES = "taxes"

    INSURANCE = "insurance"

    OTHER = "other"