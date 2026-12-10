"""Etapa de exportación de resultados."""

from pathlib import Path

import pandas as pd

from models.resultado_analisis import ResultadoAnalisis
from pipeline.contexto import ContextoPipeline
from pipeline.etapa import EtapaPipeline


columnas_comparacion = [
    "cantidad_peatones",
    "densidad_media_p_m2",
    "densidad_maxima_p_m2",
    "velocidad_media_m_s",
    "flujo_p_s",
    "distancia_media_m",
    "tiempo_medio_s",
    "eficiencia_media",
    "porcentaje_detenido_medio",
    "peatones_con_detenciones",
    # Lab 2
    "inst_media",
    "inst_mediana",
    "inst_desv_estandar",
    "inst_iqr",
    "peaton_media",
    "atip_porcentaje",
    "esp_s10_media_m",
    "fd_q_medio_p_m_s",
    "fd_J_por_ancho_medio_p_m_s",
    "modelo_lineal_rmse_evaluacion",
    "modelo_weidmann_rmse_evaluacion",
    "rend_veces_mas_rapido",
]

columnas_procesadas = ["id_peaton", "frame", "t_s", "x", "y", "d_m", "dt_s", "v_m_s", "a_m_s2",
                       "v_suave_k3", "v_suave_k9", "v_suave_k17", "atipico", "s10_m", "en_corredor"]

class ExportacionResultados(EtapaPipeline[ResultadoAnalisis, None]):
    """Exporta los resultados de los experimentos y su comparación."""

    def ejecutar(self, resultados: ResultadoAnalisis, contexto: ContextoPipeline,) -> None:
        """Guarda los resultados en la ruta de salida configurada."""
        self.fps = contexto.fps
        self._exportar(resultados, contexto.ruta_salida)
        print(f"Resultados guardados en la carpeta {contexto.ruta_salida}")
    
    def _exportar(self, resultados: ResultadoAnalisis, ruta_salida: Path) -> None:
        """Exporta los resultados a la ruta indicada."""
        ruta_salida.mkdir(parents=True, exist_ok=True)
        carpeta = str(ruta_salida)

        filas = []
        for experimento in resultados.experimentos:
            fila = [experimento.nombre] + [experimento.resultados_colectivos[c] for c in columnas_comparacion]
            filas.append(fila)
        self._escribir_csv(carpeta + "/comparacion_experimentos.csv", ["experimento"] + columnas_comparacion, filas)

        filas = [[clave, resultados.comparacion[clave]] for clave in resultados.comparacion]
        self._escribir_csv(carpeta + "/comparacion_general.csv", ["indicador", "valor"], filas)


        for experimento in resultados.experimentos:
            individuales = experimento.resultados_individuales
            primer_peaton = list(individuales.keys())[0]
            columnas = list(individuales[primer_peaton].keys())
            filas = []
            for id_peaton in individuales:
                fila = [id_peaton] + [individuales[id_peaton][c] for c in columnas]
                filas.append(fila)
            self._escribir_csv(carpeta + "/" + experimento.nombre + "_individual.csv", ["id_peaton"] + columnas, filas)


            colectivos = experimento.resultados_colectivos
            filas = [[clave, colectivos[clave]] for clave in colectivos]
            self._escribir_csv(carpeta + "/" + experimento.nombre + "_colectivo.csv", ["indicador", "valor"], filas)

        self._exportar_lab2(resultados, carpeta)

    def _exportar_lab2(self, resultados: ResultadoAnalisis, carpeta: str) -> None:
        """Resultados nuevos del Lab 2 (sección 11), guardados con Pandas."""
        datos = carpeta + "/datos_lab2"
        Path(datos).mkdir(parents=True, exist_ok=True)

        for experimento in resultados.experimentos:
            nombre = experimento.nombre
            tabla = experimento.tabla
            # Datos procesados y validados (una fila por observación)
            tabla[columnas_procesadas].to_csv(f"{datos}/{nombre}_procesado.csv", index=False, float_format="%.4f")
            # Indicadores estadísticos por peatón
            por_peaton = tabla.groupby("id_peaton").aggregate(
                observaciones=("v_m_s", "count"), v_media=("v_m_s", "mean"), v_mediana=("v_m_s", "median"),
                v_desv=("v_m_s", "std"), v_min=("v_m_s", "min"), v_max=("v_m_s", "max"),
                atipicos=("atipico", "sum"), s10_medio=("s10_m", "mean"))
            por_peaton.to_csv(f"{datos}/{nombre}_estadistica_peatones.csv", float_format="%.4f")
            # Evolución temporal de densidad, velocidad y flujos
            resultados.series_flujo[nombre].to_csv(f"{datos}/{nombre}_flujo_densidad.csv", index_label="ventana",
                                                   float_format="%.4f")
            # Valores observados, predicciones y residuos de este experimento
            pares = resultados.pares
            pares[pares["experimento"] == nombre].to_csv(f"{datos}/{nombre}_modelos.csv", index=False,
                                                          float_format="%.4f")

        # Tablas resumen: una fila por experimento, columnas según el prefijo de cada indicador
        for archivo, prefijos in [("estadistica_experimentos.csv", ["inst_", "peaton_", "atip_", "suave_"]),
                                  ("rendimiento.csv", ["rend_"]),
                                  ("espaciamiento.csv", ["esp_"]),
                                  ("flujo_densidad_resumen.csv", ["fd_"]),
                                  ("modelos_rmse_por_experimento.csv", ["modelo_"])]:
            filas = []
            for experimento in resultados.experimentos:
                r = experimento.resultados_colectivos
                fila = {"experimento": experimento.nombre}
                for clave in r:
                    if any(clave.startswith(p) for p in prefijos):
                        fila[clave] = r[clave]
                filas.append(fila)
            pd.DataFrame(filas).to_csv(f"{datos}/{archivo}", index=False, float_format="%.6f")

        validacion = [dict(experimento=e.nombre, **e.validacion) for e in resultados.experimentos]
        pd.DataFrame(validacion).to_csv(f"{datos}/validacion.csv", index=False, float_format="%.4f")

        # Parámetros, errores estándar, intervalos de confianza y métricas de los modelos
        parametros = []
        metricas = []
        for modelo in resultados.modelos:
            intervalos = modelo.intervalos_95()
            for i in range(len(modelo.parametros)):
                parametros.append({"modelo": modelo.nombre, "parametro": modelo.parametros[i],
                                   "valor": modelo.valores[i], "error_estandar": modelo.errores[i],
                                   "ic95_inferior": intervalos[i][0], "ic95_superior": intervalos[i][1]})
            for conjunto, m in [("ajuste", modelo.metricas_ajuste), ("evaluacion", modelo.metricas_evaluacion)]:
                metricas.append({"modelo": modelo.nombre, "conjunto": conjunto, **m})
        pd.DataFrame(parametros).to_csv(f"{datos}/modelos_parametros.csv", index=False, float_format="%.6f")
        pd.DataFrame(metricas).to_csv(f"{datos}/modelos_metricas.csv", index=False, float_format="%.6f")

        self._exportar_configuracion(datos)

    def _exportar_configuracion(self, datos: str) -> None:
        """Guarda los parámetros usados en esta ejecución, para poder reproducirla."""
        from stages import espacial, espaciamiento, estadistica, modelado, rendimiento
        configuracion = {
            "fps": self.fps,
            "repeticiones_rendimiento": rendimiento.repeticiones,
            "ventanas_suavizado_frames": estadistica.ventanas_suavizado,
            "criterio_atipicos": "fuera de [Q1 - 1.5 IQR, Q3 + 1.5 IQR]",
            "k_vecinos": espaciamiento.k_vecinos,
            "tramo_corredor_m": [espacial.inicio_corredor, espacial.fin_corredor],
            "ancho_corredor_m": espacial.ancho_corredor,
            "linea_flujo_m": espacial.linea_flujo,
            "ventana_tiempo_s": espacial.ventana_tiempo,
            "columna_velocidad_modelos": modelado.columna_velocidad,
            "fraccion_ajuste_temporal": modelado.fraccion_ajuste,
        }
        filas = [[clave, str(configuracion[clave]).replace(",", ";")] for clave in configuracion]
        self._escribir_csv(datos + "/configuracion.csv", ["parametro", "valor"], filas)

    def _escribir_csv(self, ruta_archivo, encabezados, filas):
        arch = open(ruta_archivo, 'w')
        arch.write(",".join(encabezados) + "\n")
        for fila in filas:
            textos = []
            for valor in fila: 
                if type(valor) == float:
                    valor = round(valor, 4)
                textos.append(str(valor))
            arch.write(",".join(textos) + "\n")
        arch.close()