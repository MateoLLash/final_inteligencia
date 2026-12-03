"""Valida la propuesta integrada 2022 sin modificar las capas publicadas.

Lee CSV Bronze con csv.DictReader y conserva vacíos como None. Es un perfil
independiente de definición, no sustituye las transformaciones PySpark.
Salidas: calidad/indicadores/propuesta_predial_2022 (sin datos de contacto).
Uso dentro de Docker: python3 pipelines/spark/validar_propuesta_predial.py
"""

import csv
import json
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from statistics import median

from conceptos import role

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "calidad/indicadores/propuesta_predial_2022"
REG = json.loads((ROOT / "pipelines/spark/fuentes.json").read_text())
PATHS = {r["Fuente"]: ROOT / r["Bronze"] for r in REG}


def rows(name):
    with PATHS[name].open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(
            f, delimiter=";" if name.startswith("RENAMU/") else ","
        )


def num(v):
    try:
        x = Decimal(str(v).strip())
        return x if x.is_finite() else None
    except (InvalidOperation, ValueError):
        return None


def total(xs):
    return sum(xs, Decimal(0)) if all(x is not None for x in xs) else None


def ratio(a, b, scale=100):
    return a / b * scale if a is not None and b is not None and b > 0 else None


def flagged(r, flag, field):
    return num(r[field]) if r.get(flag, "").strip() == "1" else None


def option(r, flag, field, yes):
    v = r.get(field, "").strip()
    return (
        int(v == str(yes))
        if r.get(flag, "").strip() == "1" and v in ["0", str(yes)]
        else None
    )


def conditional_count(r, flag, parent, field):
    """Un No informado permite cero estructural; un Sí sin cantidad sigue NULL."""
    if r.get(flag, "").strip() != "1":
        return None
    parent_value = r.get(parent, "").strip()
    value = num(r.get(field, ""))
    if parent_value == "2":
        return Decimal(0) if value in [None, Decimal(0)] else None
    if (
        parent_value == "1"
        and value is not None
        and value >= 0
        and value == value.to_integral_value()
    ):
        return value
    return None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    problems = []
    ren = list(rows("RENAMU/Base_RENAMU_2022_f.csv"))
    assert len(ren) == len({r["Ubigeo"].strip().zfill(6) for r in ren})
    # 1. Montos prediales de SIAF: exigir código y nombre, registrar detalle.
    siaf = defaultdict(lambda: defaultdict(list))
    detail = Counter()
    secmap = defaultdict(set)
    for r in rows("SIAF/2022-Ingreso.csv"):
        if r["NIVEL_GOBIERNO"].strip() != "M" or not r["EJECUTORA_NOMBRE"].startswith(
            "MUNICIPALIDAD "
        ):
            continue
        if r["ESPECIFICA_NOMBRE"].strip() != "PREDIAL":
            continue
        code = tuple(
            r[k].strip()
            for k in ["GENERICA", "SUBGENERICA", "SUBGENERICA_DET", "ESPECIFICA"]
        )
        if code != ("1", "2", "1", "1"):
            problems.append({"tipo": "CLASIFICADOR_NO_ESPERADO", "codigo": str(code)})
            continue
        ub = "".join(
            r[k].strip().zfill(2)
            for k in [
                "DEPARTAMENTO_EJECUTORA",
                "PROVINCIA_EJECUTORA",
                "DISTRITO_EJECUTORA",
            ]
        )
        secmap[r["SEC_EJEC"].strip()].add(ub)
        detail[(r["ESPECIFICA_DET"].strip(), r["ESPECIFICA_DET_NOMBRE"].strip())] += 1
        for k in ["MONTO_PIM", "MONTO_RECAUDADO"]:
            siaf[ub][k].append(num(r[k]))
    sa = {ub: {k: total(v) for k, v in vals.items()} for ub, vals in siaf.items()}
    # 2. Catálogo y corte SISMEPRE: anual más reciente por concepto en 2022.
    forms = defaultdict(set)
    for r in rows("SISMEPRE/rentas_formulario.csv"):
        forms[
            tuple(r[k].strip() for k in ["ANO_APLICACION", "PERIODO", "FORMULARIO_ID"])
        ].add(r["TITULO"])
    assert all(len(v) == 1 for v in forms.values()), "Catálogo ambiguo"
    sis = []
    sis_sec = defaultdict(set)
    for r in rows("SISMEPRE/rentas_esat_estadistica_atm.csv"):
        if r["ANO_ESTADISTICA"].strip() != "2022":
            continue
        ub = r["UBIGEO"].strip().zfill(6)
        sis_sec[r["SEC_EJEC"].strip()].add(ub)
        key = tuple(
            r[k].strip() for k in ["ANO_APLICACION", "PERIODO", "FORMULARIO_ID"]
        )
        title = next(iter(forms.get(key, {""})))
        kind = role(title)
        if "ARBITRIOS" in title.upper() or kind not in [
            "RECAUDACION",
            "EMISION",
            "SALDOS",
        ]:
            continue
        if r["MES_ESTADISTICA"].strip() == "13":
            sis.append((kind, r, key))
    fields = {
        "RECAUDACION": [
            "MON_RECAUDACTUAL_ORDIN",
            "MON_RECAUDACTUAL_COAC",
            "MON_RECAUDANTER_ORDI",
            "MON_RECAUDANTER_COAC",
        ],
        "EMISION": ["MON_EMISIONPREDIAL_AFECTO", "NUM_EMISIONPREDIAL_AFECTO"],
        "SALDOS": ["MON_SALDOPREDIAL_ORD", "MON_SALDOPREDIAL_COAC"],
    }
    selected, cuts = {}, {}
    for kind, fs in fields.items():
        eligible = [(r, key) for k, r, key in sis if k == kind]
        if not eligible:
            cuts[kind] = "SIN_ANUAL; revisar alternativa mensual completa"
            selected[kind] = {}
            continue
        app = max(int(k[0]) for r, k in eligible)
        period = max(int(k[1]) for r, k in eligible if int(k[0]) == app)
        chosen = [
            (r, k) for r, k in eligible if int(k[0]) == app and int(k[1]) == period
        ]
        cuts[kind] = {
            "aplicacion": app,
            "periodo": period,
            "formularios": sorted({k[2] for r, k in chosen}),
        }
        grouped = defaultdict(list)
        for r, k in chosen:
            grouped[r["UBIGEO"].strip().zfill(6)].append(r)
        selected[kind] = {}
        for ub, rr in grouped.items():
            signatures = {tuple(r[f].strip() for f in fs) for r in rr}
            if len(rr) > 1:
                problems.append(
                    {
                        "tipo": "REPETICION_CORTE",
                        "ubigeo": ub,
                        "concepto": kind,
                        "filas": len(rr),
                        "variantes": len(signatures),
                    }
                )
            if len(signatures) == 1:
                selected[kind][ub] = {f: num(rr[0][f]) for f in fs}
    for sec, ubs in secmap.items():
        if len(ubs) != 1 or (sec in sis_sec and sis_sec[sec] != ubs):
            problems.append(
                {
                    "tipo": "CONFLICTO_SEC_UBIGEO",
                    "sec_ejec": sec,
                    "siaf": sorted(ubs),
                    "sis": sorted(sis_sec.get(sec, set())),
                }
            )
    # 3. Clasificación SISMEPRE separada de la categoría del CSV.
    classes = defaultdict(set)
    for r in rows("SISMEPRE/rentas_entidad_estado.csv"):
        if r["ANO_APLICACION"].strip() == "2022":
            for ub in sis_sec.get(r["SEC_EJEC"].strip(), set()):
                classes[ub].add(r["CLASIFICACION"].strip())
    profiles = []
    for r in ren:
        ub = r["Ubigeo"].strip().zfill(6)
        p = {
            "UBIGEO": ub,
            "Departamento": r["Departamento"],
            "Provincia": r["Provincia"],
            "Distrito": r["Distrito"],
        }
        p["SistemaRentas"] = option(r, "VFI_P17", "P17_7", 7)
        p["PagoWeb"] = option(r, "VFI_P31", "P31_3", 3)
        p["AsistenciaTributaria"] = option(r, "VFI_P22", "P22_AT2", 2)
        p["AreaCoactiva"] = (
            int(r["P33A"])
            if r["VFI_P33"].strip() == "1" and r["P33A"].strip() in ["1", "2", "3"]
            else None
        )
        ch = [option(r, "VFI_P31", f"P31_{i}", i) for i in range(1, 5)]
        p["Canales"] = total(ch)
        p["SinPersonal"] = r["VFI_P32"].strip() == "1" and r["P32"].strip() == "2"
        staff = flagged(r, "VFI_P32", "P32_2_T") if r["P32"].strip() == "1" else None
        sexes = total(
            [flagged(r, "VFI_P32", "P32_2_M"), flagged(r, "VFI_P32", "P32_2_H")]
        )
        p["PersonalTributario"] = (
            staff if staff is not None and staff >= 0 and staff == sexes else None
        )
        p["PersonalTotal"] = flagged(r, "VFI_P19", "P19M_T")
        computers = total(
            [
                conditional_count(r, "VFI_P13", f"P13_{i}", f"P13A_{i}")
                for i in range(1, 10)
            ]
        )
        connected = conditional_count(r, "VFI_P14", "P14", "P14A_1")
        p["ComputadorasOperativas"] = computers
        p["ComputadorasInternet"] = connected
        p["Conectividad"] = ratio(connected, computers)
        if p["Conectividad"] is not None and not 0 <= p["Conectividad"] <= 100:
            problems.append(
                {
                    "tipo": "CONECTIVIDAD_FUERA_RANGO",
                    "ubigeo": ub,
                    "razon": str(p["Conectividad"]),
                }
            )
            p["Conectividad"] = None
        if (
            p["PersonalTotal"] is not None
            and p["PersonalTributario"] is not None
            and p["PersonalTributario"] > p["PersonalTotal"]
        ):
            problems.append({"tipo": "PERSONAL_TRIBUTARIO_MAYOR_TOTAL", "ubigeo": ub})
            p["PersonalTotal"] = None
        rec = selected["RECAUDACION"].get(ub, {})
        emi = selected["EMISION"].get(ub, {})
        sal = selected["SALDOS"].get(ub, {})
        p.update(
            {
                "PIM": sa.get(ub, {}).get("MONTO_PIM"),
                "Caja": sa.get(ub, {}).get("MONTO_RECAUDADO"),
                "Emision": emi.get("MON_EMISIONPREDIAL_AFECTO"),
                "Afectos": emi.get("NUM_EMISIONPREDIAL_AFECTO"),
            }
        )
        p["CobranzaActual"] = total(
            [rec.get("MON_RECAUDACTUAL_ORDIN"), rec.get("MON_RECAUDACTUAL_COAC")]
        )
        p["OrdinariaActual"] = rec.get("MON_RECAUDACTUAL_ORDIN")
        p["CobranzaAnterior"] = total(
            [rec.get("MON_RECAUDANTER_ORDI"), rec.get("MON_RECAUDANTER_COAC")]
        )
        p["Coactiva"] = total(
            [rec.get("MON_RECAUDACTUAL_COAC"), rec.get("MON_RECAUDANTER_COAC")]
        )
        p["Saldo"] = total(
            [sal.get("MON_SALDOPREDIAL_ORD"), sal.get("MON_SALDOPREDIAL_COAC")]
        )
        p["Ejecucion"] = ratio(p["Caja"], p["PIM"])
        p["CobroEmisionInicial"] = ratio(p["CobranzaActual"], p["Emision"])
        p["Carga"] = ratio(p["Afectos"], p["PersonalTributario"], 1)
        p["PesoPersonal"] = ratio(p["PersonalTributario"], p["PersonalTotal"])
        p["I01"] = (
            p["Ejecucion"] - p["CobroEmisionInicial"]
            if p["Ejecucion"] is not None and p["CobroEmisionInicial"] is not None
            else None
        )
        p["I02"] = ratio(p["PIM"], p["Emision"])
        p["I03"] = ratio(p["Caja"], p["Afectos"], 1)
        p["I04"] = ratio(p["PIM"], p["Afectos"], 1)
        p["I05"] = (
            ratio(p["Caja"] - p["CobranzaActual"] - p["CobranzaAnterior"], p["Caja"])
            if all(
                p[k] is not None for k in ["Caja", "CobranzaActual", "CobranzaAnterior"]
            )
            else None
        )
        p["I07"] = ratio(p["OrdinariaActual"], p["Caja"])
        p["I08"] = ratio(p["Saldo"], p["Caja"], 1)
        p["I09"] = ratio(p["CobranzaAnterior"], p["Caja"])
        p["I10"] = ratio(
            p["Coactiva"], total([p["CobranzaActual"], p["CobranzaAnterior"]])
        )
        p["ClasificacionSIS2022"] = "|".join(sorted(classes.get(ub, set())))
        p["ElegibleBasico"] = p["I01"] is not None and p["SistemaRentas"] is not None
        profiles.append(p)
    # 4. Elegibilidad por indicador; las brechas requieren además n>=10 por grupo.
    rules = {
        1: lambda p: p["I01"] is not None,
        2: lambda p: p["I02"] is not None,
        3: lambda p: p["I03"] is not None,
        4: lambda p: p["I04"] is not None,
        5: lambda p: p["I05"] is not None and p["SistemaRentas"] is not None,
        6: lambda p: p["I01"] is not None and p["PagoWeb"] is not None,
        7: lambda p: p["I07"] is not None and p["Canales"] is not None,
        8: lambda p: p["I08"] is not None and p["AreaCoactiva"] is not None,
        9: lambda p: p["I09"] is not None and p["AreaCoactiva"] is not None,
        10: lambda p: p["I10"] is not None
        and p["AreaCoactiva"] is not None
        and p["Caja"] is not None
        and p["Caja"] > 0,
        11: lambda p: p["CobroEmisionInicial"] is not None
        and p["Carga"] is not None
        and p["Caja"] is not None
        and p["Caja"] > 0,
        12: lambda p: p["CobroEmisionInicial"] is not None
        and p["Conectividad"] is not None
        and p["Caja"] is not None
        and p["Caja"] > 0,
        13: lambda p: p["ElegibleBasico"],
        14: lambda p: p["ElegibleBasico"],
        15: lambda p: p["I01"] is not None and p["AsistenciaTributaria"] is not None,
        16: lambda p: p["CobroEmisionInicial"] is not None
        and p["PesoPersonal"] is not None
        and p["PersonalTributario"] is not None
        and p["PersonalTributario"] > 0,
    }
    groups = {
        5: "SistemaRentas",
        6: "PagoWeb",
        7: "Canales",
        8: "AreaCoactiva",
        9: "AreaCoactiva",
        10: "AreaCoactiva",
        12: "Conectividad",
        13: "SistemaRentas",
        15: "AsistenciaTributaria",
    }
    stats = {}
    for i, fn in rules.items():
        pp = [p for p in profiles if fn(p)]
        for p in profiles:
            p[f"Elegible{i:02}"] = fn(p)
        metric = f"I{i:02}"
        values = [p[metric] for p in pp if metric in p and p[metric] is not None]
        stats[str(i)] = {
            "elegibles": len(pp),
            "universo": len(profiles),
            "cobertura_porcentaje": len(pp) / len(profiles) * 100,
            "mediana_base": str(median(values)) if values else None,
            "grupos": (
                dict(Counter(str(p[groups[i]]) for p in pp)) if i in groups else {}
            ),
        }
    summary = {
        "estado": "PERFIL_DE_DEFINICION_NO_PUBLICA_CAPAS",
        "anio": 2022,
        "universo": len(profiles),
        "cortes": cuts,
        "indicadores": stats,
        "clasificaciones_SIS": dict(
            Counter(p["ClasificacionSIS2022"] for p in profiles)
        ),
        "detalle_predial_SIAF": [
            {"codigo": k[0], "nombre": k[1], "filas": v} for k, v in detail.items()
        ],
        "observaciones": problems,
        "fuentes": [
            r
            for r in REG
            if r["Fuente"]
            in [
                "SIAF/2022-Ingreso.csv",
                "RENAMU/Base_RENAMU_2022_f.csv",
                "SISMEPRE/rentas_esat_estadistica_atm.csv",
                "SISMEPRE/rentas_formulario.csv",
                "SISMEPRE/rentas_entidad_estado.csv",
            ]
        ],
        "limitaciones": [
            "No usa correos ni datos de contacto.",
            "Conectividad: No informado del padre admite cero estructural; Sí sin cantidad sigue NULL.",
            "Medianas por filtros, brechas y clasificaciones por pares se implementarán después de cerrar reglas.",
            "Cortes anuales globales por concepto; no rellenar con cortes incompatibles por municipio.",
            "No se publicó Silver, Gold ni Power BI.",
        ],
    }
    (OUT / "Validacion.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )
    with (OUT / "Perfiles.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(profiles[0]))
        w.writeheader()
        w.writerows(profiles)
    print(
        json.dumps(
            {
                k: summary[k]
                for k in [
                    "universo",
                    "cortes",
                    "indicadores",
                    "clasificaciones_SIS",
                    "detalle_predial_SIAF",
                ]
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
