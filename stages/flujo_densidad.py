
import numpy as np
import pandas as pd

from models.resultado_analisis import ResultadoAnalisis
from pipeline.contexto import ContextoPipeline
from pipeline.etapa import EtapaPipeline
from stages.espacial import (AnalisisEspacial, ancho_corredor, inicio_corredor, largo_zona,
                            linea_flujo, ventana_tiempo, zona_medicion)

class FlujoDensidad(EtapaPipeline[ResultadoAnalisis, ResultadoAnalisis]):

    def ejecutar(self, resultado: ResultadoAnalisis, contexto: ContextoPipeline) -> ResultadoAnalisis:
        desde = inicio_corredor + zona_medicion * largo_zona
        hasta = desde + largo_zona
        area = largo_zona * ancho_corredor
        print(f"Área de medición: {round(desde, 2)} a {round(hasta, 2)} m ({round(area, 2)} m²), "
            f"línea de flujo en {linea_flujo} m, ventanas de {ventana_tiempo} s")
        
        for experimento in resultado.experimentos:
            tabla = experimento.tabla
            eje, sentido = AnalisisEspacial()._direccion_caminata(experimento)
            avance = sentido * tabla[eje].values

            inicio = tabla["t_s"].min()
            tabla["ventana"] = ((tabla["t_s"].values - inicio) / ventana_tiempo).astype(int)
            tabla["en_area"] = (avance >= desde) & (avance < hasta)

            por_frame = tabla.groupby("frame")[["en_area", "ventana"]].aggregate({"en_area": "sum", "ventana": "min"})
            por_frame["densidad"] = por_frame["en_area"] / area
            densidad = por_frame.groupby("ventana")["densidad"].mean()

            en_area = tabla[tabla["en_area"] & (tabla["v_m_s"] >= 0)]
            velocidad = en_area.groupby("ventana")["v_m_s"].mean()

            cruces = self._cruces_por_ventana(tabla, avance, inicio)

            serie = pd.DataFrame({"densidad_p_m2": densidad, "velocidad_m_s": velocidad})
            serie["inicio_s"] = serie.index.values * ventana_tiempo + inicio
            serie["flujo_especifico_q_p_m_s"] = serie["densidad_p_m2"] * serie["velocidad_m_s"]   
            serie["cruces"] = [cruces[k] if k in cruces.index else 0 for k in serie.index.values]
            serie["flujo_cruce_J_p_s"] = serie["cruces"] / ventana_tiempo                      
            serie["flujo_cruce_por_ancho_p_m_s"] = serie["flujo_cruce_J_p_s"] / ancho_corredor 

            fin = tabla["t_s"].max()
            serie = serie[serie["inicio_s"] + ventana_tiempo <= fin]
            resultado.series_flujo[experimento.nombre] = serie

            resumen = experimento.resultados_colectivos
            resumen["fd_ventanas"] = serie.shape[0]
            resumen["fd_densidad_media_p_m2"] = serie["densidad_p_m2"].mean()
            resumen["fd_velocidad_media_m_s"] = serie["velocidad_m_s"].mean()
            resumen["fd_q_medio_p_m_s"] = serie["flujo_especifico_q_p_m_s"].mean()
            resumen["fd_J_medio_p_s"] = serie["flujo_cruce_J_p_s"].mean()
            resumen["fd_J_por_ancho_medio_p_m_s"] = serie["flujo_cruce_por_ancho_p_m_s"].mean()
            resumen["fd_J_maximo_p_s"] = serie["flujo_cruce_J_p_s"].max()

            print(f"{experimento.nombre}: {serie.shape[0]} ventanas, densidad {round(resumen['fd_densidad_media_p_m2'], 2)} p/m², "
                    f"q = ρv {round(resumen['fd_q_medio_p_m_s'], 2)} p/(m·s), "
                    f"J/b {round(resumen['fd_J_por_ancho_medio_p_m_s'], 2)} p/(m·s)")
        return resultado

    def _cruces_por_ventana(self, tabla: pd.DataFrame, avance: np.ndarray, inicio: float) -> pd.Series:
        """Cuenta, por ventana, cuántos peatones cruzan la línea de flujo por primera vez."""
        ids = tabla["id_peaton"].values
        t = tabla["t_s"].values
        antes = avance[:-1]
        despues = avance[1:]
        mismo = ids[1:] == ids[:-1]
        cruza = mismo & (((antes < linea_flujo) & (despues >= linea_flujo)) |
                        ((despues < linea_flujo) & (antes >= linea_flujo)))
        cruces = pd.DataFrame({"id_peaton": ids[1:][cruza], "t_s": t[1:][cruza]})
        primer_cruce = cruces.groupby("id_peaton")["t_s"].min()          
        ventanas = pd.DataFrame({"ventana": ((primer_cruce.values - inicio) / ventana_tiempo).astype(int),
                                "uno": np.ones(len(primer_cruce))})
        return ventanas.groupby("ventana")["uno"].sum()