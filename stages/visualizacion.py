"""Etapa que genera automáticamente los 8 gráficos exigidos (sección 6)."""

import matplotlib
matplotlib.use("Agg")            # dibuja sin abrir ventanas (funciona en el servidor Linux)
import matplotlib.pyplot as plt
import numpy as np

from models.resultado_analisis import ResultadoAnalisis
from pipeline.contexto import ContextoPipeline
from pipeline.etapa import EtapaPipeline

# Colores: un tono para datos, dos para los modelos y una escala de azules para lo ordenado
gris = "#9a9a9a"
azul = "#257de0"
naranjo = "#f47230"
azules = ["#c6dbef", "#9ecae1", "#6baed6", "#4292c6", "#2171b5", "#08519c", "#08306b", "#041b40"]


class Visualizacion(EtapaPipeline[ResultadoAnalisis, ResultadoAnalisis]):
    """Crea las figuras en la carpeta <salida>/graficos."""

    def ejecutar(self, resultado: ResultadoAnalisis, contexto: ContextoPipeline) -> ResultadoAnalisis:
        self.fps = contexto.fps
        self.carpeta = contexto.ruta_salida / "graficos"
        self.carpeta.mkdir(parents=True, exist_ok=True)
        # Experimentos ordenados de menor a mayor densidad (el color más oscuro = más denso)
        self.experimentos = sorted(resultado.experimentos,
                                   key=lambda e: e.resultados_colectivos["densidad_media_p_m2"])

        self._trayectorias()
        self._histograma()
        self._caja()
        self._serie_temporal()
        self._mapa_calor()
        self._espaciamiento_velocidad(resultado)
        self._residuos(resultado)
        self._flujo_densidad(resultado)
        print(f"8 gráficos guardados en {self.carpeta}")
        return resultado

    def _guardar(self, figura, nombre: str) -> None:
        figura.tight_layout()
        figura.savefig(self.carpeta / nombre, dpi=150)
        plt.close(figura)
        print(f"  {nombre}")

    def _nombre_corto(self, experimento) -> str:
        return "Exp " + experimento.nombre.split("_")[-1]

    # ---------- 1. Trayectorias ----------
    def _trayectorias(self) -> None:
        figura, ejes = plt.subplots(2, 4, figsize=(16, 9), sharex=True, sharey=True)
        ejes_planos = ejes.ravel()
        for i in range(len(self.experimentos)):
            experimento = self.experimentos[i]
            eje = ejes_planos[i]
            for trayectoria in experimento.trayectorias:
                x = [obs.x for obs in trayectoria.observaciones]
                y = [obs.y for obs in trayectoria.observaciones]
                eje.plot(x, y, color=azul, linewidth=0.3, alpha=0.4)
            eje.set_title(f"{self._nombre_corto(experimento)} ({len(experimento.trayectorias)} peatones)")
            eje.set_xlabel("x (m)")
            eje.set_ylabel("y (m)")
            eje.set_aspect("equal")
        figura.suptitle("1. Trayectorias de los peatones (vista desde arriba)")
        self._guardar(figura, "1_trayectorias.png")

    # ---------- 2. Histograma ----------
    def _histograma(self) -> None:
        figura, ejes = plt.subplots(2, 4, figsize=(16, 8), sharex=True)
        bordes = np.linspace(0, 3, 61)          # intervalos de 0.05 m/s entre 0 y 3 m/s
        ejes_planos = ejes.ravel()
        for i in range(len(self.experimentos)):
            experimento = self.experimentos[i]
            eje = ejes_planos[i]
            tabla = experimento.tabla
            v = tabla[tabla["v_m_s"] >= 0]["v_m_s"].values
            r = experimento.resultados_colectivos
            eje.hist(v, bins=bordes, color=azul, density=True)
            eje.axvline(r["inst_media"], color="black", linestyle="-", linewidth=1.2,
                        label=f"media {round(r['inst_media'], 2)}")
            eje.axvline(r["inst_mediana"], color="black", linestyle="--", linewidth=1.2,
                        label=f"mediana {round(r['inst_mediana'], 2)}")
            eje.set_title(self._nombre_corto(experimento))
            eje.set_xlabel("Velocidad instantánea (m/s)")
            eje.set_ylabel("Densidad de frecuencia")
            eje.legend(fontsize=8)
        figura.suptitle("2. Distribución de velocidades instantáneas por experimento (valores > 3 m/s fuera del eje)")
        self._guardar(figura, "2_histograma_velocidades.png")

    # ---------- 3. Diagrama de caja ----------
    def _caja(self) -> None:
        figura, eje = plt.subplots(figsize=(12, 6))
        datos = [e.tabla[e.tabla["v_m_s"] >= 0]["v_m_s"].values for e in self.experimentos]
        nombres = [self._nombre_corto(e) for e in self.experimentos]
        eje.boxplot(datos, tick_labels=nombres, flierprops={"marker": ".", "markersize": 2, "alpha": 0.3})
        eje.set_ylim(0, 4)
        eje.set_xlabel("Experimento (ordenados de menor a mayor densidad)")
        eje.set_ylabel("Velocidad instantánea (m/s)")
        eje.set_title("3. Dispersión de velocidades y valores atípicos (criterio 1.5·IQR; eje cortado en 4 m/s)")
        eje.grid(axis="y", alpha=0.3)
        self._guardar(figura, "3_caja_velocidades.png")

    # ---------- 4. Serie temporal ----------
    def _serie_temporal(self) -> None:
        figura, ejes = plt.subplots(2, 1, figsize=(12, 8))
        elegidos = [self.experimentos[0], self.experimentos[-1]]
        for i in range(2):
            experimento = elegidos[i]
            eje = ejes[i]
            tabla = experimento.tabla
            # Peatón representativo: el de duración más cercana a la mediana del experimento
            duraciones = tabla.groupby("id_peaton")["t_s"].aggregate(lambda t: t.max() - t.min())
            diferencia = abs(duraciones - duraciones.median())
            id_elegido = diferencia[diferencia == diferencia.min()].index[0]
            peaton = tabla[tabla["id_peaton"] == id_elegido]

            eje.plot(peaton["t_v_s"], peaton["v_m_s"], color=gris, linewidth=1, label="original")
            for k, color in [(3, azules[3]), (9, azules[5]), (17, azules[7])]:
                eje.plot(peaton["t_v_s"], peaton[f"v_suave_k{k}"], color=color, linewidth=2,
                         label=f"media móvil k = {k} ({round(k / self.fps, 2)} s)")
            eje.set_title(f"{self._nombre_corto(experimento)}, peatón {id_elegido}")
            eje.set_xlabel("Tiempo (s)")
            eje.set_ylabel("Velocidad (m/s)")
            eje.legend(fontsize=8)
            eje.grid(alpha=0.3)
        figura.suptitle("4. Velocidad original y suavizada de un peatón (menor y mayor densidad)")
        self._guardar(figura, "4_serie_temporal.png")

    # ---------- 5. Mapa de calor ----------
    def _mapa_calor(self) -> None:
        elegidos = [self.experimentos[0], self.experimentos[len(self.experimentos) // 2], self.experimentos[-1]]
        figura, ejes = plt.subplots(2, 3, figsize=(15, 12))
        for columna in range(len(elegidos)):
            experimento = elegidos[columna]
            tabla = experimento.tabla

            # Arriba: FRECUENCIA ACUMULADA = todas las observaciones de todo el experimento (celdas de 0.25 m)
            celda = 0.25
            bordes_x = np.arange(-3, 3 + celda, celda)
            bordes_y = np.arange(-10, 10 + celda, celda)
            conteo, bx, by = np.histogram2d(tabla["x"].values, tabla["y"].values, bins=[bordes_x, bordes_y])
            eje = ejes[0, columna]
            imagen = eje.imshow(conteo.T, origin="lower", extent=[bx[0], bx[-1], by[0], by[-1]], cmap="Blues")
            figura.colorbar(imagen, ax=eje, label="Observaciones acumuladas por celda")
            eje.set_title(f"{self._nombre_corto(experimento)}: frecuencia acumulada (todo el experimento)")

            # Abajo: DENSIDAD INSTANTÁNEA = personas en un solo frame / área de la celda (celdas de 0.5 m)
            celda = 0.5
            bordes_x = np.arange(-3, 3 + celda, celda)
            bordes_y = np.arange(-10, 10 + celda, celda)
            frames = tabla["frame"].values
            frame_medio = frames.min() + (frames.max() - frames.min()) // 2
            instante = tabla[tabla["frame"] == frame_medio]
            conteo, bx, by = np.histogram2d(instante["x"].values, instante["y"].values, bins=[bordes_x, bordes_y])
            eje = ejes[1, columna]
            imagen = eje.imshow(conteo.T / celda**2, origin="lower", extent=[bx[0], bx[-1], by[0], by[-1]], cmap="Blues")
            figura.colorbar(imagen, ax=eje, label="Densidad instantánea (personas/m²)")
            eje.plot(instante["x"], instante["y"], ".", color=naranjo, markersize=3, label="posición de cada peatón")
            eje.set_title(f"{self._nombre_corto(experimento)}: densidad instantánea en t = {round(frame_medio / self.fps, 1)} s "
                          f"({instante.shape[0]} personas)")
            eje.legend(fontsize=8, loc="lower right")
            for fila in range(2):
                ejes[fila, columna].set_xlabel("x (m)")
                ejes[fila, columna].set_ylabel("y (m)")
        figura.suptitle("5. Ocupación del espacio. Arriba: frecuencia acumulada de observaciones (celdas de 0.25 m). "
                        "Abajo: densidad instantánea en un frame (celdas de 0.5 m)")
        self._guardar(figura, "5_mapa_calor.png")

    # ---------- 6. Espaciamiento vs velocidad ----------
    def _espaciamiento_velocidad(self, resultado: ResultadoAnalisis) -> None:
        pares = resultado.pares
        muestra = pares.iloc[::50]                        # 1 de cada 50 puntos, para que se vea
        figura, eje = plt.subplots(figsize=(11, 7))
        eje.scatter(muestra["s10_m"], muestra["v"], s=2, color=gris, alpha=0.15,
                    label=f"observaciones (1 de cada 50, total {pares.shape[0]})")

        # Promedio de v por intervalos de s10 (ayuda a ver la tendencia)
        intervalo = ((pares["s10_m"].values - 0.4) / 0.1).astype(int)   # número de intervalo de 0.1 m
        medias = pares.groupby(intervalo)[["s10_m", "v"]].mean()
        cantidad = pares.groupby(intervalo)["v"].count()
        medias = medias[cantidad.values >= 100]
        eje.plot(medias["s10_m"], medias["v"], "o", color="black", markersize=4, label="promedio por intervalo de 0.1 m")

        s = np.linspace(0.4, 4, 200)
        colores = {"lineal": naranjo, "weidmann": azul}
        for modelo in resultado.modelos:
            texto = ", ".join(f"{modelo.parametros[i]}={round(modelo.valores[i], 2)}" for i in range(len(modelo.valores)))
            eje.plot(s, modelo.predecir(s), color=colores[modelo.nombre], linewidth=2.5,
                     label=f"modelo {modelo.nombre} ({texto}; RMSE eval. {round(modelo.metricas_evaluacion['rmse'], 3)} m/s)")
        eje.set_xlim(0.4, 4)
        eje.set_ylim(0, 3)
        eje.set_xlabel("Espaciamiento medio a los 10 vecinos más cercanos, s̄₁₀ (m)")
        eje.set_ylabel("Velocidad (m/s)")
        eje.set_title("6. Espaciamiento frente a velocidad y modelos ajustados")
        eje.legend(fontsize=8, loc="upper left")
        eje.grid(alpha=0.3)
        self._guardar(figura, "6_espaciamiento_velocidad.png")

    # ---------- 7. Residuos ----------
    def _residuos(self, resultado: ResultadoAnalisis) -> None:
        pares = resultado.pares
        muestra = pares.iloc[::50]
        intervalo = ((pares["s10_m"].values - 0.4) / 0.1).astype(int)   # número de intervalo de 0.1 m
        figura, ejes = plt.subplots(2, 2, figsize=(14, 9))
        colores = {"lineal": naranjo, "weidmann": azul}
        for columna in range(len(resultado.modelos)):
            modelo = resultado.modelos[columna]
            nombre = f"res_{modelo.nombre}"
            eje = ejes[0, columna]
            eje.scatter(muestra["s10_m"], muestra[nombre], s=2, color=gris, alpha=0.15, label="residuos (1 de cada 50)")
            medias = pares.groupby(intervalo)[["s10_m", nombre]].mean()
            cantidad = pares.groupby(intervalo)[nombre].count()
            medias = medias[cantidad.values >= 100]
            eje.plot(medias["s10_m"], medias[nombre], "o-", color=colores[modelo.nombre], markersize=4,
                     label="residuo medio por intervalo")
            eje.axhline(0, color="black", linewidth=1)
            eje.set_xlim(0.4, 4)
            eje.set_ylim(-2, 3)
            eje.set_xlabel("s̄₁₀ (m)")
            eje.set_ylabel("Residuo = v observada − v predicha (m/s)")
            eje.set_title(f"Modelo {modelo.nombre}: residuos frente a s̄₁₀")
            eje.legend(fontsize=8)
            eje.grid(alpha=0.3)

            eje = ejes[1, columna]
            eje.hist(pares[nombre], bins=np.linspace(-2, 3, 101), color=colores[modelo.nombre], density=True)
            eje.axvline(0, color="black", linewidth=1)
            eje.set_xlabel("Residuo (m/s)")
            eje.set_ylabel("Densidad de frecuencia")
            eje.set_title(f"Modelo {modelo.nombre}: distribución de residuos (media {round(pares[nombre].mean(), 3)} m/s)")
        figura.suptitle("7. Residuos de los modelos (un patrón alrededor de 0 indica error sistemático)")
        self._guardar(figura, "7_residuos.png")

    # ---------- 8. Flujo y densidad ----------
    def _flujo_densidad(self, resultado: ResultadoAnalisis) -> None:
        figura, ejes = plt.subplots(1, 2, figsize=(16, 6.5))
        for i in range(len(self.experimentos)):
            experimento = self.experimentos[i]
            serie = resultado.series_flujo[experimento.nombre]
            color = azules[i]
            nombre = self._nombre_corto(experimento)
            ejes[0].plot(serie["densidad_p_m2"], serie["flujo_especifico_q_p_m_s"], "o", color=color,
                         markersize=6, label=f"{nombre}: q = ρ·v")
            ejes[0].plot(serie["densidad_p_m2"], serie["flujo_cruce_por_ancho_p_m_s"], "x", color=color,
                         markersize=6, label=f"{nombre}: J / b (cruces)")
            ejes[1].plot(serie["inicio_s"] - serie["inicio_s"].min(), serie["flujo_cruce_J_p_s"], "o-",
                         color=color, linewidth=1.5, markersize=4, label=nombre)
        ejes[0].set_xlabel("Densidad en el área de medición, ρ (personas/m²)")
        ejes[0].set_ylabel("Flujo específico (personas/(m·s))")
        ejes[0].set_title("Relación fundamental: q = ρ·v (●) y flujo de cruce por metro J/b (×), ventanas de 10 s")
        ejes[0].legend(fontsize=7, ncol=2)
        ejes[0].grid(alpha=0.3)
        ejes[1].set_xlabel("Tiempo desde el inicio del experimento (s)")
        ejes[1].set_ylabel("Flujo de cruce J (personas/s)")
        ejes[1].set_title("Evolución temporal del flujo de cruce (J = N / Δt, Δt = 10 s)")
        ejes[1].legend(fontsize=8)
        ejes[1].grid(alpha=0.3)
        figura.suptitle("8. Flujo y densidad por experimento (color más oscuro = mayor densidad media)")
        self._guardar(figura, "8_flujo_densidad.png")
