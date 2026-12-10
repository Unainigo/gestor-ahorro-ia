from enum import Enum


class ClassificationSource(str, Enum):
    RULE_ENGINE = "RULE_ENGINE"
    ML_MODEL = "ML_MODEL"
    USER_CORRECTION = "USER_CORRECTION"
