"""Contrato declarativo para backends de IA basados en CLI."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CliSpec:
    """Describe cómo invocar una CLI de IA sin código específico por herramienta."""

    name: str
    command: list[str]
    model_flag: str = "--model"
    prompt_mode: str = "arg"
    output_format: str = "json"
    timeout: int = 120
    env: dict[str, str] = field(default_factory=dict)
