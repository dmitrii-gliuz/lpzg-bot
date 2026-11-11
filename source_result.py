from dataclasses import dataclass
from enum import StrEnum


@dataclass(frozen=True, kw_only=True)
class SourceResult:
    source_name: str
    status: SourceStatus
    events: dict
    error: str | None = None
    warnings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        match self.status:
            case SourceStatus.FAILED:
                if not self.error:
                    raise ValueError("Error message is required for FAILED status")
                if self.events:
                    raise ValueError("Events must be empty for FAILED status")
            case SourceStatus.DEGRADED:
                if not self.warnings:
                    raise ValueError("Warnings are required for DEGRADED status")
                if self.error:
                    raise ValueError("Error message is not allowed for DEGRADED status")
            case SourceStatus.OK:
                if self.error:
                    raise ValueError("Error message is not allowed for OK status")
                if self.warnings:
                    raise ValueError("Warnings are not allowed for OK status")


class SourceStatus(StrEnum):
    OK = "ok"
    DEGRADED = "degraded"
    FAILED = "failed"
