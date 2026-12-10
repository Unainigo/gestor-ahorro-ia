from enum import Enum


class RecommendationStatus(str, Enum):

    PENDING = "pending"

    ACCEPTED = "accepted"

    DISMISSED = "dismissed"

    APPLIED = "applied"