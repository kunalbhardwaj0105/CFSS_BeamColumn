from dataclasses import dataclass


@dataclass
class DesignResults:
    utilization: float = 0.0
    status: str = "NOT CHECKED"