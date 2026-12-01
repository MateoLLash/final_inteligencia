"""Figuras SVG dinámicas para comparar capacidades, sin cambiar los indicadores."""


def agregar_figuras(measure):
    definiciones = [
        ('Carga comparada SVG', 'Cobro por Carga', 'n por Carga', 'GrupoCarga[Grupo]', 'Alta', 'Baja',
         'I11 Brecha Carga', 'Carga alta', 'Carga baja', 'puntos'),
        ('Conectividad comparada SVG', 'Cobro por conectividad', 'n indicador 12',
         'DimGestionMunicipal[GrupoConectividad]', 'COMPLETA', 'PARCIAL',
         'I12 Brecha conectividad', 'Completa', 'Parcial', 'anillos'),
        ('Peso personal comparado SVG', 'Cobro por PesoPersonal', 'n por PesoPersonal', 'GrupoPeso[Grupo]', 'Alta', 'Baja',
         'I16 Brecha PesoPersonal', 'Peso alto', 'Peso bajo', 'brecha'),
    ]
    for name, value, count, axis, ga, gb, gap, la, lb, style in definiciones:
        prefix = f'''VAR A = CALCULATE([{value}], {axis} = "{ga}")
VAR B = CALCULATE([{value}], {axis} = "{gb}")
VAR NA = COALESCE(CALCULATE([{count}], {axis} = "{ga}"),0)
VAR NB = COALESCE(CALCULATE([{count}], {axis} = "{gb}"),0)
VAR D = [{gap}]
VAR TA = IF(ISBLANK(A),"S/D",FORMAT(A,"0.0") & "%")
VAR TB = IF(ISBLANK(B),"S/D",FORMAT(B,"0.0") & "%")
VAR TD = IF(ISBLANK(D),"Sin comparación suficiente",FORMAT(D,"+0.0;-0.0;0.0") & " pp")
VAR Estado = IF(ISBLANK(D),"Se requieren al menos 10 municipios por grupo","Diferencia de medianas; asociación, no causalidad")
'''
        if style == 'puntos':
            body = '''VAR Lo = INT(MIN(0,MIN(A,B))/25)*25
VAR Hi = MAX(100,CEILING(MAX(A,B),25))
VAR XA = 40 + 360 * DIVIDE(A-Lo,Hi-Lo)
VAR XB = 40 + 360 * DIVIDE(B-Lo,Hi-Lo)
VAR Puntos = IF(NOT ISBLANK(A),"<circle cx='" & FORMAT(XA,"0.00","en-US") & "' cy='138' r='10' fill='#ED786B' stroke='white' stroke-width='3'/>","") & IF(NOT ISBLANK(B),"<circle cx='" & FORMAT(XB,"0.00","en-US") & "' cy='138' r='10' fill='#4E75D9' stroke='white' stroke-width='3'/>","")
VAR Forma = "<rect x='20' y='112' width='400' height='52' rx='22' fill='#F3F6FA'/><line x1='40' y1='138' x2='400' y2='138' stroke='#DCE5EF' stroke-width='4'/>" & IF(NOT ISBLANK(A) && NOT ISBLANK(B),"<line x1='" & FORMAT(XA,"0.00","en-US") & "' y1='138' x2='" & FORMAT(XB,"0.00","en-US") & "' y2='138' stroke='#879AB3' stroke-width='5'/>","") & Puntos & "<text x='40' y='182' font-size='12' fill='#65778C'>" & FORMAT(Lo,"0") & "%</text><text x='400' y='182' text-anchor='end' font-size='12' fill='#65778C'>" & FORMAT(Hi,"0") & "%</text><text x='220' y='217' text-anchor='middle' font-size='22' font-weight='700'>" & TD & "</text>"
'''
        elif style == 'anillos':
            # Los porcentajes son cobro/emisión, no partes de un total conjunto.
            body = '''VAR CA = MIN(100,MAX(0,COALESCE(A,0))) * 2.953097
VAR CB = MIN(100,MAX(0,COALESCE(B,0))) * 2.953097
VAR Forma = "<g fill='none' stroke-width='12'><circle cx='120' cy='133' r='47' stroke='#EAF0F6'/><circle cx='320' cy='133' r='47' stroke='#EAF0F6'/><circle cx='120' cy='133' r='47' stroke='#00A79D' stroke-linecap='round' transform='rotate(-90 120 133)' stroke-dasharray='" & FORMAT(CA,"0.000","en-US") & " 296'/><circle cx='320' cy='133' r='47' stroke='#4E75D9' stroke-linecap='round' transform='rotate(-90 320 133)' stroke-dasharray='" & FORMAT(CB,"0.000","en-US") & " 296'/></g><text x='120' y='140' text-anchor='middle' font-size='22' font-weight='700'>" & TA & "</text><text x='320' y='140' text-anchor='middle' font-size='22' font-weight='700'>" & TB & "</text><text x='220' y='215' text-anchor='middle' font-size='20' font-weight='700'>" & TD & "</text>"
'''
        else:
            body = '''VAR XD = 220 + MIN(100,MAX(-100,COALESCE(D,0))) * 1.8
VAR ColorD = IF(D<0,"#ED786B","#00A79D")
VAR Forma = "<rect x='40' y='123' width='180' height='24' rx='12' fill='#FCEBE8'/><rect x='220' y='123' width='180' height='24' rx='12' fill='#E3F5F2'/><line x1='220' y1='113' x2='220' y2='157' stroke='#65778C' stroke-width='2'/>" & IF(NOT ISBLANK(D),"<line x1='220' y1='135' x2='" & FORMAT(XD,"0.00","en-US") & "' y2='135' stroke='" & ColorD & "' stroke-width='5'/><circle cx='" & FORMAT(XD,"0.00","en-US") & "' cy='135' r='10' fill='" & ColorD & "' stroke='white' stroke-width='3'/>","") & "<text x='40' y='178' font-size='12' fill='#65778C'>-100 pp</text><text x='220' y='178' text-anchor='middle' font-size='12' fill='#65778C'>0</text><text x='400' y='178' text-anchor='end' font-size='12' fill='#65778C'>+100 pp</text><text x='220' y='214' text-anchor='middle' font-size='24' font-weight='700' fill='" & ColorD & "'>" & TD & "</text>"
'''
        if style == 'anillos':
            header = f'''"<text x='120' y='23' text-anchor='middle' font-size='16' font-weight='600'>{la}</text><text x='320' y='23' text-anchor='middle' font-size='16' font-weight='600'>{lb}</text><text x='120' y='48' text-anchor='middle' font-size='12' fill='#65778C'>n = " & FORMAT(NA,"#,0") & "</text><text x='320' y='48' text-anchor='middle' font-size='12' fill='#65778C'>n = " & FORMAT(NB,"#,0") & "</text>"'''
            footer = 'Arcos hasta 100%; cifras sin recortar'
        else:
            header = f'''"<rect x='20' y='8' width='190' height='87' rx='12' fill='#FFF2EF'/><rect x='230' y='8' width='190' height='87' rx='12' fill='#EFF3FF'/><text x='35' y='30' font-size='14' fill='#65778C'>{la}</text><text x='245' y='30' font-size='14' fill='#65778C'>{lb}</text><text x='35' y='57' font-size='23' font-weight='700'>" & TA & "</text><text x='245' y='57' font-size='23' font-weight='700'>" & TB & "</text><text x='35' y='80' font-size='12' fill='#65778C'>n = " & FORMAT(NA,"#,0") & "</text><text x='245' y='80' font-size='12' fill='#65778C'>n = " & FORMAT(NB,"#,0") & "</text>"'''
            footer = 'Cobro / emisión: mediana de cada grupo' if style=='puntos' else 'Brecha = peso alto menos peso bajo; escala ±100 pp'
        expression = prefix + body + f'''
VAR Cabecera = {header}
VAR S = "<svg xmlns='http://www.w3.org/2000/svg' width='440' height='270' viewBox='0 0 440 270'><rect width='440' height='270' rx='16' fill='white'/><g font-family='Segoe UI' fill='#20334D'>" & Cabecera & Forma & "<text x='220' y='240' text-anchor='middle' font-size='10' fill='#65778C'>" & Estado & "</text><text x='220' y='259' text-anchor='middle' font-size='10' fill='#65778C'>{footer}</text></g></svg>"
RETURN "data:image/svg+xml;utf8," & SUBSTITUTE(S,"#","%23")'''
        measure(name, expression, '@', 'Figuras',
                'Comparación dinámica de medianas de cobro/emisión; respeta los grupos y la elegibilidad del indicador. Los faltantes se muestran como S/D.', 'ImageUrl')
