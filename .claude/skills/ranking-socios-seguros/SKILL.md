---
name: ranking-socios-seguros
description: Arma las fichas mensuales del "Ranking Socios y Seguros comisionables" del ACA para una divisional (por defecto Rosario) — una ficha PDF por oficina para los jefes y una de la Divisional para el gerente (Flavio Stacul) — y deja en Outlook el borrador para Julieta Bloise. Usar cuando llegue o se mencione el mail "Ranking Socios y Seguros Comisionables <Mes> <Año>" (Erica Maissonave, reenviado por Julieta Bloise; puede estar en la Bandeja de entrada o en la carpeta de Julieta), o el usuario pida el ranking de socios y seguros, el posicionamiento de las oficinas, el ranking de vendedores o las fichas para los jefes, aunque no nombre la skill.
---

# Ranking Socios y Seguros comisionables

Todos los meses Gerencia (Erica Maissonave) manda el ranking de socios y seguros genuinos comisionables y Julieta Bloise se lo reenvía al usuario. Con eso esta skill produce, para la divisional pedida (por defecto ROS):

1. **Una ficha por oficina, para los jefes** (PDF de una página larga). **Solo con información de esa oficina**, sin mostrar a las demás: posición de la oficina en el país y en la Divisional en socios y seguros, aporte a la Divisional, comparación con el mes anterior, evolución del año con el puesto en el país de cada mes, sus vendedores (mes con puesto en el país y en la Divisional, y serie de los últimos 6 meses) y la Divisional en el país (total y puesto) con el aporte de la oficina en los últimos 6 meses.
2. **Una ficha de la Divisional, para el gerente (Flavio)**: puesto entre divisionales y distancia al de arriba y al de abajo, evolución del año, cuánto aporta cada oficina (barra apilada), ranking de oficinas con % de aporte, puesto en el país y acumulado del año, evolución por oficina de los últimos 6 meses y ranking de colaboradores.
3. **Un borrador en Outlook para julieta_bloise@aca.org.ar** con texto breve; el usuario adjunta los PDF a mano (uno por archivo; Outlook no acepta adjuntos desde acá). Las fichas también se comparten por WhatsApp.

El usuario es coordinador comercial, no programador: escribile en español rioplatense, entregale los PDF con SendUserFile (`display: "attach"`) y el link del borrador, nunca rutas del repo ni scripts. No envíes ningún mail.

**Diseño:** todo visual sigue el sistema de diseño **Lumen** (https://claude.ai/artifact/PatuoAk98PzxQTrovyS5k4): menta y grafito, Sora y Plus Jakarta Sans, escala de espaciado `space-1…8`, radios `radius-*`; no se inventan colores ni tamaños. `lumen/tokens.json` y `lumen/bundle.css` (en la raíz del repo, compartidos con las otras skills) son copias del sistema: si Lumen cambia, volvé a leerlos con `read_file` del artifact y reemplazalos; `lumen/lumen.py` arma el CSS y los componentes. Cada ficha es una columna de 428 px: arriba la FichaProyecto en su orden fijo (código y estado, título, responsable, avance, hasta tres KPIs, fecha de actualización) y debajo las secciones de detalle. Pasale a `rk_fichas.py` la fecha del mail con `--fecha dd/mm/aaaa`.

**Excluidos:** los empleados listados en `config.json` (`excluir`) no aparecen en ninguna ficha; agregá o sacá nombres ahí cuando el usuario lo pida.

**Privacidad:** las fichas tienen nombres de empleados. Quedan en el scratchpad; nunca las subas al repo.

`SK=.claude/skills/ranking-socios-seguros/scripts` (correr los .py con `python3 -I`).

## Paso 1: encontrar el mail

`outlook_email_search` con `query: "Ranking Socios y Seguros"` (sin carpeta: busca en todas, incluida la de Julieta). Los asuntos varían ("DIV ROS > Ranking Socios y Seguros Julio 2026", "Ranking Socios y Seguros Comisionables Noviembre 2026"): quedate con el más nuevo por `receivedDateTime` y compará su `internetMessageId` con `ultimo_mail` en `estado.json`. Leelo con `read_resource` y bajá con `?as=file` los dos adjuntos: "Ranking Socios genuinos comisionables <año>.xlsx" y "Ranking Seguros genuinos comisionables <año>.xlsx". Copialos al scratchpad (`<scratchpad>/rk/data/socios.xlsx` y `seguros.xlsx`).

## Paso 2: analizar

```bash
python3 -I $SK/rk_analizar.py <socios.xlsx> <seguros.xlsx> <scratchpad>/rk/modelo.json --divisional ROS
```
Cómo lee el Excel (`rk_lib.py`): una hoja visible por mes (`Nov2026`) con tres bloques separados por columnas vacías: personas (RK, nombre, cantidad), oficinas y divisionales. El total por divisional sale de la hoja `Consolidado`. Como el ranking no dice de qué oficina es cada vendedor, se arma desde las hojas de detalle ocultas (vendedor + oficina + divisional) tomando la oficina donde más vende; y la oficina→divisional también sale de ahí.

Controles (imprime `AVISO`): la suma de las oficinas de la Divisional tiene que dar igual al Consolidado de cada mes; y lista los vendedores del mes sin oficina conocida. Si la suma no da, revisá el nombre de las oficinas antes de seguir (los nombres se comparan sin sufijos tipo "-ESTACION").

## Paso 3: fichas y PDF

```bash
python3 -I $SK/rk_fichas.py <scratchpad>/rk/modelo.json <scratchpad>/rk/fichas --fecha <dd/mm/aaaa del mail>
node $SK/render_pdf.js <scratchpad>/rk/fichas --jpg
python3 -I $SK/rk_entrega.py <scratchpad>/rk/modelo.json <scratchpad>/rk/fichas <scratchpad>/rk/entrega
```
Mirá el JPG de la ficha de la Divisional y de una oficina antes de entregar. Los PDF de `entrega/` se llaman "Ranking <Mes> <Año> - NN <Oficina>.pdf" (ordenados por socios del mes) y "… - Divisional <X> (Gerencia).pdf".

## Paso 4: borrador para Julieta

`outlook_create_draft`, `to: ["julieta_bloise@aca.org.ar"]`, asunto `Ranking Socios y Seguros comisionables – <Mes> <Año> – Fichas Divisional <X>`, `bodyType: "html"` (solo `div p b ul li`: Outlook rechaza `style`, `class`, `border`, `colspan` e imágenes). Cuerpo breve:
- qué son: una ficha por oficina para los jefes, solo con la información de su oficina (qué muestra) y una de la Divisional para Flavio (qué muestra); van en PDF por separado para compartir por WhatsApp;
- "Lo más destacado" en 5–6 viñetas: socios y seguros de la Divisional con su puesto y lo que faltó para el de arriba, cambio de puesto respecto de meses anteriores y acumulado del año; la oficina que más aporta; concentración en seguros; vendedores destacados; oficinas sin ventas;
- la aclaración de que la oficina de cada vendedor es donde hace la mayoría de sus ventas.
Nunca lo envíes. Después mandale al usuario los PDF con SendUserFile (`display: "attach"`, la de la Divisional primero).

## Paso 5: registrar

Actualizá `ultimo_mail`, `ultimo_asunto` y `mes` en `estado.json`, commit y push (solo `estado.json`; las fichas no van al repo).

## Qué contarle al usuario

Pocas líneas: socios y seguros de la Divisional con su puesto, la oficina que más aportó, link del borrador de Outlook, y que adjunte los PDF que le pasaste. Si hubo `AVISO`, decilo.
