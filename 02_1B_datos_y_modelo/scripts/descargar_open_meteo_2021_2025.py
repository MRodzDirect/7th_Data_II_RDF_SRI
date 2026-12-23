"""
Descarga el clima diario de 2021 y 2025 de las 24 capitales provinciales (Open-Meteo Archive API)
y lo resume por mes. Salida: open_meteo_2021_2025_mensual.csv (576 filas = 24 provincias x 2 años x 12 meses).

Uso:  pip install pandas requests   y luego   python descargar_open_meteo_2021_2025.py
Las coordenadas son aproximadas; Open-Meteo las ajusta a su cuadrícula (~10 km).
Los nombres de provincia coinciden con los del CSV del SRI (mayúsculas, sin tilde salvo CAÑAR).
"""
import time
from pathlib import Path

import pandas as pd
import requests

CAPITALES = [  # provincia (como en el SRI), capital, latitud, longitud
    ("AZUAY", "Cuenca", -2.90, -79.00),
    ("BOLIVAR", "Guaranda", -1.59, -79.00),
    ("CAÑAR", "Azogues", -2.74, -78.85),
    ("CARCHI", "Tulcán", 0.81, -77.72),
    ("CHIMBORAZO", "Riobamba", -1.67, -78.65),
    ("COTOPAXI", "Latacunga", -0.93, -78.62),
    ("EL ORO", "Machala", -3.26, -79.96),
    ("ESMERALDAS", "Esmeraldas", 0.96, -79.65),
    ("GALAPAGOS", "Puerto Baquerizo Moreno", -0.90, -89.61),
    ("GUAYAS", "Guayaquil", -2.19, -79.89),
    ("IMBABURA", "Ibarra", 0.35, -78.12),
    ("LOJA", "Loja", -3.99, -79.20),
    ("LOS RIOS", "Babahoyo", -1.80, -79.53),
    ("MANABI", "Portoviejo", -1.05, -80.45),
    ("MORONA SANTIAGO", "Macas", -2.31, -78.12),
    ("NAPO", "Tena", -0.99, -77.81),
    ("ORELLANA", "Francisco de Orellana", -0.46, -76.99),
    ("PASTAZA", "Puyo", -1.49, -78.00),
    ("PICHINCHA", "Quito", -0.18, -78.47),
    ("SANTA ELENA", "Santa Elena", -2.23, -80.86),
    ("SANTO DOMINGO DE LOS TSACHILAS", "Santo Domingo", -0.25, -79.17),
    ("SUCUMBIOS", "Nueva Loja", 0.09, -76.89),
    ("TUNGURAHUA", "Ambato", -1.24, -78.62),
    ("ZAMORA CHINCHIPE", "Zamora", -4.07, -78.95),
]
URL = "https://archive-api.open-meteo.com/v1/archive"

filas = []
for prov, capital, lat, lon in CAPITALES:
    for anio in (2021, 2025):
        for intento in range(4):  # reintenta si la API limita las peticiones
            r = requests.get(URL, params={
                "latitude": lat, "longitude": lon,
                "start_date": f"{anio}-01-01", "end_date": f"{anio}-12-31",
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
                "timezone": "America/Guayaquil",
            }, timeout=60)
            if r.status_code == 429:
                time.sleep(30 * (intento + 1))
                continue
            r.raise_for_status()
            break
        d = pd.DataFrame(r.json()["daily"])
        d["time"] = pd.to_datetime(d["time"])
        d["tmedia"] = (d["temperature_2m_max"] + d["temperature_2m_min"]) / 2
        m = d.groupby(d["time"].dt.month).agg(
            temperatura_promedio=("tmedia", "mean"),
            precipitacion_promedio=("precipitation_sum", "mean"),
            dias_con_dato=("tmedia", "count"),
        ).reset_index().rename(columns={"time": "mes"})
        m.insert(0, "PROVINCIA", prov)
        m.insert(1, "capital", capital)
        m.insert(2, "latitud", lat)
        m.insert(3, "longitud", lon)
        m.insert(4, "anio", anio)
        filas.append(m)
        print(prov, anio, "OK")
        time.sleep(2)

out = pd.concat(filas, ignore_index=True).round(2)
salida = Path(__file__).resolve().parents[1] / "datos" / "originales" / "open_meteo_2021_2025_mensual.csv"
salida.parent.mkdir(parents=True, exist_ok=True)
out.to_csv(salida, index=False, encoding="utf-8")
print(len(out), "filas guardadas en", salida)
