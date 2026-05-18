from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ActionResult:
    success: bool
    detail: str


class BaseAction(ABC):
    """Abstract interface for every executable action ShowUp can take."""

    @abstractmethod
    async def validate(self, payload: dict) -> bool:
        """Return True if *payload* has all required fields for this action type."""

    @abstractmethod
    async def execute(self, payload: dict) -> ActionResult:
        """Execute the action and return a result describing what happened."""
