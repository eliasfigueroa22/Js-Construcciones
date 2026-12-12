<!-- Este archivo es la traducción de README.md. Al cambiar uno, actualizar también el otro. -->

[English](README.md) | **Español**

# JS Construcciones: de 42 planillas de Excel a una sola fuente de verdad

Una constructora de Paraguay llevaba entre 10 y 15 obras a la vez y anotaba cada compra, pago y cobro en **42 planillas de Excel separadas**, una por obra. Cada informe necesitaba de 30 a 60 minutos de limpieza manual, y nadie podía responder preguntas simples como *"¿cuánto cemento compramos entre todas las obras?"*.

**La decisión clave** no fue elegir las herramientas más potentes, sino las que un equipo que solo sabía Excel pudiera seguir usando sin mí: un modelo de datos ordenado en Airtable para la carga, y Excel + Power Query para los informes que ya sabían leer.

| | Antes | Después |
|---|---|---|
| Tiempo por informe | 30–60 min | 1–2 min (**−97%**) |
| Dónde están los datos | 42 archivos | 1 base de datos |
| Registros de proveedores | 743, llenos de duplicados | 336 (**−55%**) |
| Registros migrados | más de 6.800 | más de 6.800, ninguno perdido |
| Tiempo de entrega | | 21 días |

Más adelante, el mismo modelo alimentó una capa de análisis (dbt + DuckDB) y, cuando la interfaz de Airtable le quedó chica al equipo, **[Obratio](https://eliasfigueroa.vercel.app)**, la aplicación web que hoy maneja la operación diaria de la empresa.

![Obra en construcción](Photos/DJI_0047.JPG)
*Una de las obras de la empresa en ejecución*

---

## El problema

Cuando entré a la empresa, ni siquiera estaban cargados todos los datos, y los que había estaban demasiado desordenados para sacar informes. No había listas maestras de proveedores, trabajadores ni rubros, así que un mismo proveedor podía aparecer escrito de cinco formas distintas.

- **42 planillas de Excel**, una por obra, cada una con varias hojas y sus propios nombres de columnas.
- **Más de 6.800 registros** entre julio de 2024 y enero de 2026: compras, pagos, ingresos, presupuestos, mano de obra y préstamos.
- **743 registros de proveedores**, con muchísimos duplicados y nombres inconsistentes.
- **Ninguna fuente única de verdad.**

Eso tenía dos costos. Cargar datos era una lucha diaria sin ninguna validación, así que los errores entraban sin que nadie lo notara. Y como los nombres y rubros no estaban normalizados, cada informe necesitaba tablas dinámicas y limpieza a mano: **de 30 a 60 minutos por pedido**, sin forma de automatizarlo.

Los que necesitaban las respuestas eran los arquitectos a cargo de las obras: cuánto llevaba gastado cada obra en materiales y mano de obra, por rubro y por trabajador, además de los adelantos a trabajadores y los presupuestos y certificados de los subcontratistas.

## Las decisiones y por qué

### 1. Limpiar antes de mover nada

Primero junté todas las tablas parecidas con Power Query y después normalicé los campos que importan para los informes: nombres de proveedores, rubros y nombres de trabajadores. Para los duplicados usé un script de coincidencia aproximada ([`files/fuzzy_matching.py`](files/fuzzy_matching.py)) que propone pares probables, por ejemplo *"FERRETERIA SOL"* y *"FERRETERÍA SOL S.A."*.

**Revisé a mano cada par propuesto antes de unirlo.** Un duplicado que se escapa parte en dos el gasto de un proveedor, pero una unión equivocada es peor: mezcla en silencio a dos proveedores distintos, y todos los informes posteriores salen mal sin que nadie lo note. La coincidencia automática encontraba los candidatos; la decisión seguía siendo manual.

### 2. Elegir las herramientas para las personas que las iban a usar

Las restricciones no eran técnicas:

- Mis compañeros tenían **conocimientos básicos de Excel**. Lo que no pudieran usar por su cuenta iba a morir cuando yo me fuera.
- El volumen era de unas **100 filas nuevas por día**, no de escala corporativa.
- El dueño **prefería informes impresos** antes que tableros interactivos.
- Las compras venían con **facturas en papel**, así que la carga tenía que ser rápida y difícil de equivocar.

| Opción | Por qué no, o por qué sí |
|---|---|
| Seguir con Excel para todo | Excelente para tablas dinámicas, pero sin validación ni relaciones entre tablas. Los errores nacían en la carga. |
| Google Sheets | El mismo problema: no relaciona tablas. |
| Una base de datos SQL | Correcta para los datos, equivocada para las personas: mis compañeros no la podían usar directamente. |
| SAP o un sistema a medida | Mucho más caro, con poco impacto inmediato a esta escala. |
| Power BI | La arquitectura lo soporta (lee Airtable igual que Power Query), pero el dueño quería informes impresos. Quedó listo para más adelante. |
| **Airtable + Excel (elegida)** | **Airtable** para la carga: tablas relacionadas, validación, permisos por persona y una API. **Excel + Power Query** para los informes, porque nada igualaba sus tablas dinámicas y todos ya lo conocían. |

**Python** hizo el trabajo pesado de una sola vez: normalizar columnas en las 42 planillas y encontrar duplicados. Es un trabajo repetible que a mano hubiera llevado semanas y no se hubiera podido verificar.

### 3. Un modelo que responde las preguntas que la gente hace de verdad

Usé un **modelo estrella**: las tablas de hechos guardan las transacciones y las tablas de dimensiones les dan contexto (qué obra, qué proveedor, qué trabajador, qué rubro). Cada tabla de hechos tiene un nivel de detalle claro: una fila de `FactCompra` es una compra, una fila de `FactPago` es un pago. Así los totales siempre son predecibles.

Una decisión que vale la pena explicar: **los gastos personales del dueño pasaban por el mismo circuito, pero quedaron en tablas propias** (`FactComprasPersonal`, `DimProveedoresPersonal`). Mezclarlos habría inflado los costos de las obras; separarlos mantuvo honestos los números de la empresa y simplificó la limpieza de proveedores.

### 4. Migrar sin perder nada

Con los datos limpios, la migración en sí fue simple: unificar los nombres de columnas de las 42 planillas, exportar a CSV, importar en Airtable y vincular las relaciones. **No se descartó ningún registro.** Todo lo que había en los archivos viejos llegó al sistema nuevo, limpio y ordenado.

## Resultados

| Métrica | Antes | Después |
|---|---|---|
| Tiempo para generar un informe | 30–60 min | 1–2 min (~97% menos) |
| Fuentes de datos | 42 archivos | 1 base de datos |
| Proveedores de la empresa | 743 | 336 (−55%) |
| Proveedores de gastos personales del dueño | 561 | 270 (−51%) |
| Errores de carga | Revisión manual | Bloqueados por la validación de Airtable |

En la práctica: **cualquier persona de la oficina saca el informe de una obra en dos clics**, y los números son confiables sin tener que revisarlos de nuevo.

![Informe de pagos de mano de obra](Photos/Worker%20Report.png)
*Informe de pagos de mano de obra: obra → sector → rubro → trabajador (datos tapados)*

![Interfaz de informes en Excel](Photos/Interface.png)
*Interfaz de informes en un clic con VBA, con exportación a PDF (datos tapados)*

El proyecto llevó **21 días**: 3 de relevamiento y diseño, 13 de scripts, armado de Airtable y migración, y 5 de informes, automatización y pruebas con los usuarios.

### Lo que no cambió de un día para otro

El modelo soporta más de lo que se activó: ítems de presupuesto con precios unitarios, gestión de compras, inventario por obra, flujo de caja y conciliación bancaria. Eso quedó apagado a propósito. **Depende de cómo la empresa compra, paga y documenta, no de los datos.** Activarlo antes de que cambien esos hábitos habría dado un sistema que nadie mantiene al día.

## Qué aprendí

- **Dibujar el flujo completo antes de construir.** La próxima vez voy a dedicar uno o dos días a mapear el proceso de punta a punta. La ambigüedad me costó más tiempo que cualquier problema técnico.
- **Ver trabajar a la gente antes de diseñar para ella.** Lo que yo imaginaba como un buen flujo no siempre coincidía con cómo mis compañeros manejaban su día. Preguntarles cosas chicas, como qué colores o qué disposición les resultaba más fácil, sacó a la luz cosas que no había considerado.
- **Leer la documentación de una herramienta antes de elegirla**, para saber exactamente qué no puede hacer.
- **Excel es difícil de superar para informes.** Esperaba reemplazarlo; terminé construyendo alrededor de él.

---

## Lo que vino después

### v2.0: una capa de análisis para las preguntas entre obras (marzo de 2026)

Airtable y Excel respondían bien las preguntas del día a día: *¿cuánto lleva gastado la obra X?* No respondían las preguntas cruzadas: **qué proveedores se llevan la mayor parte del gasto, qué obras se desvían de lo proyectado, cómo se mueve el gasto mes a mes.** Por eso construí un almacén de datos analítico sobre el mismo modelo, con dbt y DuckDB, y controles automáticos de calidad de datos.

Lo que mostró:

- **17 de 346 proveedores concentran el 80% de todo el gasto.**
- **3 obras concentran el 74% del gasto total.**
- La división es de aproximadamente **55% materiales y 45% mano de obra**.

El equipo lo usó sobre todo para **controlar mejor los gastos generales de cada obra y cuadrar lo gastado con lo proyectado.** Esa diferencia entre lo proyectado y lo real es uno de los lugares donde la empresa más plata perdía, porque cerca del 90% de las obras arrancaba sin un presupuesto formal.

### Obratio: cuando la interfaz pasó a ser el cuello de botella

Airtable resolvió el guardado y la validación, pero la fricción pasó a la interfaz: **la carga de datos para personas no técnicas, y ver y descargar los informes.** Eso me llevó a construir **Obratio**, una aplicación web pensada alrededor de esas dos tareas. Reemplazó a Airtable en la operación diaria de la empresa y hoy se ofrece a otras constructoras.

---

## Detalle técnico

### Arquitectura (v1.0, en producción)

```
42 planillas de Excel (una por obra)
        │  Power Query (unión) + Python (pandas, rapidfuzz) para normalizar
        ▼
Airtable: modelo estrella, carga con validación
        │  API de Airtable → Power Query (conexión en vivo)
        ▼
Excel + VBA: informes de obra, materiales, mano de obra, préstamos y presupuestos en un clic, exportación a PDF
```

| Capa | Herramienta | Por qué |
|-------|------|-----|
| Base operativa | Airtable | Tablas relacionadas, validación y permisos, usable por personas no técnicas |
| Limpieza y migración | Python (pandas, rapidfuzz) | Normalización y detección de duplicados repetible en las 42 planillas |
| Conexión de datos | Power Query (M) | Conexión en vivo a la API de Airtable ([`files/airtable_connection.m`](files/airtable_connection.m)) |
| Informes | Excel | Tablas dinámicas que todos ya conocen |
| Automatización | VBA | Informes en un clic y exportación a PDF |

### Modelo de datos

Documentación completa (en inglés) en [`files/data-model.md`](files/data-model.md) y [`files/data-dictionary.md`](files/data-dictionary.md).

| Tabla de hechos | Una fila es |
|-------------|-------------|
| FactCompra | Una compra de materiales |
| FactPago | Un pago a un trabajador o contratista |
| FactIngreso | Un cobro a un cliente |
| FactPresupuestoCliente | Una línea de presupuesto al cliente |
| FactPresupuestoSubcontratista | Un presupuesto de subcontratista |
| FactFacturacionSubcontratista | Una factura o certificado de subcontratista |
| FactDeuda | Un adelanto o deuda de un trabajador |
| FactPagoDeuda | Un pago de deuda |
| FactComprasPersonal | Una compra personal del dueño |

| Dimensión | Registros al migrar | Descripción |
|------------------|---------|-------------|
| DimProveedores | 336 | Proveedores de la empresa |
| DimProveedoresPersonal | 270 | Proveedores de gastos personales del dueño |
| DimObras | 45 | Obras |
| DimClientes | 9 | Clientes |
| DimTrabajador | 112 | Trabajadores y contratistas |
| DimRubro | 39 | Rubros de gasto |
| DimSector | 54 | Sectores dentro de una obra |

![Airtable](Photos/Airtable.png)
*Vista de datos de FactCompra en Airtable (datos tapados)*

![Vista de diagrama en Power Pivot](Photos/image.png)
*El modelo en Power Pivot*

### v2.0: dbt + DuckDB

```
Airtable (producción)
    │  extracción con Python (pyairtable)
    ▼
DuckDB (raw) ──► dbt: staging (16) → intermediate (4) → marts (7)
                       │
                       ├── 105 controles de calidad de datos
                       ├── 5 consultas SQL de análisis
                       └── cuaderno Jupyter de exploración
```

| Mart | Pregunta que responde |
|------|------|
| `fct_gasto_por_obra` | ¿Cuánto lleva gastado cada obra y en qué puesto está? |
| `fct_costo_por_rubro` | ¿En qué se va la plata dentro de cada obra? |
| `fct_proveedor_analytics` | ¿Qué proveedores concentran el gasto (Pareto 80/20)? |
| `fct_desviacion_presupuesto` | ¿Qué rubros se desvían de lo proyectado? |
| `fct_tendencia_mensual` | ¿Cómo se mueve el gasto mes a mes? |
| `fct_trabajador_analytics` | ¿Cuánto se le pagó a cada trabajador y cuánto debe? |
| `dim_obras_enriched` | Una fila por obra con todos sus totales |

Los 105 controles verifican valores únicos, valores faltantes, relaciones entre tablas y valores permitidos, más tres reglas propias: ningún monto negativo, fechas dentro de un rango válido y ninguna compra que apunte a una obra inexistente.

Consultas de análisis en [`v2_analytics/analytics/queries/`](v2_analytics/analytics/queries/): Pareto de proveedores, tendencia mensual con variación contra el mes anterior, rentabilidad por obra, concentración del gasto por rubro, y pagos y deudas de trabajadores.

![Linaje de modelos dbt](Photos/dbt_dag_overview.png)
*Linaje de modelos: 16 staging → 4 intermediate → 7 marts*

![Linaje de fct_gasto_por_obra](Photos/dbt_dag_fct_gasto_por_obra.png)
*Ejemplo: fuentes → staging → int_obra_gastos_totales → fct_gasto_por_obra*

### Cómo ejecutarlo

El repo incluye una **base de ejemplo anonimizada**, así que no hace falta ninguna credencial:

```bash
pip install -r requirements.txt
cd v2_analytics/dbt_project
dbt deps
dbt run
dbt test
jupyter notebook ../analytics/notebooks/eda_js_construcciones.ipynb
```

Sobre los datos de ejemplo:
- Los nombres de clientes, obras, proveedores y trabajadores son inventados.
- Los textos libres se borraron.
- Todos los montos están multiplicados por un mismo factor que no se publica: los porcentajes, rankings y tendencias son reales, pero los montos absolutos no.
- Los presupuestos a clientes, parte de los ingresos, las deudas de trabajadores y los registros de subcontratistas eran muy escasos en los datos reales, así que se generaron de forma sintética. Los resultados de desvío de presupuesto son ilustrativos, no hallazgos reales.

Ver [`generate_sample_db.py`](v2_analytics/sample/generate_sample_db.py) y [`anonymize_sample.py`](v2_analytics/sample/anonymize_sample.py).

Con credenciales de Airtable, el proceso completo corre desde la extracción:

```bash
cp .env.example .env   # agregar el token y el ID de la base de Airtable
python -m v2_analytics.extract.airtable_to_duckdb
cd v2_analytics/dbt_project && dbt deps && dbt run && dbt test
```

### Estructura del repositorio

```
├── README.md                       # Versión en inglés
├── README.es.md                    # Esta versión
├── requirements.txt
├── .env.example
├── Photos/                         # Capturas y foto de obra
├── files/
│   ├── data-model.md               # Modelo dimensional
│   ├── data-dictionary.md          # Diccionario de campos
│   ├── fuzzy_matching.py           # Detección de duplicados (v1.0)
│   ├── airtable_connection.m       # Conexión de Power Query
│   └── schema_example.json         # Referencia del esquema de Airtable
└── v2_analytics/
    ├── extract/                    # Airtable → DuckDB
    ├── sample/                     # Base de ejemplo anonimizada y sus scripts
    ├── dbt_project/                # staging, intermediate, marts, controles
    └── analytics/                  # Consultas SQL, cuaderno, CSV para Looker
```

---

## Contacto

Elias Figueroa · [eliasfigueroa.vercel.app](https://eliasfigueroa.vercel.app) · [LinkedIn](https://www.linkedin.com/in/eliasfigueroar) · eliasfigueroa52@gmail.com
