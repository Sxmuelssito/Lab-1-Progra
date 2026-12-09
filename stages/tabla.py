"""Etapa que convierte las trayectorias en una tabla de pandas y calcula la cinemática con numpy"""
import pandas as pd 
import numpy as np 

from models.experimento import Experimento
from pipeline.contexto import ContextoPipeline
from pipeline.etapa import EtapaPipeline


class ConstruccionTabla(EtapaPipeline[list[Experimento], list[Experimento]]):

    def ejecutar(self, experimentos: list[Experimento], contexto: ContextoPipeline ) -> list[Experimento]:
        for experimento in experimentos: 
            tabla = self._crear_tabla(experimento)
            tabla = self._calcular_cinematica(tabla, contexto.fps)
            experimento.tabla = tabla 
            self._revisar(experimento)
        return experimentos

    def _crear_tabla(self, experimento: Experimento) -> pd.DataFrame:
        observaciones = [obs for t in experimento.trayectorias for obs in t.observaciones]
        return pd.DataFrame({
            "experimento": [experimento.nombre for obs in observaciones],
            "id_peaton": [obs.id_peaton for obs in observaciones],
            "frame": [obs.frame for obs in observaciones],
            "x": [obs.x for obs in observaciones],
            "y": [obs.y for obs in observaciones],
        })


    def _calcular_cinematica(self, tabla: pd.DataFrame, fps: float) -> pd.DataFrame:
        ids = tabla["id_peaton"].values
        frames = tabla["frame"].values
        x = tabla["x"].values
        y = tabla["y"].values
        n = len(tabla)

        dx = x[1:] - x[:-1]
        dy = y[1:] - y[:-1]
        dt = (frames[1:] - frames[:-1]) / fps 

        valido = (ids[1:] == ids[:-1]) & (dt > 0)

        d = np.ones(n) * np.nan
        intervalo = np.ones(n) * np.nan 
        v = np.ones(n) * np.nan

        distancias = np.sqrt(dx**2 + dy**2) 
        d[:-1][valido] = distancias[valido]
        intervalo[:-1][valido] = dt[valido]
        v[:-1][valido] = distancias[valido] / dt[valido]

        tabla["t_s"] = frames / fps
        tabla["d_m"] = d 
        tabla["dt_s"] = intervalo 
        tabla["v_m_s"] = v 


        t_v = tabla["t_s"].values + intervalo / 2 
        tabla["t_v_s"] = t_v


        a = np.ones(n) * np.nan
        a[:-1] = (v[1:] - v[:-1]) / (t_v[1:] - t_v[:-1])
        tabla["a_m_s2"] = a

        return tabla 

    def _revisar(self, experimento: Experimento) -> None: 
        tabla = experimento.tabla 
        intervalos = tabla["dt_s"]
        saltos = len(tabla[intervalos > intervalos.min()])
        experimento.validacion = {
            "observaciones": tabla.shape[0],
            "peatones": len(experimento.trayectorias),
            "frames_faltantes_(saltos)": saltos,
            "intervalos_no_validos": len(tabla[intervalos <= 0]),
            "velocidades_calculadas": tabla["v_m_s"].count(),
            "x_min_m": tabla["x"].min(), "x_max_m": tabla["x"].max(),
            "y_min_m": tabla["y"].min(), "y_max_m": tabla["y"].max(),
        }
        print(f"{experimento.nombre}: tabla con {tabla.shape[0]} filas, "
            f"{len(experimento.trayectorias)} peatones, {saltos} saltos de frame")
        