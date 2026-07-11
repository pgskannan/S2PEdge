from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class ValidationError:
    code: str
    message: str


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    errors: List[ValidationError]

    @staticmethod
    def success() -> "ValidationResult":
        return ValidationResult(ok=True, errors=[])

    @staticmethod
    def failure(errors: List[ValidationError]) -> "ValidationResult":
        return ValidationResult(ok=False, errors=list(errors))
