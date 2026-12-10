"""Resultados de los análisis realizados sobre varios experimentos."""
import pandas as pd

from dataclasses import dataclass, field

from .experimento import Experimento



@dataclass
class ResultadoAnalisis:
    """Conserva los experimentos y los resultados de su comparación."""

    experimentos: list[Experimento]
    comparacion: dict[str, float]
    pares: pd.DataFrame | None = None
    modelos: list = field(default_factory = list)
    series_flujo: dict = field(default_factory=dict)
    
    