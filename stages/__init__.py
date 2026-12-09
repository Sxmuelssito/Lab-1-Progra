"""Etapas del pipeline."""

from .carga import CargaExperimentos
from .colectivo import ComparacionExperimentos
from .exportacion import ExportacionResultados
from .individual import AnalisisIndividual
from .preparacion import PreparacionTrayectorias
from .espacial import AnalisisEspacial
from .tabla import ConstruccionTabla

__all__ = [
    "AnalisisEspacial",
    "AnalisisIndividual",
    "CargaExperimentos",
    "ComparacionExperimentos",
    "ConstrccionTabla",
    "ExportacionResultados",
    "PreparacionTrayectorias",
]


