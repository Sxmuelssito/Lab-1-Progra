import numpy as np 
import pandas as pd

from models.modelo_velocidad import ModeloLineal, ModeloWeidmann
from models.resultado_analisis import ResultadoAnalisis
from pipeline.contexto import ContextoPipeline
from pipeline.etapa import EtapaPipeline

columna_velocidad = "v_m_s"
fraccion_ajuste = 0.7 

class ModeladoVelocidad(EtapaPipeline[ResultadoAnalisis, ResultadoAnalisis]):

    def ejecutar(self, resultado: ResultadoAnalisis, contexto: ContextoPipeline) -> ResultadoAnalisis:
        pares = self._juntar_pares(resultado)
        ajuste = pares[pares["es_ajuste"]]
        evaluacion = pares[~pares["es_ajuste"]]
        print(f"Pares (s10, v): {pares.shape[0]} en total, {ajuste.shape[0]} para ajuste, "
            f"{evaluacion.shape[0]} para evaluación")

        modelos = [ModeloLineal(), ModeloWeidmann()]
        for modelo in modelos:
            modelo.ajustar(ajuste["s10_m"].values, ajuste["v"].values)

            modelo.metricas_ajuste = modelo.metricas(ajuste["s10_m"].values, ajuste["v"].values)
            modelo.metricas_evaluacion = modelo.metricas(evaluacion["s10_m"].values, evaluacion["v"].values)

            pares[f"pred_{modelo.nombre}"] = modelo.predecir(pares["s10_m"].values)
            pares[f"res_{modelo.nombre}"] = pares["v"] - pares[f"pred_{modelo.nombre}"]

            self._mostrar(modelo)

        for experimento in resultado.experimentos: 
            reservados = pares[(~pares["es_ajuste"]) & (pares["experimento"] == experimento.nombre)]
            for modelo in modelos:
                rmse = np.sqrt((reservados[f"res_{modelo.nombre}"]**2).mean())
                experimento.resultados_colectivos[f"modelo_{modelo.nombre}_rmse_evaluacion"] = rmse

        resultado.pares = pares
        resultado.modelos = modelos
        return resultado
        

    def _juntar_pares(self, resultado: ResultadoAnalisis) -> pd.DataFrame:
        columnas = ["experimento", "id_peaton", "frame", "t_s", "s10_m", "v", "es_ajuste"]
        datos = {columna: [] for columna in columnas}
        for experimento in resultado.experimentos:
            tabla = experimento.tabla
            validos = tabla[(tabla["s10_m"] > 0) & (tabla[columna_velocidad] >= 0) & tabla["en_corredor"]]

            inicio = validos["t_s"].min()
            fin = validos["t_s"].max()
            corte = inicio + fraccion_ajuste * (fin - inicio)

            datos["experimento"].extend(validos["experimento"].values)
            datos["id_peaton"].extend(validos["id_peaton"].values)
            datos["frame"].extend(validos["frame"].values)
            datos["t_s"].extend(validos["t_s"].values)
            datos["s10_m"].extend(validos["s10_m"].values)
            datos["v"].extend(validos[columna_velocidad].values)
            datos["es_ajuste"].extend(validos["t_s"].values < corte)
        return pd.DataFrame(datos)


    def _mostrar(self, modelo) -> None:
        print(f"Modelo {modelo.nombre}:")
        intervalos = modelo.intervalos_95()
        for i in range(len(modelo.parametros)):
            print(f"  {modelo.parametros[i]} = {round(modelo.valores[i], 4)} ± {round(modelo.errores[i], 4)} "
                f"(IC 95 %: {round(intervalos[i][0], 4)} a {round(intervalos[i][1], 4)})")
        a = modelo.metricas_ajuste
        e = modelo.metricas_evaluacion
        print(f"  Ajuste:     RMSE {round(a['rmse'], 4)} m/s, R² {round(a['r2'], 4)}")
        print(f"  Evaluación: RMSE {round(e['rmse'], 4)} m/s, R² {round(e['r2'], 4)}")