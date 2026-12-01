# Guion para explicar los seis dashboards

## Antes de empezar

“Elegimos un año y un territorio. Cada indicador utiliza las municipalidades que tienen los componentes válidos para calcularlo. Por eso el número de municipios puede cambiar de un indicador a otro y de un año a otro”.

**Válidos / universo del ámbito** distingue los que entran al cálculo de las municipalidades registradas en la selección territorial. Los filtros adicionales pueden reducir aún más la población del indicador. No es un conteo de municipalidades que desaparecieron.

En RENAMU hay 1 891 registros en 2023 y 1 892 en 2026. Para I03 son válidos 626 y 545, respectivamente; para I06, 613 y 530. La diferencia corresponde a cobertura del cálculo.

**2026 es parcial:** la caja comparable llega hasta junio y el PIM disponible al corte reportado de noviembre. No hay saldo compatible de 2026. **2025** mezcla definiciones SISMEPRE de insoluto y de insoluto más reajuste. Los avisos del informe lo recuerdan.

## 1. Presupuesto y recaudación

“Aquí comparo dos referencias: el presupuesto predial y la emisión inicial. Alcanzar el presupuesto no implica haber cobrado toda la emisión”.

- Ejecución: recaudado SIAF dividido entre PIM.
- Cobro sobre emisión: cobranza corriente SISMEPRE dividida entre emisión inicial.
- I01: diferencia de esos dos porcentajes por municipalidad; luego se presenta la mediana.
- I02: PIM dividido entre emisión inicial; también se presenta la mediana municipal.

Los dos anillos muestran medianas separadas. No se restan para obtener I01: la mediana de diferencias no tiene por qué coincidir con la diferencia de medianas. Los importes totales de las tarjetas tampoco se dividen para reconstruir estas medianas.

**Si preguntan por qué cambió entre años:** “Cambió el resultado observado para la población válida. Para explicar su causa tendría que revisar las mismas municipalidades, sus componentes y cortes; la cifra agregada por sí sola no lo demuestra”.

## 2. Base tributaria

“Comparamos cuánto se recauda y cuánto se presupuesta por contribuyente afecto. Esto permite comparar municipios de tamaños diferentes”.

I03 divide la caja SIAF entre los afectos SISMEPRE; I04 divide el PIM entre esos afectos. Se muestra la mediana de los cocientes municipales. La tarjeta de contribuyentes suma los afectos reportados disponibles; no es el denominador directo de la tarjeta de mediana.

En 2023 I03 tiene 626 municipios válidos y en 2026, 545. Hay 413 comunes a ambos años, 213 válidos solo en 2023 y 132 solo en 2026. No son exactamente las mismas poblaciones.

**Si un cociente es muy grande:** revisar tanto el importe como el número de afectos. Un denominador pequeño puede elevar mucho el resultado. Eso no confirma, por sí solo, un error ni una mejor gestión.

## 3. Eficiencia de cobranza

“Aquí observamos cuántos municipios cumplen simultáneamente una referencia presupuestaria y una de cobro, y comparamos los grupos según tengan pago web”.

I06 exige ejecución de al menos 100 % y cobro sobre emisión al menos igual al umbral de la selección. Ese umbral se muestra en el panel. Los grupos con y sin web se comparan con esa misma referencia; la asociación no demuestra que la web cause el resultado.

El gráfico de tramos cuenta municipios con cobro menor a 50 %, desde 50 % hasta menos de 100 %, y desde 100 %. Todos los elegibles están en uno de esos tramos, incluidos los valores extremos. Los tramos son una ayuda visual; no sustituyen la regla de I06.

**Cero y faltante son distintos:** en 2026 hay 52 municipios válidos con pago web y ninguno cumple ambas referencias: 0 de 52 = **0,0 %**. Sin denominador válido corresponde un dato ausente.

I05 compara importes de SIAF y SISMEPRE. Una mediana de 0,0 % no significa que todos coincidan: la tabla permite revisar diferencias individuales. I07 compara cobranza ordinaria corriente SISMEPRE con caja SIAF; son componentes de fuentes diferentes, no una identidad contable garantizada.

## 4. Deuda y cobranza coactiva

“El saldo es una foto de deuda pendiente y la caja es un flujo de ingreso. I08 relaciona sus tamaños; I09 observa recuperación de años anteriores e I10 compara el peso coactivo entre grupos”.

- I08 se expresa en **veces**: 1,01 significa que el saldo equivale aproximadamente a 1,01 veces la caja utilizada. No significa 1,01 % ni meses para cobrarlo.
- Un ratio muy alto puede deberse a una caja pequeña: revisar numerador y denominador antes de concluir. No usarlo automáticamente como ranking de gravedad.
- I09: recuperación de deuda anterior relativa a la caja.
- I10: diferencia del peso de cobranza coactiva entre municipios con área y sin área. La comparación requiere al menos diez municipios por grupo.

**2026:** “No hay saldo compatible para calcular I08. Por eso dice Sin saldo disponible y muestra cero municipios elegibles para ese indicador. La cobranza disponible sí permite calcular otros indicadores”. Las coberturas de I08, I09 e I10 aparecen separadas.

## 5. Capacidad tributaria

“Comparamos el cobro relativo de grupos de municipios según carga de contribuyentes, conectividad y peso del personal tributario”.

- I11: mediana del grupo con carga alta menos mediana del grupo con carga baja. Carga relaciona afectos y personal tributario.
- I12: mediana con conectividad completa menos mediana con conectividad parcial.
- I16: mediana con peso alto del personal tributario menos mediana con peso bajo.

Las diferencias se expresan en **puntos porcentuales**. Por ejemplo, 52,7 % menos 68,5 % es aproximadamente −15,8 pp; el valor del indicador puede diferir una décima por redondeo de los valores mostrados. El signo negativo significa que el primer grupo tiene menor cobro relativo; no demuestra la causa.

Los SVG muestran el orden de los grupos, sus medianas y sus conteos. El gráfico superior distribuye a todos los elegibles de I11 por nivel de cobro, sin ocultar los extremos. I11, I12 e I16 tienen poblaciones válidas diferentes. El selector de recaudación afecta I11 e I12; no convierte I16 en un indicador por tercil.

## 6. Capacidad y resultados

“Primero compruebo cuánto del universo tiene información utilizable. Después identifico municipios para seguimiento y observo cuáles solicitaron asistencia”.

I14 mide disponibilidad para el diagnóstico básico: municipios elegibles divididos entre el universo del ámbito. El mosaico **no es una nota de desempeño**. I13 compara medianas de cobro según sistema de rentas, dentro de la categoría y tramo elegidos.

Un municipio se señala para revisión si su ejecución está por debajo de 100 % y su cobro está por debajo de la mediana de referencia. I15 divide los que solicitan asistencia entre los señalados para revisión.

Ejemplo de las capturas de 2023: 87 solicitudes entre 131 municipios a revisar = aproximadamente **66,4 %**. En 2026, 126 entre 244 = aproximadamente **51,6 %**. Esto describe esas poblaciones y cortes; no demuestra que la necesidad nacional de apoyo haya aumentado o disminuido.

## Respuestas que puedes utilizar

| Pregunta | Respuesta |
|---|---|
| ¿Por qué hay menos municipios este año? | El indicador tiene menos municipios con componentes válidos; no significa que desaparecieran. |
| ¿Por qué subió o bajó el indicador? | Cambió el resultado observado. Hay que considerar cobertura, cortes, definiciones y los mismos municipios antes de explicar su causa. |
| ¿En blanco equivale a cero? | No. Cero es un resultado calculable; un faltante significa que no podemos calcularlo con los datos disponibles. |
| ¿La web, el sistema o el personal causan mejor cobro? | Estos gráficos comparan asociaciones entre grupos; no establecen causalidad. |
| ¿2026 se compara directamente con 2023? | No como años completos: 2026 es parcial y sus cortes están indicados. |

Los datos de Gold y las reglas de los 16 indicadores se conservan. Se corrigió la presentación del cero de I06 y se añadieron ayudas de exposición.
