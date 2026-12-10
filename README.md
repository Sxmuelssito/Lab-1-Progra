# Análisis de Trayectorias Peatonales

Los argumentos permiten configurar el programa desde la terminal sin editar el código fuente. `--input` y `--output` tienen valores predeterminados y pueden cambiarse al ejecutar el programa.

## Instalación de bibliotecas

```bash
pip install -r bibliotecas.txt
```

## Ejecución básica

```bash
python3 main.py
```

## Ejecución con parámetros

```bash
python3 main.py --input ./data --output ./results
```

## Especificar frecuencia

```bash
python3 main.py --input ./data --output ./results --fps 25
```

```bash
python3 main.py --input ./data_16fps --output ./results_lab2 --fps 16
```

## Mostrar ayuda

```bash
python3 main.py --help
```

Los comandos también pueden ejecutarse con `python` o con `py` cuando corresponda.

## Resultados

Al ejecutar el programa se crean automáticamente, dentro de la carpeta indicada en `--output`:

- Los archivos CSV con los resultados por peatón y por experimento.
- La carpeta `graficos/` con los 8 gráficos en PNG.
- La carpeta `datos_lab2/` con los datos procesados, la estadística, los parámetros y métricas de los modelos, el flujo y la densidad, y la configuración usada.
