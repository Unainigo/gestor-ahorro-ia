from enum import Enum


class GoalStatus(str, Enum):

    ACTIVE = "active"

    COMPLETED = "completed"

    CANCELLED = "cancelled"

    PAUSED = "paused"