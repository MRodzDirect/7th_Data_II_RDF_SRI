# Grafo de conocimiento: datos territoriales del SRI

El repositorio sigue el orden de las etapas del proyecto y agrupa cada artefacto donde se obtiene, modela, transforma o explota:

| Etapa | Contenido |
| --- | --- |
| [1A — Definición y fuentes](01_1A_definicion_y_fuentes/) | Informe de dominio, problema, preguntas de competencia y fuentes; referencias bibliográficas. |
| [1B — Datos y modelo](02_1B_datos_y_modelo/) | Datos originales, diagramas entidad-relación y RDF, esquema semántico Turtle, scripts e informe de obtención/modelado. |
| [1C — Construcción del grafo](03_1C_construccion_del_grafo/) | RDF de instancias, reporte de transformación e informe de implementación en GraphDB. |
| [2A — Consultas SPARQL](04_2A_consultas_sparql/) | Espacio para consultas ejecutables, evidencias de ejecución y resultados exportados. |

El [informe integrado](04_2A_consultas_sparql/informes/Informe_Total.pdf) reúne el desarrollo de las etapas. Hay ejemplos y patrones de consulta SPARQL dentro de los informes, pero todavía no hay consultas independientes `.rq`/`.sparql` ni resultados exportados; los README de 2A detallan este estado.

## Recorrido del proyecto

1. Definir el problema, las preguntas de competencia y las fuentes de datos.
2. Obtener y caracterizar los datos; diseñar el modelo entidad-relación y el esquema semántico.
3. Transformar los datos a RDF e implementar/explorar el grafo en GraphDB.
4. Consultar el grafo con SPARQL, guardar las evidencias y analizar los resultados.
