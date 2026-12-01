"""Clasifica títulos SISMEPRE sin asumir un número fijo de formulario."""

import unicodedata


# %% 1. Identificar el concepto mediante el titulo del formulario
def role(title):
    """Clasifica recaudacion, saldos o emision predial por texto, no por numero fijo."""
    t = "".join(
        c
        for c in unicodedata.normalize("NFD", (title or "").upper())
        if unicodedata.category(c) != "Mn"
    )
    if "PREDIAL" not in t:
        return "OTRO"
    if "RECAUDACION" in t:
        return "RECAUDACION"
    if "SALDOS" in t:
        return "SALDOS"
    if "EMISION INICIAL" in t:
        return "EMISION"
    return "OTRO"
