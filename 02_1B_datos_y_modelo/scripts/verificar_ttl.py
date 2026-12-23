#!/usr/bin/env python3
"""Verifica los RDF de instancias de 1C contra el esquema semántico de 1B."""
from pathlib import Path
import rdflib
from rdflib import RDF, RDFS, XSD, Literal, URIRef

BASE = Path(__file__).resolve().parent.parent
RDF_DIR = BASE.parent / "03_1C_construccion_del_grafo" / "rdf"
esq = rdflib.Graph().parse(BASE / "rdf" / "esquema_semantico.ttl", format="turtle")
ins = rdflib.Graph()
for f in sorted(RDF_DIR.glob("instancias_*.ttl")):
    n = len(ins); ins.parse(f, format="turtle"); print(f"{f.name}: +{len(ins) - n:,} tripletas nuevas")
print("Tripletas del esquema   :", len(esq))
print("Tripletas de instancias :", len(ins))
g = esq + ins
print("Tripletas combinadas    :", len(g))

S = "http://example.org/ec/sri-territorial/"
for c in ["Provincia", "Canton", "SectorCIIU", "RegistroVentaMensual", "RentaPetrolera", "Inflacion", "ObservacionClimatica"]:
    print(f"  instancias de sri:{c}:", len(list(ins.subjects(RDF.type, URIRef(S + c)))))

def superclases(c):
    vistos, pila = set(), [c]
    while pila:
        x = pila.pop()
        if x in vistos: continue
        vistos.add(x); pila += list(g.objects(x, RDFS.subClassOf))
    return vistos

cache = {}
def tipos(r):
    if r not in cache:
        t = set()
        for c in ins.objects(r, RDF.type): t |= superclases(c)
        cache[r] = t
    return cache[r]

errores = 0
for s, p, o in ins:
    if p == RDF.type: continue
    for d in esq.objects(p, RDFS.domain):
        if d not in tipos(s):
            errores += 1; print("DOMINIO", s, p) if errores < 10 else None
    for r in esq.objects(p, RDFS.range):
        if isinstance(o, Literal):
            if (o.datatype or XSD.string) != r:
                errores += 1; print("TIPO", s, p, o, o.datatype, r) if errores < 10 else None
        elif r not in tipos(o):
            errores += 1; print("RANGO", s, p, o) if errores < 10 else None
    if not esq.value(p, RDF.type):
        errores += 1; print("PROPIEDAD NO DECLARADA", p) if errores < 10 else None
print("Errores de dominio/rango/tipo:", errores)
