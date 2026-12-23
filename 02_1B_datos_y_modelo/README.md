# 1B — Obtención de datos y diseño del modelo

- `datos/originales/`: archivos CSV utilizados como datos de entrada.
- `diagramas/`: versiones de los modelos entidad-relación y del esquema RDF; se conservan las distintas versiones.
- `rdf/esquema_semantico.ttl`: declaraciones del esquema semántico.
- `scripts/`: descarga, transformación y verificación de datos/RDF.
- `informes/`: informe de obtención y diseño del modelo.

Nota de reproducibilidad: `transformar_a_rdf.py` espera también `banco_mundial_renta_petrolera.json` y `banco_mundial_inflacion.json`; esos archivos de entrada no están incluidos actualmente, aunque sí se conserva el RDF generado para Banco Mundial en la etapa 1C.
