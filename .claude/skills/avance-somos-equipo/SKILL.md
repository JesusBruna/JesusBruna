---
name: avance-somos-equipo
description: Analiza los avances y cierres mensuales de nuevas asociaciones del programa "Somos Equipo IV" del ACA (mails de Fernando Cancelmo / Gestión Operativa con asunto "Ingresos Somos Equipo IV - al DD-MM" o "Cierre <mes>", con el Excel "SOMOS EQUIPO IV - Informe concesionarios") y arma, por divisional, una ficha interactiva tipo banner y un borrador de mail con el avance. Usar siempre que el usuario mencione Somos Equipo, nuevas asociaciones, altas de socios por concesionario, el mail de Cancelmo, "cómo viene la divisional", "avance de Rosario" (u otra divisional) o "cierre del mes de asociaciones", aunque no nombre la skill.
---

# Avance Somos Equipo IV (nuevas asociaciones)

Cada pocos días Gestión Operativa manda el avance de altas de socios hechas por los concesionarios, y a principio de mes el cierre del mes anterior. Fernando Cancelmo lo reenvía al usuario. Con eso esta skill produce, para la divisional que pida el usuario (por defecto Rosario):

1. una **ficha para WhatsApp**: imagen PNG vertical (1080 px de ancho) con el avance contra la meta, la proyección, el ranking, dónde poner el foco y el semáforo de todas las estaciones. Es la entrega principal: el usuario la comparte desde el celular;
2. una **ficha interactiva tipo banner** (dashboard de Claude) con el mismo avance, una ficha por estación que se abre al tocarla, la evolución mensual y el ranking de divisionales;
3. un **borrador de mail en Outlook** con un texto breve, más la ficha de la divisional (JPG) y un ZIP con la ficha de cada estación para que el usuario los adjunte a mano (las fichas también van por WhatsApp).

El usuario es coordinador comercial y no programador. Entregale siempre la imagen (con SendUserFile, `display: "render"`) y el link de la ficha, nunca un `.py`, `.csv` ni una ruta del repo. Escribile en español rioplatense. No mandes ningún mail sin que lo confirme.

## Diseño: sistema Lumen

Todo lo visual (tablero, ficha divisional y fichas por estación) usa el sistema de diseño Lumen. Los tokens y componentes están en `lumen/` en la raíz del repo (`tokens.json`, `bundle.css` y `lumen.py`), copiados del artifact Lumen. Las reglas: colores menta y grafito, tipografías Sora y Plus Jakarta Sans, la escala de espaciado y los radios. No inventes colores ni tamaños. La FichaProyecto mantiene siempre el mismo orden: código y estado, título, responsable, barra de avance, hasta 3 KPIs y "Actualizado". Los estados siempre llevan una palabra, nunca solo un color. Sin emojis ni signos de exclamación. El tablero (`ficha/index.html`) mapea las variables del host a los tokens Lumen dentro de `.se-wrap`.

## Paso 1: encontrar el último mail

Buscá en Outlook (conector Microsoft 365) con `outlook_email_search`, `query: "Ingresos Somos Equipo IV"`. Ordená vos los resultados por fecha y tomá el más nuevo de `Fernando_Cancelmo@aca.org.ar` (si no está, sirve el reenvío de otra persona con el mismo asunto). Del asunto sacá:

- **avance** — "al 15-12", "al 24-9", "al 10-09-26 8:30 hs": el día de corte es el número antes del mes.
- **cierre** — "Cierre Octubre", "Cierre AGOSTO 26": mes cerrado, sin proyección.

Leé el mail con `read_resource` y bajá los adjuntos con `read_resource` + `?as=file`: el Excel `SOMOS EQUIPO IV - Informe concesionarios ...xlsx` (obligatorio) y `... Informe empleados ...xlsx` (opcional). Copiá cada archivo a una carpeta propia en el scratchpad antes de procesarlo.

El cuerpo del mail trae una tabla "RKG x Divisional" con los totales por divisional: usala para verificar el paso 2.

## Paso 2: analizar

```bash
SK=<ruta de esta skill>/scripts
python3 -I $SK/analizar.py <concesionarios.xlsx> <salida> --divisional ROS --dia 15 --empleados <empleados.xlsx>
# cierre de mes: --cierre en lugar de --dia
```

Códigos de divisional (hoja Metas) y su número en la hoja Base: TUC=1 Tucumán, TRW=2 Trelew, ROS=3 Rosario, COR=4 Córdoba, NQN=5 Neuquén, CAP=6 Capital y GBA, MDP=7 Mar del Plata, AM=65 (sin metas).

El Excel tiene estas hojas: **Base** (una fila por empleado de concesionario y mes: CC, Divisional, Dependencia, Concesionario, Empleado, Cantidad, FechaAlta = primer día del mes) y **Metas** (una fila por estación con su código de divisional, CC y metas mensuales). El mes del informe es la FechaAlta más alta de Base.

**Verificá siempre:**
- El total del mes de la divisional que imprime el script tiene que coincidir con la tabla "RKG x Divisional" del cuerpo del mail.
- El script avisa qué columna de Metas tomó como meta del mes: es la que está justo antes de "le falta o supera". Tiene que ser la del mes del informe (por ejemplo "metas DIC" en diciembre). Si Gestión Operativa cambió la planilla, corregí `i_meta` en `analizar.py`.
- Las altas de concesionarios cuyo CC no está en Metas quedan como "sin meta" y se informan aparte. Si aparece una estación nueva con muchas altas sin meta, avisale al usuario.

Salida: `estaciones.csv`, `mensual.csv`, `divisionales.csv`, `corte.csv`, `resumen.json` y `mail.html`.

## Paso 3: actualizar la ficha

Hay una ficha por divisional en `fichas.json` (slug y url). Reutilizala para que el link que ya compartió el usuario no cambie. Si la divisional no tiene ficha, creala con `create_from_type`, slug `7dfcf06e-b15d-4b48-aeaf-1d6edfc6d7a0` (tipo Data), título `Somos Equipo IV · Divisional <nombre>`, y agregala a `fichas.json`.

1. `upload_asset` con los cuatro CSV (`estaciones.csv`, `mensual.csv`, `divisionales.csv`, `corte.csv`) y anotá cada `url` (`/_blob/...`).
2. Armá los documentos en una carpeta **dentro del directorio de trabajo** (no en /tmp, `db_write_files` la rechaza):
   ```bash
   python3 -I $SK/docs_ficha.py <salida> <repo>/.dashdocs --estaciones /_blob/.. --mensual /_blob/.. --divisionales /_blob/.. --corte /_blob/..
   ```
3. Leé la versión actual de cada documento con `db_get` (`dash/meta`, `datasets/estaciones`, `datasets/mensual`, `datasets/divisionales`, `datasets/corte`, `files/index.html`) y escribilos todos juntos con `db_write_files`, `op: "set"` e `ifVersion`. En una ficha nueva, sin `ifVersion`.
4. Borrá la carpeta `.dashdocs`.
5. Mirá `data/users/<id de db_whoami>/check` con `db_get`. Si dice `failed`, leé `runs` y corregí. Si no existe, nadie abrió la ficha todavía: no es un error.

La página es `ficha/index.html` de esta skill, y toma todo de los datos (divisional, fecha, mes, si es cierre). No hace falta tocarla para un corte nuevo. Si la cambiás, respetá las reglas del tipo Data (`<meta name="dash-one-writer">`, lo que depende de datos va en elementos `data-draw`, cada `<script>` tiene su propio scope y lo compartido va en `window`) y volvé a subir `files/index.html` a todas las fichas de `fichas.json`.

## Paso 4: ficha para WhatsApp

```bash
python3 -I $SK/ficha_whatsapp.py <salida> <scratchpad>/wa.html
node $SK/render_png.js <scratchpad>/wa.html <repo>/somos-equipo/whatsapp/<Divisional>_<AAAA-MM-DD>.png
```

Mirá la imagen antes de entregarla (que no se corte ningún nombre ni número). Mandásela al usuario con SendUserFile y guardala en el repo. Desde esta sesión no hay acceso a WhatsApp: el usuario la comparte desde el celular (mantener apretada la imagen → Compartir → WhatsApp). Si en algún momento la sesión tiene la computadora del usuario conectada con WhatsApp Desktop, se puede preparar el envío con computer use, pero el usuario confirma cada envío.

### Ficha de una estación

Si el usuario pide la ficha de una estación (para mandársela al concesionario), buscá su CC en `estaciones.csv`/hoja Metas y corré:

```bash
python3 -I $SK/ficha_estacion.py <concesionarios.xlsx> <scratchpad>/est.html --cc <CC> --dia <día> [--cierre] [--divisional ROS]
node $SK/render_png.js <scratchpad>/est.html <scratchpad>/<Estacion>_<AAAA-MM-DD>.png
```

Muestra altas vs meta, proyección, promedio de 6 meses, puesto en la divisional (por % de avance), un mensaje según cómo viene, las altas de los últimos 12 meses con la línea de la meta actual y los vendedores con sus altas de los últimos 6 meses. Trae nombres de empleados: es para el concesionario de esa estación. Entregásela con SendUserFile y guardala solo en el scratchpad, nunca en el repo.

## Paso 5: borrador de mail en Outlook + fichas para adjuntar

El usuario prefiere Outlook y adjunta las fichas él mismo (el conector de Outlook no acepta imágenes ni adjuntos). El cuerpo es **breve**: las fichas cuentan el detalle y también circulan por WhatsApp.

1. Fichas de todas las estaciones, en JPG (más livianas) y comprimidas en un ZIP:
   ```bash
   python3 -I $SK/fichas_estaciones.py <concesionarios.xlsx> <scratchpad>/fichas --dia <día> [--cierre] [--divisional ROS]
   node $SK/render_png.js <scratchpad>/wa.html <scratchpad>/fichas/00_Divisional_<Divisional>.jpg
   cd <scratchpad>/fichas && zip -q -j Fichas_estaciones_<Divisional>_<dd-mm>.zip [0-9][0-9]_*.jpg -x '00_*'
   ```
   (Si el usuario prefiere un solo archivo para leer, `unir_pdf.py <out.pdf> <jpgs>` las une en un PDF.)
   Mirá al menos una ficha con altas y una en cero antes de seguir.
2. `outlook_create_draft`, `bodyType: "html"`, destinatario el que indique el usuario (la última vez fue julieta_bloise@aca.org.ar; si no dice nada, sin destinatario), asunto `Avance Somos Equipo IV – Divisional <Nombre> – al <dd/mm>` (o `– Cierre <mes>`). Cuerpo breve: saludo; qué se adjunta (ficha de la Divisional: altas vs meta, proyección, puesto y semáforo; ZIP con una ficha por estación: altas, proyección, 12 meses y vendedores); "Cómo venimos" en 5–6 viñetas cortas: altas vs meta (%) y proyección o cierre con altas/día necesarias, puesto y meses anteriores, tendencia del año vs año anterior, quiénes cumplieron y las que siguen, estaciones en cero con foco en las que venden habitualmente, altas sin meta; una línea aclarando que la proyección supone el ritmo actual; "Saludos,". Solo `<div><p><b><ul><li>`: Outlook rechaza `style`, `class`, `border`, `colspan` e imágenes. Nunca lo envíes.
3. Mandale al usuario con SendUserFile (`display: "attach"`) la ficha divisional JPG y el ZIP de estaciones, para que los adjunte.
4. Las fichas de estación traen nombres de empleados: quedan en el scratchpad, no en el repo.

Solo si el usuario lo pide, el borrador puede ir en Gmail con la ficha en el cuerpo (`mcp__Gmail__create_draft`, imagen `cid:att0` inline + PDF como referencias `sha256:<hash>:<ruta>`, con un destinatario provisorio porque Gmail lo exige).

## Qué contarle al usuario

En pocas líneas: cuántas altas lleva la divisional contra la meta, la proyección (o el cierre), el puesto en el ranking, cuántas estaciones cumplieron y cuáles venden habitualmente y este mes están en cero. Después, la imagen para WhatsApp, el link de la ficha interactiva y el link del borrador de Outlook, recordándole adjuntar la ficha divisional y el ZIP. Aclará que la proyección supone que el ritmo de lo que va del mes se mantiene hasta el final, y que los números de la ficha son una copia fija del Excel: se actualizan cuando se corre esta skill con un mail nuevo.
