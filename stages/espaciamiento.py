import numpy as np 
from scipy.spatial import cKDTree

from models.experimento import Experimento
from pipeline.contexto import ContextoPipeline
from pipeline.etapa import EtapaPipeline
from stages.espacial import AnalisisEspacial, inicio_corredor, fin_corredor

k_vecinos = 10 

class Espaciamiento(EtapaPipeline[list[Experimento], list[Experimento]]):

    def ejecutar(self, experimentos: list[Experimento], contexto: ContextoPipeline) -> list[Experimento]:
        for experimento in experimentos:
            tabla = experimento.tabla
            s10 = np.ones(tabla.shape[0]) * np.nan
            frames_usados = 0

            for frame, grupo in tabla.groupby("frame"):
                if grupo.shape[0] < k_vecinos + 1:
                    continue
                posiciones = grupo[["x", "y"]].values
                arbol = cKDTree(posiciones)

                distancias, indices = arbol.query(posiciones, k=k_vecinos + 1)
                s10[grupo.index.values] = distancias[:, 1:].mean(axis=1)
                frames_usados += 1

            tabla["s10_m"] = s10
            tabla["en_corredor"] = self._adentro_corredor(experimento)

            pares = tabla[(tabla["s10_m"] > 0) & (tabla["v_m_s"] >= 0) & tabla["en_corredor"]]

            resultados = experimento.resultados_colectivos
            resultados["esp_frames_con_10_vecinos"] = frames_usados
            resultados["esp_pares_validos"] = pares.shape[0]
            resultados["esp_s10_media_m"] = pares["s10_m"].mean()
            resultados["esp_s10_mediana_m"] = pares["s10_m"].median()
            resultados["esp_s10_minimo_m"] = pares["s10_m"].min()
            resultados["esp_s10_maximo_m"] = pares["s10_m"].max()

            print(f"{experimento.nombre}: {pares.shape[0]} pares (s10, v), "
                f"espaciamiento medio {round(resultados['esp_s10_media_m'], 2)} m")
        return experimentos


    def _adentro_corredor(self,  experimento: Experimento) -> np.ndarray:
        eje, sentido = AnalisisEspacial()._direccion_caminata(experimento)
        avance = sentido * experimento.tabla[eje].values    
        return (avance >= inicio_corredor) & (avance < fin_corredor)



