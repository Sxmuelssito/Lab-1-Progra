import time

import numpy as np 

from models.experimento import Experimento 
from pipeline.contexto import ContextoPipeline
from pipeline.etapa import EtapaPipeline

repeticiones = 5 

class ComparacionRendimiento(EtapaPipeline[list[Experimento], list[Experimento]]):

    def ejecutar(self, experimentos: list[Experimento], contexto: ContextoPipeline) -> list[Experimento]:
        fps = contexto.fps
        print("Comparación de tiempos: ciclo for (Lab 1) vs NumPy (Lab 2)")
        for experimento in experimentos:
            tiempos_for = [self._medir(self._version_for, experimento, fps) for i in range(repeticiones)]
            tiempos_numpy = [self._medir(self._version_numpy, experimento, fps) for i in range(repeticiones)]

            prom_for = sum(tiempos_for) / repeticiones
            prom_numpy = sum(tiempos_numpy) / repeticiones

            con_for = np.array(self._version_for(experimento, fps))
            con_numpy = self._version_numpy(experimento, fps)
            diferencia = np.abs(con_for - con_numpy).max()

            resultados = experimento.resultados_colectivos
            resultados["rend_observaciones"] = experimento.tabla.shape[0]
            resultados["rend_repeticiones"] = repeticiones
            resultados["rend_tiempo_for_s"] = prom_for
            resultados["rend_tiempo_for_min_s"] = min(tiempos_for)
            resultados["rend_tiempo_numpy_s"] = prom_numpy
            resultados["rend_tiempo_numpy_min_s"] = min(tiempos_numpy)
            resultados["rend_veces_mas_rapido"] = prom_for / prom_numpy
            resultados["rend_diferencia_maxima_m_s"] = diferencia

            print(f"{experimento.nombre}: {experimento.tabla.shape[0]} observaciones, for: "
                f"{round(prom_for, 4)} s, numpy: {round(prom_numpy, 4)} s, {round(prom_for / prom_numpy, 1)} veces más rápido, diferencia máxima {diferencia}")
        return experimentos


    def _medir(self, funcion, experimento: Experimento, fps: float) -> float: 
        inicio = time.perf_counter()
        funcion(experimento, fps)
        return time.perf_counter() - inicio

    def _version_for(self, experimento: Experimento, fps: float) -> list[float]:
        velocidades = []
        for trayectoria in experimento.trayectorias: 
            velocidades.extend(trayectoria.calcular_velocidades(fps))
        return velocidades

    def _version_numpy(self, experimento: Experimento, fps: float) -> np.ndarray:
        tabla = experimento.tabla
        ids = tabla["id_peaton"].values
        frames = tabla["frame"].values
        x = tabla["x"].values
        y = tabla["y"].values

        dx = x[1:] - x[:-1]
        dy = y[1:] - y[:-1]
        dt = (frames[1:] - frames[:-1]) / fps
        valido = (ids[1:] == ids[:-1]) & (dt > 0)

        return np.sqrt(dx[valido]**2 + dy[valido]**2) / dt[valido]

