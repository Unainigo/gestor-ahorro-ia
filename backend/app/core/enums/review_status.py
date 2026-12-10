from enum import Enum


class ReviewStatus(str, Enum):
    PENDING_REVIEW = "PENDING_REVIEW"
    NOT_REQUIRED = "NOT_REQUIRED"
    REVIEWED = "REVIEWED"
