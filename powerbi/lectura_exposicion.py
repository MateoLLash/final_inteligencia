"""Ayudas de lectura: cobertura, ausencia de datos y distribuciones sin recortes."""


def agregar_medidas(b, tables):
    add = b['measure']
    tables.append(b['table']('NivelCobro', [b['column']('Nivel')],
        'let Datos = #table(type table [Nivel = text], {{"1. Menos de 50 %"},{"2. De 50 a menos de 100 %"},{"3. Desde 100 %"}}) in Datos', hidden=True))
    for i in [3, 6, 8, 11]:
        add(f'Cobertura visible {i:02}', f'FORMAT(COALESCE([n indicador {i:02}],0),"#,0") & " / " & FORMAT([Universo municipal],"#,0")', '@', 'Lectura para exponer')
    add('Saldo disponible tarjeta', 'IF(ISBLANK([I08 Saldo sobre caja]),"Sin saldo disponible",FORMAT([I08 Saldo sobre caja],"0.00") & " veces")', '@', 'Lectura para exponer')
    for i in [6, 11]:
        add(f'Municipios por nivel {i:02}', f'''VAR G = SELECTEDVALUE(NivelCobro[Nivel])
VAR B = FILTER(FactPredialIntegrado, FactPredialIntegrado[Elegible{i:02}] = TRUE())
RETURN COALESCE(COUNTROWS(FILTER(B, SWITCH(G,
"1. Menos de 50 %", FactPredialIntegrado[CobroEmisionInicial] < 50,
"2. De 50 a menos de 100 %", FactPredialIntegrado[CobroEmisionInicial] >= 50 && FactPredialIntegrado[CobroEmisionInicial] < 100,
"3. Desde 100 %", FactPredialIntegrado[CobroEmisionInicial] >= 100, FALSE()))),0)''', '#,0', 'Lectura para exponer')
    # Solo cambia la presentación de I06: cero éxitos con denominador positivo es 0 %.
    m = next(m for m in b['MEASURES'] if m['name'] == 'I06 Cumplimiento según web')
    m['expression'] = '100 * DIVIDE(COALESCE([n cumple referencias],0), [n indicador 06])'
    common = '''VAR A = [Año seleccionado]
VAR U = FORMAT([Universo municipal],"#,0")
VAR Aviso = IF(A=2026,"2026 parcial: caja a junio; PIM reportado a noviembre. No comparar como un año completo.",
IF(A=2025,"2025: SISMEPRE mezcla insoluto e insoluto más reajuste; revisar esa diferencia al comparar años.",
"Al cambiar el año cambian los municipios con datos válidos. Una variación no explica por sí sola su causa."))
'''
    lines = {
        1: ('"Válidos: I01 " & FORMAT(COALESCE([n indicador 01],0),"#,0") & "; I02 " & FORMAT(COALESCE([n indicador 02],0),"#,0") & " de " & U & " del ámbito. No es el total del país."',
            '"I01 compara ejecución y cobro por municipio; I02 divide PIM entre emisión inicial. Las tarjetas muestran medianas."'),
        2: ('"I03: " & [Cobertura visible 03] & " municipios del ámbito cumplen los requisitos de cálculo."',
            '"I03 = recaudado SIAF / afectos; I04 = PIM / afectos. Se presenta la mediana municipal, no la razón de totales."'),
        3: ('"I06: " & [Cobertura visible 06] & " válidos; " & FORMAT(COALESCE([n cumple referencias],0),"#,0") & " cumplen ambas referencias."',
            '"Cumplir: ejecución de al menos 100 % y cobro de al menos " & FORMAT([Umbral cobro para web],"0.0") & " %. Los grupos web describen asociaciones."'),
        4: ('"Válidos: I08 " & FORMAT(COALESCE([n indicador 08],0),"#,0") & "; I09 " & FORMAT(COALESCE([n indicador 09],0),"#,0") & "; I10 " & FORMAT(COALESCE([n indicador 10],0),"#,0") & ". Cada indicador tiene su propia cobertura."',
            'IF(A=2026,"Sin saldo reportado para I08 en 2026. I09 e I10 sí usan cobranza disponible; un saldo faltante no vale cero.","I08 indica cuántas veces el saldo equivale a la caja; I09 recupera deuda anterior; I10 compara peso coactivo.")'),
        5: ('"Válidos: carga I11 " & FORMAT(COALESCE([n indicador 11],0),"#,0") & "; conectividad I12 " & FORMAT(COALESCE([n indicador 12],0),"#,0") & "; peso del personal I16 " & FORMAT(COALESCE([n indicador 16],0),"#,0") & "."',
            '"Brecha = mediana del primer grupo menos la del segundo, en puntos porcentuales. Negativa: el primer grupo cobra menos."'),
        6: ('"Cobertura I14: " & FORMAT(COALESCE([n básico sin filtro de capacidad],0),"#,0") & " / " & U & ". Disponibilidad de datos, no desempeño."',
            '"A revisar: ejecución menor a 100 % y cobro bajo la mediana. I15: solicitudes de asistencia / municipios a revisar."'),
    }
    for i, (one, two) in lines.items():
        context=common
        if i==5:
            context=common.replace('VAR Aviso =','VAR AvisoGeneral =')+'''VAR Aviso = IF(A=2019,"2019: total de personal incluye locación de servicios; desde 2020 se registra aparte. Comparar I16 con cautela.",
IF(A=2021,"2021: la etiqueta del total de personal dice 2020; el bloque y componentes indican 2021. Ver nota de fuente.",AvisoGeneral))
'''
        expression = context + f'''VAR L1 = {one}
VAR L2 = {two}
VAR S = "<svg xmlns='http://www.w3.org/2000/svg' width='1100' height='96' viewBox='0 0 1100 96'><rect width='1100' height='96' rx='10' fill='#E8F4F3'/><g font-family='Segoe UI' font-size='16' fill='#20334D'><text x='16' y='24' font-weight='600'>" & L1 & "</text><text x='16' y='51'>" & L2 & "</text><text x='16' y='79' fill='#53677F'>" & Aviso & "</text></g></svg>"
RETURN "data:image/svg+xml;utf8," & SUBSTITUTE(S,"#","%23")'''
        add(f'Lectura página {i:02} SVG', expression, '@', 'Lectura para exponer',
            'Explica cobertura, fórmula y límites del ejercicio sin atribuir causalidad.', 'ImageUrl')


def agregar_panel(b, number):
    # Área separada para leer tres frases; no se superpone a las tablas ni al pie.
    b['visual']('tableEx',250,847,1140,106,query={'Values':[b['M'](f'Lectura página {number:02} SVG')]},objects={
        'columnHeaders':b['props'](fontSize=b['lit'](1),autoSizeColumnWidth=b['lit'](False)),
        'columnWidth':[{'properties':{'value':b['lit'](1112)},'selector':{'metadata':b['M'](f'Lectura página {number:02} SVG')['queryRef']}}],
        'values':b['props'](backColorPrimary=b['color']('#E8F4F3'),fontSize=b['lit'](1)),
        'grid':b['props'](imageHeight=b['lit'](96),imageWidth=b['lit'](1100),rowPadding=b['lit'](0),gridVertical=b['lit'](False),gridHorizontal=b['lit'](False)),
        'total':b['props'](totals=b['lit'](False))})
    v=b['CURRENT']['visuals'][-1]
    v['visual']['visualContainerObjects']['padding']=b['props'](top=b['lit'](2),bottom=b['lit'](2),left=b['lit'](5),right=b['lit'](5))
