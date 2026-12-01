"""Construye el proyecto PBIP predial con seis páginas y medidas documentadas.

No altera el informe anterior, archivos PBIX ni los datos Medallion.
La validación nativa y visual se registra por separado de la revisión estática.
"""

import json
import re
from figuras_capacidad import agregar_figuras
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'powerbi/Predial2022'
REPORT = OUT / 'Predial2022.Report'
MODEL = OUT / 'Predial2022.SemanticModel'
NAVY, TEAL, BLUE, GOLD, CORAL = '#142B49', '#00A79D', '#4E75D9', '#F3B34C', '#ED786B'
INK, MUTED, BG, BORDER = '#20334D', '#65778C', '#F3F6FA', '#E1E8F0'


def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'predial2022/'+name))


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def column(name, kind='string', hidden=False, sort=None):
    c={'name':name,'dataType':kind,'sourceColumn':name,'summarizeBy':'none','lineageTag':uid('col/'+name)}
    if hidden:c['isHidden']=True
    if sort:c['sortByColumn']=sort
    return c


def table(name, columns, expression, hidden=False):
    return {'name':name,'isHidden':hidden,'lineageTag':uid('table/'+name),'columns':columns,
            'partitions':[{'name':name,'mode':'import','source':{'type':'m','expression':expression.splitlines()}}]}


M_READ='''(Nombre as text) as table =>
let
  Archivos = Table.SelectRows(Folder.Files(FolderGold & "\\" & Nombre), each [Extension] = ".parquet"),
  Datos = Table.Combine(List.Transform(Table.ToRecords(Archivos), (Archivo) => let
    Carpeta = Record.Field(Archivo, "Folder Path"),
    Tabla = Parquet.Document(File.Contents(Carpeta & Archivo[Name])),
    ConParticion = if Nombre = "ingreso_categoria_anio" and not Table.HasColumns(Tabla, "anio")
      then Table.AddColumn(Tabla, "anio", each Number.FromText(Text.BeforeDelimiter(Text.AfterDelimiter(Carpeta, "anio="), "\\")), Int64.Type)
      else Tabla
    in ConParticion))
in Datos'''

DIM_BASE={
    'UBIGEO':'string','Departamento':'string','Provincia':'string','Distrito':'string','TipoMunicipal':'string',
    'Categoria':'string','EstadoCategoria':'string','SistemaRentas':'int64','PagoWeb':'int64','AsistenciaTributaria':'int64',
    'AreaCoactiva':'int64','Canales':'int64','PersonalTributario':'int64','PersonalTotal':'double',
    'Conectividad':'double','GrupoConectividad':'string','SinPersonal':'boolean','ConflictoPersonal':'boolean',
}
DIM_NEW=['Municipalidad','GrupoSistema','GrupoWeb','GrupoArea','GrupoAsistencia','CanalesPago','TipoMunicipalNombre']
DIM_BASE.update({'Ano':'int64','ClaveMunicipioAno':'string','Municipalidad':'string','TieneRENAMU':'boolean'})
DIM_BASE.update({'CanalBilleteraDigital':'int64','AnoReferencia':'int64','FechaPersonal':'dateTime'})
DIM_NEW.remove('Municipalidad')
FACT_TYPES={'UBIGEO':'string','Ano':'int64'}
for k in ['PIM','Caja','Emision','Afectos','CobranzaActual','CobranzaAnterior','OrdinariaActual','Coactiva','Saldo',
          'TotalCobranza','DiferenciaFuentes','Ejecucion','CobroEmisionInicial','Carga','PesoPersonal',
          'I01','I02','I03','I04','I05','I07','I08','I09','I10']:
    FACT_TYPES[k]='double'
for i in range(1,17):FACT_TYPES[f'Elegible{i:02}']='boolean'
FACT_TYPES.update({'RevisarCobroMayorEmision':'boolean','MotivoNoBasico':'string'})
FACT_TYPES.update({'ClaveMunicipioAno':'string','MesCorteCaja':'int64','MesCortePresupuesto':'int64',
                   'MesCorteRECAUDACION':'int64','DefinicionRECAUDACION':'string',
                   'CajaSiafTotal':'double','TieneRENAMU':'boolean','EsParcial':'boolean'})


def m_types(types):
    names={'string':'type text','int64':'Int64.Type','double':'type number','boolean':'type logical','dateTime':'type datetime','decimal':'Currency.Type'}
    return '{'+', '.join('{"'+k+'", '+names[v]+'}' for k,v in types.items())+'}'


MEASURES=[]


def measure(name, expr, fmt='0.0', folder='Contexto', description=None, category=None):
    d={'name':name,'expression':expr,'formatString':fmt,'displayFolder':folder,'lineageTag':uid('measure/'+name),
       'description':description or 'Ejercicio seleccionado. Respeta territorio, categoría y cobertura; los faltantes no se imputan.'}
    if category:d['dataCategory']=category
    MEASURES.append(d)


PCT='0.0" %"'; PP='+0.0" pp";-0.0" pp";0.0" pp"'; SOL='"S/ "#,0.0'; COUNT='#,0'


def med(i, field=None):
    return f'MEDIANX(FILTER(FactPredialIntegrado, FactPredialIntegrado[Elegible{i:02}] = TRUE()), FactPredialIntegrado[{field or f"I{i:02}"}])'


def build_measures():
    measure('Mínimo por grupo','10','0','Reglas','Umbral metodológico explícito; no es un conteo observado.')
    capacity=['GrupoWeb','PagoWeb','GrupoArea','AreaCoactiva','GrupoSistema','SistemaRentas','GrupoAsistencia',
              'AsistenciaTributaria','GrupoConectividad','Conectividad','CanalesPago','Canales','PersonalTributario',
              'PersonalTotal','SinPersonal','ConflictoPersonal']
    keep='REMOVEFILTERS('+', '.join('DimGestionMunicipal['+x+']' for x in capacity)+')'
    measure('Universo municipal',f'CALCULATE(COUNTROWS(DimGestionMunicipal), {keep})',COUNT)
    for i in range(1,17):measure(f'n indicador {i:02}',f'COUNTROWS(FILTER(FactPredialIntegrado, FactPredialIntegrado[Elegible{i:02}] = TRUE()))',COUNT,'Cobertura')
    measure('n básico sin filtro de capacidad',f'CALCULATE([n indicador 14], {keep})',COUNT,'Cobertura')
    measure('I14 Cobertura utilizable','100 * DIVIDE([n básico sin filtro de capacidad], [Universo municipal])',PCT,'14 Cobertura')
    for i, name, fmt in [(1,'I01 Brecha ejecución y cobro',PP),(2,'I02 PIM sobre emisión',PCT),
                         (3,'I03 Recaudado por afecto',SOL),(4,'I04 PIM por afecto',SOL),
                         (5,'I05 Diferencia relativa entre fuentes',PCT),(7,'I07 Ordinaria por caja',PCT),
                         (8,'I08 Saldo sobre caja','0.00" veces"'),(9,'I09 Recuperación anterior por caja',PCT)]:
        measure(name,med(i),fmt,f'{i:02} Indicador', 'Mediana de cocientes municipales elegibles. No equivale a una razón de totales.')
    measure('Mediana ejecución PIM',med(1,'Ejecucion'),PCT)
    measure('Mediana cobro emisión',med(1,'CobroEmisionInicial'),PCT)
    for col,label in [('Caja','Recaudado'),('PIM','PIM'),('Emision','Emisión'),('Saldo','Saldo'),('CobranzaActual','Cobranza corriente'),('CobranzaAnterior','Recuperación anterior')]:
        measure(label+' millones',f'DIVIDE(SUM(FactPredialIntegrado[{col}]), 1000000)','"S/ "#,0.0" M"')
    measure('Afectos reportados','SUM(FactPredialIntegrado[Afectos])',COUNT)
    measure('Umbral cobro para web','CALCULATE(CALCULATE('+med(6,'CobroEmisionInicial')+', REMOVEFILTERS(DimGestionMunicipal[GrupoWeb], DimGestionMunicipal[PagoWeb])), ALLSELECTED(DimGestionMunicipal))',PCT,'06 Cumplimiento')
    measure('n cumple referencias','VAR Corte = [Umbral cobro para web] RETURN COUNTROWS(FILTER(FactPredialIntegrado, FactPredialIntegrado[Elegible06] = TRUE() && FactPredialIntegrado[Ejecucion] >= 100 && FactPredialIntegrado[CobroEmisionInicial] >= Corte))',COUNT,'06 Cumplimiento')
    measure('I06 Cumplimiento según web','100 * DIVIDE([n cumple referencias], [n indicador 06])',PCT,'06 Cumplimiento')
    measure('Mediana peso coactivo',med(10),PCT,'10 Coactiva')
    measure('Cobranza por vía millones',
            'VAR B = FILTER(FactPredialIntegrado, FactPredialIntegrado[Elegible10] = TRUE()) RETURN DIVIDE(SWITCH(SELECTEDVALUE(ViaCobro[Via]), "Coactiva", SUMX(B, FactPredialIntegrado[Coactiva]), "Ordinaria", SUMX(B, FactPredialIntegrado[TotalCobranza] - FactPredialIntegrado[Coactiva])), 1000000)',
            '"S/ "#,0.0" M"','10 Coactiva')
    measure('I10 Brecha por área', '''VAR B = FILTER(FactPredialIntegrado, FactPredialIntegrado[Elegible10] = TRUE())
VAR Con = FILTER(B, RELATED(DimGestionMunicipal[GrupoArea]) = "Con área")
VAR Sin = FILTER(B, RELATED(DimGestionMunicipal[GrupoArea]) = "Sin área")
RETURN IF(COUNTROWS(Con) >= [Mínimo por grupo] && COUNTROWS(Sin) >= [Mínimo por grupo], MEDIANX(Con, FactPredialIntegrado[I10]) - MEDIANX(Sin, FactPredialIntegrado[I10]))''',PP,'10 Coactiva')
    # Carga y peso usan ejes desconectados para que el punto de corte no cambie entre barras.
    for i,field,axis in [(11,'Carga','GrupoCarga'),(16,'PesoPersonal','GrupoPeso')]:
        measure(f'Corte {field}',med(i,field),'0.00',f'{i:02} Capacidad')
        measure(f'Cobro por {field}',f'''VAR B = FILTER(FactPredialIntegrado, FactPredialIntegrado[Elegible{i:02}] = TRUE())
VAR Corte = [Corte {field}]
VAR G = SELECTEDVALUE({axis}[Grupo])
VAR S = FILTER(B, IF(G = "Alta", FactPredialIntegrado[{field}] > Corte, FactPredialIntegrado[{field}] <= Corte))
RETURN IF(COUNTROWS(S) >= [Mínimo por grupo], MEDIANX(S, FactPredialIntegrado[CobroEmisionInicial]))''',PCT,f'{i:02} Capacidad')
        measure(f'n por {field}',f'''VAR B = FILTER(FactPredialIntegrado, FactPredialIntegrado[Elegible{i:02}] = TRUE()) VAR C = [Corte {field}]
RETURN COUNTROWS(FILTER(B, IF(SELECTEDVALUE({axis}[Grupo]) = "Alta", FactPredialIntegrado[{field}] > C, FactPredialIntegrado[{field}] <= C)))''',COUNT,f'{i:02} Capacidad')
        measure(f'I{i:02} Brecha {field}',f'VAR A = CALCULATE([Cobro por {field}], {axis}[Grupo] = "Alta") VAR B = CALCULATE([Cobro por {field}], {axis}[Grupo] = "Baja") RETURN IF(NOT ISBLANK(A) && NOT ISBLANK(B), A - B)',PP,f'{i:02} Capacidad')
    measure('Cobro por conectividad','IF([n indicador 12] >= [Mínimo por grupo], '+med(12,'CobroEmisionInicial')+')',PCT,'12 Conectividad')
    measure('I12 Brecha conectividad','VAR A = CALCULATE([Cobro por conectividad], DimGestionMunicipal[GrupoConectividad] = "COMPLETA") VAR B = CALCULATE([Cobro por conectividad], DimGestionMunicipal[GrupoConectividad] = "PARCIAL") RETURN IF(NOT ISBLANK(A) && NOT ISBLANK(B), A - B)',PP,'12 Conectividad')
    # Tramo fijo por fila municipal; el selector solo escoge cuál comparar.
    base13='FILTER(FactPredialIntegrado, FactPredialIntegrado[Elegible13] = TRUE() && IF(SELECTEDVALUE(TramoEjecucion[Tramo], "Por debajo del PIM") = "Por debajo del PIM", FactPredialIntegrado[Ejecucion] < 100, FactPredialIntegrado[Ejecucion] >= 100))'
    measure('n sistema por tramo',f'COUNTROWS({base13})',COUNT,'13 Sistema')
    measure('Cobro por sistema y tramo',f'VAR B = {base13} RETURN IF(COUNTROWS(B) >= [Mínimo por grupo], MEDIANX(B, FactPredialIntegrado[CobroEmisionInicial]))',PCT,'13 Sistema')
    measure('I13 Brecha sistema por tramo','VAR A = CALCULATE([Cobro por sistema y tramo], DimGestionMunicipal[GrupoSistema] = "Con sistema") VAR B = CALCULATE([Cobro por sistema y tramo], DimGestionMunicipal[GrupoSistema] = "Sin sistema") RETURN IF(HASONEVALUE(DimGestionMunicipal[Categoria]) && NOT ISBLANK(A) && NOT ISBLANK(B), A-B)',PP,'13 Sistema')
    measure('Umbral revisión','CALCULATE(CALCULATE('+med(15,'CobroEmisionInicial')+', REMOVEFILTERS(DimGestionMunicipal[GrupoAsistencia], DimGestionMunicipal[AsistenciaTributaria])), ALLSELECTED(DimGestionMunicipal))',PCT,'15 Priorización')
    measure('n municipios a revisar','VAR C = [Umbral revisión] RETURN COUNTROWS(FILTER(FactPredialIntegrado, FactPredialIntegrado[Elegible15] = TRUE() && FactPredialIntegrado[Ejecucion] < 100 && FactPredialIntegrado[CobroEmisionInicial] < C))',COUNT,'15 Priorización')
    measure('n a revisar con solicitud','CALCULATE([n municipios a revisar], DimGestionMunicipal[AsistenciaTributaria] = 1)',COUNT,'15 Priorización')
    measure('I15 Solicitan asistencia','VAR D = CALCULATE([n municipios a revisar], REMOVEFILTERS(DimGestionMunicipal[GrupoAsistencia], DimGestionMunicipal[AsistenciaTributaria])) RETURN 100 * DIVIDE([n a revisar con solicitud], D)',PCT,'15 Priorización')
    measure('Priorizar municipio','VAR C = [Umbral revisión] RETURN IF(HASONEVALUE(DimGestionMunicipal[UBIGEO]) && SELECTEDVALUE(FactPredialIntegrado[Elegible15], FALSE()) = TRUE() && MAX(FactPredialIntegrado[Ejecucion]) < 100 && MAX(FactPredialIntegrado[CobroEmisionInicial]) < C && SELECTEDVALUE(DimGestionMunicipal[AsistenciaTributaria]) = 1, 1)',COUNT,'15 Priorización')
    measure('Señal de revisión','IF(HASONEVALUE(DimGestionMunicipal[UBIGEO]), IF(SELECTEDVALUE(FactPredialIntegrado[RevisarCobroMayorEmision]), "Revisar cobro/emisión", IF(SELECTEDVALUE(DimGestionMunicipal[ConflictoPersonal]), "Revisar personal", "")))','@','Detalle')
    # Medidas por punto: cada burbuja recibe el filtro del UBIGEO de la dimensión.
    for name,field,i,scale in [('Punto PIM','PIM',2,1000000),('Punto emisión','Emision',2,1000000),
                             ('Punto afectos','Afectos',3,1),('Punto caja','Caja',3,1000000),
                             ('Punto ejecución','Ejecucion',6,1),('Punto cobro','CobroEmisionInicial',6,1),
                             ('Punto carga','Carga',11,1),('Punto cobro carga','CobroEmisionInicial',11,1)]:
        measure(name,f'DIVIDE(MAXX(FILTER(FactPredialIntegrado, FactPredialIntegrado[Elegible{i:02}] = TRUE()), FactPredialIntegrado[{field}]), {scale})','#,0.00','Puntos')
    measure('Punto tamaño','IF([n indicador 06] > 0, 1)','0','Puntos')
    measure('Gauge mínimo','0','0','Diseño');measure('Gauge máximo','100','0','Diseño')
    measure('Mensaje cobertura','FORMAT([n básico sin filtro de capacidad], "#,0") & " de " & FORMAT([Universo municipal], "#,0") & " municipalidades con datos básicos"','@','Diseño')
    measure('N sin personal','COUNTROWS(FILTER(DimGestionMunicipal, DimGestionMunicipal[SinPersonal] = TRUE()))',COUNT,'Contexto')
    # Figuras vectoriales propias, calculadas a partir de medidas y sin dependencias externas.
    measure('Anillos comparativos SVG', '''VAR A = [Mediana ejecución PIM] VAR B = [Mediana cobro emisión]
VAR CA = MIN(100, MAX(0, COALESCE(A, 0))) * 3.769911
VAR CB = MIN(100, MAX(0, COALESCE(B, 0))) * 3.769911
VAR S = "<svg xmlns='http://www.w3.org/2000/svg' width='420' height='220' viewBox='0 0 420 220'><rect width='420' height='220' rx='18' fill='white'/><g fill='none' stroke-width='13'><circle cx='110' cy='95' r='60' stroke='#EAF0F6'/><circle cx='310' cy='95' r='60' stroke='#EAF0F6'/><circle cx='110' cy='95' r='60' stroke='#4E75D9' stroke-linecap='round' transform='rotate(-90 110 95)' stroke-dasharray='" & FORMAT(CA,"0.000","en-US") & " 377'/><circle cx='310' cy='95' r='60' stroke='#00A79D' stroke-linecap='round' transform='rotate(-90 310 95)' stroke-dasharray='" & FORMAT(CB,"0.000","en-US") & " 377'/></g><g font-family='Segoe UI' text-anchor='middle' fill='#20334D'><text x='110' y='103' font-size='26' font-weight='600'>" & IF(ISBLANK(A),"S/D",FORMAT(A,"0.0")) & "%</text><text x='310' y='103' font-size='26' font-weight='600'>" & IF(ISBLANK(B),"S/D",FORMAT(B,"0.0")) & "%</text><text x='110' y='180' font-size='14'>Ejecución del PIM</text><text x='310' y='180' font-size='14'>Cobro / emisión inicial</text><text x='210' y='210' font-size='10' fill='#65778C'>Medianas · arcos hasta 100 %; cifras sin recortar</text></g></svg>"
RETURN "data:image/svg+xml;utf8," & SUBSTITUTE(S,"#","%23")''','@','Figuras','Anillos de comparación de medianas. Los arcos se limitan a 100%; las cifras conservan su valor.', 'ImageUrl')
    measure('Mosaico cobertura SVG', '''VAR P = COALESCE([I14 Cobertura utilizable],0)
VAR Tiles = CONCATENATEX(GENERATESERIES(0,99), VAR K=[Value] VAR X=16+MOD(K,10)*20 VAR Y=12+INT(K/10)*20 RETURN "<rect x='" & X & "' y='" & Y & "' width='15' height='15' rx='4' fill='" & IF(K<INT(P),"#00A79D","#E7EDF4") & "'/>", "")
VAR S="<svg xmlns='http://www.w3.org/2000/svg' width='240' height='252' viewBox='0 0 240 252'><rect width='240' height='252' fill='white'/>" & Tiles & "<text x='116' y='238' text-anchor='middle' font-family='Segoe UI' font-size='22' font-weight='600' fill='#142B49'>" & IF(ISBLANK([I14 Cobertura utilizable]),"S/D",FORMAT([I14 Cobertura utilizable],"0.0") & "%") & "</text></svg>"
RETURN "data:image/svg+xml;utf8," & SUBSTITUTE(S,"#","%23")''','@','Figuras','Cada cuadro completo representa aproximadamente un punto porcentual; la cifra inferior muestra la cobertura calculada.', 'ImageUrl')

    measure('Comparación web SVG', '''VAR A = CALCULATE([I06 Cumplimiento según web], DimGestionMunicipal[GrupoWeb] = "Sin pago web")
VAR B = CALCULATE([I06 Cumplimiento según web], DimGestionMunicipal[GrupoWeb] = "Con pago web")
VAR NA = COALESCE(CALCULATE([n indicador 06], DimGestionMunicipal[GrupoWeb] = "Sin pago web"),0)
VAR NB = COALESCE(CALCULATE([n indicador 06], DimGestionMunicipal[GrupoWeb] = "Con pago web"),0)
VAR Filas = CONCATENATEX(GENERATESERIES(0,1), VAR K=[Value] VAR V=IF(K=0,A,B) VAR N=IF(K=0,NA,NB) VAR Y=IF(K=0,72,172) VAR W=MIN(100,MAX(0,COALESCE(V,0)))*3.6 RETURN
"<text x='20' y='" & (Y-16) & "' font-size='16' font-weight='600'>" & IF(K=0,"Sin pago web","Con pago web") & "</text><text x='380' y='" & (Y-16) & "' text-anchor='end' font-size='20' font-weight='700'>" & IF(ISBLANK(V),"S/D",FORMAT(V,"0.0") & "%") & "</text><rect x='20' y='" & Y & "' width='360' height='14' rx='7' fill='#EAF0F6'/><rect x='20' y='" & Y & "' width='" & FORMAT(W,"0.00","en-US") & "' height='14' rx='7' fill='" & IF(K=0,"#4E75D9","#00A79D") & "'/><text x='20' y='" & (Y+40) & "' font-size='12' fill='#65778C'>n = " & FORMAT(N,"#,0") & " municipalidades válidas</text>","")
VAR S="<svg xmlns='http://www.w3.org/2000/svg' width='400' height='250' viewBox='0 0 400 250'><rect width='400' height='250' rx='16' fill='white'/><g font-family='Segoe UI' fill='#20334D'>" & Filas & "<text x='20' y='242' font-size='11' fill='#65778C'>Cumplen ejecución y referencia de cobro</text></g></svg>"
RETURN "data:image/svg+xml;utf8," & SUBSTITUTE(S,"#","%23")''','@','Figuras','Comparación del porcentaje que cumple ambas referencias, por disponibilidad de pago web. No implica causalidad.','ImageUrl')
    # Comparaciones dentro de terciles de recaudación. Los empates no se dividen.
    index={m['name']:m for m in MEASURES}
    def put(name,expr):index[name]['expression']=expr
    for i,removed in [(10,'DimGestionMunicipal[GrupoArea], DimGestionMunicipal[AreaCoactiva]'),(11,''),(12,'DimGestionMunicipal[GrupoConectividad]')]:
        for pct,label in [('1/3','inferior'),('2/3','superior')]:
            expr=f'PERCENTILEX.INC(FILTER(FactPredialIntegrado, FactPredialIntegrado[Elegible{i:02}] = TRUE() && FactPredialIntegrado[Caja] > 0), FactPredialIntegrado[Caja], {pct})'
            if removed:expr=f'CALCULATE({expr}, REMOVEFILTERS({removed}))'
            expr=f'CALCULATE({expr}, ALLSELECTED(DimGestionMunicipal))'
            measure(f'Corte recaudación {i} {label}',expr,SOL,'Tramos')
    def cohort(i):
        return f'''VAR Lo = [Corte recaudación {i} inferior] VAR Hi = [Corte recaudación {i} superior]
VAR Nivel = SELECTEDVALUE(TramoRecaudacion[Nivel], "Todos")
VAR B = FILTER(FactPredialIntegrado, FactPredialIntegrado[Elegible{i:02}] = TRUE() && SWITCH(Nivel, "Baja", FactPredialIntegrado[Caja] <= Lo, "Media", FactPredialIntegrado[Caja] > Lo && FactPredialIntegrado[Caja] <= Hi, "Alta", FactPredialIntegrado[Caja] > Hi, TRUE()))'''
    for i in [10,11,12]:put(f'n indicador {i:02}',cohort(i)+' RETURN COUNTROWS(B)')
    put('Mediana peso coactivo',cohort(10)+' RETURN MEDIANX(B, FactPredialIntegrado[I10])')
    put('Cobranza por vía millones',cohort(10)+' RETURN DIVIDE(SWITCH(SELECTEDVALUE(ViaCobro[Via]), "Coactiva", SUMX(B, FactPredialIntegrado[Coactiva]), "Ordinaria", SUMX(B, FactPredialIntegrado[TotalCobranza] - FactPredialIntegrado[Coactiva])), 1000000)')
    put('I10 Brecha por área',cohort(10)+'''
VAR Con = FILTER(B, RELATED(DimGestionMunicipal[GrupoArea]) = "Con área")
VAR Sin = FILTER(B, RELATED(DimGestionMunicipal[GrupoArea]) = "Sin área")
RETURN IF(COUNTROWS(Con) >= [Mínimo por grupo] && COUNTROWS(Sin) >= [Mínimo por grupo], MEDIANX(Con, FactPredialIntegrado[I10]) - MEDIANX(Sin, FactPredialIntegrado[I10]))''')
    put('Corte Carga',cohort(11)+' RETURN MEDIANX(B, FactPredialIntegrado[Carga])')
    for i,field,axis in [(11,'Carga','GrupoCarga'),(16,'PesoPersonal','GrupoPeso')]:
        prefix=cohort(11) if i==11 else 'VAR B = FILTER(FactPredialIntegrado, FactPredialIntegrado[Elegible16] = TRUE())'
        subset=f'''VAR Corte = [Corte {field}] VAR G = SELECTEDVALUE({axis}[Grupo])
VAR S = FILTER(B, IF(G = "Alta", FactPredialIntegrado[{field}] > Corte, FactPredialIntegrado[{field}] <= Corte))'''
        put(f'Cobro por {field}',prefix+'\n'+subset+' RETURN MEDIANX(S, FactPredialIntegrado[CobroEmisionInicial])')
        put(f'n por {field}',prefix+'\n'+subset+' RETURN COUNTROWS(S)')
        put(f'I{i:02} Brecha {field}',f'''VAR A = CALCULATE([Cobro por {field}], {axis}[Grupo] = "Alta")
VAR B = CALCULATE([Cobro por {field}], {axis}[Grupo] = "Baja")
VAR NA = CALCULATE([n por {field}], {axis}[Grupo] = "Alta")
VAR NB = CALCULATE([n por {field}], {axis}[Grupo] = "Baja")
RETURN IF(NA >= [Mínimo por grupo] && NB >= [Mínimo por grupo] && NOT ISBLANK(A) && NOT ISBLANK(B), A-B)''')
    put('Cobro por conectividad',cohort(12)+' RETURN MEDIANX(B, FactPredialIntegrado[CobroEmisionInicial])')
    put('I12 Brecha conectividad','''VAR A = CALCULATE([Cobro por conectividad], DimGestionMunicipal[GrupoConectividad] = "COMPLETA")
VAR B = CALCULATE([Cobro por conectividad], DimGestionMunicipal[GrupoConectividad] = "PARCIAL")
VAR NA = CALCULATE([n indicador 12], DimGestionMunicipal[GrupoConectividad] = "COMPLETA")
VAR NB = CALCULATE([n indicador 12], DimGestionMunicipal[GrupoConectividad] = "PARCIAL")
RETURN IF(NA >= [Mínimo por grupo] && NB >= [Mínimo por grupo] && NOT ISBLANK(A) && NOT ISBLANK(B), A-B)''')
    for name in ['Punto carga','Punto cobro carga']:
        field='Carga' if name=='Punto carga' else 'CobroEmisionInicial'
        put(name,cohort(11)+f' RETURN MAXX(B, FactPredialIntegrado[{field}])')
    index['Anillos comparativos SVG']['expression']=index['Anillos comparativos SVG']['expression'].replace(
        "<text x='210' y='210' font-size='10' fill='#65778C'>Medianas · arcos hasta 100 %; cifras sin recortar</text>",
        "<text x='210' y='199' font-size='9' fill='#65778C'>Arcos hasta 100 %; cifras sin recortar</text><text x='210' y='215' font-size='9' fill='#65778C'>I01 es la mediana de brechas por municipio</text>")
    put('Cobro por sistema y tramo',f'VAR B = {base13} RETURN MEDIANX(B, FactPredialIntegrado[CobroEmisionInicial])')
    put('I13 Brecha sistema por tramo','''VAR A = CALCULATE([Cobro por sistema y tramo], DimGestionMunicipal[GrupoSistema] = "Con sistema")
VAR B = CALCULATE([Cobro por sistema y tramo], DimGestionMunicipal[GrupoSistema] = "Sin sistema")
VAR NA = CALCULATE([n sistema por tramo], DimGestionMunicipal[GrupoSistema] = "Con sistema")
VAR NB = CALCULATE([n sistema por tramo], DimGestionMunicipal[GrupoSistema] = "Sin sistema")
RETURN IF(HASONEVALUE(DimGestionMunicipal[Categoria]) && NA >= [Mínimo por grupo] && NB >= [Mínimo por grupo] && NOT ISBLANK(A) && NOT ISBLANK(B), A-B)''')


def build_model():
    from modelo_multianual import construir_modelo
    return construir_modelo(globals())


# %% PBIR: composición común, consultas y formatos nativos
def lit(value):
    if isinstance(value,bool):v=str(value).lower()
    elif isinstance(value,(int,float)):v=str(value)+'D'
    else:v="'"+str(value).replace("'","''")+"'"
    return {'expr':{'Literal':{'Value':v}}}


def color(c):return {'solid':{'color':lit(c)}}


def props(**kwargs):return [{'properties':kwargs}]


def projection(table_name, field, kind='Column'):
    return {'field':{kind:{'Expression':{'SourceRef':{'Entity':table_name}},'Property':field}},
            'queryRef':table_name+'.'+field,'nativeQueryRef':field,**({'active':True} if kind=='Column' else {})}


def C(name,table='DimGestionMunicipal'):return projection(table,name)
def M(name):return projection('FactPredialIntegrado',name,'Measure')


PAGES=[]
CURRENT=None
Z=0


def visual(vtype,x,y,w,h,title=None,query=None,objects=None,bg='#FFFFFF',titlecolor=INK):
    global Z
    Z+=1
    name=uid(CURRENT['name']+'/'+str(Z)).replace('-','')[:20]
    vco={'background':props(show=lit(True),color=color(bg),transparency=lit(0)),
         'border':props(show=lit(True),color=color(BORDER),radius=lit(12)),
         'visualHeader':props(show=lit(False)),
         'padding':props(top=lit(10),bottom=lit(10),left=lit(12),right=lit(12))}
    if title:vco['title']=props(show=lit(True),text=lit(title),fontSize=lit(12),fontColor=color(titlecolor),alignment=lit('left'))
    v={'visualType':vtype,'visualContainerObjects':vco,'drillFilterOtherVisuals':True}
    if query:v['query']={'queryState':{role:{'projections':fields} for role,fields in query.items()}}
    if objects:v['objects']=objects
    doc={'$schema':'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json',
         'name':name,'position':{'x':x,'y':y,'z':Z,'height':h,'width':w,'tabOrder':Z},'visual':v}
    CURRENT['visuals'].append(doc)
    return doc


def text(s,x,y,w,h,size=12,fg=INK,bg=BG,bold=False):
    v=visual('textbox',x,y,w,h,objects={'general':props(paragraphs=[{'textRuns':[{'value':s,'textStyle':{'fontFamily':'Segoe UI','fontSize':str(size)+'pt','color':fg,'fontWeight':'bold' if bold else 'normal'}}]}])},bg=bg)
    v['visual']['visualContainerObjects']['border']=props(show=lit(False))
    v['visual']['visualContainerObjects']['padding']=props(top=lit(0),bottom=lit(0),left=lit(0),right=lit(0))
    return v


def card(name,title,x,y,w=266,h=102,accent=TEAL):
    v=visual('card',x,y,w,h,title,{'Values':[M(name)]},{'labels':props(color=color(INK),fontSize=lit(27),labelDisplayUnits=lit(1),precision=lit(1)),
                                                         'categoryLabels':props(show=lit(False))})
    v['visual']['visualContainerObjects']['border']=props(show=lit(True),color=color(accent),radius=lit(12))
    return v


def label_measure(name,x,y,w,h,size=10,fg=MUTED,bg=BG):
    v=visual('card',x,y,w,h,query={'Values':[M(name)]},objects={
        'labels':props(color=color(fg),fontSize=lit(size),labelDisplayUnits=lit(1),precision=lit(0)),
        'categoryLabels':props(show=lit(False))},bg=bg)
    v['visual']['visualContainerObjects']['border']=props(show=lit(False))
    v['visual']['visualContainerObjects']['padding']=props(top=lit(0),bottom=lit(0),left=lit(0),right=lit(0))
    return v


def slicer(field,title,x,y,w=190,h=76,table='DimGestionMunicipal',selected=None):
    objects={'data':props(mode=lit('Dropdown')),'selection':props(singleSelect=lit(bool(selected)),selectAllCheckboxEnabled=lit(not bool(selected))),
             'items':props(fontColor=color(INK),textSize=lit(11)),'header':props(show=lit(False))}
    if selected:
        selected_literal=str(selected)+'L' if isinstance(selected,int) else "'"+selected+"'"
        objects['general']=props(filter={'filter':{'Version':2,'From':[{'Name':'a','Entity':table,'Type':0}],
                    'Where':[{'Condition':{'In':{'Expressions':[{'Column':{'Expression':{'SourceRef':{'Source':'a'}},'Property':field}}],
                                               'Values':[[{'Literal':{'Value':selected_literal}}]]}}}]}})
    return visual('slicer',x,y,w,h,title,{'Values':[C(field,table)]},objects)


def chart(vtype,title,x,y,w,h,query,legend=False):
    # Comparaciones de dos o tres grupos: barras horizontales con cifras legibles.
    compact_groups={'GrupoArea','GrupoConectividad','Grupo','CanalesPago'}
    if vtype=='clusteredColumnChart' and query.get('Category') and query['Category'][0]['field']['Column']['Property'] in compact_groups:
        vtype='clusteredBarChart'
    labels={'Punto PIM':'PIM predial (S/ M)','Punto emisión':'Emisión inicial (S/ M)',
            'Punto afectos':'Contribuyentes afectos','Punto caja':'Recaudado (S/ M)',
            'Punto ejecución':'Ejecución del PIM (%)','Punto cobro':'Cobro / emisión (%)',
            'Punto carga':'Afectos por trabajador','Punto cobro carga':'Cobro / emisión (%)',
            'GrupoWeb':'Pago por web','GrupoArea':'Área coactiva','Categoria':'Categoría',
            'GrupoConectividad':'Conectividad','I03 Recaudado por afecto':'I03 · recaudado por afecto',
            'I04 PIM por afecto':'I04 · PIM por afecto'}
    for fields in query.values():
        for p in fields:
            p['displayName']=labels.get(p['nativeQueryRef'],p['nativeQueryRef'])
    objects={'categoryAxis':props(fontSize=lit(10),labelColor=color(MUTED)),
             'valueAxis':props(fontSize=lit(10),labelColor=color(MUTED),labelDisplayUnits=lit(1),gridlineColor=color('#E9EFF5')),
             'legend':props(show=lit(legend),position=lit('Top'),fontSize=lit(10)),
             'labels':props(show=lit(False)), 'dataPoint':props(defaultColor=color(TEAL)),
             'plotArea':props(transparency=lit(100))}
    if vtype=='scatterChart':
        objects['categoryAxis']=props(showAxisTitle=lit(True),fontSize=lit(11))
        objects['valueAxis']=props(showAxisTitle=lit(True),fontSize=lit(11))
        objects['bubbles']=props(bubbleSize=lit(22))
    else:
        objects['labels']=props(show=lit(True),fontSize=lit(11),color=color(INK),labelPrecision=lit(1),labelDisplayUnits=lit(1))
        objects['categoryAxis'][0]['properties']['showAxisTitle']=lit(False)
        objects['valueAxis'][0]['properties']['showAxisTitle']=lit(False)
    if vtype=='donutChart':
        objects['slices']=props(innerRadiusRatio=lit(72))
        objects['labels']=props(show=lit(True),fontSize=lit(11),labelStyle=lit('Category, data value'))
    if 'Series' in query or vtype=='donutChart':
        objects.pop('dataPoint',None)
    elif len(query.get('Y',[]))>1:
        objects['dataPoint']=[{'properties':{'fill':color([TEAL,BLUE,CORAL,GOLD][i%4])},'selector':{'metadata':field['queryRef']}} for i,field in enumerate(query['Y'])]
    return visual(vtype,x,y,w,h,title,query,objects)


def detail(title,x,y,w,h,measures,columns=None,filter_measure=None):
    fields=columns or [C('Distrito')]
    if not any(p['field']['Column']['Property']=='UBIGEO' for p in fields):fields=[C('UBIGEO')]+fields
    result=visual('tableEx',x,y,w,h,title,{'Values':fields+[M(m) for m in measures]},
                  {'columnHeaders':props(fontColor=color('#FFFFFF'),backColor=color(NAVY),fontSize=lit(10),autoSizeColumnWidth=lit(False),wordWrap=lit(True)),
                   'values':props(fontColorPrimary=color(INK),fontColorSecondary=color(INK),fontSize=lit(11),backColorPrimary=color('#FFFFFF'),backColorSecondary=color('#F0F5F9'),wordWrap=lit(False)),
                   'grid':props(gridVertical=lit(False),gridHorizontal=lit(True),gridHorizontalColor=color('#E1E8F0'),rowPadding=lit(7)),
                   'total':props(totals=lit(False))})
    result['visual']['visualContainerObjects']['stylePreset']=props(name=lit('None'))
    short={'I03 Recaudado por afecto':'I03 · S/ por afecto','I04 PIM por afecto':'I04 · PIM por afecto',
           'n indicador 03':'Municipios válidos','Mediana ejecución PIM':'Ejecución PIM (%)',
           'Mediana cobro emisión':'Cobro / emisión (%)','I02 PIM sobre emisión':'PIM / emisión (%)',
           'I05 Diferencia relativa entre fuentes':'Diferencia fuentes (%)','Recaudado millones':'SIAF (S/ M)',
           'I08 Saldo sobre caja':'Saldo / caja (veces)','I09 Recuperación anterior por caja':'Recuperación (%)',
           'Mediana peso coactivo':'Coactiva (%)','Saldo millones':'Saldo (S/ M)',
           'Distrito':'Municipalidad','Categoria':'Categoría','Municipalidad':'Municipalidad'}
    for p in result['visual']['query']['queryState']['Values']['projections']:
        p.pop('active',None)
        p['displayName']=short.get(p['nativeQueryRef'],p['nativeQueryRef'])
    projections=result['visual']['query']['queryState']['Values']['projections']
    budget=w-48
    fixed={'UBIGEO':70,'Distrito':180 if w>800 else 145,'Categoria':155}
    widths=[]
    for p in projections:
        prop=next(iter(p['field'].values()))['Property'];widths.append(fixed.get(prop))
    remaining=budget-sum(x or 0 for x in widths)
    share=remaining/max(1,sum(x is None for x in widths))
    result['visual']['objects']['columnWidth']=[{'properties':{'value':lit(width or share)},'selector':{'metadata':p['queryRef']}} for p,width in zip(projections,widths)]
    valid_measure=filter_measure or measures[0]
    result['filterConfig']={'filters':[{'name':uid(CURRENT['name']+'/'+title+'/validos'),
        'field':M(valid_measure)['field'],'type':'Advanced','filter':{
            'Version':2,'From':[{'Name':'m','Entity':'FactPredialIntegrado','Type':0}],
            'Where':[{'Condition':{'Not':{'Expression':{'Comparison':{
                'ComparisonKind':0,'Left':{'Measure':{'Expression':{'SourceRef':{'Source':'m'}},'Property':valid_measure}},
                'Right':{'Literal':{'Value':'null'}}}}}}}]}}]}
    result['visual']['query']['sortDefinition']={'sort':[{'field':M(measures[0])['field'],'direction':'Descending'}]}
    return result


def svg(name,title,x,y,w,h):
    ratio={'Anillos comparativos SVG':420/220,'Mosaico cobertura SVG':240/252,'Comparación web SVG':400/250,
           'Carga comparada SVG':440/270,'Conectividad comparada SVG':440/270,'Peso personal comparado SVG':440/270}[name]
    image_h=min(h-70,(w-44)/ratio)
    image_w=image_h*ratio
    result=visual('tableEx',x,y,w,h,title,{'Values':[M(name)]},{
        'columnHeaders':props(fontColor=color('#FFFFFF'),backColor=color('#FFFFFF'),fontSize=lit(1),autoSizeColumnWidth=lit(False),wordWrap=lit(False)),
        'columnWidth':[{'properties':{'value':lit(w-34)},'selector':{'metadata':M(name)['queryRef']}}],
        'values':props(backColorPrimary=color('#FFFFFF'),backColorSecondary=color('#FFFFFF'),fontSize=lit(1)),
        'grid':props(imageHeight=lit(image_h),imageWidth=lit(image_w),gridVertical=lit(False),gridHorizontal=lit(False),rowPadding=lit(0)),
        'total':props(totals=lit(False))})
    result['visual']['visualContainerObjects']['stylePreset']=props(name=lit('None'))
    return result


def begin(number,title,question,n):
    global CURRENT,Z
    Z=0;CURRENT={'name':f'{number:02}_predial','title':title,'visuals':[]};PAGES.append(CURRENT)
    text('PREDIAL  /  PERÚ',22,8,225,46,14,'#FFFFFF',NAVY,True)
    text(f'0{number}   {title}',250,5,1010,48,21,'#FFFFFF',NAVY,True)
    label_measure('Año seleccionado',1310,5,112,48,21,'#65DED1',NAVY)
    text(question,250,62,1150,32,12,MUTED)
    text('EXPLORA EL ÁMBITO',20,76,200,30,10,MUTED,BG,True)
    common=[('Departamento','Departamento'),('Provincia','Provincia'),('Municipalidad','Municipalidad'),('Categoria','Categoría (referencia)')]
    if number>=3:common.append(('TipoMunicipalNombre','Tipo municipal'))
    for i,(field,label) in enumerate(common):
        slicer(field,label,20,112+i*(80 if number>=3 else 93),190,68 if number>=3 else 78)
    years=list(range(2022,2027)) if number>=3 else list(range(2017,2027))
    yr=slicer('Ano','Año de análisis',20,512 if number>=3 else 484,190,68 if number>=3 else 78,table='DimAno',selected=2022)
    yr['filterConfig']={'filters':[{'name':'anos_disponibles','field':C('Ano','DimAno')['field'],'type':'Categorical',
        'filter':{'Version':2,'From':[{'Name':'a','Entity':'DimAno','Type':0}],
            'Where':[{'Condition':{'In':{'Expressions':[{'Column':{'Expression':{'SourceRef':{'Source':'a'}},'Property':'Ano'}}],
                                       'Values':[[{'Literal':{'Value':str(year)+'L'}}] for year in years]}}}]}}]}
    extra=number in [4,5]
    if extra:slicer('Nivel','Recaudación · '+('I10' if number==4 else 'I11 e I12'),20,592,190,68,table='TramoRecaudacion',selected='Todos')
    text('CLAVE DE LECTURA',20,680 if extra else 600,195,30,10,TEAL,BG,True)
    notes={1:'Presupuesto y emisión son referencias diferentes.\n\nUna ejecución alta puede coincidir con menor cobro.',
           2:'La base importa.\n\nComparamos importes por contribuyente, no solo totales.',
           3:'Comparamos perfiles de gestión.\n\nLas diferencias observadas no prueban causalidad.',
           4:'El saldo es una foto de la deuda.\n\nNo se suma como si fuera un flujo anual.',
           5:'La carga relaciona contribuyentes y personal.\n\nCada comparación informa su cobertura.',
           6:'Primero revisamos cobertura; luego priorizamos.\n\nLa lista orienta el seguimiento municipal.'}
    text(notes[number],20,718 if extra else 638,190,112 if extra else 155,11,MUTED)
    label_measure('Nota de periodo',250,960,1140,30,10)
    if number==1:label_measure('Cobertura I01 e I02',1050,65,340,30,10)


def build_pages():
    global CURRENT
    begin(1,'Presupuesto y recaudación','¿Alcanzar el presupuesto coincide con cobrar la emisión inicial?',1)
    for x,m,t,a in [(250,'I01 Brecha ejecución y cobro','I01 · brecha mediana',CORAL),(539,'I02 PIM sobre emisión','I02 · PIM / emisión inicial',BLUE),(828,'PIM millones','PIM predial · reportado',GOLD),(1117,'Recaudado millones','Recaudado SIAF · al corte',TEAL)]:card(m,t,x,112,273,104,a)
    svg('Anillos comparativos SVG','Dos referencias para leer la brecha',250,238,475,268)
    chart('scatterChart','I02 · PIM y emisión inicial · S/ millones',745,238,645,268,{'Category':[C('UBIGEO')],'Series':[C('Categoria')],'X':[M('Punto PIM')],'Y':[M('Punto emisión')],'Tooltips':[C('Distrito'),M('I02 PIM sobre emisión')]},True)
    chart('clusteredBarChart','I01 · brecha por categoría, en pp',250,526,475,285,{'Category':[C('Categoria')],'Y':[M('I01 Brecha ejecución y cobro')]})
    detail('Del presupuesto a la emisión · detalle municipal',745,526,645,285,['I02 PIM sobre emisión','Mediana ejecución PIM','Mediana cobro emisión'])
    begin(2,'Base tributaria','¿Cuánto se recauda y presupuesta por contribuyente afecto?',3)
    for x,m,t,a in [(250,'I03 Recaudado por afecto','I03 · recaudado por afecto',TEAL),(539,'I04 PIM por afecto','I04 · PIM por afecto',BLUE),(828,'Afectos reportados','Contribuyentes · reportados',GOLD),(1117,'Cobertura visible 03','I03 · válidos / universo del ámbito',CORAL)]:card(m,t,x,112,273,104,a)
    chart('scatterChart','Constelación municipal · afectos y recaudación',250,238,650,320,{'Category':[C('UBIGEO')],'Series':[C('Categoria')],'X':[M('Punto afectos')],'Y':[M('Punto caja')],'Tooltips':[C('Distrito'),M('I03 Recaudado por afecto')]},True)
    chart('clusteredColumnChart','Recaudado y PIM por afecto · S/',920,238,470,320,{'Category':[C('Categoria')],'Y':[M('I03 Recaudado por afecto'),M('I04 PIM por afecto')]},True)
    detail('Detalle municipal · medianas en soles por contribuyente',250,578,1140,253,['I03 Recaudado por afecto','I04 PIM por afecto'],[C('Distrito'),C('Categoria')])
    begin(3,'Eficiencia de cobranza','¿Qué resultados coinciden con los medios de pago disponibles?',6)
    for x,m,t,a in [(250,'I06 Cumplimiento según web','I06 · cumple ambas referencias',TEAL),(539,'I05 Diferencia relativa entre fuentes','I05 · diferencia entre fuentes',CORAL),(828,'I07 Ordinaria por caja','I07 · ordinaria / caja',BLUE),(1117,'Cobertura visible 06','I06 · válidos / universo del ámbito',GOLD)]:card(m,t,x,112,273,104,a)
    chart('clusteredBarChart','Municipios por cobro / emisión · población válida I06',250,238,650,320,{'Category':[C('Nivel','NivelCobro')],'Y':[M('Municipios por nivel 06')]})
    svg('Comparación web SVG','I06 · dos perfiles de cumplimiento',920,238,470,320)
    chart('clusteredColumnChart','I07 · cobranza ordinaria relativa, por canales',250,578,470,233,{'Category':[C('CanalesPago')],'Y':[M('I07 Ordinaria por caja')],'Tooltips':[M('n indicador 07')]})
    detail('I05 · diferencias para revisar, no errores confirmados',740,578,650,233,['I05 Diferencia relativa entre fuentes','Recaudado millones'])
    begin(4,'Deuda y cobranza coactiva','¿Qué saldo queda frente a la caja al corte y cómo se recupera la deuda?',8)
    for x,m,t,a in [(250,'Saldo disponible tarjeta','I08 · saldo / caja al corte',CORAL),(539,'I09 Recuperación anterior por caja','I09 · recuperación relativa',TEAL),(828,'I10 Brecha por área','I10 · con área menos sin área',BLUE),(1117,'Cobertura visible 08','I08 · válidos / universo del ámbito',GOLD)]:
        v=card(m,t,x,112,273,104,a)
        if m=='Saldo disponible tarjeta':v['visual']['objects']['labels'][0]['properties']['fontSize']=lit(21)
    chart('donutChart','Composición de la cobranza · S/ millones',250,238,375,300,{'Category':[C('Via','ViaCobro')],'Y':[M('Cobranza por vía millones')]},True)
    chart('clusteredColumnChart','I09 · recuperación y tipo de área coactiva',645,238,350,300,{'Category':[C('GrupoArea')],'Y':[M('I09 Recuperación anterior por caja')]})
    chart('clusteredColumnChart','I10 · peso de la cobranza coactiva',1015,238,375,300,{'Category':[C('GrupoArea')],'Y':[M('Mediana peso coactivo')],'Tooltips':[M('n indicador 10')]})
    detail('Cartera municipal · saldos y recuperación según datos disponibles',250,558,1140,253,['I08 Saldo sobre caja','I09 Recuperación anterior por caja','Mediana peso coactivo','Saldo millones'],filter_measure='Hay datos de cartera')
    begin(5,'Capacidad tributaria','¿Cómo varía la cobranza según carga, peso del personal y conectividad?',11)
    for x,m,t,a in [(250,'I11 Brecha Carga','I11 · carga alta menos baja',CORAL),(539,'I12 Brecha conectividad','I12 · completa menos parcial',TEAL),(828,'I16 Brecha PesoPersonal','I16 · peso alto menos bajo',BLUE),(1117,'Cobertura visible 11','I11 · válidos / universo del ámbito',GOLD)]:card(m,t,x,112,273,104,a)
    chart('clusteredBarChart','Municipios por cobro / emisión · población válida I11',250,238,1140,280,{'Category':[C('Nivel','NivelCobro')],'Y':[M('Municipios por nivel 11')]})
    svg('Carga comparada SVG','I11 · distancia entre niveles de carga',250,538,369,293)
    svg('Conectividad comparada SVG','I12 · dos perfiles de conectividad',635,538,369,293)
    svg('Peso personal comparado SVG','I16 · brecha por peso del personal',1020,538,370,293)
    begin(6,'Capacidad y resultados','¿Qué municipalidades requieren seguimiento y solicitan asistencia?',15)
    for x,m,t,a in [(250,'I15 Solicitan asistencia','I15 · a revisar y solicita apoyo',TEAL),(539,'I14 Cobertura utilizable','I14 · cobertura del diagnóstico',BLUE),(828,'n municipios a revisar','Municipalidades · a revisar',CORAL),(1117,'n a revisar con solicitud','Municipalidades · con solicitud',GOLD)]:card(m,t,x,112,273,104,a)
    svg('Mosaico cobertura SVG','Cobertura · cada cuadro ≈ 1 pp',250,238,320,300)
    chart('clusteredColumnChart','I13 · cobro por sistema dentro de cada categoría',590,238,800,300,{'Category':[C('Categoria')],'Series':[C('GrupoSistema')],'Y':[M('Cobro por sistema y tramo')],'Tooltips':[M('n sistema por tramo'),M('I13 Brecha sistema por tramo')]},True)
    slicer('Tramo','Tramo de ejecución para I13',250,558,320,76,table='TramoEjecucion',selected='Por debajo del PIM')
    text('Brechas: al menos 10 por grupo.\nLos grupos con menos respaldo\nse mantienen en los conteos.\n\nEl mosaico indica disponibilidad,\nno desempeño municipal.',250,654,320,157,11,MUTED)
    priority=detail('Municipios con señal de revisión y solicitud de asistencia',590,558,800,253,['Mediana ejecución PIM','Mediana cobro emisión'],[C('Distrito')])
    priority['filterConfig']={'filters':[{'name':'solo_priorizados','field':M('Priorizar municipio')['field'],'type':'Advanced',
        'filter':{'Version':2,'From':[{'Name':'m','Entity':'FactPredialIntegrado','Type':0}],
            'Where':[{'Condition':{'Comparison':{'ComparisonKind':0,
                'Left':{'Measure':{'Expression':{'SourceRef':{'Source':'m'}},'Property':'Priorizar municipio'}},
                'Right':{'Literal':{'Value':'1L'}}}}}]}}]}
    priority['visual']['query']['sortDefinition']={'sort':[{'field':M('Mediana cobro emisión')['field'],'direction':'Ascending'}]}
    # Cada página usa los mismos filtros comunes y un lienzo 16:10 con espacio de lectura.
    from lectura_exposicion import agregar_panel
    for page in PAGES:
        CURRENT=page
        agregar_panel(globals(),int(page['name'][:2]))
        folder=REPORT/'definition/pages'/page['name']
        page_doc={'$schema':'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json',
                  'name':page['name'],'displayName':page['title'],'displayOption':'FitToPage','height':1000,'width':1440,
                  'objects':{'background':props(color=color(BG),transparency=lit(0)),'outspace':props(color=color(BG))}}
        # Una franja de cabecera continua sin imágenes ni recursos remotos.
        header=page['visuals'][0]
        # El fondo oscuro lo aporta un textbox ancho, situado detrás del resto.
        backdrop=json.loads(json.dumps(header));backdrop['name']=uid(page['name']+'/header').replace('-','')[:20]
        backdrop['position'].update(x=0,y=0,width=1440,height=56,z=0,tabOrder=0)
        backdrop['visual']['objects']['general'][0]['properties']['paragraphs'][0]['textRuns'][0]['value']=''
        page['visuals'].insert(0,backdrop)
        save(folder/'page.json',page_doc)
        for v in page['visuals']:save(folder/'visuals'/v['name']/'visual.json',v)
        expected={v['name'] for v in page['visuals']}
        for previous in (folder/'visuals').glob('*/visual.json'):
            if previous.parent.name not in expected:
                assert OUT.resolve() in previous.resolve().parents
                previous.unlink();previous.parent.rmdir()
    save(REPORT/'definition/pages/pages.json',{'$schema':'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json',
                                            'pageOrder':[p['name'] for p in PAGES],'activePageName':PAGES[0]['name']})


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    assert not (MODEL/'.pbi').exists(), 'No regenerar encima de una sesión Desktop guardada sin revisar diferencias.'
    model=build_model();build_pages()
    save(OUT/'Predial2022.pbip',{'version':'1.0','artifacts':[{'report':{'path':'Predial2022.Report'}}],'settings':{'enableAutoRecovery':True}})
    save(REPORT/'definition.pbir',{'version':'4.0','datasetReference':{'byPath':{'path':'../Predial2022.SemanticModel'}}})
    save(REPORT/'definition/version.json',{
        '$schema':'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json',
        'version':'2.0.0'})
    theme_name='TemaPredial2022.json'
    save(REPORT/'StaticResources/RegisteredResources'/theme_name,{
        'name':'Predial · Atlántico','dataColors':[TEAL,BLUE,CORAL,GOLD,'#8C77C7','#55BCD5','#90C7B5'],
        'background':BG,'foreground':INK,'tableAccent':TEAL,
        'textClasses':{'title':{'fontFace':'Segoe UI Semibold','fontSize':13,'color':INK},
                       'label':{'fontFace':'Segoe UI','fontSize':11,'color':MUTED},
                       'callout':{'fontFace':'Segoe UI Semibold','fontSize':28,'color':INK}},
        'visualStyles':{'*':{'*':{'background':[{'color':{'solid':{'color':'#FFFFFF'}},'transparency':0}],
                                  'border':[{'show':True,'color':{'solid':{'color':BORDER}},'radius':12}]}}}
    })
    save(REPORT/'definition/report.json',{'$schema':'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json',
        'themeCollection':{'customTheme':{'name':theme_name,'type':'RegisteredResources','reportVersionAtImport':{'visual':'2.9.0','page':'2.0.0','report':'3.3.0'}}},
        'resourcePackages':[{'name':'RegisteredResources','type':'RegisteredResources','items':[{'name':theme_name,'path':theme_name,'type':'CustomTheme'}]}],
        'objects':{'outspacePane':props(expanded=lit(False))},'settings':{'useEnhancedTooltips':True}})
    plan={'estado':'BORRADOR_PBIP_PENDIENTE_VALIDACION_DESKTOP','modelo':'Predial2022','fuente':'Gold Parquet local',
          'tablas':len(model['model']['tables']),'medidas':len(MEASURES),'paginas':len(PAGES),
          'visuales':sum(len(p['visuals']) for p in PAGES),'nativos':sorted({v['visual']['visualType'] for p in PAGES for v in p['visuals']}),
          'reglas':['Medianas municipales; razones almacenadas en puntos porcentuales, formato sin multiplicación adicional.',
                    'n mínimo por grupo=10; faltantes permanecen BLANK.',
                    'Cobertura ignora filtros de capacidad y conserva filtros territoriales/categoría.',
                    'Terciles dinámicos por recaudación para I10, I11 e I12; empates se mantienen y no hay respaldo automático a otro grupo.']}
    save(OUT/'EstadoValidacion.json',plan)
    save(ROOT/'calidad/powerbi_predial/PlanDiseno.json',plan)
    (OUT/'LEEME.md').write_text('# Predial integrado multianual\n\nAbrir `Predial2022.pbip` en Power BI Desktop y actualizar. Páginas 1–2: 2017–2026; páginas 3–6: 2022–2026. Las consultas leen Gold Parquet. Revisar GUIA.md para cortes y cobertura; 2026 es parcial.\n\nSe mantienen las instantáneas anteriores. El estado de validación distingue revisión estática, cálculo nativo y revisión visual.\n',encoding='utf-8')
    print(json.dumps(plan,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
