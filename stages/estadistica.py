import numpy as np 
import pandas as pd 

from models.experimento import Experimento
from pipeline.contexto import ContextoPipeline
from pipeline. etapa import EtapaPipeline

ventanas_suavizado = [3, 9, 17]

class EstadisticaVelocidades(EtapaPipeline[list[Experimento], list[Experimento]]): 

    def ejecutar(self, experimentos: list[Experimento], contexto: ContextoPipeline) -> list[Experimento]:
        for experimento in experimentos:
            tabla = experimento.tabla
            resultados = experimento.resultados_colectivos

            instantaneas = tabla[tabla["v_m_s"] >= 0]["v_m_s"]
            por_peaton = tabla.groupby("id_peaton")["v_m_s"].mean()
            self._guardar(resultados, "inst", self._resumen(instantaneas))
            self._guardar(resultados, "peaton", self._resumen(por_peaton))

            self._marcar_atipicos(experimento, instantaneas)

            for k in ventanas_suavizado:
                self._suavizar(experimento, k)

            print(f"{experimento.nombre}: velocidad media {round(resultados['inst_media'], 3)} m/s, "
                f"mediana {round(resultados['inst_mediana'], 3)} m/s, "
                f"atípicos {resultados['atip_cantidad']} ({round(resultados['atip_porcentaje'], 1)} %)")
        return experimentos

    def _resumen(self, velocidades: pd.Series) -> dict[str, float]:
        q1 = velocidades.quantile(0.25)
        q3 = velocidades.quantile(0.75)
        return {
        "n": velocidades.count(),
        "media": velocidades.mean(),
        "mediana": velocidades.median(),
        "minimo": velocidades.min(),
        "maximo": velocidades.max(),
        "varianza": velocidades.var(),
        "desv_estandar": velocidades.std(),
        "q1": q1,
        "q3": q3,
        "iqr": q3 - q1,
        "p10": velocidades.quantile(0.10),
        "p90": velocidades.quantile(0.90),
        }

    def _guardar(self, resultados: dict, prefijo: str, indicadores: dict) -> None:
        for clave in indicadores:
            resultados[f"{prefijo}_{clave}"] = indicadores[clave]


    def _marcar_atipicos(self, experimento: Experimento, velocidades: pd.Series) -> None:
        resultados = experimento.resultados_colectivos
        tabla = experimento.tabla
        limite_inf = resultados["inst_q1"] - 1.5 * resultados["inst_iqr"]
        limite_sup = resultados["inst_q3"] + 1.5 * resultados["inst_iqr"]

        v = tabla["v_m_s"].values
        atipico = (v < limite_inf) | (v > limite_sup)       
        tabla["atipico"] = atipico

        aislado = np.zeros(len(v), dtype=bool)
        aislado[1:-1] = atipico[1:-1] & ~atipico[:-2] & ~atipico[2:]

        cantidad = atipico.sum()
        resultados["atip_limite_inferior_m_s"] = limite_inf
        resultados["atip_limite_superior_m_s"] = limite_sup
        resultados["atip_cantidad"] = cantidad
        resultados["atip_porcentaje"] = 100 * cantidad / len(velocidades)
        resultados["atip_bajo_limite"] = (v < limite_inf).sum()
        resultados["atip_sobre_limite"] = (v > limite_sup).sum()
        resultados["atip_aislados"] = aislado.sum()
        resultados["atip_sobre_2_5_m_s"] = (v > 2.5).sum()  
        resultados["atip_peatones_con_atipicos"] = len(tabla[atipico].groupby("id_peaton"))

    def _suavizar(self, experimento: Experimento, k: int) -> None:
        tabla = experimento.tabla
        v = tabla["v_m_s"].values
        ids = tabla["id_peaton"].values
        n = len(v)

        suma = np.zeros(n)
        completa = np.ones(n, dtype=bool)
        for j in range(k):
            desplazada = np.ones(n) * np.nan
            desplazada[j:] = v[:n - j]
            mismo_peaton = np.zeros(n, dtype=bool)
            mismo_peaton[j:] = ids[j:] == ids[:n - j]

            suma += desplazada
            completa = completa & mismo_peaton

        suave = suma / k
        suave[~completa] = np.nan
        tabla[f"v_suave_k{k}"] = suave

        filas = tabla[tabla[f"v_suave_k{k}"] >= 0]
        resultados = experimento.resultados_colectivos
        resultados[f"suave_k{k}_desv_original"] = filas["v_m_s"].std()
        resultados[f"suave_k{k}_desv_suavizada"] = filas[f"v_suave_k{k}"].std()
        resultados[f"suave_k{k}_filas_sin_valor"] = n - len(filas)

