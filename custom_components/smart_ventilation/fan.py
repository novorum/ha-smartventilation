from __future__ import annotations

from dataclasses import dataclass

from .const import MODE_CO2, MODE_MANUAL


@dataclass
class FanCommandRateLimiter:
    deadband: float
    command_interval: float
    reapply_interval: float = 300.0
    last_target: int | None = None
    last_apply: float = 0.0

    def should_apply(self, target: int, mode: str, now: float) -> bool:
        if self.last_target is None:
            return True
        elapsed = now - self.last_apply
        if target == self.last_target:
            return elapsed >= self.reapply_interval
        if mode in (MODE_MANUAL, MODE_CO2):
            return True
        if abs(target - self.last_target) < self.deadband:
            return False
        return elapsed >= self.command_interval

    def mark_applied(self, target: int, now: float) -> None:
        self.last_target = target
        self.last_apply = now
