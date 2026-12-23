#!/usr/bin/env python3
"""
Transformación de datos a RDF/Turtle: SRI 2021 y 2025, Banco Mundial (renta petrolera e inflación) y Open-Meteo.

Entradas (carpeta datos/originales/):
  sri_ventas_2021.csv                  SRI 2021, latin1, separador '|', coma decimal, columna VENTAS_NETAS_TARIFA_12
  sri_ventas_2025.csv                  SRI 2025, UTF-8, separador ',', decimales con coma entre comillas, VENTAS_NETAS_TARIFA_GRAVADA
  banco_mundial_renta_petrolera.json   API World Bank, NY.GDP.PETR.RT.ZS
  banco_mundial_inflacion.json         API World Bank, FP.CPI.TOTL.ZG
  open_meteo_2021_2025_mensual.csv     (opcional) clima mensual de las 24 capitales provinciales
Salidas (carpeta 03_1C_construccion_del_grafo/rdf/):
  instancias_territorio.ttl   provincias, cantones y sectores (compartidos por los dos años)
  instancias_sri_2021.ttl     registros de venta 2021 y su enlace desde el cantón
  instancias_sri_2025.ttl     registros de venta 2025 y su enlace desde el cantón
  instancias_banco_mundial.ttl  renta petrolera (sri:RentaPetrolera) e inflación (sri:Inflacion)
  instancias_clima.ttl        observaciones climáticas mensuales y datos de la capital
Archivo de calidad: datos/originales/calidad_sri_anomalias.csv
Reporte: 03_1C_construccion_del_grafo/informes/reporte_transformacion.md

Uso desde la raíz del repositorio:  python 02_1B_datos_y_modelo/scripts/transformar_a_rdf.py
"""
import json
import re
import unicodedata
from decimal import Decimal
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent
D = BASE / "datos" / "originales"
R = BASE.parent / "03_1C_construccion_del_grafo" / "rdf"
INFORMES = BASE.parent / "03_1C_construccion_del_grafo" / "informes"

CIIU = {
    "A": "Agricultura, ganadería, silvicultura y pesca",
    "B": "Explotación de minas y canteras",
    "C": "Industrias manufactureras",
    "D": "Suministro de electricidad, gas, vapor y aire acondicionado",
    "E": "Distribución de agua; alcantarillado, gestión de desechos y actividades de saneamiento",
    "F": "Construcción",
    "G": "Comercio al por mayor y al por menor; reparación de vehículos automotores y motocicletas",
    "H": "Transporte y almacenamiento",
    "I": "Actividades de alojamiento y de servicio de comidas",
    "J": "Información y comunicación",
    "K": "Actividades financieras y de seguros",
    "L": "Actividades inmobiliarias",
    "M": "Actividades profesionales, científicas y técnicas",
    "N": "Actividades de servicios administrativos y de apoyo",
    "O": "Administración pública y defensa; planes de seguridad social de afiliación obligatoria",
    "P": "Enseñanza",
    "Q": "Actividades de atención de la salud humana y de asistencia social",
    "R": "Artes, entretenimiento y recreación",
    "S": "Otras actividades de servicios",
    "T": "Actividades de los hogares como empleadores; actividades no diferenciadas de los hogares",
    "U": "Actividades de organizaciones y órganos extraterritoriales",
}
SECTORES_VALIDOS = set("ABCDEFGHIJKLMNOPQRSTUVWX")
HEAD = """@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
@prefix sri:  <http://example.org/ec/sri-territorial/> .

# {titulo}
# Generado por scripts/transformar_a_rdf.py con las clases y propiedades de rdf/esquema_semantico.ttl.

"""


def slug(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "_", t).strip("_").upper()


def esc(t):
    return t.replace("\\", "\\\\").replace('"', '\\"')


def dec(v):
    d = Decimal(str(v).strip().replace(",", ".") or "0")
    s = format(d.quantize(Decimal("0.0001")), "f").rstrip("0")
    if s.endswith("."):
        s += "00"
    elif len(s.split(".")[1]) < 2:
        s += "0"
    return s


class Salida:
    def __init__(self, ruta, titulo):
        self.f = open(ruta, "w", encoding="utf-8", newline="\n")
        self.f.write(HEAD.format(titulo=titulo))
        self.n = 0

    def bloque(self, sujeto, tipo, props):
        self.f.write(" ;\n".join([f"{sujeto} a {tipo}"] + [f"    {p} {o}" for p, o in props]) + " .\n\n")
        self.n += 1 + len(props)

    def cerrar(self):
        self.f.close()


def leer_sri(ruta, anio):
    if anio == 2021:
        df = pd.read_csv(ruta, sep="|", encoding="latin1", dtype=str, keep_default_na=False)
        df = df.rename(columns={"VENTAS_NETAS_TARIFA_12": "GRAVADA"})
    else:
        df = pd.read_csv(ruta, sep=",", encoding="utf-8", dtype=str, keep_default_na=False)
        df = df.rename(columns={"VENTAS_NETAS_TARIFA_GRAVADA": "GRAVADA"})
    df.columns = ["ANIO"] + list(df.columns[1:])  # 'AÑO' puede llegar con la Ñ alterada
    for c in df.columns:
        df[c] = df[c].str.strip()
    return df


def main():
    R.mkdir(parents=True, exist_ok=True)
    INFORMES.mkdir(parents=True, exist_ok=True)
    rep = []
    anomalias = []
    limpios = {}
    # ---------------------------------------------------------------- 1. SRI: lectura y calidad
    for anio in (2021, 2025):
        df = leer_sri(D / f"sri_ventas_{anio}.csv", anio)
        n0 = len(df)
        m_nd = df["PROVINCIA"] == "ND"
        m_sec = ~df["CODIGO_SECTOR_N1"].isin(SECTORES_VALIDOS)
        m_vacio = df["CODIGO_SECTOR_N1"] == ""
        for motivo, m in (("provincia ND (no definida)", m_nd),
                          ("sector vacío", m_vacio & ~m_nd),
                          ("sector con código no válido (9)", m_sec & ~m_vacio & ~m_nd)):
            x = df[m].copy(); x.insert(0, "motivo", motivo); x.insert(1, "anio_archivo", anio)
            anomalias.append(x)
        n_nd, n_vacio, n_sec = int(m_nd.sum()), int((m_vacio & ~m_nd).sum()), int((m_sec & ~m_vacio & ~m_nd).sum())
        df = df[~m_nd & ~m_sec].copy()
        dup = int(df.duplicated(["ANIO", "MES", "CODIGO_SECTOR_N1", "PROVINCIA", "CANTON"]).sum())
        num = lambda c: df[c].str.replace(",", ".").replace("", "0").astype(float)
        # En ambos años TOTAL_VENTAS = tarifa gravada + tarifa 0 + exportaciones.
        suma = num("GRAVADA") + num("VENTAS_NETAS_TARIFA_0") + num("EXPORTACIONES")
        m_tot = (suma - num("TOTAL_VENTAS")).abs() > 0.02
        x = df[m_tot].copy(); x.insert(0, "motivo", "TOTAL_VENTAS distinto de gravada + tarifa 0 + exportaciones"); x.insert(1, "anio_archivo", anio)
        anomalias.append(x)
        limpios[anio] = df
        rep.append((anio, n0, n_nd, n_vacio, n_sec, len(df), dup, int(m_tot.sum())))
    pd.concat(anomalias).to_csv(D / "calidad_sri_anomalias.csv", index=False, encoding="utf-8")

    # ---------------------------------------------------------------- 2. Territorio (unión de ambos años)
    todo = pd.concat(limpios.values())
    todo["prov_id"] = todo["PROVINCIA"].map(slug)
    todo["cant_id"] = todo["prov_id"] + "_" + todo["CANTON"].map(slug)
    pares = todo[["PROVINCIA", "prov_id", "CANTON", "cant_id"]].drop_duplicates().sort_values(["prov_id", "cant_id"])
    provincias = pares[["PROVINCIA", "prov_id"]].drop_duplicates()
    sectores = sorted(todo["CODIGO_SECTOR_N1"].unique())
    total = {}

    t = Salida(R / "instancias_territorio.ttl", "INSTANCIAS: provincias, cantones y sectores CIIU (unión de SRI 2021 y 2025)")
    cantones_de = pares.groupby("prov_id")["cant_id"].apply(list).to_dict()
    for _, r in provincias.sort_values("prov_id").iterrows():
        props = [("sri:idProvincia", f'"{r.prov_id}"'), ("sri:nombreProvincia", f'"{esc(r.PROVINCIA)}"')]
        props += [("sri:tieneCanton", f"sri:Canton_{c}") for c in cantones_de[r.prov_id]]
        t.bloque(f"sri:Provincia_{r.prov_id}", "sri:Provincia", props)
    for s in sectores:
        props = [("sri:codigoSector", f'"{s}"')]
        if s in CIIU:
            props.append(("sri:nombreSector", f'"{esc(CIIU[s])}"'))
        t.bloque(f"sri:Sector_{s}", "sri:SectorCIIU", props)
    for _, r in pares.iterrows():
        t.bloque(f"sri:Canton_{r.cant_id}", "sri:Canton",
                 [("sri:idCanton", f'"{r.cant_id}"'), ("sri:nombreCanton", f'"{esc(r.CANTON)}"'),
                  ("sri:perteneceAProvincia", f"sri:Provincia_{r.prov_id}")])
    t.cerrar(); total["territorio"] = t.n

    # ---------------------------------------------------------------- 3. Registros de venta por año
    for anio, df in limpios.items():
        df = df.copy()
        df["cant_id"] = df["PROVINCIA"].map(slug) + "_" + df["CANTON"]
        df["cant_id"] = df["PROVINCIA"].map(slug) + "_" + df["CANTON"].map(slug)
        t = Salida(R / f"instancias_sri_{anio}.ttl", f"INSTANCIAS: registros de venta mensual SRI {anio}")
        for row in df.itertuples(index=False):
            rid = f"Registro_{row.ANIO}_{int(row.MES):02d}_{row.CODIGO_SECTOR_N1}_{row.cant_id}"
            t.bloque(f"sri:{rid}", "sri:RegistroVentaMensual", [
                ("sri:anio", f'"{row.ANIO}"^^xsd:gYear'),
                ("sri:mes", f'"--{int(row.MES):02d}"^^xsd:gMonth'),
                ("sri:ventaGravada", dec(row.GRAVADA)),
                ("sri:ventaTarifa0", dec(row.VENTAS_NETAS_TARIFA_0)),
                ("sri:exportaciones", dec(row.EXPORTACIONES)),
                ("sri:totalVentas", dec(row.TOTAL_VENTAS)),
                ("sri:correspondeASector", f"sri:Sector_{row.CODIGO_SECTOR_N1}")])
        for cid, g in df.groupby("cant_id"):
            rids = [f"sri:Registro_{r.ANIO}_{int(r.MES):02d}_{r.CODIGO_SECTOR_N1}_{cid}" for r in g.itertuples(index=False)]
            f_ = t.f
            f_.write(f"sri:Canton_{cid}\n    " + " ;\n    ".join(f"sri:tieneRegistroVentaMensual {x}" for x in rids) + " .\n\n")
            t.n += len(rids)
        t.cerrar(); total[f"sri_{anio}"] = t.n

    # ---------------------------------------------------------------- 4. Banco Mundial
    t = Salida(R / "instancias_banco_mundial.ttl", "INSTANCIAS: Banco Mundial (renta petrolera e inflación de Ecuador)")
    bm = []
    for archivo, clase, unidad in (("banco_mundial_renta_petrolera.json", "sri:RentaPetrolera", "% del PIB"),
                                   ("banco_mundial_inflacion.json", "sri:Inflacion", "% anual")):
        meta, filas = json.load(open(D / archivo, encoding="utf-8"))
        nulos = sum(1 for x in filas if x["value"] is None)
        for r in sorted(filas, key=lambda r: r["date"]):
            if r["value"] is None:
                continue
            cod = r["indicator"]["id"]
            t.bloque(f"sri:Indicador_{slug(cod)}_{r['date']}", clase, [
                ("sri:codigoIndicador", f'"{cod}"'),
                ("sri:nombreIndicador", f'"{esc(r["indicator"]["value"])}"'),
                ("sri:anioIndicador", f'"{r["date"]}"^^xsd:gYear'),
                ("sri:valorIndicador", str(Decimal(str(r["value"])))),
                ("sri:unidadIndicador", f'"{unidad}"'),
                ("sri:esProyeccion", "false")])
        bm.append((clase, len(filas), nulos, len(filas) - nulos))
    t.cerrar(); total["bm"] = t.n

    # ---------------------------------------------------------------- 5. Clima (opcional)
    clima_csv = D / "open_meteo_2021_2025_mensual.csv"
    n_clima = 0
    if clima_csv.exists():
        c = pd.read_csv(clima_csv, encoding="utf-8")
        c["prov_id"] = c["PROVINCIA"].map(slug)
        validas = set(provincias["prov_id"])
        sin = sorted(set(c["prov_id"]) - validas)
        c = c[c["prov_id"].isin(validas)]
        t = Salida(R / "instancias_clima.ttl", "INSTANCIAS: clima mensual de la capital de cada provincia (Open-Meteo)")
        for pid, g in c.groupby("prov_id"):
            r0 = g.iloc[0]
            obs = [f"sri:ObservacionClimatica_{pid}_{int(x.anio)}_{int(x.mes):02d}" for x in g.itertuples(index=False)]
            props = [("sri:nombreCapital", f'"{esc(str(r0.capital))}"'),
                     ("sri:latitudCapital", dec(r0.latitud)), ("sri:longitudCapital", dec(r0.longitud))]
            props += [("sri:observaClima", o) for o in obs]
            t.f.write(f"sri:Provincia_{pid}\n    " + " ;\n    ".join(f"{p} {o}" for p, o in props) + " .\n\n"); t.n += len(props)
            for o, x in zip(obs, g.itertuples(index=False)):
                t.bloque(o, "sri:ObservacionClimatica", [
                    ("sri:anioClima", f'"{int(x.anio)}"^^xsd:gYear'),
                    ("sri:mesClima", f'"--{int(x.mes):02d}"^^xsd:gMonth'),
                    ("sri:temperaturaPromedio", dec(x.temperatura_promedio)),
                    ("sri:precipitacionPromedio", dec(x.precipitacion_promedio))])
                n_clima += 1
        t.cerrar(); total["clima"] = t.n
        if sin:
            print("AVISO: provincias del clima sin correspondencia en el SRI:", sin)

    # ---------------------------------------------------------------- 6. Reporte
    L = ["# Reporte de transformación a RDF\n", "## SRI\n",
         "| Año | Filas leídas | Excl. provincia ND | Excl. sector vacío | Excl. sector 9 | Registros transformados | Duplicados | TOTAL_VENTAS inconsistente |",
         "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for a, n0, nd, ve, se, nl, dp, tt in rep:
        L.append(f"| {a} | {n0:,} | {nd} | {ve} | {se} | {nl:,} | {dp} | {tt} |")
    L += ["", f"Provincias: {len(provincias)}. Cantones (provincia + cantón): {len(pares)}. Sectores: {len(sectores)}.\n",
          "## Banco Mundial\n", "| Clase | Leídos | Nulos | Transformados |", "|---|---:|---:|---:|"]
    L += [f"| {c} | {a} | {b} | {d} |" for c, a, b, d in bm]
    if n_clima:
        L += ["", f"## Clima\n\nObservaciones climáticas transformadas: {n_clima}.\n"]
    L += ["", "## Tripletas por archivo\n", "| Archivo | Tripletas |", "|---|---:|"]
    L += [f"| {k} | {v:,} |" for k, v in total.items()]
    L += [f"| **Total instancias** | **{sum(total.values()):,}** |"]
    (INFORMES / "reporte_transformacion.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
