import numpy as np 
from scipy.optimize import curve_fit

class ModeloVelocidad:

    nombre = "base"
    parametros: list[str] = []
    valores_iniciales: list[float] = []
    limite_inferior: list[float] = []
    limite_superior: list[float] = []

    def __init__(self):
        self.valores = None
        self.errores = None 
        self.n_ajuste = 0

    def funcion(self, s, *parametros): 
        raise NotImplementedError

    def ajustar(self, s: np.ndarray, v: np.ndarray) -> None:
        valores, covarianza = curve_fit(
            self.funcion, s, v,
            p0 = self.valores_iniciales,
            bounds = (self.limite_inferior, self.limite_superior)
        )
        self.valores = valores
        self.errores = np.sqrt(np.diag(covarianza))
        self.n_ajuste = len(s)

    def predecir(self, s: np.ndarray) -> np.ndarray:
        return self.funcion(s, *self.valores)

    def metricas(self, s: np.ndarray, v: np.ndarray) -> dict[str, float]:
        residuos = v - self.predecir(s)
        mse = (residuos**2).mean()
        variabilidad = ((v-v.mean())**2).sum()
        if len(v) > 1 and variabilidad > 0: 
            r2 = 1 - (residuos**2).sum() / variabilidad
        else: 
            r2 = np.nan
        return {"n": len(v), "mse": mse, "rmse": np.sqrt(mse), "r2": r2}

    def intervalos_95(self) -> list[tuple[float, float]]: 
        return [(self.valores[i] - 1.96 * self.errores[i], self.valores[i] + 1.96 * self.errores[i]) for i in range(len(self.valores))]

class ModeloLineal(ModeloVelocidad): 
    nombre = "lineal"
    parametros  = ["a", "b"]
    valores_iniciales = [0.0, 1.0]
    limite_inferior = [-np.inf, -np.inf]
    limite_superior = [np.inf, np.inf]

    def funcion(self, s, a, b): 
        return a + b * s

class ModeloWeidmann(ModeloVelocidad):
    nombre = "weidmann"
    parametros = ["v0", "T", "L"]
    valores_iniciales = [1.3, 1.0, 0.4]
    limite_inferior = [0.1, 0.01, 0.0]
    limite_superior = [3.0, 10.0, 2.0]

    def funcion(self, s, v0, T, L):
        return v0 * (1 - np.exp((L - s) / (v0 * T)))
