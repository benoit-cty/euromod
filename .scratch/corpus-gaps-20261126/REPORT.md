# Parameters the system could not find a source for, and what each one asked for

26 November 2026. Database: `nomos-core` on the shared server. Read-only analysis; nothing was changed.

## What this is

The 397 parameters whose **latest outcome is "not found"**, with the sources the system said it needed for each. Use it to decide what to ingest next.

- **Where the outcomes come from:** the review queue, and benchmark runs since 1 November 2026 with `gpt-6-luna` or `gpt-6.1-sol` (system year 2025). For each parameter the more recent of the two counts.
- **"Sources asked for"** is the text the pipeline's scout step wrote during the run, in its own words. It can be wrong: it sometimes asks for an act that does not exist.
- **"In the corpus"** is an automatic match on the act's number or title, any version. It does not check that the needed article or the needed date is held. French code articles are the exception: they are matched article by article. A few verdicts were set by hand and carry a note.
- **Only parameters that were run appear.** Coverage differs a lot by country (table below).

Files next to this report: `not_found_parameters.csv` (one row per parameter, every source asked for, untruncated) and `acts_named.csv` (every act named, whether it is in the corpus, and which parameters name it).

## Update, 26 November 2026: what was ingested after this list was made

Nine acts were added through the worker's `ingest` jobs (existing BOE and Irish adapters), then embedded (1,761 passages):

| Act | Region | Official id | Provisions | Versions |
|---|---|---|---|---|
| Decreto Foral Legislativo 4/2008 (Navarra's consolidated income-tax law) | Navarra | BON-n-2008-90013 | 240 | 589 |
| Ley 17/2017, Código tributario de Cataluña | Cataluña | DOGC-f-2017-90436 | 198 | 229 |
| Ley 16/2010, de servicios sociales | Castilla y León | BOE-A-2011-402 | 170 | 183 |
| Ley 7/2009, de Servicios Sociales | La Rioja | BOE-A-2010-658 | 158 | 144 |
| Ley 18/2003, de Apoyo a las Familias | Cataluña | BOE-A-2003-15896 | 75 | 83 |
| Ley 9/2006, Tributaria de Canarias | Canarias | BOE-A-2007-3699 | 69 | 88 |
| Real Decreto-ley 16/2014 (Programa de Activación para el Empleo) | National | BOE-A-2014-13249 | 23 | 44 |
| National Training Fund Act 2000 (Revised) | Ireland | 2000/act/41/revised | 12 | 12 |
| Ley 1/2014, de perros de asistencia (not relevant, see note) | Illes Balears | BOE-A-2014-3754 | 47 | 47 |

Notes:

- **The Balearic Ley 1/2014 is not relevant.** One parameter named a 'Ley 1/2014' amending the Balearic tax text; the act with that number is about assistance dogs. It is genuine law and harmless, but useless here.
- **BOE marks Cataluña's Ley 18/2003 as 'Desactualizado'**: its consolidated text may not include the latest amendments.
- **Not ingested, because BOE's database does not hold them:** the three Basque *normas forales* (33/2013, 13/2013, 3/2014), Cantabria's Decreto 23/2007, País Vasco's Decretos 30/2015 and 27/2023, Castilla-La Mancha's Decreto 80/2012, Cataluña's Decreto 151/2009, Andalucía's Decreto 137/2002 and the other regional decrees in the table below. They need to be contributed as documents with a URL and a validity date. Bizkaia's published consolidated text is dated 1 January 2026, so it would not serve system year 2025.
- **Not ingested, no source:** a current text of Ireland's Taxes Consolidation Act 1997.
- **Not ingested, by design:** the 2021 wording of Lithuania's income tax law (the adapter keeps versions from 2022, `EUROMOD_WINDOW_START`).
- **Not ingested, needs article ids:** France's Code de la sécurité sociale art. R821-2 and D834-1.

## Summary

| Country | Parameters | Examined | Not found | Missing act ingested since, re-run needed | Names an act not in the corpus | Act held, needed version missing | Every act named is in the corpus | Names no act | Not legislation |
|---|---|---|---|---|---|---|---|---|---|
| Spain | 1219 | 930 | 304 | 19 | 52 | 0 | 155 | 27 | 51 |
| France | 730 | 356 | 30 | 0 | 4 | 0 | 18 | 6 | 2 |
| Ireland | 582 | 56 | 21 | 1 | 0 | 5 | 11 | 0 | 4 |
| Lithuania | 152 | 117 | 8 | 0 | 0 | 2 | 3 | 2 | 1 |
| Netherlands | 528 | 154 | 34 | 0 | 0 | 0 | 28 | 0 | 6 |
| **All** | 3211 | 1613 | 397 | 20 | 56 | 7 | 215 | 35 | 64 |

How to read the six groups:

- **Missing act ingested since, re-run needed:** the act it named was added to the corpus on 26 November 2026 (see the update below). The parameter still counts as not found until it is run again.
- **Names an act that is not in the corpus:** the clearest ingestion candidates.
- **Act held, needed version missing:** the act is there, but not as it read on the date needed. Set by hand, so only the cases I checked are counted; more may be hidden in the next group.
- **Every act it names is in the corpus:** ingesting more will probably not fix these; the problem is in finding or deriving the value, or the needed version is missing.
- **Names no act:** the system described what it was looking for but could not name it. Often a yearly regional order or resolution.
- **Not legislation:** EUROMOD's own conventions (for example unused tax-bracket slots), statistics, or administrative schemes.

## Acts named most often that are not in the corpus

| Country | Region | Act | Parameters naming it |
|---|---|---|---|
| ES | País Vasco | Norma Foral 33/2013 | 18 |
| ES | País Vasco | Norma Foral 13/2013 | 17 |
| ES | País Vasco | Norma Foral 3/2014 | 17 |
| ES | Cantabria | Decreto 23/2007 | 9 |
| ES | País Vasco | Decreto 30/2015 | 4 |
| ES | Castilla-La Mancha | Decreto 80/2012 | 4 |
| ES | Cataluña | Decreto 151/2009 | 4 |
| ES | País Vasco | Decreto 27/2023 | 3 |
| ES | Andalucía | Decreto 137/2002 | 2 |
| FR | — | Code de la sécurité sociale, art. R821-2 | 1 |
| FR | — | Code de la sécurité sociale, art. D834-1 | 1 |

Spanish acts named by a single parameter are in `acts_named.csv`. Two notes on this table:

- Ireland's Taxes Consolidation Act 1997 does not appear because it *is* in the corpus, but only as enacted in 1997 (counted under "needed version missing"). 5 Irish parameters need its current text.
- The three Basque *normas forales* (33/2013 Álava, 13/2013 Bizkaia, 3/2014 Gipuzkoa) are named together by the same parameters.

## Documents the system tried to ingest during these runs and failed

| Country | Failure | Document | Parameters affected |
|---|---|---|---|
| ES | embeddings build failed | — | 8 |
| ES | ingest failed | — | 1 |
| FR | ingest failed | `JORFTEXT000051168090` | 1 |
| IE | web search unavailable (Tavily limit) | — | 2 |
| LT | ingest failed | `0e9b972180d211ef84ff9693ecd03ff5/asr` | 1 |
| LT | ingest failed | `0eccee1365fc11efad96fef38de4d94a/asr` | 1 |
| LT | ingest failed | `10464950a98d11f09acade6e6b5e7456/asr` | 1 |
| LT | ingest failed | `16b6df20761e11e8a76a9c274644efa9/asr` | 1 |
| LT | ingest failed | `459ed7900d1a11ea8649a5fd254c4864/asr` | 1 |
| LT | ingest failed | `46060d509f1711ee8172b53a675305ab/asr` | 1 |
| LT | ingest failed | `47e3e8704ead11ec86bdcb0a6d573b32/asr` | 1 |
| LT | ingest failed | `53a7d010a90611f09acade6e6b5e7456/asr` | 1 |
| LT | ingest failed | `5c671151173811eea9b3de7dd350a34e/asr` | 1 |
| LT | ingest failed | `6768b5401ff711eaadfcfdb735b57421/asr` | 1 |
| LT | ingest failed | `948cf420b68011f09105e65d686755d5/asr` | 1 |
| LT | ingest failed | `b4d7b6422f1111efb121d2fe3a0eff27/asr` | 1 |
| LT | ingest failed | `c08fb2427b6b11e89188e16a6495e98c/asr` | 1 |
| LT | ingest failed | `c65aa612c5d911f08962cdb35f3f1615/asr` | 2 |
| LT | ingest failed | `d61544101d4e11e4988dd8c7447f8ac5/asr` | 1 |
| LT | ingest failed | `f6d5529021d911efb121d2fe3a0eff27/asr` | 1 |

## Spain: 304 parameters

Mostly from the full-country run of 10–11 November 2026, which predates the regional-gazette work of 18 November.

### National (33: 1 act ingested since, 26 name only acts in the corpus, 2 name no act, 4 not legislation)

- **`$IPREM`** — Index used for the calculation of social benefits (IPREM) - monthly *(Every act it names is in the corpus.)*
  - In the corpus: Ley 31/2022
  - Asked for: Disposición adicional de la Ley 31/2022, de 23 de diciembre, de Presupuestos Generales del Estado para el año 2023, relativa a la determinación del IPREM para 2023, y norma que mantenga o modifique sus cuantías para 2025 (Ley de Presupuestos Generales del Estado para 2025, si se hubiera aprobado, o norma de prórroga presupuestaria aplicable).
  - Asked for: Disposición adicional nonagésima de la Ley 31/2022, de 23 de diciembre, de Presupuestos Generales del Estado para el año 2023 (determinación del IPREM para 2023).
  - (+1 more in the CSV)
- **`$IRSC`** — Index used for the calculation of social benefits in Catalonia IRSC (Indicador de Renda de Suficiencia de Catalunya) - monthly *(Names no act by number or title.)*
  - Asked for: Norma de la Generalitat de Catalunya que fija o actualiza la cuantía del Indicador de Renda de Suficiència de Catalunya (IRSC) aplicable en 2025; en particular, la Llei de pressupostos de la Generalitat de Catalunya per a 2025 o, si los presupuestos estaban prorrogados, la disposición con rango de ley o el acuerdo normativo que establezca la actualización del IRSC para 2025.
  - Asked for: Llei de pressupostos de la Generalitat de Catalunya per al 2025 (disposició o annex que fixa l’Indicador de renda de suficiència de Catalunya, IRSC)
- **`$UB_QperMin`** — Qualifying period: min no of months in work *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Real Decreto Legislativo 8/2015
  - Asked for: artículo 266 del texto refundido de la Ley General de la Seguridad Social, aprobado por Real Decreto Legislativo 8/2015 (requisito de cotización para el acceso a la prestación contributiva por desempleo)
  - Asked for: EUROMOD country report or model documentation for Spain (ES), bunct_es/HHoT_un, specifying how the 360-day minimum contribution requirement is represented as months in the qualifying-period parameter.
- **`$tscag_er_rate2`** — Employer Contribution: unemployment (desempleo) *(Every act it names is in the corpus.)*
  - In the corpus: Ley 31/2022; Orden 178/2025
  - Asked for: Artículo 122 de la Ley 31/2022, de 23 de diciembre, de Presupuestos Generales del Estado para el año 2023 (vigente por prórroga presupuestaria en 2025), sobre bases y tipos de cotización a la Seguridad Social, Desempleo, Fondo de Garantía Salarial y Formación Profesional; en particular, el tipo de desempleo aplicable al Sistema Especial para Trabajadores por Cuenta Ajena Agrarios.
  - Asked for: Orden PJC/178/2025, de 25 de febrero, por la que se desarrollan las normas legales de cotización a la Seguridad Social, desempleo, protección por cese de actividad, Fondo de Garantía Salarial y formación profesional para el ejercicio 2025
- **`$tscft_ee_lim1`** — Employee Contribution lim1:  additional solidarity contribution *(Every act it names is in the corpus.)*
  - In the corpus: Real Decreto-ley 1/2025; Orden 178/2025
  - Asked for: Orden anual por la que se desarrollan las normas legales de cotización a la Seguridad Social para el ejercicio 2025, que fija la base máxima de cotización del Régimen General.
  - Asked for: el artículo 66 del Real Decreto-ley 1/2025, de 28 de enero, por el que se aprueban medidas urgentes en materia económica, de transporte, de Seguridad Social, y para hacer frente a situaciones de vulnerabilidad
  - (+1 more in the CSV)
- **`$tscft_er_lim3`** — Employer Contribution lim3:  additional solidarity contribution *(Every act it names is in the corpus.)*
  - In the corpus: Orden 178/2025
  - Asked for: Orden PJC/178/2025, de л?
  - Asked for: Orden PJC/178/2025, de 25 de febrero, por la que se desarrollan las normas legales de cotización a la Seguridad Social, desempleo, protección por cese de actividad, Fondo de Garantía Salarial y formación profesional para el ejercicio 2025; disposición que fija las bases máximas de cotización.
- **`$tscft_ftbs_minamt5`** — Workers under eighteen years of age, whatever their category may be (Trabajadores menores de 18 años, cualquiera que sea su categoría profesional) *(Every act it names is in the corpus.)*
  - In the corpus: Orden 178/2025
  - Asked for: Orden PJC/178/2025, de 25 de febrero, por la que se desarrollan las normas legales de cotización a la Seguridad Social, desempleo, protección por cese de actividad, Fondo de Garantía Salarial y formación profesional para el ejercicio 2025 (bases mínimas de cotización del Régimen General).
- **`$tscpt_ptbs_minamt1`** — Engineers and those with a university degree (Ingenieros y licenciados), Aged 18+ and With tertiary education, and Occupation: 1 Senior officials and managers, or 2 Professionals - Hourly contribution base *(Every act it names is in the corpus.)*
  - In the corpus: Orden 178/2025
  - Asked for: Orden PJC/178/2025, de 25 de febrero, por la que se desarrollan las normas legales de cotización a la Seguridad Social, desempleo, protección por cese de actividad, Fondo de Garantía Salarial y formación profesional para el ejercicio 2025 (precepto que fija las bases mínimas por hora aplicables a los contratos a tiempo parcial).
  - Asked for: La Orden PJC/178/2025, de 25 de febrero, artículo 38, en su texto íntegro, y cualquier disposición que lo modifique para 2025, en cuanto establezcan las bases mínimas por hora aplicables a los contratos a tiempo parcial por grupo de cotización.
- **`$tscpt_ptbs_minamt2`** — Technical engineers, skilled personnel and qualified assistants (Ingenieros Técnicos, Peritos y Ayudantes titulados), Aged 18+ and Without tertiary education, and Occupation: 1 Senior officials and managers, or 2 Professionals - Hourly contribution base *(Every act it names is in the corpus.)*
  - In the corpus: Orden 178/2025
  - Asked for: Orden PJC/178/2025, de 25 de febrero, por la que se desarrollan las normas legales de cotización a la Seguridad Social, desempleo, protección por cese de actividad, Fondo de Garantía Salarial y formación profesional para el ejercicio 2025, artículo sobre bases mínimas por hora para contratos a tiempo parcial (probablemente artículo 37).
  - Asked for: Orden PJC/178/2025, de 25 de febrero, artículo 37, sobre bases mínimas por horas aplicables a los contratos de trabajo a tiempo parcial en 2025
- **`$tscpt_ptbs_minamt3`** — Administrative and workshop managers (Jefes Administrativos y de Taller), Aged 18+, and With tertiary education, and Occupation is not: 1 Senior officials and managers, or 2 Professionals - Hourly contribution base *(Every act it names is in the corpus.)*
  - In the corpus: Orden 178/2025; Real Decreto 87/2025
  - Asked for: Artículo 37 de la Orden PJC/178/2025, de 25 de febrero, por la que se desarrollan las normas legales de cotización a la Seguridad Social, desempleo, protección por cese de actividad, Fondo de Garantía Salarial y formación profesional para el ejercicio 2025, relativo a las bases mínimas por hora de los contratos a tiempo parcial.
  - Asked for: Real Decreto 87/2025, de 11 de febrero, por el que se fija el salario mínimo interprofesional para 2025 (si se necesita determinar la cuantía horaria a partir de la regla de actualización automática).
- **`$bch00_amt1`** — Amount per child aged 0-17 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 35/2007; Real Decreto Legislativo 8/2015; Ley 19/2021
  - Asked for: The BOE provision introducing age-differentiated amounts for the prestación familiar por hijo a cargo with effect from 1 January 2008 (and any subsequent provisions governing those age-band amounts).
  - Asked for: Ley 35/2007, de 15 de noviembre, por la que se modifica la Ley  General de la Seguridad Social en materia de prestaciones familiares, disposición final segunda (modificación del artículo 182 bis y régimen aplicable desde 2008).
  - (+2 more in the CSV)
- **`$bunct_my1`** — Duration in months *(Every act it names is in the corpus.)*
  - In the corpus: Real Decreto 625/1985; Real Decreto Legislativo 8/2015
  - Asked for: la disposición reglamentaria aplicable a la prestación contributiva por desempleo que establezca cómo convertir los períodos de prestación expresados en días en meses; en particular, las disposiciones vigentes del Real Decreto 625/1985, de 2 de abril, sobre prestación contributiva por desempleo (no la regla de su artículo 8 relativa al subsidio)
  - Asked for: Normativa reglamentaria vigente de desarrollo del artículo 269 del texto refundido de la Ley General de la Seguridad Social (Real Decreto Legislativo 8/2015), en cuanto establezca expresamente la duración en meses de la prestación contributiva por desempleo para el tramo de cotización de 360 días.
- **`$bunct_my10`** — Duration in months *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: Informe de país de EUROMOD para España, tabla de duración de la prestación contributiva por desempleo (versión aplicable al año 2025), que indique la conversión de los tramos de días a meses.
  - Asked for: Informe del país de España para EUROMOD correspondiente al año 2025, tabla de duración de la prestación contributiva por desempleo (tramo de cotización de 1.980–2.159 días)
  - (+1 more in the CSV)
- **`$bunct_my11`** — Duration in months *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: Informe de país de EUROMOD para España (Country Report ES), apartado sobre la duración máxima de la prestación contributiva por desempleo, que indique su duración en meses.
  - Asked for: Norma española aplicable a la prestación contributiva por desempleo que establezca expresamente la equivalencia en meses del período máximo de 720 días (si existe).
  - (+2 more in the CSV)
- **`$bunct_my4`** — Duration in months *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: Documentación metodológica del Country Report de EUROMOD España que establece la conversión de los días de duración de la prestación contributiva por desempleo a meses para la escala de duración de bunct_es/SchedCalc.
  - Asked for: EUROMOD España Country Report, unemployment benefit duration schedule (the row for 900–1,079 contribution days and its days-to-months presentation)
- **`$bunct_my5`** — Duration in months *(Every act it names is in the corpus.)*
  - In the corpus: Real Decreto Legislativo 8/2015
  - Asked for: Country Report for Spain, table “benefit duration: basic entitlement” (duration schedule), stating the fifth-band duration in months
  - Asked for: La disposición reglamentaria vigente que establezca la conversión de los días de duración de la prestación contributiva por desempleo en meses, si existe; en particular, la norma aplicable de desarrollo del artículo 269 del texto refundido de la Ley General de la Seguridad Social (Real Decreto Legislativo 8/2015, de 30 de octubre).
- **`$bunmt_amt`** — Benefit amount as percentage of IPREM *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Real Decreto-ley 16/2014.
  - In the corpus: Real Decreto Legislativo 8/2015; Real Decreto-ley 16/2014; Real Decreto-ley 1/2011; Real Decreto-ley 2/2024
  - Asked for: Texto refundido de la Ley General de la Seguridad Social, aprobado por Real Decreto Legislativo 8/2015, artículos 274 y siguientes y disposiciones adicionales sobre subsidios por desempleo, en la redacción vigente a 1 de julio de 2025
  - Asked for: Normativa reguladora vigente a 1 de julio de 2025 del subsidio extraordinario por desempleo y del Programa de Activación para el Empleo (Real Decreto-ley 16/2014, de 19 de diciembre, y sus modificaciones)
  - (+3 more in the CSV)
- **`$poacm_minamt2`** — Minimum pension: Aged <  65 and with non dependant partner *(Every act it names is in the corpus.)*
  - In the corpus: Real Decreto 316/2025
  - Asked for: Anexo I del Real Decreto 316/2025, de 15 de abril, relativo a las cuantías mínimas de las pensiones contributivas para 2025.
  - Asked for: Real Decreto 316/2025, de 15 de abril, sobre revalorización de las pensiones del sistema de la Seguridad Social para el ejercicio 2025, anexo I (cuantías mínimas de las pensiones contributivas de la Seguridad Social).
- **`$poacm_minamt3`** — Minimum pension: Aged >= 65 and with dependant partner *(Every act it names is in the corpus.)*
  - In the corpus: Real Decreto 316/2025; Real Decreto-ley 1/2025
  - Asked for: Anexo I del Real Decreto 316/2025, de 15 de abril (cuantías mínimas de las pensiones contributivas de la Seguridad Social para 2025)
  - Asked for: Anexo I del Real Decreto-ley 1/2025, de 28 de enero, por el que se aprueban medidas urgentes en materia económica, de transporte, de Seguridad Social, y para hacer frente a situaciones de vulnerabilidad
- **`$poacm_minamt6`** — Minimum pension: Aged >=  65 and without partner *(Every act it names is in the corpus.)*
  - In the corpus: Real Decreto 316/2025
  - Asked for: Anexo I del Real Decreto 316/2025, citado en el artículo 9 del extracto, por el que se fijan las cuantías mínimas de las pensiones del sistema de la Seguridad Social para 2025
  - Asked for: Anexo I del Real Decreto 316/2025, de 15 de abril, sobre revalorización de las pensiones del sistema de la Seguridad Social, de las pensiones de Clases Pasivas del Estado y de otras prestaciones sociales públicas para el ejercicio 2025 (cuantías mínimas de las pensiones contributivas).
- **`$poanc_rent_amt`** — Complementary Benefit (housing rent) *(Every act it names is in the corpus.)*
  - In the corpus: Real Decreto-ley 1/2025
  - Asked for: La norma estatal de revalorización de las pensiones no contributivas y fijación de las cuantías de las prestaciones de la Seguridad Social para 2025, en la redacción vigente a 1 de julio de 2025 (disposición anual que establezca el complemento de pensión para el alquiler de vivienda a favor de los pensionistas de la Seguridad Social en su modalidad no contributiva).
  - Asked for: La norma con rango de ley que fije o actualice para 2025 la cuantía del complemento de pensión para el alquiler de vivienda de las pensiones no contributivas (disposición sobre cuantías de pensiones y prestaciones públicas para 2025; en particular, el artículo 65 del Real Decreto-ley 1/2025, de 28 de enero, y cualquier norma posterior que lo modifique o complete).
- **`$psuwdcm_minamt4`** — Minimum pension: Disability > 65% or Aged >= 65 *(Every act it names is in the corpus.)*
  - In the corpus: Real Decreto 316/2025
  - Asked for: Real Decreto 316/2025, de 15 de abril, por el que se regula la limitación de la cuantía inicial de las pensiones públicas y la revalorización de las pensiones públicas del sistema de la Seguridad Social y de Clases Pasivas para el ejercicio 2025, anexo I (cuantías mínimas de las pensiones contributivas de la Seguridad Social para 2025).
  - Asked for: Anexo I del Real Decreto 316/2025, de 15 de abril, sobre revalorización de las pensiones del sistema de la Seguridad Social para el ejercicio 2025 (cuantías mínimas de las pensiones contributivas, apartado de pensión de viudedad).
- **`$psuwdcm_minamt5`** — Minimum pension: with dependant children *(Every act it names is in the corpus.)*
  - In the corpus: Real Decreto 316/2025; Real Decreto-ley 1/2025
  - Asked for: Anexo I del Real Decreto 316/2025, de 15 de abril, por el que se establecen las cuantías mínimas de las pensiones contributivas de la Seguridad Social para 2025.
  - Asked for: Anexo I del Real Decreto-ley 1/2025, de 28 de enero, por el que se aprueban medidas urgentes en materia económica, de transporte, de Seguridad Social, y para hacer frente a situaciones de vulnerabilidad (cuantías mínimas de las pensiones contributivas del sistema de la Seguridad Social para 2025).
- **`$tin_mortgtc_rate2`** — Mortgage tax credit: rate 2 - National *(Every act it names is in the corpus.)*
  - In the corpus: Ley 35/2006
  - Asked for: Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, artículo 68.1, texto vigente a 1 de julio de 2025
- **`$tin_mortgtc_regrate1`** — Mortgage tax credit: rate 1 - Regional *(Every act it names is in the corpus.)*
  - In the corpus: Ley 35/2006; Ley 22/2009
  - Asked for: Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, artículo 78 (tramo autonómico de la deducción por inversión en vivienda habitual), en la redacción aplicable a 1 de julio de 2025
  - Asked for: Artículo 78.2 de la Ley 35/2006, del Impuesto sobre la Renta de las Personas Físicas, en su redacción vigente a 31 de diciembre de 2012 (tipo general del tramo autonómico)
  - (+1 more in the CSV)
- **`$tin_renttc_lim1`** — Rent tax credit: income limit 1 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 35/2006
  - Asked for: Disposición transitoria decimoquinta de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas (Deducción por alquiler de la vivienda habitual), texto consolidado vigente en 2025.
  - Asked for: Artículo 68.7 de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, en su redacción vigente a 31 de diciembre de 2014, aplicable por el régimen transitorio de la deducción por alquiler de vivienda habitual.
- **`$tin_renttc_lim2`** — Rent tax credit: income limit 2 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 35/2006; Ley 39/2010; Ley 26/2014
  - Asked for: Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, artículo 68.7 (deducción por alquiler de la vivienda habitual) y disposición transitoria decimoquinta (régimen transitorio aplicable a contratos anteriores al 1 de enero de 2015), en la redacción vigente a 1 de julio de 2025
  - Asked for: Ley 39/2010, de 22 de diciembre, de Presupuestos Generales del Estado para 2011, artículo 69.1, que modificó con efectos desde 1 de enero de 2011 los límites de la deducción estatal por alquiler de vivienda habitual
  - (+1 more in the CSV)
- **`$tin_renttc_maxamt`** — Rent tax credit: expenditure limit *(Every act it names is in the corpus.)*
  - In the corpus: Ley 35/2006
  - Asked for: Disposición transitoria decimoquinta de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, texto consolidado vigente en 2025 (deducción por alquiler de la vivienda habitual).
  - Asked for: Artículo 68.7 de la Ley 35/2006, de 28 de noviembre, en su redacción vigente a 31 de diciembre de 2014, aplicable conforme al régimen transitorio de la deducción por alquiler de vivienda habitual.
  - (+2 more in the CSV)
- **`$tin_renttc_rate2`** — Rent tax credit: rate 2 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 35/2006
  - Asked for: Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, disposición transitoria decimoquinta (deducción por alquiler de la vivienda habitual; contratos celebrados antes del 1 de enero de 2015).
  - Asked for: Artículo 68.7 de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, en su redacción vigente a 31 de diciembre de 2014.
- **`$tin_untc_amt`** — Universal tax credit: amount *(Every act it names is in the corpus.)*
  - In the corpus: Ley 35/2006; Ley 39/2010
  - Asked for: Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, texto consolidado vigente a 1 de julio de 2025, incluidas sus disposiciones sobre deducciones de la cuota diferencial
  - Asked for: Ley 39/2010, de 22 de diciembre, de Presupuestos Generales del Estado para el año 2011, disposición derogatoria o modificativa relativa a la deducción de 400 euros del artículo 80 bis de la Ley 35/2006
- **`$tin_untc_lim1`** — Universal tax credit: income limit 1 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 35/2006; Ley 26/2014
  - Asked for: Texto consolidado de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, artículo 80 bis («Deducción por obtención de rendimientos del trabajo o de actividades económicas»), incluidas sus disposiciones de modificación y derogación y la versión vigente a 1 de julio de 2025.
  - Asked for: La redacción histórica del artículo 80 bis de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, que establecía la deducción de 400 euros y sus límites de renta (incluida la redacción aplicable antes de su supresión por el artículo 1.55 de la Ley 26/2014, de 27 de noviembre).
- **`$tin_untc_rate`** — Universal tax credit: withdrawal rate *(Every act it names is in the corpus.)*
  - In the corpus: Ley 26/2014; Ley 35/2006
  - Asked for: Ley 26/2014, de 27 de noviembre, por la que se modifican la Ley 35/2006, de 28 de noviembre, del IRPF, y otras normas tributarias y del sistema de protección social (including its repeal/amendment of artículo 80 bis, effective 1 January 2015)
  - Asked for: Texto refundido/consolidated version of la Ley 35/2006, de 28 de noviembre, del IRPF, in force on 1 July 2025, especially article 80 bis and the repeal provisions affecting it
  - (+1 more in the CSV)
- **`$tpr_rate`** *(Names no act by number or title.)*
  - Asked for: La ordenanza fiscal municipal reguladora del Impuesto sobre Bienes Inmuebles aplicable en 2025 (municipality-specific; needed if tpr_es represents IBI)
  - Asked for: La normativa autonómica aplicable en 2025 sobre la modalidad de Actos Jurídicos Documentados del Impuesto sobre Transmisiones Patrimoniales y Actos Jurídicos Documentados (needed if tpr_es represents AJD)
  - (+2 more in the CSV)

### Cantabria (33: 10 name an act not in the corpus, 22 name only acts in the corpus, 1 name no act)

- **`$bchrg_reg13_amt1`** — amount1 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 23/2007
  - Asked for: La norma de la Comunidad Autónoma de Cantabria reguladora de la ayuda económica por nacimiento o adopción de segundo hijo o sucesivo, en su versión vigente a 1 de julio de 2025 (decreto u orden autonómica que establezca la cuantía y los tramos de renta)
  - Asked for: En su caso, la orden de la Consejería competente de Cantabria que convoque o actualice para 2025 la ayuda económica por nacimiento o adopción de segundo hijo o sucesivo
  - (+1 more in the CSV)
- **`$bchrg_reg13_amt2`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 23/2007
  - Asked for: Normativa de la Comunidad Autónoma de Cantabria reguladora de las ayudas económicas por nacimiento o adopción de hijo y sus cuantías por tramos de ingresos, en la redacción vigente a 1 de julio de 2025
  - Asked for: Orden o resolución de convocatoria de la Comunidad Autónoma de Cantabria para 2025 de ayudas por nacimiento o adopción, si las cuantías se concretan o actualizan anualmente
  - (+1 more in the CSV)
- **`$bchrg_reg13_amt3`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 23/2007
  - Asked for: Decreto 23/2007, de 1 de marzo, por el que se establecen las ayudas económicas a las madres por nacimiento o adopción de segundo o sucesivo hijo y por parto o adopción múltiples, en su redacción vigente a 1 de julio de 2025
  - Asked for: Las disposiciones autonómicas de Cantabria que modifiquen o actualicen para 2025 las cuantías y tramos de ingresos de las ayudas reguladas por el Decreto 23/2007 (incluida, en su caso, la orden anual de convocatoria)
  - (+1 more in the CSV)
- **`$bchrg_reg13_amt4`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 23/2007
  - Asked for: La norma autonómica de Cantabria reguladora de las ayudas económicas a madres por nacimiento o adopción de segundo o sucesivos hijos y por parto o adopción múltiple, en su texto vigente a 1 de julio de 2025 (incluidas sus disposiciones de actualización de cuantías).
  - Asked for: La orden o resolución de Cantabria que fije o convoque para 2025 las cuantías de dichas ayudas, si se establecen anualmente.
  - (+1 more in the CSV)
- **`$bchrg_reg13_amt5`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 23/2007
  - Asked for: Decreto 23/2007, de 1 de marzo, por el que se regula la concesión de ayudas económicas a las familias por nacimiento o adopción de hijos en Cantabria, en su redacción vigente a 1 de julio de 2025; including any modifying or implementing Cantabria acts/orders in force on that date
  - Asked for: Decreto 23/2007, de 16 de marzo, por el que se establecen y regulan las ayudas económicas para apoyar a las familias por hijos nacidos o adoptados en Cantabria, en su redacción vigente a 1 de julio de 2025, incluidas sus modificaciones posteriores.
- **`$bchrg_reg13_amt6`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 23/2007
  - Asked for: Decreto 23/2007, de 8 de marzo, por el que se regula la concesión de ayudas económicas a familias con hijos nacidos o adoptados en Cantabria, including any amendments in force on 1 de julio de 2025
  - Asked for: Convocatoria u orden de la Consejería competente en materia de servicios sociales de Cantabria reguladora de las ayudas económicas por nacimiento o adopción múltiple para 2025, if the amount is set annually
  - (+2 more in the CSV)
- **`$bchrg_reg13_amt7`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 1335/2005
  - Asked for: el real decreto que fija el salario mínimo interprofesional para 2025, necesario para cuantificar la prestación estatal por parto o adopción múltiples a la que remite el artículo 26 del Decreto 1335/2005; la normativa de Cantabria que establezca, en su caso, el importe anual específico de la prestación means-tested descrita
  - Asked for: Normativa autonómica de Cantabria vigente en 2025 que regula la prestación económica sometida a límites de ingresos por nacimiento o adopción múltiple (decreto regulador y sus modificaciones, en particular la disposición que fija el importe para partos/adopciones triples o de orden superior).
  - (+1 more in the CSV)
- **`$bchrg_reg13_lim1`** — limit1 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 23/2007
  - Asked for: Decreto 23/2007, de 8 de marzo, por el que se establecen las ayudas económicas a las madres por nacimiento o adopción de segundo o sucesivo hijo, así como por parto o adopción múltiples, de Cantabria (texto vigente y sus modificaciones).
  - Asked for: Normativa vigente de Cantabria que regula las ayudas económicas a las familias por nacimiento o adopción de hijos y por parto o adopción múltiple (incluida su versión consolidada vigente a 1 de julio de 2025)
  - (+1 more in the CSV)
- **`$bchrg_reg13_lim2`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 23/2007
  - Asked for: Decreto de Cantabria que regula las ayudas económicas a las familias por nacimiento o adopción de hijos, en su versión vigente en 2025 (incluidos los preceptos que establecen los límites de ingresos para el segundo hijo, partos múltiples o familias numerosas)
  - Asked for: Convocatoria u orden de Cantabria aplicable en 2025 para las ayudas económicas a las familias por nacimiento o adopción de hijos, si fija o actualiza los límites de ingresos
  - (+2 more in the CSV)
- **`$bchrg_reg13_lim3`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 23/2007
  - Asked for: la norma autonómica de Cantabria vigente en 2025 que regula la prestación económica por nacimiento o adopción de segundo hijo o sucesivos, o por parto/adopción múltiple, y establece sus límites de renta; en particular, el artículo o disposición vigente que fija el límite ampliado para familias numerosas u otro supuesto especial
  - Asked for: Decreto de Cantabria 23/2007, de 1 de marzo, por el que se establecen y regulan las ayudas económicas a las familias por hijo nacido o adoptado, en su redacción vigente a 1 de julio de 2025 (incluidas las disposiciones que fijan los límites de ingresos para el segundo nacimiento y los supuestos de parto múltiple).
  - (+1 more in the CSV)
- **`$poanc_rg13_amt1`** — Region: Cantabria *(Every act it names is in the corpus.)*
  - In the corpus: Ley 2/2024
  - Asked for: Ley de Presupuestos Generales de la Comunidad Autónoma de Cantabria para 2025, including any provision on regional complements to non-contributory pensions
  - Asked for: Normativa autonómica de Cantabria vigente a 1 de julio de 2025 que, en su caso, establezca un complemento autonómico para perceptores de pensiones no contributivas (ley o decreto regulador y su disposición de cuantías para 2025)
  - (+2 more in the CSV)
- **`$poanc_rg13_amt2`** — Region: Cantabria *(Names no act by number or title.)*
  - Asked for: Norma de Cantabria vigente a 1 de julio de 2025 que establezca el complemento regional de pensiones no contributivas (ley o decreto regulador y, si su importe se fija anualmente, la orden o resolución de cuantías para 2025).
  - Asked for: Ley de Cantabria de Presupuestos Generales de la Comunidad Autónoma de Cantabria para 2025, en la medida en que fije la cuantía del complemento regional.
  - (+1 more in the CSV)
- **`$tin_depallrg13_amt2`** — Cantabria Family Tax Allowance (Minimo Familiar): amount per dependent parent *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008
  - Asked for: Decreto Legislativo 62/2008, de 19 de junio, por el que se aprueba el texto refundido de la Ley de Medidas Fiscales en materia de Tributos cedidos por el Estado de Cantabria, en la redacción vigente a 1 de julio de 2025 (disposición sobre el mínimo familiar por ascendientes).
- **`$tin_rg13_rate1`** — Region Cantabria: rate 1 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008; Ley 2/2024
  - Asked for: Decreto Legislativo 62/2008, de 19 de junio, por el que se aprueba el texto refundido de la Ley de Medidas Fiscales en materia de Tributos cedidos por el Estado, en su redacción vigente a 1 de julio de 2025 (escala autonómica del IRPF de Cantabria); and the Cantabrian law amending that scale for 2025, if applicable.
  - Asked for: Texto refundido de la Ley de Medidas Fiscales en materia de Tributos Cedidos por el Estado, aprobado por Decreto Legislativo 62/2008, de 19 de junio, en su redacción vigente a 1 de julio de 2025 (escala autonómica del IRPF)
  - (+1 more in the CSV)
- **`$tin_rg13_rate10`** — Region Cantabria: rate 10 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008; Ley 35/2006
  - Asked for: Artículo del texto refundido de la Ley de Cantabria de medidas fiscales en materia de tributos cedidos por el Estado que establece la escala autonómica del IRPF, en la redacción vigente en 2025 (aprobado por Decreto Legislativo 62/2008, de 19 de junio, y sus modificaciones vigentes).
  - Asked for: Ley de Cantabria de Presupuestos Generales de la Comunidad Autónoma de Cantabria para 2025, en cuanto modifique la escala autonómica del IRPF.
  - (+2 more in the CSV)
- **`$tin_rg13_rate3`** — Region Cantabria: rate 3 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008; Ley 3/2023
  - Asked for: Decreto Legislativo 62/2008, de 19 de junio, por el que se aprueba el texto refundido de la Ley de Medidas Fiscales en materia de Tributos Cedidos por el Estado, artículo 2 (escala autonómica del IRPF), en la redacción vigente a 1 de julio de 2025
  - Asked for: Ley de Cantabria 3/2023, de 26 de diciembre, de Medidas Fiscales y Administrativas, disposición que modifica la escala autonómica del IRPF para 2024
  - (+1 more in the CSV)
- **`$tin_rg13_rate4`** — Region Cantabria: rate 4 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008; Ley 10/2013; Ley 6/2015
  - Asked for: Decreto Legislativo 62/2008, de 19 de junio, por el que se aprueba el texto refundido de la Ley de Medidas Fiscales en materia de Tributos Cedidos por el Estado, artículo que establece la escala autonómica del IRPF, en su redacción vigente a 1 de julio de 2025
  - Asked for: Las leyes de Cantabria de medidas fiscales que hayan modificado esa escala y estuvieran vigentes a 1 de julio de 2025
  - (+1 more in the CSV)
- **`$tin_rg13_rate5`** — Region Cantabria: rate 5 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008; Ley 2/2024
  - Asked for: Texto refundido de la Ley de Medidas Fiscales en materia de Tributos Cedidos por el Estado, aprobado por Decreto Legislativo 62/2008, de 19 de junio, artículo 10, en su redacción vigente a 1 de enero de 2025 (escala autonómica del IRPF).
  - Asked for: Ley de Cantabria 2/2024, de 23 de diciembre, de Medidas Fiscales y Administrativas para 2025, disposiciones modificativas del artículo 10 del Decreto Legislativo 62/2008, de 19 de junio, si las hubiera.
  - (+1 more in the CSV)
- **`$tin_rg13_rate6`** — Region Cantabria: rate 6 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008; Ley 10/2013; Ley 6/2015
  - Asked for: Decreto Legislativo 62/2008, de 19 de junio, por el que se aprueba el texto refundido de la Ley de Medidas Fiscales en materia de Tributos cedidos por el Estado, artículo 10 (escala autonómica del IRPF), en su redacción vigente a 1 de julio de 2025; incluidas, si procede, las leyes de Cantabria modificativas vigentes para 2025.
  - Asked for: Texto consolidado vigente a 1 de julio de 2025 del artículo 10 del texto refundido de la Ley de Medidas Fiscales en materia de Tributos cedidos por el Estado, aprobado por Decreto Legislativo 62/2008, de 19 de junio, de Cantabria, incluida su modificación por la Ley de Cantabria 10/2013, de 27 de diciembre, de Medidas Fiscales y Administrativas, y por la Ley de Cantabria 6/2015, de 28 de diciembre, de Medidas Fiscales y Administrativas.
- **`$tin_rg13_rate7`** — Region Cantabria: rate 7 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008; Ley 3/2024
  - Asked for: Artículo 10 del texto refundido de la Ley de Medidas Fiscales en materia de Tributos Cedidos por el Estado, aprobado por Decreto Legislativo 62/2008, de 19 de junio, en su redacción vigente a 1 de julio de 2025
  - Asked for: Las leyes de medidas fiscales y administrativas de Cantabria que modificaron el artículo 10 del texto refundido para los ejercicios 2024 y 2025
  - (+2 more in the CSV)
- **`$tin_rg13_rate8`** — Region Cantabria: rate 8 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008
  - Asked for: Decreto Legislativo 62/2008, de 19 de junio, por el que se aprueba el texto refundido de la Ley de Medidas Fiscales en materia de Tributos cedidos por el Estado, artículo 10 (escala autonómica del IRPF), en su redacción vigente a 1 de julio de 2025; junto con las leyes de Cantabria de medidas fiscales y administrativas que modificaron ese artículo para los ejercicios 2024 y 2025.
  - Asked for: Texto refundido de la Ley de Medidas Fiscales en materia de Tributos Cedidos por el Estado de Cantabria, aprobado por Decreto Legislativo 62/2008, de 19 de junio, artículo 10, en la redacción vigente a 1 de julio de 2025 (escala autonómica del IRPF).
  - (+1 more in the CSV)
- **`$tin_rg13_rate9`** — Region Cantabria: rate 9 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008
  - Asked for: Decreto Legislativo 62/2008, de 19 de junio, por el que se aprueba el texto refundido de la Ley de Medidas Fiscales en materia de Tributos Cedidos por el Estado (texto consolidado vigente a 1 de julio de 2025), artículo 10, escala autonómica del IRPF; including any Cantabria amending law in force by that date that amended the scale.
- **`$tin_rg13_upthres1`** — Region Cantabria: limit 1 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008; Ley 2/2024
  - Asked for: Artículo 10 del texto refundido de la Ley de Medidas Fiscales en materia de Tributos cedidos por el Estado, aprobado por Decreto Legislativo 62/2008, de 19 de junio, de Cantabria, en su redacción vigente a 1 de julio de 2025
  - Asked for: Ley de Cantabria 2/2024, de 23 de diciembre, de Presupuestos Generales de la Comunidad Autónoma de Cantabria para 2025, en cuanto pudiera modificar la escala autonómica del IRPF
  - (+1 more in the CSV)
- **`$tin_rg13_upthres3`** — Region Cantabria: limit 3 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008
  - Asked for: Texto refundido de la Ley de Medidas Fiscales en materia de Tributos Cedidos por el Estado de Cantabria, aprobado por Decreto Legislativo 62/2008, de 19 de junio, disposición vigente a 1 de julio de 2025, en la parte que establece la escala autonómica del IRPF aplicable a la base liquidable general (incluidas sus modificaciones posteriores).
- **`$tin_rg13_upthres4`** — Region Cantabria: limit 4 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 5/2011; Decreto Legislativo 62/2008; Ley 3/2023; Ley 3/2024
  - Asked for: Ley de Cantabria 5/2011, de 29 de diciembre, de medidas fiscales y administrativas (disposición que regula o modifica la escala autonómica del IRPF de Cantabria, texto vigente a 1 de julio de 2025)
  - Asked for: Norma de Cantabria publicada para el ejercicio 2025 que, en su caso, modifique la escala autonómica del IRPF: ley de medidas fiscales y administrativas o ley de presupuestos generales de la Comunidad Autónoma de Cantabria para 2025
  - (+1 more in the CSV)
- **`$tin_rg13_upthres5`** — Region Cantabria: limit 5 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008; Ley 10/2013
  - Asked for: Artículo 10 del texto refundido de la Ley de Medidas Fiscales en materia de Tributos cedidos por el Estado, aprobado por Decreto Legislativo 62/2008, de 19 de junio, en su redacción vigente a 1 de julio de 2025 (escala autonómica del IRPF de Cantabria).
  - Asked for: La ley de Cantabria de medidas fiscales y administrativas aplicable al ejercicio 2025, en cuanto modifique la escala autonómica del IRPF del artículo 10 del texto refundido aprobado por Decreto Legislativo 62/2008.
  - (+1 more in the CSV)
- **`$tin_rg13_upthres6`** — Region Cantabria: limit 6 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008
  - Asked for: Artículo 10 del texto refundido de la Ley de Medidas Fiscales en materia de Tributos cedidos por el Estado de Cantabria, aprobado por Decreto Legislativo 62/2008, de 19 de junio, en su redacción vigente a 1 de julio de 2025 (escala autonómica del IRPF).
  - Asked for: Decreto Legislativo 62/2008, de 19 de junio, por el que se aprueba el texto refundido de la Ley de Medidas Fiscales en materia de Tributos cedidos por el Estado, artículo 10 (texto consolidado vigente a 1 de julio de 2025, incluida la escala autonómica del IRPF de Cantabria)
  - (+1 more in the CSV)
- **`$tin_rg13_upthres7`** — Region Cantabria: limit 7 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008
  - Asked for: Texto refundido de la Ley de Medidas Fiscales en materia de Tributos cedidos por el Estado, aprobado por Decreto Legislativo 62/2008, de 19 de junio, en su redacción vigente a 1 de julio de 2025 (precepto que regula la escala autonómica del IRPF), incluidas las leyes de Cantabria que lo modifiquen.
  - Asked for: Decreto Legislativo 62/2008, de 19 de junio, por el que se aprueba el texto refundido de la Ley de Medidas Fiscales en materia de Tributos Cedidos por el Estado, artículo 2 (escala autonómica del IRPF), en su redacción vigente a 1 de julio de 2025; including any modifying Ley de Cantabria in force by that date.
- **`$tin_rg13_upthres8`** — Region Cantabria: limit 8 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008; Ley 2/2024
  - Asked for: Decreto Legislativo 62/2008, de 19 de junio, por el que se aprueba el texto refundido de la Ley de Medidas Fiscales en materia de Tributos Cedidos por el Estado, disposición relativa a la escala autonómica del IRPF, en la redacción vigente a 1 de julio de 2025.
  - Asked for: Ley de Cantabria 2/2024, de 23 de diciembre, de Presupuestos Generales de la Comunidad Autónoma de Cantabria para el año 2025, y las disposiciones legales de Cantabria vigentes en 2025 que modifiquen dicha escala autonómica del IRPF.
- **`$tin_rg13_upthres9`** — Region Cantabria: limit 9 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008; Ley 10/2013
  - Asked for: Texto refundido de la Ley de Cantabria de medidas fiscales en materia de tributos cedidos por el Estado, aprobado por Decreto Legislativo 62/2008, de 19 de junio, artículo 10 (escala autonómica del Impuesto sobre la Renta de las Personas Físicas), en la redacción vigente a 1 de julio de 2025; en particular, las modificaciones aplicables de las leyes de medidas fiscales y administrativas de Cantabria.
  - Asked for: Decreto Legislativo 62/2008, de 19 de junio, por el que se aprueba el texto refundido de la Ley de Medidas Fiscales en materia de Tributos cedidos por el Estado, artículo 10, en su redacción consolidada vigente a 1 de julio de 2025 (escala autonómica del IRPF de Cantabria).
  - (+1 more in the CSV)
- **`$tintc_rg13_rent_amt_it`** — Cantabria rent tax credit amount it *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008
  - Asked for: Artículo 2 del Decreto Legislativo 62/2008, de 19 de junio, por el que se aprueba el texto refundido de la Ley de Medidas Fiscales en materia de Tributos Cedidos por el Estado, en su redacción vigente a 1 de julio de 2025 (deducción autonómica por arrendamiento de vivienda habitual).
  - Asked for: Decreto Legislativo 62/2008, de 19 de junio, por el que se aprueba el texto refundido de la Ley de Medidas Fiscales en materia de Tributos Cedidos por el Estado, artículo 2.1 (redacción vigente a 1 de julio de 2025).
- **`$tintc_rg13_rent_amt_jt`** — Cantabria rent tax credit amount jt *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008
  - Asked for: Decreto Legislativo 62/2008, de 19 de junio, por el que se aprueba el texto refundido de la Ley de Medidas Fiscales en materia de Tributos Cedidos por el Estado, artículo 2 (redacción vigente a 1 de julio de 2025), and the Cantabria law amending that article for 2025, if applicable.
  - Asked for: Ley de Cantabria de medidas fiscales y administrativas para 2025, en cuanto modifique el artículo 2 del Decreto Legislativo 62/2008
- **`$tintc_rg13_rent_lim_it`** — Cantabria rent tax credit limit jt *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 62/2008; Ley 3/2024
  - Asked for: Decreto Legislativo 62/2008, de 19 de junio, por el que se aprueba el texto refundido de la Ley de Medidas Fiscales en materia de Tributos Cedidos por el Estado, Cantabria (provisión sobre la deducción autonómica por arrendamiento de vivienda habitual en el IRPF), en su redacción vigente a 1 de julio de 2025.
  - Asked for: Ley de Cantabria 3/2024, de 23 de diciembre, de medidas fiscales y administrativas para 2025, disposición modificativa del Decreto Legislativo 62/2008, en su caso.

### País Vasco (26: 23 name an act not in the corpus, 1 name only acts in the corpus, 2 name no act)

- **`$bchrg_reg21_amt1`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 27/2023
  - Asked for: Decreto 27/2023, de 21 de febrero, de ayudas a las familias con hijas e hijos (Gobierno Vasco), y sus modificaciones vigentes en 2025; en particular, los preceptos o anexos que fijan las cuantías por edad y orden de hijo.
  - Asked for: Si el calendario de pagos 2023-2025 fue aprobado mediante disposición posterior: la orden o decreto del Gobierno Vasco que actualiza para 2023-2025 las cuantías de las ayudas económicas por hijo o hija a cargo.
- **`$bchrg_reg21_amt2`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 27/2023; Decreto 30/2015
  - Asked for: Decreto 27/2023, de 21 de febrero, de ayudas económicas a las familias con hijas o hijos, including its provisions or amendments setting the 2025 amounts for the 2023–2025 schedule (Boletín Oficial del País Vasco).
  - Asked for: Decreto 30/2015, de 17 de marzo, de las ayudas económicas a las familias con hijos e hijas a cargo, del Gobierno Vasco, en su redacción vigente a 1 de julio de 2025; incluidas las disposiciones de actualización o modificación aplicables al período 2023-2025.
- **`$bchrg_reg21_amt4`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 30/2015
  - Asked for: Decreto 30/2015, de 17 de marzo, de las ayudas económicas a las familias con hijos e hijas a cargo, del País Vasco, incluidas sus modificaciones vigentes a 1 de julio de 2025 (disposiciones que regulan las ayudas por nacimiento o adopción múltiple y su cuantía).
- **`$bchrg_reg21_lim1`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 30/2015
  - Asked for: Decreto 30/2015, de 17 de marzo, de las ayudas económicas de apoyo a las familias con hijos e hijas, en su redacción vigente a 1 de julio de 2025, incluidas las disposiciones que lo modifiquen.
  - Asked for: Decreto del Gobierno Vasco regulador de las ayudas económicas a las familias con hijos e hijas a cargo, incluidas las ayudas extraordinarias por parto o adopción múltiple, en la redacción vigente a 1 de julio de 2025 (incluidas sus modificaciones y disposiciones de desarrollo).
- **`$bchrg_reg21_lim2`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 30/2015; Decreto 27/2023
  - Asked for: Decreto 30/2015, de 17 de marzo, de las ayudas económicas a las familias con hijos e hijas a cargo, del País Vasco, en su redacción vigente a 1 de julio de 2025 (incluidas sus modificaciones aplicables).
  - Asked for: Decreto 27/2023, de 21 de febrero, de ayudas a las familias con hijas e hijos, en su redacción vigente a 1 de julio de 2025, y sus disposiciones de desarrollo o modificación que establezcan los límites de renta familiar.
- **`$poanc_rg21_amt1`** — Region: Basque Country *(Every act it names is in the corpus.)*
  - In the corpus: Ley 14/2022
  - Asked for: Normativa del País Vasco vigente a 1 de julio de 2025 que regule, en su caso, complementos autonómicos a las pensiones no contributivas de jubilación; en particular, la Ley 14/2022, de 22 de diciembre, del Sistema Vasco de Garantía de Ingresos y para la Inclusión, y sus disposiciones reglamentarias de desarrollo.
  - Asked for: Normativa vigente de la Comunidad Autónoma del País Vasco a 1 de julio de 2025 que establezca o regule, en su caso, un complemento autonómico a la pensión no contributiva de jubilación; incluida la Ley de Presupuestos Generales de la Comunidad Autónoma de Euskadi para 2025 y, si existe, el decreto u orden que regule dicho complemento.
- **`$poanc_rg21_amt2`** — Region: Basque Country (as in Guipúzcoa and Vizcaya) *(Names no act by number or title.)*
  - Asked for: Normativa foral vigente en 2025 de Gipuzkoa que regule las prestaciones o complementos forales vinculados a la renta de garantía de ingresos, incluidas las disposiciones de cuantías aplicables.
  - Asked for: Normativa foral vigente en 2025 de Bizkaia que regule las prestaciones o complementos forales vinculados a la renta de garantía de ingresos, incluidas las disposiciones de cuantías aplicables.
  - (+1 more in the CSV)
- **`$tin_rg21_rate1`** — Region Basque Country: rate 1 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 13/2013; Norma Foral 3/2014; Norma Foral 33/2013
  - Asked for: Norma Foral 13/2013, de 5 de diciembre, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Bizkaia, en su redacción vigente a 1 de julio de 2025
  - Asked for: Norma Foral 3/2014, de 17 de enero, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Gipuzkoa, en su redacción vigente a 1 de julio de 2025
  - (+2 more in the CSV)
- **`$tin_rg21_rate10`** — Region Basque Country: rate 10 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 33/2013; Norma Foral 13/2013; Norma Foral 3/2014
  - Asked for: Norma Foral 33/2013, de 27 de noviembre, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Álava, texto consolidado vigente a 1 de julio de 2025
  - Asked for: Norma Foral 13/2013, de 5 de diciembre, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Bizkaia, texto consolidado vigente a 1 de julio de 2025
  - (+1 more in the CSV)
- **`$tin_rg21_rate2`** — Region Basque Country: rate 2 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 13/2013; Norma Foral 3/2014; Norma Foral 33/2013
  - Asked for: Norma Foral del Impuesto sobre la Renta de las Personas Físicas vigente en 2025 del Territorio Histórico de Álava (Araba), incluida su escala aplicable a la base liquidable general
  - Asked for: Norma Foral 13/2013, de 5 de diciembre, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Bizkaia, en su redacción vigente en 2025, incluida su escala aplicable a la base liquidable general
  - (+2 more in the CSV)
- **`$tin_rg21_rate3`** — Region Basque Country: rate 3 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 33/2013; Norma Foral 13/2013; Norma Foral 3/2014
  - Asked for: Norma Foral del Impuesto sobre la Renta de las Personas Físicas de Álava, texto consolidado vigente a 1 de julio de 2025 (Norma Foral 33/2013, de 27 de noviembre, y sus modificaciones), artículo de la escala de gravamen de la base liquidable general
  - Asked for: Norma Foral 33/2013, de 27 de noviembre, del Impuesto sobre la Renta de las Personas Físicas (Álava), texto consolidado vigente a 1 de julio de 2025, incluidas sus modificaciones aplicables al ejercicio 2025
  - (+2 more in the CSV)
- **`$tin_rg21_rate4`** — Region Basque Country: rate 4 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 13/2013; Norma Foral 3/2014; Norma Foral 33/2013
  - Asked for: Norma Foral 13/2013, de 5 de diciembre, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Álava, en su redacción vigente a 1 de julio de 2025 (escala aplicable a la base liquidable general).
  - Asked for: Norma Foral 3/2014, de 17 de enero, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Gipuzkoa, en su redacción vigente a 1 de julio de 2025 (escala aplicable a la base liquidable general).
  - (+1 more in the CSV)
- **`$tin_rg21_rate5`** — Region Basque Country: rate 5 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 13/2013; Norma Foral 3/2014; Norma Foral 33/2013
  - Asked for: Norma Foral del Impuesto sobre la Renta de las Personas Físicas de Álava, en su redacción vigente para 2025, y sus normas forales de modificación de la escala aplicable en 2025
  - Asked for: Norma Foral 13/2013, de 5 de diciembre, del Impuesto sobre la Renta de las Personas Físicas de Bizkaia, en su redacción vigente para 2025, y sus normas forales de modificación de la escala aplicable en 2025
  - (+2 more in the CSV)
- **`$tin_rg21_rate6`** — Region Basque Country: rate 6 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 33/2013; Norma Foral 13/2013; Norma Foral 3/2014
  - Asked for: Norma Foral del Territorio Histórico de Álava 33/2013, de 27 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, en su redacción vigente el 1 de julio de 2025, y las normas forales de modificación aplicables a 2025.
  - Asked for: Norma Foral del Territorio Histórico de Bizkaia 13/2013, de 5 de diciembre, del Impuesto sobre la Renta de las Personas Físicas, en su redacción vigente el 1 de julio de 2025, y las normas forales de modificación aplicables a 2025.
  - (+2 more in the CSV)
- **`$tin_rg21_rate7`** — Region Basque Country: rate 7 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 33/2013
  - Asked for: Norma Foral del Impuesto sobre la Renta de las Personas Físicas de Álava (Norma Foral 33/2013, texto consolidado vigente a 1 de julio de 2025) y sus modificaciones aplicables
- **`$tin_rg21_rate8`** — Region Basque Country: rate 8 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 33/2013; Norma Foral 13/2013; Norma Foral 3/2014
  - Asked for: Norma Foral 33/2013, de 27 de noviembre, del Impuesto sobre la Renta de las Personas Físicas (Álava), in the version applicable on 1 de julio de 2025, including any 2025 amendments
  - Asked for: Norma Foral 13/2013, de 5 de diciembre, del Impuesto sobre la Renta de las Personas Físicas (Bizkaia), in the version applicable on 1 de julio de 2025, including any 2025 amendments
  - (+2 more in the CSV)
- **`$tin_rg21_rate9`** — Region Basque Country: rate 9 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 33/2013; Norma Foral 13/2013; Norma Foral 3/2014
  - Asked for: Norma Foral 33/2013, de 27 de noviembre, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Álava, texto vigente en 2025
  - Asked for: Norma Foral 13/2013, de 5 de diciembre, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Bizkaia, texto vigente en 2025
  - (+1 more in the CSV)
- **`$tin_rg21_upthres1`** — Region Basque Country: limit 1 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 13/2013; Norma Foral 33/2013; Norma Foral 3/2014
  - Asked for: Norma Foral del Impuesto sobre la Renta de las Personas Físicas de Álava vigente en 2025 (escala aplicable a la base liquidable general)
  - Asked for: Norma Foral 13/2013, de 5 de diciembre, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Bizkaia, en su redacción aplicable a 2025
  - (+2 more in the CSV)
- **`$tin_rg21_upthres2`** — Region Basque Country: limit 2 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 13/2013; Norma Foral 3/2014; Norma Foral 33/2013
  - Asked for: Norma Foral 13/2013, de 5 de diciembre, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Álava, en su redacción vigente a 1 de julio de 2025 (incluidas, en su caso, las normas forales de modificación aprobadas para 2025)
  - Asked for: Norma Foral 3/2014, de 17 de enero, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Gipuzkoa, en su redacción vigente a 1 de julio de 2025 (incluidas, en su caso, las normas forales de modificación aprobadas para 2025)
  - (+2 more in the CSV)
- **`$tin_rg21_upthres3`** — Region Basque Country: limit 3 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 13/2013; Norma Foral 33/2013; Norma Foral 3/2014
  - Asked for: Norma Foral 13/2013, de 5 de diciembre, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Bizkaia, texto vigente en 2025, y sus modificaciones aplicables al ejercicio 2025
  - Asked for: Norma Foral 33/2013, de 27 de noviembre, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Álava, texto vigente en 2025, y sus modificaciones aplicables al ejercicio 2025
  - (+1 more in the CSV)
- **`$tin_rg21_upthres4`** — Region Basque Country: limit 4 *(Names no act by number or title.)*
  - Asked for: Norma Foral de Bizkaia del Impuesto sobre la Renta de las Personas Físicas, texto vigente para 2025, incluidas sus modificaciones para el ejercicio 2025
  - Asked for: Norma Foral de Gipuzkoa del Impuesto sobre la Renta de las Personas Físicas, texto vigente para 2025, incluidas sus modificaciones para el ejercicio 2025
  - (+2 more in the CSV)
- **`$tin_rg21_upthres5`** — Region Basque Country: limit 5 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 3/2014; Norma Foral 33/2013; Norma Foral 13/2013
  - Asked for: Norma Foral del Impuesto sobre la Renta de las Personas Físicas de Álava, texto consolidado vigente a 1 de julio de 2025, y norma foral de medidas tributarias de Álava para 2025, si modifica la escala autonómica/foral del IRPF.
  - Asked for: Norma Foral 3/2014, de 17 de enero, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Gipuzkoa, texto consolidado vigente a 1 de julio de 2025, y norma foral de medidas tributarias de Gipuzkoa para 2025, si modifica la escala autonómica/foral del IRPF.
  - (+2 more in the CSV)
- **`$tin_rg21_upthres6`** — Region Basque Country: limit 6 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 33/2013; Norma Foral 13/2013; Norma Foral 3/2014
  - Asked for: Norma Foral 33/2013, de 27 de noviembre, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Álava, en su versión vigente para 2025
  - Asked for: Norma Foral 13/2013, de 5 de diciembre, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Bizkaia, en su versión vigente para 2025
  - (+1 more in the CSV)
- **`$tin_rg21_upthres7`** — Region Basque Country: limit 7 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 33/2013; Norma Foral 13/2013; Norma Foral 3/2014
  - Asked for: Norma Foral del Impuesto sobre la Renta de las Personas Físicas de Álava, texto consolidado vigente a 1 de julio de 2025 (incluidas sus modificaciones aplicables al ejercicio 2025)
  - Asked for: Norma Foral 33/2013, de 27 de noviembre, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Álava, en su redacción vigente a 1 de julio de 2025 (artículo sobre la tarifa aplicable a la base liquidable general).
  - (+2 more in the CSV)
- **`$tin_rg21_upthres8`** — Region Basque Country: limit 8 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 13/2013; Norma Foral 3/2014; Norma Foral 33/2013
  - Asked for: Norma Foral 13/2013, de 5 de diciembre, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Álava, in the version in force on 1 July 2025
  - Asked for: Norma Foral 3/2014, de 17 de enero, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Gipuzkoa, in the version in force on 1 July 2025
  - (+1 more in the CSV)
- **`$tin_rg21_upthres9`** — Region Basque Country: limit 9 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Norma Foral 33/2013; Norma Foral 13/2013; Norma Foral 3/2014
  - Asked for: Norma Foral 33/2013, de 27 de noviembre, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Álava, en la redacción vigente a 1 de julio de 2025, incluida la escala aplicable a 2025.
  - Asked for: Norma Foral 13/2013, de 5 de diciembre, del Impuesto sobre la Renta de las Personas Físicas del Territorio Histórico de Bizkaia, en la redacción vigente a 1 de julio de 2025, incluida la escala aplicable a 2025.
  - (+2 more in the CSV)

### Navarra (20: 16 act ingested since, 2 name an act not in the corpus, 2 name only acts in the corpus)

- **`$bsarg_rg22_basic_amt`** — Navarra GMI basic amount *(Every act it names is in the corpus.)*
  - In the corpus: Ley Foral 15/2016
  - Asked for: La disposición, acuerdo o resolución anual del Gobierno de Navarra que actualice las cuantías de la Renta Garantizada para 2025 (o, en su defecto, la publicación oficial que fije la cuantía mensual aplicable en 2025).
  - Asked for: La disposición normativa anual del Gobierno de Navarra que actualiza para 2025 la cuantía de la Renta Garantizada en aplicación del artículo 7.3 de la Ley Foral 15/2016, de 17 de noviembre, de derechos a la Inclusión Social y a la Renta Garantizada (orden foral o acuerdo de actualización publicado en el Boletín Oficial de Navarra).
- **`$poanc_rg22_amt1`** — Region: Navarra *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto Foral 26/2018
  - In the corpus: Ley Foral 15/2016
  - Asked for: Ley Foral 15/2016, de 11 de noviembre, por la que se regulan los derechos a la Inclusión Social y a la Renta Garantizada, texto consolidado vigente a 1 de julio de 2025
  - Asked for: Decreto Foral 26/2018, de 25 de abril, de desarrollo de los derechos a la Inclusión Social y a la Renta Garantizada, texto vigente a 1 de julio de 2025
  - (+2 more in the CSV)
- **`$poanc_rg22_amt2`** — Region: Navarra *(Every act it names is in the corpus.)*
  - In the corpus: Ley Foral 19/2024
  - Asked for: La Ley Foral de Presupuestos Generales de Navarra para 2025, junto con la disposición o norma foral de Navarra que fija para 2025 la cuantía del complemento regional de que se trate.
  - Asked for: La norma foral de Navarra reguladora del complemento autonómico para las personas perceptoras de pensiones no contributivas, en la redacción vigente a 1 de julio de 2025, y la disposición de desarrollo que fije sus cuantías para 2025, si existe.
  - (+1 more in the CSV)
- **`$tin_rg22_rate1`** — Region Navarra: rate 1 *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Decreto Foral Legislativo 4/2008.
  - In the corpus: Decreto Foral Legislativo 4/2008
  - Asked for: Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas, aprobado por Decreto Foral Legislativo 4/2008, de 2 de junio, artículo 59 (escala de gravamen de la base liquidable general), en su redacción vigente a 1 de julio de 2025
  - Asked for: Ley Foral de modificación de diversos impuestos y otras medidas tributarias de Navarra aprobada para 2025, y las disposiciones modificativas de la tarifa del IRPF vigentes a 1 de julio de 2025
- **`$tin_rg22_rate10`** — Region Navarra: rate 10 *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Decreto Foral Legislativo 4/2008.
  - In the corpus: Ley Foral 22/1998; Decreto Foral Legislativo 4/2008
  - Asked for: Ley Foral 22/1998, de 30 de diciembre, del Impuesto sobre la Renta de las Personas Físicas, artículo 59 (escala de gravamen de la base liquidable general), en la redacción vigente a 1 de julio de 2025.
  - Asked for: Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas, aprobado por Decreto Foral Legislativo 4/2008, de 2 de junio, en su redacción consolidada vigente a 1 de julio de 2025 (disposición sobre la escala autonómica de la base liquidable general).
  - (+1 more in the CSV)
- **`$tin_rg22_rate2`** — Region Navarra: rate 2 *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Decreto Foral Legislativo 4/2008.
  - In the corpus: Decreto Foral Legislativo 4/2008; Ley Foral 23/2015
  - Asked for: Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas, aprobado por Decreto Foral Legislativo 4/2008, de 2 de junio, artículo que establece la escala de gravamen de la base liquidable general, en la redacción vigente a 1 de julio de 2025
  - Asked for: Leyes Forales de modificación del Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas publicadas hasta el 1 de julio de 2025, incluidas las disposiciones que modifican la escala de gravamen
  - (+1 more in the CSV)
- **`$tin_rg22_rate3`** — Region Navarra: rate 3 *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Decreto Foral Legislativo 4/2008.
  - In the corpus: Decreto Foral Legislativo 4/2008; Ley Foral 23/2015
  - Asked for: Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas (Decreto Foral Legislativo 4/2008, de 2 de junio), artículo 59 (escala de gravamen de la base liquidable general), en su redacción vigente a 1 de julio de 2025.
  - Asked for: Ley Foral 23/2015, de 28 de diciembre, de modificación de diversos impuestos y otras medidas tributarias, modificación del artículo 59 del Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas
- **`$tin_rg22_rate4`** — Region Navarra: rate 4 *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Decreto Foral Legislativo 4/2008.
  - In the corpus: Decreto Foral Legislativo 4/2008; Ley Foral 2/2024; Ley Foral 23/2015
  - Asked for: Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas, aprobado por Decreto Foral Legislativo 4/2008, de 2 de junio, disposición adicional sexagésima quinta, en redacción vigente a 1 de julio de 2025
  - Asked for: Texto íntegro de la Ley Foral 2/2024, disposición final cuarta, con la nueva redacción de la disposición adicional sexagésima quinta del Texto Refundido de la Ley Foral del IRPF
  - (+2 more in the CSV)
- **`$tin_rg22_rate5`** — Region Navarra: rate 5 *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Decreto Foral Legislativo 4/2008.
  - In the corpus: Ley Foral 22/1998; Decreto Foral Legislativo 4/2008
  - Asked for: Ley Foral 22/1998, de 30 de diciembre, del Impuesto sobre la Renta de las Personas Físicas de Navarra, artículo 59 (escala de gravamen), en su redacción vigente a 1 de julio de 2025; y, si procede, la ley foral que modificó dicha escala para 2025.
  - Asked for: Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas, aprobado por Decreto Foral Legislativo 4/2008, de 2 de junio, artículo 59, en su redacción vigente a 1 de julio de 2025; incluidas las leyes forales de modificación tributaria que hayan modificado dicho artículo hasta esa fecha.
- **`$tin_rg22_rate6`** — Region Navarra: rate 6 *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Decreto Foral Legislativo 4/2008.
  - In the corpus: Decreto Foral Legislativo 4/2008
  - Asked for: Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas, aprobado por Decreto Foral Legislativo 4/2008, de 2 de junio, artículo 59.1, en la redacción vigente a 1 de julio de 2025; including any Ley Foral de modificación tributaria de Navarra for 2024 or 2025 that amends that scale.
- **`$tin_rg22_rate7`** — Region Navarra: rate 7 *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Decreto Foral Legislativo 4/2008.
  - In the corpus: Ley Foral 26/2016; Decreto Foral Legislativo 4/2008
  - Asked for: Ley Foral 26/2016, de 28 de diciembre, del Impuesto sobre la Renta de las Personas Físicas, texto consolidado vigente a 1 de julio de 2025 (escala de gravamen de la base liquidable general).
  - Asked for: Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas, aprobado por Decreto Foral Legislativo 4/2008, de 2 de junio, artículo 59, en su redacción consolidada vigente a 1 de julio de 2025
  - (+1 more in the CSV)
- **`$tin_rg22_rate9`** — Region Navarra: rate 9 *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Decreto Foral Legislativo 4/2008.
  - In the corpus: Ley Foral 22/1998; Decreto Foral Legislativo 4/2008
  - Asked for: Ley Foral 22/1998, de 30 de diciembre, del Impuesto sobre la Renta de las Personas Físicas (Navarra), en su redacción vigente a 1 de julio de 2025, preceptos y anexos que establecen la escala autonómica de gravamen de la base liquidable general
  - Asked for: Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas (Decreto Foral Legislativo 4/2008, de 2 de junio), artículo 59, en la redacción vigente a 1 de julio de 2025; incluidas las leyes forales modificativas vigentes que alteren la escala autonómica de la base liquidable general.
- **`$tin_rg22_upthres1`** — Region Navarra: limit 1 *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Decreto Foral Legislativo 4/2008.
  - In the corpus: Decreto Foral Legislativo 4/2008
  - Asked for: Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas, aprobado por Decreto Foral Legislativo 4/2008, de 2 de junio, artículo 59 (escala de gravamen de la base liquidable general), en la redacción vigente a 1 de julio de 2025
  - Asked for: Ley Foral de modificación de diversos impuestos y otras medidas tributarias para 2025, en su caso, que modifique la escala del IRPF navarro
- **`$tin_rg22_upthres2`** — Region Navarra: limit 2 *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Decreto Foral Legislativo 4/2008.
  - In the corpus: Decreto Foral Legislativo 4/2008
  - Asked for: Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas, aprobado por Decreto Foral Legislativo 4/2008, artículo 59.1 (texto consolidado vigente a 1 de julio de 2025)
  - Asked for: Leyes Forales de Navarra de modificación de la normativa tributaria aprobadas en 2024 y 2025, en cuanto modifiquen el artículo 59.1 del Texto Refundido de la Ley Foral del IRPF
  - (+1 more in the CSV)
- **`$tin_rg22_upthres4`** — Region Navarra: limit 4 *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Decreto Foral Legislativo 4/2008.
  - In the corpus: Ley Foral 26/2016; Decreto Foral Legislativo 4/2008
  - Asked for: Ley Foral 26/2016, de 28 de diciembre, del Impuesto sobre la Renta de las Personas Físicas, artículo 59 (tarifa de la base liquidable general), en su redacción vigente a 1 de julio de 2025
  - Asked for: Ley Foral de modificación de diversos impuestos y otras medidas tributarias para 2025, de Navarra, if it amends the IRPF tariff in article 59
  - (+1 more in the CSV)
- **`$tin_rg22_upthres5`** — Region Navarra: limit 5 *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Decreto Foral Legislativo 4/2008.
  - In the corpus: Decreto Foral Legislativo 4/2008
  - Asked for: Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas, aprobado por Decreto Foral Legislativo 4/2008, de 2 de junio, artículo que regula la escala de gravamen de la base liquidable general, en la redacción vigente a 1 de julio de 2025; incluidas las leyes forales modificativas que fijen dicha escala.
- **`$tin_rg22_upthres6`** — Region Navarra: limit 6 *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Decreto Foral Legislativo 4/2008.
  - In the corpus: Decreto Foral Legislativo 4/2008
  - Asked for: Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas, aprobado por Decreto Foral Legislativo 4/2008, de 2 de junio, en su redacción vigente a 1 de julio de 2025 (disposición que establece la tarifa de la base liquidable general del IRPF de Navarra)
  - Asked for: Ley Foral de modificación de diversos impuestos y otras medidas tributarias aprobada para el año 2025, en cuanto modifique la tarifa del IRPF de Navarra
- **`$tin_rg22_upthres7`** — Region Navarra: limit 7 *(Names an act that is not in the corpus.)*
  - Note: Ingested on 26 November 2026, after this run: Decreto Foral Legislativo 4/2008.
  - Not in the corpus: Ley Foral 16/2024
  - In the corpus: Decreto Foral Legislativo 4/2008
  - Asked for: Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas, aprobado por Decreto Foral Legislativo 4/2008, de 2 de junio, en su redacción vigente a 1 de julio de 2025 (disposición sobre la escala de gravamen general)
  - Asked for: Ley Foral 16/2024, de 26 de diciembre, de Presupuestos Generales de Navarra para el año 2025, incluidas sus modificaciones de la normativa foral del IRPF
- **`$tin_rg22_upthres8`** — Region Navarra: limit 8 *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Decreto Foral Legislativo 4/2008.
  - In the corpus: Decreto Foral Legislativo 4/2008
  - Asked for: Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas, aprobado por Decreto Foral Legislativo 4/2008, de 2 de junio, artículo 59 (escala de gravamen), en la redacción vigente a 1 de julio de 2025
  - Asked for: Ley Foral de Navarra de medidas fiscales y tributarias para 2025, en cuanto modifique la escala del IRPF del artículo 59 del Texto Refundido de la Ley Foral del IRPF
- **`$tin_rg22_upthres9`** — Region Navarra: limit 9 *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Decreto Foral Legislativo 4/2008.
  - In the corpus: Decreto Foral Legislativo 4/2008
  - Asked for: Texto Refundido de la Ley Foral del Impuesto sobre la Renta de las Personas Físicas, aprobado por Decreto Foral Legislativo 4/2008, de 2 de junio, artículo 59 (escala de gravamen), en su redacción vigente para 2025.
  - Asked for: Ley Foral de modificación de diversos impuestos y otras medidas tributarias para 2025, en su caso, en lo relativo a la escala del IRPF de Navarra.
  - (+1 more in the CSV)

### Canarias (20: 19 name only acts in the corpus, 1 not legislation)

- **`$bsarg_rg70_amt1`** — Canarias GMI amount, 1 member family *(Every act it names is in the corpus.)*
  - In the corpus: Ley 19/2021; Ley 31/2022; Real Decreto-ley 1/2025
  - Asked for: artículo 13 de la Ley 19/2021, de 20 de diciembre, por la que se establece el ingreso mínimo vital, en su redacción vigente a 1 de julio de 2025
  - Asked for: la disposición estatal que fija o actualiza la cuantía garantizada del ingreso mínimo vital para 2025 (incluidas, en su caso, las normas de revalorización aprobadas en 2025)
  - (+1 more in the CSV)
- **`$bsarg_rg70_amt2`** — Canarias GMI amount, 2 member family *(Every act it names is in the corpus.)*
  - In the corpus: Ley 19/2021; Real Decreto-ley 1/2025
  - Asked for: Artículo 13 de la Ley 19/2021, de 20 de diciembre, por la que se establece el ingreso mínimo vital, en la redacción aplicable durante 2025
  - Asked for: Norma estatal publicada para 2025 que actualiza las cuantías garantizadas del ingreso mínimo vital previstas en el artículo 13 de la Ley 19/2021
  - (+2 more in the CSV)
- **`$bsarg_rg70_amt4`** — Canarias GMI amount, 4 member family *(Every act it names is in the corpus.)*
  - In the corpus: Ley 5/2022; Ley 5/2024; Ley 19/2021
  - Asked for: Ley 5/2022, de 19 de diciembre, de la Renta Canaria de Ciudadanía (provisions and applicable regulations setting the household-size amounts in force on 1 de julio de 2025)
  - Asked for: Ley 5/2024, de 26 de diciembre, de Presupuestos Generales de la Comunidad Autónoma de Canarias para 2025 (any provision fixing or updating the 2025 Renta Canaria de Ciudadanía amounts)
  - (+2 more in the CSV)
- **`$bsarg_rg70_amt6`** — Canarias GMI amount, 6+ member family *(Every act it names is in the corpus.)*
  - In the corpus: Ley 19/2021
  - Asked for: Ley de Presupuestos Generales de la Comunidad Autónoma de Canarias para 2025, including any provision or annex updating the cuantías de la renta de ciudadanía
  - Asked for: Ley 19/2021, de 20 de diciembre, por la que se establece el ingreso mínimo vital, and the state act or annual provision fixing its applicable amounts for 2025, if the Canarias scale incorporates or follows those amounts
  - (+1 more in the CSV)
- **`$poanc_rg70_amt1`** — Region: Canarias *(Every act it names is in the corpus.)*
  - In the corpus: Ley 5/2022
  - Asked for: Reglamento de desarrollo del complemento a las pensiones no contributivas con cargo a la renta canaria de ciudadanía, previsto en el artículo 43.4 de la Ley 5/2022, de 19 de diciembre, de la Renta Canaria de Ciudadanía (si aprobado y vigente en 2025)
  - Asked for: Ley de Presupuestos Generales de la Comunidad Autónoma de Canarias para 2025, disposiciones o créditos que fijen el importe del complemento a las pensiones no contributivas
  - (+2 more in the CSV)
- **`$poanc_rg70_amt2`** — Region: Canarias *(Every act it names is in the corpus.)*
  - In the corpus: Ley 5/2022; Ley 5/2024
  - Asked for: Ley de Presupuestos Generales de la Comunidad Autónoma de Canarias para 2025, disposiciones que establezcan complementos autonómicos de pensiones o prestaciones regionales equivalentes; en su caso, el desarrollo reglamentario del complemento previsto en el artículo 43 de la Ley 5/2022, de 19 de diciembre, de la renta de ciudadanía de Canarias
  - Asked for: La Ley de Presupuestos Generales de la Comunidad Autónoma de Canarias para 2025 (Ley 5/2024), junto con la norma autonómica canaria de desarrollo que, en su caso, establezca complementos o ayudas regionales aplicables en 2025.
- **`$tin_rg70_rate1`** — Region Canarias: rate 1 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2009; Ley 5/2024
  - Asked for: Texto refundido de las disposiciones legales vigentes dictadas por la Comunidad Autónoma de Canarias en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2009, de 21 de abril (precepto que establece la escala autonómica del IRPF), en su redacción vigente a 1 de julio de 2025
  - Asked for: Ley 5/2024, de 26 de diciembre, de Presupuestos Generales de la Comunidad Autónoma de Canarias para 2025, disposiciones que modifiquen la escala autonómica del IRPF
- **`$tin_rg70_rate10`** — Region Canarias: rate 10 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2009; Ley 5/2024
  - Asked for: Decreto Legislativo 1/2009, de 21 de abril, por el que se aprueba el Texto Refundido de las disposiciones legales vigentes dictadas por la Comunidad Autónoma de Canarias en materia de tributos cedidos, en la redacción vigente a 1 de julio de 2025 (escala autonómica del IRPF)
  - Asked for: Ley 5/2024, de 26 de diciembre, de Presupuestos Generales de la Comunidad Autónoma de Canarias para 2025, y cualquier ley canaria modificativa de la escala autonómica del IRPF vigente a 1 de julio de 2025
- **`$tin_rg70_rate2`** — Region Canarias: rate 2 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2009; Ley 5/2024
  - Asked for: Decreto Legislativo 1/2009, de 21 de abril, por el que se aprueba el Texto Refundido de las disposiciones legales vigentes dictadas por la Comunidad Autónoma de Canarias en materia de tributos cedidos, en su redacción vigente a 1 de julio de 2025 (escala autonómica del IRPF).
  - Asked for: Ley 5/2024, de 26 de diciembre, de Presupuestos Generales de la Comunidad Autónoma de Canarias para 2025, disposiciones tributarias que modifiquen, en su caso, la escala autonómica del IRPF.
- **`$tin_rg70_rate5`** — Region Canarias: rate 5 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2009; Ley 5/2024
  - Asked for: Decreto Legislativo 1/2009, de 21 de abril, por el que se aprueba el Texto Refundido de las disposiciones legales vigentes dictadas por la Comunidad Autónoma de Canarias en materia de tributos cedidos por el Estado, en su versión vigente a 1 de julio de 2025 (disposición que regula la escala autonómica del IRPF)
  - Asked for: Ley 5/2024, de 26 de diciembre, de Presupuestos Generales de la Comunidad Autónoma de Canarias para 2025, incluidas sus modificaciones vigentes a 1 de julio de 2025
  - (+2 more in the CSV)
- **`$tin_rg70_rate8`** — Region Canarias: rate 8 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2009; Ley 5/2024
  - Asked for: Texto Refundido de las disposiciones legales vigentes dictadas por la Comunidad Autónoma de Canarias en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2009, de 21 de abril, en su redacción vigente a 1 de julio de 2025 (precepto que regula la escala autonómica del IRPF).
  - Asked for: El texto refundido de las disposiciones legales dictadas por la Comunidad Autónoma de Canarias en materia de tributos cedidos, aprobado por el Decreto Legislativo 1/2009, de 21 de abril, en su redacción vigente a 1 de julio de 2025 (precepto regulador de la escala autonómica del IRPF).
  - (+1 more in the CSV)
- **`$tin_rg70_rate9`** — Region Canarias: rate 9 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2009; Ley 5/2024
  - Asked for: Texto refundido de las disposiciones legales vigentes dictadas por la Comunidad Autónoma de Canarias en materia de tributos cedidos, aprobado por el Decreto Legislativo 1/2009, de 21 de abril, en su redacción vigente para 2025 (disposición sobre la escala autonómica del IRPF).
  - Asked for: Ley de Presupuestos Generales de la Comunidad Autónoma de Canarias para 2025, Ley 5/2024, de 26 de diciembre, en su caso, en las disposiciones que modifiquen la escala autonómica del IRPF.
  - (+1 more in the CSV)
- **`$tin_rg70_upthres1`** — Region Canarias: limit 1 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2009; Ley 5/2024; Ley 7/2022
  - Asked for: Texto refundido de las disposiciones legales vigentes dictadas por la Comunidad Autónoma de Canarias en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2009, de 21 de abril, en su redacción vigente a 1 de julio de 2025 (precepto que establece la escala autonómica del IRPF); Ley 5/2024, de 26 de diciembre, de Presupuestos Generales de la Comunidad Autónoma de Canarias para 2025, disposición final décima.
  - Asked for: Ley 7/2022, de 28 de diciembre, de Presupuestos Generales de la Comunidad Autónoma de Canarias para 2023, disposición que modificó la escala autonómica del IRPF, y las leyes posteriores de presupuestos de Canarias que pudieran modificarla para 2024 o 2025.
- **`$tin_rg70_upthres7`** — Region Canarias: limit 7 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 9/2006; Ley 5/2024
  - Asked for: La disposición de la Ley 9/2006, de 11 de diciembre, Tributaria de la Comunidad Autónoma de Canarias, que regula la escala autonómica del IRPF, en la redacción vigente a 1 de julio de 2025
  - Asked for: La Ley 5/2024, de 26 de diciembre, de Presupuestos Generales de la Comunidad Autónoma de Canarias para 2025, incluidas sus modificaciones de la escala autonómica del IRPF
  - (+1 more in the CSV)
- **`$tin_rg70_upthres8`** — Region Canarias: limit 8 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2009; Ley 5/2024
  - Asked for: Decreto Legislativo 1/2009, de 21 de abril, por el que se aprueba el Texto Refundido de las disposiciones legales vigentes dictadas por la Comunidad Autónoma de Canarias en materia de tributos cedidos, artículo que establece la escala autonómica del IRPF, en su redacción vigente a 1 de julio de 2025
  - Asked for: La ley de presupuestos generales de la Comunidad Autónoma de Canarias para 2025 y cualquier ley autonómica de modificación tributaria vigente a 1 de julio de 2025 que modifique la escala autonómica del IRPF
  - (+2 more in the CSV)
- **`$tin_rg70_upthres9`** — Region Canarias: limit 9 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2009
  - Asked for: Texto Refundido de las disposiciones legales vigentes dictadas por la Comunidad Autónoma de Canarias en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2009, de 21 de abril, artículo 18-bis (texto consolidado vigente a 1 de julio de 2025), y las leyes de medidas tributarias de la Comunidad Autónoma de Canarias que lo hayan modificado para la escala autonómica del IRPF
- **`$tintc_rg70_disab_ret_amt2`** — Canarias taxpayer's disability tax credit max amount2 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2009; Ley 5/2024
  - Asked for: Texto refundido de las disposiciones legales vigentes dictadas por la Comunidad Autónoma de Canarias en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2009, de 21 de abril, en la redacción vigente para 2025: disposición que regula la deducción autonómica conjunta para contribuyentes con discapacidad y mayores de 65 años (y sus modificaciones vigentes).
  - Asked for: Artículo 13 del Texto Refundido de las disposiciones legales dictadas por la Comunidad Autónoma de Canarias en materia de tributos cedidos, aprobado por el Decreto Legislativo 1/2009, de 21 de abril, en la redacción vigente a 1 de julio de 2025 (incluidas las modificaciones de la Ley 5/2024, de 26 de diciembre, de Presupuestos Generales de la Comunidad Autónoma de Canarias para 2025).
- **`$tintc_rg70_disab_ret_upperlim_jt`** — Canarias taxpayer's disability tax credit  limit jt *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2009; Ley 5/2024
  - Asked for: Artículo 4 del Decreto Legislativo 1/2009, de 21 de abril, por el que se aprueba el Texto Refundido de las disposiciones legales vigentes dictadas por la Comunidad Autónoma de Canarias en materia de tributos cedidos, en su redacción vigente a 1 de julio de 2025
  - Asked for: Ley 5/2024, de 26 de diciembre, de Presupuestos Generales de la Comunidad Autónoma de Canarias para 2025, disposición final décima, texto íntegro de la modificación de las deducciones autonómicas del IRPF
  - (+1 more in the CSV)
- **`$tintc_rg70_rent_amt`** — Canarias rent tax credit min amount *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2009; Ley 5/2024
  - Asked for: Texto Refundido de las disposiciones legales vigentes dictadas por la Comunidad Autónoma de Canarias en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2009, de 21 de abril, artículo 15 (texto consolidado vigente a 1 de julio de 2025), y las leyes de modificación posteriores que hayan alterado la deducción por alquiler de vivienda habitual
  - Asked for: Artículo 15 del texto refundido de las disposiciones legales vigentes dictadas por la Comunidad Autónoma de Canarias en materia de tributos cedidos, aprobado por el Decreto Legislativo 1/2009, de 21 de abril, en su redacción vigente a 1 de julio de 2025.
  - (+1 more in the CSV)
- **`$tintc_rg70_rent_lim_it`** — Canarias rent tax credit limit it *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2009; Ley 5/2024; Decreto-ley 1/2025
  - Asked for: Texto Refundido de las disposiciones legales vigentes dictadas por la Comunidad Autónoma de Canarias en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2009, de 21 de abril, artículo 15 (deducción por alquiler de vivienda habitual), en la redacción vigente para el ejercicio 2025; y las leyes de medidas fiscales de la Comunidad Autónoma de Canarias que lo modifican para dicho ejercicio.
  - Asked for: Disposición final décima de la Ley 5/2024, de 26 de diciembre, de Presupuestos Generales de la Comunidad Autónoma de Canarias para 2025, que modifica el texto refundido aprobado por el Decreto Legislativo 1/2009 (texto íntegro de la modificación del artículo 15).
  - (+1 more in the CSV)

### Castilla-La Mancha (19: 4 name an act not in the corpus, 8 name only acts in the corpus, 2 name no act, 5 not legislation)

- **`$bchrg_reg42_amt1`** — amount1 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 80/2012
  - Asked for: Decreto 80/2012, de 26 de abril, por el que se regulan ayudas económicas a familias numerosas y familias acogedoras de Castilla-La Mancha, including its current amendments or implementing provisions fixing the amount for 2022–2025.
- **`$bchrg_reg42_amt2`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 80/2012
  - In the corpus: Ley 17/2010
  - Asked for: Decreto 80/2012, de 26 de abril, por el que se regulan las ayudas económicas a familias numerosas de Castilla-La Mancha, y sus modificaciones vigentes a 1 de julio de 2025
  - Asked for: La disposición u orden de la Junta de Comunidades de Castilla-La Mancha que fija o actualiza para 2022-2025 las cuantías mensuales de la ayuda económica a familias numerosas en función del IPREM
  - (+1 more in the CSV)
- **`$bchrg_reg42_amt3`** *(Every act it names is in the corpus.)*
  - In the corpus: Ley 17/2010
  - Asked for: La disposición reglamentaria vigente de desarrollo del artículo 8 de la Ley 17/2010, de 29 de diciembre, de medidas urgentes en materia de empleo, trabajo autónomo y cooperativas, que fija las condiciones y cuantías de la ayuda económica directa a las familias numerosas de Castilla-La Mancha; en particular, la tabla o coeficiente aplicable a familias con cinco hijos menores de 18 años durante 2022-2025.
  - Asked for: La disposición reglamentaria de desarrollo del artículo 8 de la Ley 17/2010, de 29 de diciembre, de familias numerosas de Castilla-La Mancha, que fija las condiciones y cuantías de las ayudas económicas directas a familias numerosas.
  - (+1 more in the CSV)
- **`$bchrg_reg42_amt4`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 80/2012
  - In the corpus: Ley 17/2010
  - Asked for: La disposición reglamentaria de desarrollo del artículo 8 de la Ley 17/2010, de 29 de diciembre, de las familias numerosas de Castilla-La Mancha, por la que se regulen las condiciones y cuantías de la ayuda económica directa.
  - Asked for: La norma de Castilla-La Mancha que establece o actualiza para 2025 la cuantía de esta ayuda en función del IPREM y del coeficiente de fertilidad, si dicha actualización se fija mediante acto anual.
  - (+1 more in the CSV)
- **`$bchrg_reg42_amt5`** *(Every act it names is in the corpus.)*
  - In the corpus: Ley 17/2010
  - Asked for: El decreto u otra disposición reglamentaria de Castilla-La Mancha que desarrolla el artículo 8 de la Ley 17/2010, de 20 de mayo, de las familias numerosas de Castilla-La Mancha, y fija las cuantías de la ayuda económica directa.
  - Asked for: Disposición reglamentaria de desarrollo del artículo 8 de la Ley 17/2010, de 29 de diciembre, de las familias numerosas de Castilla-La Mancha, que establezca las cuantías mensuales graduadas de la ayuda económica directa.
- **`$bchrg_reg42_amt6`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 80/2012
  - In the corpus: Ley 17/2010
  - Asked for: La disposición reglamentaria de desarrollo del artículo 8 de la Ley 17/2010, de 29 de diciembre, de las Familias Numerosas de Castilla-La Mancha, que fija las condiciones y cuantías de la ayuda económica directa por número de hijos; y, en su caso, la disposición autonómica vigente en 2025 que actualice las cuantías vinculadas al IPREM.
  - Asked for: el Decreto 80/2012, de 26 de abril, por el que se regulan las ayudas económicas a familias numerosas de Castilla-La Mancha, y sus modificaciones vigentes en 2025 que establezcan o actualicen las cuantías mensuales por número de hijos e hijas
- **`$bchrg_reg42_amt7`** *(Every act it names is in the corpus.)*
  - In the corpus: Ley 17/2010
  - Asked for: La norma reglamentaria de desarrollo del artículo 8 de la Ley 17/2010, de 29 de diciembre, de las Familias Numerosas de Castilla-La Mancha y de la Maternidad, que regula las condiciones y cuantías de la ayuda económica directa a familias numerosas (incluidas sus modificaciones o actualización aplicable en 2025).
  - Asked for: El decreto autonómico de desarrollo reglamentario del artículo 8 de la Ley 17/2010, de 29 de diciembre, de las Familias Numerosas de Castilla-La Mancha y de la Maternidad, que regula la ayuda económica directa a las familias numerosas (y sus modificaciones vigentes a 1 de julio de 2025).
- **`$bchrg_reg42_amt8`** *(Every act it names is in the corpus.)*
  - In the corpus: Ley 17/2010
  - Asked for: La disposición reglamentaria de desarrollo del artículo 8 de la Ley 17/2010, de 29 de diciembre, de las familias numerosas de Castilla-La Mancha, que fija las cuantías y tramos de la ayuda económica directa (incluida la normativa vigente para 2025).
- **`$poanc_rg42_amt1`** — Region: Castilla-La Mancha *(Names no act by number or title.)*
  - Asked for: Ley de Presupuestos Generales de la Junta de Comunidades de Castilla-La Mancha para 2025
  - Asked for: Normativa autonómica de Castilla-La Mancha vigente a 1 de julio de 2025 que, en su caso, establezca un complemento autonómico de las pensiones no contributivas
  - (+1 more in the CSV)
- **`$poanc_rg42_amt2`** — Region: Castilla-La Mancha *(Names no act by number or title.)*
  - Asked for: Ley de Presupuestos Generales de Castilla-La Mancha para 2025, including any provision or implementing regulation setting a regional supplement to non-contributory pensions or other relevant pension benefit; if established separately, the 2025 Castilla-La Mancha decree or order regulating that supplement.
  - Asked for: Normativa de Castilla-La Mancha vigente en 2025 que regule y, en su caso, fije la cuantía del complemento autonómico de pensiones al que corresponde este parámetro (la disposición autonómica aplicable; por ejemplo, la Ley de Presupuestos Generales de Castilla-La Mancha para 2025 o el decreto/orden específico que regule dicho complemento).
- **`$tin_rg42_rate10`** — Region Castilla-La Mancha: rate 10 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 8/2013
  - Asked for: No legislative source appears to define a rate for a tenth, unused EUROMOD bracket. If confirmation of the legal schedule is required, consult the consolidated text of Ley 8/2013, de 21 de noviembre, de Medidas Tributarias de Castilla-La Mancha, artículo 13 bis (escala autonómica del IRPF).
  - Asked for: The EUROMOD Spain model parameter/configuration source defining tin_cons_es (including the placeholder parameter $tin_rg42_rate10), because a model-only placeholder is not specified by the cited regional IRPF schedule.
- **`$tin_rg42_rate6`** — Region Castilla-La Mancha: rate 6 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 8/2013
  - Asked for: Una norma autonómica posterior de Castilla-La Mancha que modifique el artículo 13 bis de la Ley 8/2013, de 21 de noviembre, de Medidas Tributarias de Castilla-La Mancha, y que fije expresamente un sexto tipo en la escala autonómica del IRPF, si existe.
  - Asked for: Texto consolidado vigente para 2025 de la Ley 8/2013, de 21 de noviembre, de Medidas Tributarias de Castilla-La Mancha, artículo 13 bis (escala autonómica del IRPF), incluidas sus modificaciones posteriores.
- **`$tin_rg42_rate7`** — Region Castilla-La Mancha: rate 7 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 8/2013
  - Asked for: Documentación técnica de EUROMOD para España, parámetro de implementación de la escala autonómica del IRPF de Castilla-La Mancha (slot 7), versión del año de sistema 2025.
  - Asked for: Texto consolidado de la Ley 8/2013, de 21 de noviembre, de Medidas Tributarias de Castilla-La Mancha, artículo 13 bis, con sus modificaciones vigentes a 1 de julio de 2025; específicamente, cualquier disposición autonómica vigente que establezca un tipo marginal adicional o una regla aplicable a un séptimo tramo de la escala autonómica del IRPF.
- **`$tin_rg42_rate8`** — Region Castilla-La Mancha: rate 8 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 8/2013
  - Asked for: Texto consolidado de la Ley 8/2013, de 21 de noviembre, de Medidas Tributarias de Castilla-La Mancha, artículo 13 bis (escala autonómica del IRPF), vigente a 1 de julio de 2025; y, si el dato corresponde a una convención del modelo para posiciones de tramo no existentes, documentación de especificación de la escala regional del IRPF de EUROMOD para España.
  - Asked for: Texto consolidado vigente en 2025 de la Ley 8/2013, de 21 de noviembre, de Medidas Tributarias de Castilla-La Mancha, artículo 13 bis (o la norma autonómica vigente que establezca expresamente el tipo del octavo tramo de la escala autonómica del IRPF).
- **`$tin_rg42_rate9`** — Region Castilla-La Mancha: rate 9 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 8/2013
  - Asked for: Texto consolidado de la Ley 8/2013, de 21 de noviembre, de Medidas Tributarias de Castilla-La Mancha, artículo 13 bis (escala autonómica del IRPF), en su redacción vigente a 1 de julio de 2025
  - Asked for: La Ley 8/2013, de 21 de noviembre, de Medidas Tributarias de Castilla-La Mancha, artículo 13 bis, en su redacción vigente y sus modificaciones posteriores que establezcan, en su caso, una tarifa autonómica IRPF con tipos marginales adicionales para Castilla-La Mancha.
- **`$tin_rg42_upthres6`** — Region Castilla-La Mancha: limit 6 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 8/2013
  - Asked for: Texto consolidado vigente a 1 de julio de 2025 de la Ley 8/2013, de 21 de noviembre, de Medidas Tributarias de Castilla-La Mancha, artículo 13 bis (para confirmar la escala autonómica completa; la escala aportada ya termina «En adelante» en el quinto tramo).
- **`$tin_rg42_upthres7`** — Region Castilla-La Mancha: limit 7 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: The Castilla-La Mancha regional IRPF scale in force is stated to have five bracket rows, with the fifth applying “En adelante.” It therefore establishes no seventh-bracket upper threshold. The value sought is an unused-slot sentinel in the model, not a statutory boundary, and no extract states that sentinel; it cannot be inferred from the scale.
  - Asked for: EUROMOD ES model parameter/configuration documentation or source code defining the unused seventh-slot sentinel for tin_cons_es/def_const/$tin_rg42_upthres7
- **`$tin_rg42_upthres8`** — Region Castilla-La Mancha: limit 8 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 8/2013
  - Asked for: Texto consolidado vigente en 2025 de la Ley 8/2013, de 21 de noviembre, de Medidas Tributarias de Castilla-La Mancha, artículo 13 bis (escala autonómica del IRPF).
  - Asked for: Redacción consolidada vigente del artículo 13 bis de la Ley 8/2013, de 21 de noviembre, de Medidas Tributarias de Castilla-La Mancha.
- **`$tin_rg42_upthres9`** — Region Castilla-La Mancha: limit 9 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 8/2013
  - Asked for: No es preciso buscar otra norma: el valor solicitado es un límite superior de un slot inactivo de la matriz fija de EUROMOD, no un umbral tributario fijado por ley.
  - Asked for: Texto consolidado de la Ley 8/2013, de 21 de noviembre, de Medidas Tributarias de Castilla-La Mancha, artículo 13 bis, en la redacción vigente a 1 de julio de 2025 (para verificar la escala autonómica entonces aplicable).

### Comunitat Valenciana (18: 1 name an act not in the corpus, 16 name only acts in the corpus, 1 name no act)

- **`$poanc_rg52_amt1`** — Region: Valencia *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 60/2018
  - In the corpus: Ley 6/2025; Ley 19/2017
  - Asked for: Ley de presupuestos de la Generalitat para el ejercicio 2025: disposiciones y anexos relativos a ayudas o complementos autonómicos para personas beneficiarias de pensiones no contributivas.
  - Asked for: Artículo 4.1.b.2.º del Reglamento para las modalidades de renta valenciana de inclusión, aprobado por el Decreto 60/2018, de 11 de mayo, del Consell, en su texto consolidado vigente a 1 de julio de 2025.
  - (+2 more in the CSV)
- **`$poanc_rg52_amt2`** — Region: Valencia *(Names no act by number or title.)*
  - Asked for: La disposición autonómica valenciana vigente a 1 de julio de 2025 que establezca o regule el complemento regional correspondiente (incluida, en su caso, la Ley de presupuestos de la Generalitat Valenciana para 2025 y su normativa de desarrollo).
  - Asked for: La norma de la Generalitat Valenciana que regule o fije para 2025 el complemento autonómico de las pensiones no contributivas, junto con su disposición de desarrollo vigente a 1 de julio de 2025.
- **`$tin_rg52_lim11`** — Region Valencia: limit 11 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/1997; Ley 5/2025
  - Asked for: Ley 13/1997, de 23 de diciembre, de la Generalitat, artículo segundo (escala autonómica del IRPF), en la redacción vigente a 1 de julio de 2025, incluidas las leyes de modificación aplicables.
  - Asked for: Artículo segundo de la Ley 13/1997, de 23 de diciembre, de la Generalitat, por la que se regula el tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos, en su redacción vigente a 1 de julio de 2025 (incluidas las modificaciones aplicables introducidas por la Ley 5/2025, de 30 de mayo, de la Generalitat).
- **`$tin_rg52_rate10`** — Region Valencia: rate 10 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/1997
  - Asked for: Artículo segundo (Escala autonómica) de la Ley 13/1997, de 23 de diciembre, de la Generalitat Valenciana, por la que se regula el tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos, texto consolidado vigente a 1 de julio de 2025.
- **`$tin_rg52_rate11`** — Region Valencia: rate 11 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/1997; Ley 13/2016; Ley 5/2025
  - Asked for: Ley 13/1997, de 23 de diciembre, de la Generalitat Valenciana, artículo segundo, en la redacción vigente a 1 de julio de 2025, y las leyes de la Generalitat que modificaron dicho artículo después de la Ley 13/2016, de 29 de diciembre, para fijar la escala autonómica del IRPF aplicable en 2025
  - Asked for: Artículo segundo de la Ley 13/1997, de 23 de diciembre, de la Generalitat Valenciana, por la que se regula el tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos, en su redacción vigente a 1 de julio de 2025 (incluidas las modificaciones con efectos desde esa fecha introducidas por la Ley 5/2025, de 30 de mayo, de la Generalitat).
- **`$tin_rg52_rate12`** — Region Valencia: rate 12 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/1997
  - Asked for: Ley 13/1997, de 23 de diciembre, de la Generalitat Valenciana, por la que se regula el tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos, artículo segundo (escala autonómica aplicable), texto vigente a 1 de julio de 2025
  - Asked for: Artículo segundo de la Ley 13/1997, de 23 de diciembre, de la Generalitat Valenciana, por la que se regula el tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos (escala autonómica del IRPF), en la redacción vigente a 1 de julio de 2025, incluidas las normas autonómicas que la hayan modificado.
- **`$tin_rg52_rate2`** — Region Valencia: rate 2 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/1997
  - Asked for: Artículo segundo de la Ley 13/1997, de 23 de diciembre, de la Generalitat Valenciana, por la que se regula el tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos, en su redacción vigente a 1 de julio de 2025 (incluidas las leyes valencianas de modificación aplicables).
  - Asked for: La redacción vigente a 1 de julio de 2025 del artículo segundo («Escala autonómica») de la Ley 13/1997, de 23 de diciembre, de la Generalitat, por la que se regula el tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos; en particular, las disposiciones valencianas que hayan modificado dicha escala desde su última redacción aportada.
- **`$tin_rg52_upthres2`** — Region Valencia: limit 2 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/1997
  - Asked for: Artículo segundo («Escala autonómica»), apartado 1, de la Ley 13/1997, de 23 de diciembre, de la Generalitat, por la que se regula el tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos, texto consolidado vigente a 1 de julio de 2025.
  - Asked for: Artículo segundo. Escala autonómica, de la Ley 13/1997, de 23 de diciembre, de la Generalitat, por la que se regula el tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos, texto consolidado vigente a 1 de julio de 2025.
- **`$tintc_rg52_birth_lim2_it`** — C. Valenciana birth tax credit lim2 it *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/1997; Ley 5/2025
  - Asked for: Artículo cuarto de la Ley 13/1997, de 23 de diciembre, de la Generalitat, por la que se regula el tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos, en su redacción vigente a 1 de julio de 2025; incluidas las leyes de medidas fiscales de la Generalitat para 2025 que lo hubieran modificado.
  - Asked for: Artículo cuarto, apartado uno, letra a), de la Ley 13/1997, de 23 de diciembre, de la Generalitat, en su redacción vigente a 1 de julio de 2025 (incluidas las modificaciones introducidas por los artículos 22 a 25 de la Ley 5/2025, de 30 de mayo, de medidas fiscales, de gestión administrativa y financiera, y de organización de la Generalitat).
- **`$tintc_rg52_birth_lim2_jt`** — C. Valenciana birth tax credit lim2 jt *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/1997; Ley 5/2025
  - Asked for: Ley 13/1997, de 23 de diciembre, de la Generalitat Valenciana, por la que se regula el tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos, artículo cuarto, texto consolidado vigente a 1 de julio de 2025 (deducción por nacimiento o adopción de hijos).
  - Asked for: Ley de medidas fiscales, de gestión administrativa y financiera y de organización de la Generalitat para el ejercicio 2025, y las leyes modificativas de la Ley 13/1997 aprobadas desde 2022 que fijan los límites de renta de la deducción por nacimiento o adopción de hijos.
  - (+1 more in the CSV)
- **`$tintc_rg52_largefam_lim1_it`** — C. Valenciana large family tax credit lim1 it *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/1997
  - Asked for: Ley 13/1997, de 23 de diciembre, de la Generalitat Valenciana, por la que se regula el tramo autonómico del impuesto sobre la renta de las personas físicas y restantes tributos cedidos, artículo 4, apartado cuatro (párrafos primero y segundo), en la redacción vigente a 1 de julio de 2025.
  - Asked for: artículo 4, apartado cuatro, de la Ley 13/1997, de 23 de diciembre, de la Generalitat, por la que se regula el tramo autonómico del impuesto sobre la renta de las personas físicas y restantes tributos cedidos, en su redacción vigente a 1 de julio de 2025
- **`$tintc_rg52_largefam_lim2_it`** — C. Valenciana large family tax credit lim2 it *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/1997
  - Asked for: Ley 13/1997, de 23 de diciembre, de la Generalitat Valenciana, por la que se regula el tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos, artículo que regula la deducción autonómica por familia numerosa, en la redacción vigente a 1 de julio de 2025.
  - Asked for: Artículo 4, apartado cuatro, de la Ley 13/1997, de 23 de diciembre, de la Generalitat, por la que se regula el tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos, en la redacción vigente a 1 de julio de 2025.
- **`$tintc_rg52_rent_lim1_jt`** — C. Valenciana rent tax credit lim1 jt *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/1997
  - Asked for: Ley 13/1997, de 23 de diciembre, de la Generalitat Valenciana, artículo 4.Uno.j), en la redacción vigente a 1 de julio de 2025, y las disposiciones de modificación de dicho precepto aplicables al ejercicio 2025
  - Asked for: Texto consolidado del artículo 4.Uno.j), número 5.º, de la Ley 13/1997, de 23 de diciembre, de la Generalitat Valenciana, vigente a 1 de julio de 2025 (deducción por arrendamiento de vivienda habitual), incluida la redacción resultante de sus modificaciones vigentes.
- **`$tintc_rg52_rent_lim2_it`** — C. Valenciana rent tax credit lim2 it *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/1997
  - Asked for: Artículo 4.Uno.n) y apartado cuatro de la Ley 13/1997, de 23 de diciembre, de la Generalitat, por la que se regula el tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos, en la redacción vigente para el período impositivo 2025; en particular, las modificaciones introducidas por las leyes de medidas fiscales de la Comunitat Valenciana aplicables a dicho período.
  - Asked for: Artículo 4, apartado cuatro, de la Ley 13/1997, de 23 de diciembre, de la Generalitat Valenciana, por la que se regula el tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos, en la redacción vigente a 1 de julio de 2025
- **`$tintc_rg52_wlbalance_lim1_it`** — C. Valenciana work-life balance  tax credit lim1 it *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/1997
  - Asked for: Ley 13/1997, de 23 de diciembre, de la Generalitat Valenciana, por la que se regula el tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos, artículo 4 (texto consolidado vigente a 1 de julio de 2025, en particular la deducción por conciliación del trabajo con la vida familiar).
- **`$tintc_rg52_wlbalance_lim1_jt`** — C. Valenciana work-life balance  tax credit lim1 jt *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/1997
  - Asked for: Artículo 4 de la Ley 13/1997, de 23 de diciembre, de la Generalitat Valenciana, en su redacción vigente a 1 de julio de 2025 (deducciones autonómicas en el IRPF; deducción por conciliación del trabajo con la vida familiar).
  - Asked for: La ley de medidas fiscales de la Generalitat Valenciana aplicable al ejercicio 2025 que, en su caso, modifique el artículo 4 de la Ley 13/1997 (texto publicado en el DOGV y, en su caso, BOE).
  - (+1 more in the CSV)
- **`$tintc_rg52_wlbalance_lim2_it`** — C. Valenciana work-life balance  tax credit lim2 it *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/1997
  - Asked for: Ley 13/1997, de 23 de diciembre, por la que se regula el tramo autonómico del impuesto sobre la renta de las personas físicas y restantes tributos cedidos, artículo 4 (deducciones autonómicas en el IRPF), en la redacción vigente a 1 de julio de 2025; en particular, las modificaciones de la deducción valenciana por conciliación del trabajo con la vida familiar y sus límites de renta.
  - Asked for: Ley 13/1997, de 23 de diciembre, de la Generalitat Valenciana, reguladora del tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos, artículo 4, apartado cuatro (texto vigente a 1 de julio de 2025).
- **`$tintc_rg52_wlbalance_lim2_jt`** — C. Valenciana work-life balance  tax credit lim2 jt *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/1997
  - Asked for: Ley 13/1997, de 23 de diciembre, por la que se regula el tramo autonómico del impuesto sobre la renta de las personas físicas y restantes tributos cedidos, artículo 4 (texto vigente a 1 de julio de 2025), que regula las deducciones autonómicas del IRPF de la Comunitat Valenciana, incluida la deducción por conciliación del trabajo con la vida familiar.
  - Asked for: Artículo 4, apartado cuatro, de la Ley 13/1997, de 23 de diciembre, de la Generalitat, por la que se regula el tramo autonómico del Impuesto sobre la Renta de las Personas Físicas y restantes tributos cedidos, en su redacción vigente a 1 de julio de 2025.

### Cataluña (18: 2 act ingested since, 4 name an act not in the corpus, 8 name only acts in the corpus, 2 name no act, 2 not legislation)

- **`$bchrg_reg51_amt1`** *(Names no act by number or title.)*
  - Asked for: La normativa de la Generalitat de Catalunya reguladora de l’ajut econòmic per a famílies en què s’hagi produït un naixement o una adopció, incloses les bases reguladores i la convocatòria vigents per a l’exercici 2025.
  - Asked for: La norma de la Generalitat de Catalunya reguladora de l’ajuda econòmica per a famílies en què s’hagi produït un naixement o una adopció, inclosos els articles que fixen la quantia i els requisits vigents el 2025
  - (+1 more in the CSV)
- **`$bchrg_reg51_amt2`** *(Names an act that is not in the corpus.)*
  - Note: Ingested on 26 November 2026, after this run: Ley 18/2003.
  - Not in the corpus: Decreto 151/2009
  - In the corpus: Ley 18/2003
  - Asked for: La Llei 18/2003, de 4 de juliol, de suport a les famílies, i la normativa de desplegament de la Generalitat de Catalunya que regula la prestació econòmica per naixement o adopció de fill/a per a famílies amb necessitats especials (inclosa la modificació vigent el 2025).
  - Asked for: La convocatòria o resolució de la Generalitat de Catalunya corresponent a l’exercici 2025, si l’import de la prestació s’hi fixa o actualitza.
  - (+2 more in the CSV)
- **`$bchrg_reg51_amt3`** *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Ley 18/2003.
  - In the corpus: Ley 18/2003
  - Asked for: La normativa de la Generalitat de Catalunya reguladora de la prestació econòmica per naixement o adopció de fill/a de caràcter sotmès a límit d’ingressos, incloses les disposicions vigents el 2025 que fixen la seva quantia.
  - Asked for: La normativa catalana reguladora i de desplegament de la prestació econòmica per naixement o adopció de fills, en particular la Llei 18/2003, de 4 de juliol, de suport a les famílies, i el decret o l’ordre vigent que en fixa les quanties i els llindars de renda.
- **`$bchrg_reg51_amt4`** *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/2006
  - Asked for: la normativa de la Generalitat de Catalunya vigent a 1 de julio de 2025 que regule la prestación o ayuda económica por nacimiento o adopción y establezca sus cuantías anuales
  - Asked for: la Ley de presupuestos de la Generalitat de Catalunya para 2025, en lo relativo a las cuantías de las prestaciones familiares
  - (+2 more in the CSV)
- **`$bchrg_reg51_lim1`** *(Names an act that is not in the corpus.)*
  - Note: Ingested on 26 November 2026, after this run: Ley 18/2003.
  - Not in the corpus: Decreto 151/2009
  - In the corpus: Ley 18/2003
  - Asked for: Decret 151/2009, de 29 de setembre, de desplegament parcial de la Llei 18/2003, de 4 de juliol, de suport a les famílies (disposicions reguladores de la prestació econòmica per naixement o adopció i el seu llindar de renda)
  - Asked for: Llei 18/2003, de 4 de juliol, de suport a les famílies
- **`$bchrg_reg51_lim2`** *(Names an act that is not in the corpus.)*
  - Note: Ingested on 26 November 2026, after this run: Ley 18/2003.
  - Not in the corpus: Decreto 151/2009
  - In the corpus: Ley 18/2003
  - Asked for: La disposició o norma de la Generalitat de Catalunya que regula la prestació per naixement o adopció i fixa per a l’exercici 2025 els límits d’ingressos segons la composició familiar.
  - Asked for: Llei 18/2003, de 4 de juliol, de suport a les famílies (Cataluña), provisions governing the income-tested childbirth/adoption benefit
  - (+1 more in the CSV)
- **`$bchrg_reg51_lim3`** *(Names an act that is not in the corpus.)*
  - Note: Ingested on 26 November 2026, after this run: Ley 18/2003.
  - Not in the corpus: Decreto 151/2009
  - In the corpus: Ley 18/2003
  - Asked for: La norma catalana reguladora de la prestació econòmica sotmesa al nivell d’ingressos per a famílies amb infants nascuts o adoptats, incluida la Ley 18/2003, de 4 de julio, de apoyo a las familias, y su normativa de desarrollo vigente en 2025 (en particular, el Decreto 151/2009, de 29 de septiembre, de desarrollo parcial de la Ley 18/2003, si establece o remite al umbral).
  - Asked for: La normativa catalana reguladora de la prestació econòmica per naixement, adopció, tutela o acolliment, incloses les disposicions de desplegament que fixen el llindar de renda, vigents el 2025 (Llei 18/2003, de 4 de juliol, de suport a les famílies, i el seu desplegament reglamentari, si escau).
  - (+1 more in the CSV)
- **`$poanc_rg51_amt1`** — Region: Catalunya. Since 2017 this complement is discontinued.Nevertheless, pensioners might be complemented up to the regional GMI threshold in place in Catalunya if they meet the elig. conditions. *(Every act it names is in the corpus.)*
  - In the corpus: Ley 14/2017
  - Asked for: la disposición transitoria tercera de la Ley 14/2017, de 20 de julio, de la renta garantizada de ciudadanía, en su redacción vigente a 1 de julio de 2025
  - Asked for: Disposición transitoria tercera de la Ley 14/2017, de 20 de julio, de la renta garantizada de ciudadanía (texto íntegro vigente a 1 de julio de 2025)
- **`$poanc_rg51_amt2`** — Region: Catalunya *(Every act it names is in the corpus.)*
  - In the corpus: Ley 13/2006; Ley 14/2017
  - Asked for: La normativa catalana vigent el 1 de julio de 2025 que establezca o suprima el complemento regional de Catalunya objeto de este parámetro; en particular, las disposiciones aplicables de la Llei 13/2006, de 27 de juliol, de prestacions socials de caràcter econòmic, y de la Llei 14/2017, del 20 de juliol, de la renda garantida de ciutadania, incluidas sus modificaciones vigentes.
  - Asked for: Llei 14/2017, de 20 de juliol, de la renda garantida de ciutadania, disposició transitòria tercera, and any applicable Catalan provisions amending or repealing the former Catalunya regional complement
  - (+1 more in the CSV)
- **`$tin_perallrg51_amt`** — Catalunya - Personal Tax Allowance for specific tax bases (< 12,450 EUR) *(Every act it names is in the corpus.)*
  - In the corpus: Decreto-ley 36/2020; Decreto-ley 5/2025
  - Asked for: La disposició de la normativa tributària de Catalunya que estableix el mínim personal incrementat per als contribuents amb base imposable inferior a 12.450 euros, en la redacció vigent a 1 de juliol de 2025 (incloses les modificacions del Decret llei 36/2020 i les lleis de mesures fiscals posteriors, si escau).
  - Asked for: Article 611-2 del llibre sisè del Codi tributari de Catalunya, en la redacció vigent el 2025, incloses les modificacions introduïdes per l’article 3.2 del Decret llei 5/2025, de 25 de març.
- **`$tin_perallrg51_lim`** — Catalunya - Personal Tax Allowance income limit *(Names no act by number or title.)*
  - Asked for: The provision of the consolidated tax legislation of Catalonia (Law 1/2024, of 14 March) governing the regional personal minimum and its income-base eligibility threshold, including any amendment in force on 1 July 2025.
  - Asked for: Article 3 of Decree-law 5/2025, of 25 March, amending the consolidated tax legislation of Catalonia, insofar as it modifies the regional personal allowance or its income threshold.
  - (+1 more in the CSV)
- **`$tin_rg51_rate10`** — Region Catalunya: rate 10 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto-ley 5/2025
  - Asked for: The in-force Catalan regional scale in Article 611-1 lists eight brackets only, with the final rate of 25.50% applying “En adelante.” It does not prescribe a marginal rate for a tenth bracket. The parameter description identifies this slot as a zero-width structural placeholder, so the 25.50% rate for the operative top bracket cannot be treated as the value of rate10, and the extracts provide no legal value for the placeholder itself.
  - Asked for: Decret-llei 5/2025, de 25 de març, article 3.1, que modifica l'article 611-1 del llibre sisè del Codi tributari de Catalunya (per comprovar la redacció íntegra de l'escala autonòmica).
- **`$tin_rg51_rate9`** — Region Catalunya: rate 9 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto-ley 5/2025
  - Asked for: La norma catalana que establezca una escala autonómica del IRPF con un noveno tramo, si existe, o la disposición normativa que modifique el artículo 611-1 del Código tributario de Cataluña para incorporarlo.
  - Asked for: Decreto-ley 5/2025, de 25 de marzo, art. 3.1, que modifica el artículo 611-1 de la escala autonómica del IRPF de Cataluña (o cualquier modificación posterior de dicho artículo vigente a 1 de julio de 2025).
- **`$tin_rg51_upthres8`** — Region Catalunya: limit 8 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: Documentación técnica o código fuente de EUROMOD para la definición del valor centinela de límite sin máximo del parámetro tin_cons_es ($tin_rg51_upthres8).
  - Asked for: EUROMOD España policy source tin_cons_es (definition of v_tin_ts_lt8_rg or the fixed numeric sentinel used for an open-ended Catalunya IRPF band)
- **`$tin_rg51_upthres9`** — Region Catalunya: limit 9 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: EUROMOD ES tin_cons_es policy-file specification or parameter metadata defining the numeric no-limit sentinel for tin_rg51_upthres9 (not a legislative source)
  - Asked for: Catalonia’s applicable 2025 IRPF scale has a final 25.50% band applying from €175,000 “En adelante,” so the statutory upper boundary is unlimited and no finite numeric upper threshold is stated. The parameter description identifies its number as an artificial EUROMOD no-limit sentinel, but that sentinel value is not stated in any legal extract. Under the evidence rules it cannot be proposed as a legally supported value; the extract supports only that the band is open-ended.
- **`$tintc_rg51_mortg_lim_it`** — Cataluña mortgage tax credit limit it *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2024; Ley 35/2006
  - Asked for: Artículo 612-4 del libro sexto del Código tributario de Cataluña (deducción por inversión en vivienda habitual: adquisición o rehabilitación), en la redacción vigente a 1 de julio de 2025; para el límite de base imponible aplicable, consultar el texto consolidado del Código tributario de Cataluña y las normas catalanas que lo modifican.
  - Asked for: Código tributario de Cataluña (Decreto legislativo 1/2024, de 12 de marzo), libro sexto, artículo 612-4 y disposiciones conexas, texto consolidado vigente a 1 de julio de 2025, para comprobar si existe una condición de renta aplicable a la deducción por rehabilitación de vivienda habitual.
  - (+1 more in the CSV)
- **`$tintc_rg51_mortg_rate1`** — Cataluña mortgage tax credit (State rate + regional rate) *(Every act it names is in the corpus.)*
  - In the corpus: Ley 35/2006
  - Asked for: Artículo 68.1 de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, en la redacción vigente a 1 de julio de 2025
  - Asked for: Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, artículo 68.1 (deducción por inversión en vivienda habitual), en la redacción aplicable a los contribuyentes con derecho al régimen transitorio; disposición transitoria decimoctava de la misma Ley
- **`$tintc_rg51_mortg_rate2`** — Cataluña mortgage tax credit (State rate + increased regional rate for special cases) *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: Ley 17/2017.
  - In the corpus: Real Decreto Legislativo 3/2004; Ley 17/2017; Ley 35/2006
  - Asked for: artículo 78 del texto refundido de la Ley del Impuesto sobre la Renta de las Personas Físicas, aprobado por el Real Decreto Legislativo 3/2004, de 5 de marzo (tramo autonómico de la deducción por inversión en vivienda habitual)
  - Asked for: normativa de la Comunidad Autónoma de Cataluña que fija el porcentaje autonómico incrementado para determinados contribuyentes en la deducción por inversión en vivienda habitual del IRPF, vigente en 2025
  - (+2 more in the CSV)

### Comunidad de Madrid (16: 3 name an act not in the corpus, 7 name only acts in the corpus, 1 name no act, 5 not legislation)

- **`$bchrg_reg30_amt1`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 19/2022; Ley 5/2021
  - Asked for: Decreto 19/2022, de 20 de abril, del Consejo de Gobierno, por el que se regula la prestación económica de pago mensual por gestación, nacimiento de hijo o adopción de menores.
  - Asked for: Ley 5/2021, de 23 de diciembre, de medidas urgentes para el impulso de la actividad económica y la modernización de la Administración de la Comunidad de Madrid (precepto que establece la ayuda económica por gestación, nacimiento o adopción de menores)
  - (+1 more in the CSV)
- **`$bchrg_reg30_lim1`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 1/2022
  - Asked for: La norma de la Comunidad de Madrid que regula la ayuda económica mensual por gestación, nacimiento de hijo o adopción de menores, incluidos sus requisitos y límites de renta (texto vigente a 1 de julio de 2025).
  - Asked for: Decreto 1/2022, de 19 de enero, del Consejo de Gobierno, por el que se regula la concesión directa de ayudas económicas de pago mensual por gestación, nacimiento de hijo o adopción de menores en la Comunidad de Madrid, y sus modificaciones vigentes a 1 de julio de 2025
- **`$bchrg_reg30_lim2`** *(Names an act that is not in the corpus.)*
  - Not in the corpus: Ley 5/2022
  - Asked for: Ley de la Comunidad de Madrid que estableció en 2022 la prestación económica por gestación, nacimiento o adopción de hijo (la norma de creación y sus disposiciones sobre el requisito de ingresos)
  - Asked for: Decreto del Consejo de Gobierno de la Comunidad de Madrid que desarrolla y regula la prestación económica por gestación, nacimiento o adopción de hijo, en su versión vigente a 1 de julio de 2025
  - (+1 more in the CSV)
- **`$poanc_rg30_amt1`** — Region: Madrid *(Names no act by number or title.)*
  - Asked for: Normativa de la Comunidad de Madrid vigente a 1 de julio de 2025 que, en su caso, establezca un complemento autonómico a la pensión no contributiva de jubilación (ley, decreto u orden de la Comunidad de Madrid para el ejercicio 2025).
  - Asked for: Ley de Presupuestos Generales de la Comunidad de Madrid para 2025 y, si el presupuesto de 2024 estuviera prorrogado, la norma o acuerdo de prórroga aplicable en 2025, incluidos sus anexos de prestaciones y ayudas sociales.
  - (+1 more in the CSV)
- **`$poanc_rg30_amt2`** — Region: Madrid *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2010
  - Asked for: La norma de la Comunidad de Madrid que regule el complemento regional pertinente, en su redacción aplicable a 2025 (en particular, la ley autonómica de presupuestos para 2025 o, si el presupuesto de 2024 fue prorrogado, la norma de prórroga y la normativa sustantiva aplicable).
  - Asked for: La normativa de la Comunidad de Madrid aplicable al IRPF del ejercicio 2025 que fija el mínimo personal y familiar y la escala autonómica del gravamen, incluidas las disposiciones vigentes del texto refundido de las disposiciones legales de la Comunidad de Madrid en materia de tributos cedidos (Decreto Legislativo 1/2010) y sus modificaciones para 2025.
- **`$tin_rg30_rate10`** — Region Madrid: rate 10 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2010
  - Asked for: La norma autonómica de la Comunidad de Madrid vigente a 1 de julio de 2025 que, en su caso, modifique el artículo 1 del texto refundido de las disposiciones legales de la Comunidad de Madrid en materia de tributos cedidos por el Estado, aprobado por Decreto Legislativo 1/2010, relativa a la escala autonómica del IRPF.
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad de Madrid en materia de tributos cedidos por el Estado, aprobado por Decreto Legislativo 1/2010, artículo 1, en su redacción consolidada vigente a 1 de julio de 2025 (para verificar si una modificación posterior establece un décimo tramo).
- **`$tin_rg30_rate7`** — Region Madrid: rate 7 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2010
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad de Madrid en materia de tributos cedidos por el Estado, aprobado por Decreto Legislativo 1/2010, artículo 1, en su redacción vigente a 1 de julio de 2025
- **`$tin_rg30_rate8`** — Region Madrid: rate 8 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 8/2022; Ley 13/2023
  - Asked for: Texto Refundido de las Disposiciones Legales de la Comunidad de Madrid en materia de tributos cedidos por el Estado, artículo 1, texto consolidado vigente a 1 de julio de 2025; leyes de la Comunidad de Madrid que, en su caso, hayan modificado dicho artículo desde la Ley 8/2022
  - Asked for: Ley 13/2023, de 15 de diciembre, por la que se modifica el texto refundido de las disposiciones legales de la Comunidad de Madrid en materia de tributos cedidos por el Estado para deflactar la escala autonómica, el mínimo personal y familiar, las cuantías de las deducciones autonómicas y los límites de renta para la aplicación de las mismas
- **`$tin_rg30_rate9`** — Region Madrid: rate 9 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Decreto Legislativo 1/2010
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad de Madrid en materia de tributos cedidos por el Estado, aprobado por Decreto Legislativo 1/2010, artículo 1, texto consolidado vigente a 1 de julio de 2025
  - Asked for: Documentación técnica de EUROMOD para España, política tin_cons_es, bloque «Tax Schedule - Madrid» (definición de la constante $tin_rg30_rate9 y su tratamiento como banda no utilizada).
- **`$tin_rg30_upthres6`** — Region Madrid: limit 6 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: Código EUROMOD España, fichero tin_cons_es y definición de la variable $tin_rg30_upthres6 (el valor centinela del parámetro de modelo no aparece fijado en la escala legal).
  - Asked for: EUROMOD tin_cons_es parameter metadata or source code defining $tin_rg30_upthres6 (the placeholder is model-defined, not a statutory threshold); no Madrid or state legal act can establish this model-only sentinel.
- **`$tin_rg30_upthres7`** — Region Madrid: limit 7 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: La definición del parámetro tin_cons_es/ArithOp v_tin_ts_lt7_rg en la documentación o el código fuente de EUROMOD (el valor centinela no parece estar fijado por una norma tributaria).
  - Asked for: EUROMOD model parameter source/configuration for tin_cons_es, parameter $tin_rg30_upthres7, and associated ArithOp v_tin_ts_lt7_rg (to verify the model-specific sentinel; this is not a legal source).
- **`$tin_rg30_upthres8`** — Region Madrid: limit 8 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: Código fuente, archivo de parámetros o documentación técnica de EUROMOD para ES/tin_cons_es/def_const/$tin_rg30_upthres8, que establezca el valor centinela numérico usado para representar el límite sin máximo.
  - Asked for: EUROMOD tin_cons_es model parameter specification or source data defining the technical sentinel for Madrid’s unused eighth income-bracket threshold
- **`$tin_rg30_upthres9`** — Region Madrid: limit 9 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Decreto Legislativo 1/2010
  - Asked for: Texto Refundido de las Disposiciones Legales de la Comunidad de Madrid en materia de tributos cedidos por el Estado, aprobado por Decreto Legislativo 1/2010, de 21 de octubre, artículo 1 (texto consolidado vigente a 1 de julio de 2025); ley de la Comunidad de Madrid que, en su caso, modifique para 2025 la escala autonómica del IRPF.
  - Asked for: Código fuente y documentación de parámetros de EUROMOD para España, sistema de 2025: definición de tin_cons_es/def_const/$tin_rg30_upthres9 y ArithOp v_tin_ts_lt9_rg (valor de cierre/sentido de «no limit»).
- **`$tintc_rg30_birth_lim_it`** — C. Madrid birth tax credit limit it *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2010; Ley 13/2023
  - Asked for: Texto Refundido de las disposiciones legales de la Comunidad de Madrid en materia de tributos cedidos por el Estado, aprobado por Decreto Legislativo 1/2010, de 21 de octubre, artículo 4, versión vigente a 1 de julio de 2025 (incluida cualquier modificación posterior sobre los requisitos y límites de renta de la deducción por nacimiento o adopción de hijos).
  - Asked for: Ley 13/2023, de 15 de diciembre, por la que se modifica el Texto Refundido de las disposiciones legales de la Comunidad de Madrid en materia de tributos cedidos por el Estado, disposición que establece o modifica los límites de renta de la deducción por nacimiento o adopción de hijos
- **`$tintc_rg30_rent_lim_it`** — C. Madrid rent tax credit limit it *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2010; Ley 13/2023
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad de Madrid en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2010, de 21 de octubre, artículo que regula la deducción por arrendamiento de vivienda habitual para menores de 35 años, en su redacción vigente a 1 de julio de 2025, junto con las leyes de la Comunidad de Madrid que lo modifican.
  - Asked for: Ley 13/2023, de 15 de diciembre, por la que se modifica el texto refundido de las disposiciones legales de la Comunidad de Madrid en materia de tributos cedidos por el Estado, para deflactar la escala autonómica, el mínimo personal y familiar, las cuantías de las deducciones autonómicas y los límites de renta para la aplicación de las mismas, artículo modificativo del artículo 8
- **`$tintc_rg30_rent_lim_jt`** — C. Madrid rent tax credit limit jt *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2010; Ley 13/2023
  - Asked for: Artículo 8 del Texto Refundido de las Disposiciones Legales de la Comunidad de Madrid en materia de tributos cedidos por el Estado, aprobado por Decreto Legislativo 1/2010, de 21 de octubre, en su redacción vigente a 1 de julio de 2025 (deducción por arrendamiento de vivienda habitual por menores de 35 años), incluyendo las modificaciones de la Ley 13/2023, de 15 de diciembre.
  - Asked for: Texto Refundido de las Disposiciones Legales de la Comunidad de Madrid en materia de tributos cedidos por el Estado, aprobado por Decreto Legislativo 1/2010, de 21 de octubre, artículo 8 (Deducción por arrendamiento de vivienda habitual), en su redacción vigente a 1 de julio de 2025; en particular, la modificación del artículo 8 por la Ley 13/2023, de 15 de diciembre.

### Castilla y León (14: 1 name an act not in the corpus, 6 name only acts in the corpus, 1 name no act, 6 not legislation)

- **`$poanc_rg41_amt1`** — Region: Castilla y León *(Names an act that is not in the corpus.)*
  - Note: Ingested on 26 November 2026, after this run: Ley 16/2010.
  - Not in the corpus: Ley 7/2010
  - In the corpus: Ley 16/2010
  - Asked for: La normativa autonómica vigente en Castilla y León a 1 de julio de 2025 que establezca, en su caso, un complemento autonómico a las pensiones no contributivas de jubilación; en particular, la ley de presupuestos generales de la Comunidad de Castilla y León para 2025 y su normativa autonómica de desarrollo.
  - Asked for: Ley 7/2010, de 30 de agosto, por la que se regula la Renta Garantizada de Ciudadanía de Castilla y León, en su redacción vigente en 2025, y su normativa de desarrollo, para comprobar la prestación autonómica de apoyo de bajos ingresos descrita como distinta del complemento de pensión.
  - (+3 more in the CSV)
- **`$poanc_rg41_amt2`** — Region: Castilla y León *(Names no act by number or title.)*
  - Asked for: Castilla y León legislation in force on 1 July 2025 establishing or regulating the regional complement/top-up for the relevant pension benefit, including any 2025 annual implementing or budgetary provision fixing its amount.
  - Asked for: La ley de presupuestos generales de la Comunidad de Castilla y León para 2025, incluidas sus disposiciones sobre complementos autonómicos de las pensiones no contributivas (o, si no se aprobó una nueva ley, la disposición de prórroga presupuestaria aplicable en 2025).
  - (+1 more in the CSV)
- **`$tin_rg41_rate10`** — Region Castilla y León: rate 10 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2013
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad de Castilla y León en materia de tributos propios y cedidos, aprobado por Decreto Legislativo 1/2013, de 12 de septiembre, precepto vigente que establece la escala autonómica del IRPF (incluidas sus modificaciones vigentes a 1 de julio de 2025).
- **`$tin_rg41_rate2`** — Region Castilla y León: rate 2 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2013
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad de Castilla y León en materia de tributos propios y cedidos, aprobado por Decreto Legislativo 1/2013, de 12 de septiembre, en su redacción vigente a 1 de julio de 2025 (escala autonómica del IRPF, base liquidable general).
  - Asked for: Decreto Legislativo 1/2013, de 12 de septiembre, por el que se aprueba el texto refundido de las disposiciones legales de la Comunidad de Castilla y León en materia de tributos propios y cedidos, artículo que establece la escala autonómica del IRPF sobre la base liquidable general, en su redacción consolidada vigente a 1 de julio de 2025; y, en su caso, las leyes de Castilla y León que lo modificaron con efectos para los ejercicios 2022 a 2025.
- **`$tin_rg41_rate3`** — Region Castilla y León: rate 3 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2013
  - Asked for: Decreto Legislativo 1/2013, de 12 de septiembre, por el que se aprueba el texto refundido de las disposiciones legales de la Comunidad de Castilla y León en materia de tributos propios y cedidos, precepto que establece la escala autonómica del IRPF vigente en 2025; en su caso, la ley de Castilla y León que lo modificó para 2025.
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad de Castilla y León en materia de tributos propios y cedidos, aprobado por Decreto Legislativo 1/2013, de 12 de septiembre, artículo 1 (escala autonómica del Impuesto sobre la Renta de las Personas Físicas), en su redacción vigente a 1 de julio de 2025, incluidas las leyes de Castilla y León que lo hayan modificado.
- **`$tin_rg41_rate6`** — Region Castilla y León: rate 6 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2013
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad de Castilla y León en materia de tributos propios y cedidos, aprobado por Decreto Legislativo 1/2013, de 12 de septiembre, artículo 1 (texto consolidado vigente a 1 de julio de 2025).
- **`$tin_rg41_rate7`** — Region Castilla y León: rate 7 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Decreto Legislativo 1/2013
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad de Castilla y León en materia de tributos propios y cedidos, aprobado por Decreto Legislativo 1/2013, de 12 de septiembre, artículo 1 (texto consolidado vigente a 1 de julio de 2025)
  - Asked for: Decreto Legislativo 1/2013, de 12 de septiembre, por el que se aprueba el texto refundido de las disposiciones legales de la Comunidad de Castilla y León en materia de tributos propios y cedidos, artículo 1, en su versión vigente a 1 de julio de 2025 (para confirmar la escala regional aplicable; el extracto disponible muestra cinco rates, pero no fija un tipo cero para un séptimo tramo inactivo).
  - (+1 more in the CSV)
- **`$tin_rg41_rate8`** — Region Castilla y León: rate 8 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Decreto Legislativo 1/2013
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad de Castilla y León en materia de tributos propios y cedidos, aprobado por Decreto Legislativo 1/2013, de 12 de septiembre, en su versión vigente a 1 de julio de 2025
  - Asked for: EUROMOD ES country report or model specification documenting the Castilla y León unused eighth-bracket placeholder (not a value stated by the supplied legal extracts)
- **`$tin_rg41_rate9`** — Region Castilla y León: rate 9 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2013
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad de Castilla y León en materia de tributos propios y cedidos, aprobado por Decreto Legislativo 1/2013, de 12 de septiembre, en su redacción vigente a 1 de julio de 2025 (to verify the current regional IRPF scale; a separate model-source specification would be needed to establish a placeholder value for a bracket not created by law).
  - Asked for: No legal act is expected to state a rate for an unused, model-only ninth bracket; the model's parameter or implementation specification defining this placeholder would be needed. For statutory confirmation of Castilla y León's active regional IRPF scale: Texto refundido de las disposiciones legales de la Comunidad de Castilla y León en materia de tributos propios y cedidos, artículo 1 (escala autonómica), versión vigente a 1 de julio de 2025.
- **`$tin_rg41_upthres5`** — Region Castilla y León: limit 5 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad de Castilla y León en materia de tributos propios y cedidos, artículo 1 («Escala autonómica»), texto consolidado vigente a 1 de julio de 2025 (to confirm that no later amendment changes the schedule; the numeric EUROMOD sentinel is a model convention, not a statutory value).
  - Asked for: EUROMOD ES country report or model parameter documentation specifying the numeric coding (sentinel) for an unlimited upper threshold in the Castilla y León IRPF schedule
- **`$tin_rg41_upthres6`** — Region Castilla y León: limit 6 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2013; Ley 35/2006
  - Asked for: Decreto Legislativo 1/2013, de 12 de septiembre, por el que se aprueba el texto refundido de las disposiciones legales de la Comunidad de Castilla y León en materia de tributos propios y cedidos, artículos relativos a la escala autonómica del IRPF, en la redacción vigente el 1 de julio de 2025
  - Asked for: Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, disposiciones sobre la escala autonómica y normativa estatal aplicable vigente el 1 de julio de 2025
  - (+2 more in the CSV)
- **`$tin_rg41_upthres7`** — Region Castilla y León: limit 7 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Decreto Legislativo 1/2013
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad de Castilla y León en materia de tributos propios y cedidos, aprobado por Decreto Legislativo 1/2013, de 12 de septiembre, en su redacción consolidada vigente a 1 de julio de 2025; en particular, las modificaciones de la escala autonómica del IRPF.
  - Asked for: EUROMOD ES model parameter definition/configuration for tin_cons_es, specifically the mapping of Castilla y León's unused seventh-threshold slot to the numeric no-limit sentinel.
- **`$tin_rg41_upthres8`** — Region Castilla y León: limit 8 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Decreto Legislativo 1/2013
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad de Castilla y León en materia de tributos propios y cedidos, aprobado por Decreto Legislativo 1/2013, de 12 de septiembre, en la redacción vigente a 1 de julio de 2025
  - Asked for: Norma de la Comunidad de Castilla y León que, en su caso, modifica para el ejercicio 2025 la escala autonómica del IRPF (ley autonómica de medidas tributarias vigente en 2025)
  - (+1 more in the CSV)
- **`$tin_rg41_upthres9`** — Region Castilla y León: limit 9 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Decreto Legislativo 1/2013
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad de Castilla y León en materia de tributos propios y cedidos, aprobado por Decreto Legislativo 1/2013, artículo 1 (escala autonómica), en su redacción vigente a 1 de julio de 2025
  - Asked for: Documentación técnica de EUROMOD para España, versión del sistema 2025: definición de los parámetros regionales del IRPF en tin_cons_es, incluido el mapeo de «sin límite» al umbral 9 de Castilla y León.
  - (+1 more in the CSV)

### Aragón (12: 1 name an act not in the corpus, 5 name only acts in the corpus, 6 name no act)

- **`$bchrg_reg24_basic_amt`** — Basic amount of means-tested child benefit for multiple birth (Aragón) *(Names no act by number or title.)*
  - Asked for: Orden del Gobierno de Aragón por la que se convocan para el año 2025 ayudas económicas para familias con hijos e hijas nacidos de partos múltiples o procedentes de adopción múltiple, apartado relativo a la cuantía de las ayudas.
  - Asked for: Orden del Gobierno de Aragón por la que se establecen las bases reguladoras de las ayudas económicas para familias con hijos e hijas nacidos de partos múltiples o procedentes de adopción múltiple, texto consolidado vigente en 2025, artículo relativo a la cuantía.
  - (+2 more in the CSV)
- **`$bchrg_reg24_lim1`** — Limit1 of means-tested child benefit  for multiple birth (Aragón) *(Names no act by number or title.)*
  - Asked for: La norma reguladora y la convocatoria del Gobierno de Aragón para 2025 de las ayudas económicas a familias con hijos nacidos de parto múltiple, incluidas las bases que fijan los límites de ingresos.
  - Asked for: La orden o convocatoria del Gobierno de Aragón vigente en 2025 que regula o convoca las ayudas económicas a familias por parto múltiple, incluida la disposición que fija sus límites de ingresos y, en su caso, las bases reguladoras autonómicas aplicables.
- **`$bchrg_reg24_lim2`** — Limit2 of means-tested child benefit  for multiple birth (Aragón) *(Names no act by number or title.)*
  - Asked for: La norma de la Comunidad Autónoma de Aragón que regula la prestación económica por parto o adopción múltiple y fija sus límites de renta familiar, en la redacción vigente a 1 de julio de 2025; en su caso, la convocatoria o disposición anual de actualización de esa prestación para 2025.
  - Asked for: La norma autonómica de Aragón reguladora de las ayudas económicas a familias por parto múltiple (disposición que fija los tramos de renta y cuantías, y sus modificaciones vigentes a 1 de julio de 2025), publicada en el Boletín Oficial de Aragón.
- **`$bchrg_reg24_lim3`** — Limit3 of means-tested child benefit  for multiple birth (Aragón) *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 48/1993
  - Asked for: La norma autonómica de Aragón (orden o decreto) reguladora de las ayudas económicas a familias con hijos nacidos de partos múltiples, en la redacción vigente a 1 de julio de 2025, incluidas sus modificaciones hasta 2025.
  - Asked for: La convocatoria de Aragón para 2025 de ayudas económicas a familias con hijos nacidos de partos múltiples, si fija o actualiza los límites de renta.
  - (+2 more in the CSV)
- **`$bchrg_reg24_lim4`** — Limit4 of means-tested child benefit  for multiple birth (Aragón) *(Names no act by number or title.)*
  - Asked for: La convocatoria anual de ayudas por parto o adopción múltiple de Aragón vigente a 1 de julio de 2025, con sus bases reguladoras o resolución de convocatoria que establezca los límites de renta familiar.
  - Asked for: Convocatoria de ayudas de Aragón para 2025 destinadas a familias con hijos e hijas nacidos de partos múltiples o procedentes de adopción múltiple, con sus bases reguladoras; en particular, la orden o resolución del departamento competente que fije los tramos de renta familiar y las cuantías de la ayuda.
- **`$bchrg_reg24_lim5`** — Limit5 of means-tested child benefit  for multiple birth (Aragón) *(Names no act by number or title.)*
  - Asked for: Normativa de la Comunidad Autónoma de Aragón que regula las prestaciones económicas condicionadas por nivel de renta por parto o adopción múltiple, incluida la disposición vigente a 1 de julio de 2025 que fija sus tramos de renta.
  - Asked for: Norma aragonesa reguladora de las ayudas económicas para familias con hijos nacidos de partos múltiples o procedentes de adopción múltiple, en su redacción vigente a 1 de julio de 2025; si los límites se actualizan mediante convocatoria, la convocatoria de ayudas correspondiente a 2025 publicada por el órgano competente del Gobierno de Aragón.
- **`$bchrg_reg24_lim6`** — Limit6 of means-tested child benefit  for multiple birth (Aragón) *(Names no act by number or title.)*
  - Asked for: La norma aragonesa reguladora de las ayudas económicas a familias por parto o adopción múltiple (incluida la disposición que fija el límite de ingresos para el sexto tramo) vigente a 1 de julio de 2025; en particular, la orden anual del Gobierno de Aragón de convocatoria y bases de estas ayudas para 2025, si el límite se establece o actualiza por convocatoria.
  - Asked for: La orden del Gobierno de Aragón que regula las prestaciones económicas de apoyo a las familias por parto múltiple y fija sus límites de ingresos, en la redacción vigente a 1 de julio de 2025.
  - (+1 more in the CSV)
- **`$poanc_rg24_amt2`** — Region: Aragon *(Every act it names is in the corpus.)*
  - In the corpus: Ley 3/2021
  - Asked for: Ley de Presupuestos de la Comunidad Autónoma de Aragón para 2025, disposiciones sobre la cuantía de la Prestación Aragonesa Complementaria del Ingreso Mínimo Vital
  - Asked for: Orden de la Consejera de Bienestar Social y Familia que determina para 2025 la cuantía concreta de la Prestación Aragonesa Complementaria del Ingreso Mínimo Vital
  - (+2 more in the CSV)
- **`$tin_rg24_rate6`** — Region Aragon: rate 6 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2005
  - Asked for: La norma de la Comunidad Autónoma de Aragón que, vigente a 1 de julio de 2025, modifica el artículo 110.1 del texto refundido de las disposiciones dictadas por la Comunidad Autónoma de Aragón en materia de tributos cedidos (escala autonómica del IRPF).
  - Asked for: Texto refundido de las disposiciones dictadas por la Comunidad Autónoma de Aragón en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2005, de 26 de septiembre, artículo 110.1, en su redacción vigente a 1 de julio de 2025 (incluidas las leyes autonómicas posteriores que lo hayan modificado).
- **`$tin_rg24_upthres1`** — Region Aragon: limit 1 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2005; Ley 17/2023
  - Asked for: Artículo 110.1 del Texto Refundido de las disposiciones dictadas por la Comunidad Autónoma de Aragón en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2005, de 26 de septiembre, en su redacción vigente a 1 de julio de 2025.
  - Asked for: La norma aragonesa que modificó el artículo 110.1 y fijó la escala autonómica del IRPF aplicable en 2025 (ley de medidas tributarias de Aragón, ejercicio 2025, si procede).
  - (+2 more in the CSV)
- **`$tin_rg24_upthres3`** — Region Aragon: limit 3 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2005
  - Asked for: La norma de la Comunidad Autónoma de Aragón que fija o modifica para 2025 la escala autonómica del IRPF del artículo 110-1 del Texto Refundido de las disposiciones dictadas por la Comunidad Autónoma de Aragón en materia de tributos cedidos (Decreto Legislativo 1/2005, de 26 de septiembre), en particular la disposición con la escala aplicable al ejercicio 2025.
  - Asked for: Texto refundido de las disposiciones dictadas por la Comunidad Autónoma de Aragón en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2005, de 26 de septiembre, del Gobierno de Aragón, artículo 110.1 (redacción vigente a 1 de julio de 2025); normas posteriores de la Comunidad Autónoma de Aragón que hayan modificado la escala autonómica del IRPF para 2025.
- **`$tin_rg24_upthres6`** — Region Aragon: limit 6 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2005
  - Asked for: Texto refundido de las disposiciones dictadas por la Comunidad Autónoma de Aragón en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2005, de 26 de septiembre, artículo 110.1, en su redacción vigente a 1 de julio de 2025 (incluidas sus modificaciones posteriores sobre la escala autonómica del IRPF).
  - Asked for: Texto consolidado, vigente a 1 de julio de 2025, del Decreto Legislativo 1/2005, de 26 de septiembre, del Gobierno de Aragón, por el que se aprueba el texto refundido de las disposiciones dictadas por la Comunidad Autónoma de Aragón en materia de tributos cedidos, en particular el artículo 110.1 (escala autonómica del IRPF).
  - (+1 more in the CSV)

### Ceuta (12: 4 name only acts in the corpus, 2 name no act, 6 not legislation)

- **`$bsarg_rg63_basic_amt`** — Ceuta: GMI basic amount *(Names no act by number or title.)*
  - Asked for: Reglamento del Ingreso Mínimo de Inserción Social de la Ciudad Autónoma de Ceuta, en su versión vigente a 1 de julio de 2025 (BOCCE), incluida la disposición que fija la cuantía básica mensual.
  - Asked for: Acuerdo o disposición de la Ciudad Autónoma de Ceuta publicado en el BOCCE que actualizó la cuantía básica del IMIS con efectos desde 1 de enero de 2023, y cualquier modificación o actualización posterior vigente a 1 de julio de 2025.
- **`$bsarg_rg63_up_lim`** — Ceuta: GMI upper limit *(Names no act by number or title.)*
  - Asked for: Reglamento regulador de las ayudas económicas del Ingreso Mínimo de Inserción Social (IMIS) de la Ciudad Autónoma de Ceuta, en su texto vigente a 1 de julio de 2025, incluidas sus modificaciones y las disposiciones de actualización de cuantías aplicables a 2025.
  - Asked for: Reglamento del Ingreso Mínimo de Inserción Social de la Ciudad Autónoma de Ceuta, en su versión vigente a 1 de julio de 2025, y las disposiciones de la Ciudad Autónoma de Ceuta que lo modifiquen o actualicen en 2023-2025, en particular las que fijen el límite máximo mensual de la prestación.
- **`$tin_rg63_rate10`** — Region Ceuta: rate 10 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 35/2006
  - Asked for: Artículo 65 de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas (texto vigente a 1 de julio de 2025), relativo a la escala autonómica del impuesto.
  - Asked for: La documentación de definición/configuración de la política EUROMOD tin_cons_es para Ceuta (ES63), que establece los valores de los slots de tipo no utilizados de la escala autonómica.
- **`$tin_rg63_rate6`** — Region Ceuta: rate 6 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 35/2006; Ley 26/2014
  - Asked for: artículo 65 de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas (LIRPF), en su versión vigente a 1 de julio de 2025
  - Asked for: Ley 26/2014, de 27 de noviembre, por la que se modifica la Ley 35/2006 del IRPF, artículo 1.41 (modificación del artículo 65), en la redacción publicada en el BOE y sus disposiciones de entrada en vigor.
- **`$tin_rg63_rate7`** — Region Ceuta: rate 7 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 35/2006
  - Asked for: artículo 65 de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas
  - Asked for: No legal document: the seventh-rate placeholder is a model-specific parameter for an unused bracket, rather than a statutory rate; no source act is identified in the extracts as setting that placeholder.
- **`$tin_rg63_rate8`** — Region Ceuta: rate 8 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 35/2006
  - Asked for: artículo 65 de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas (escala autonómica aplicable a los residentes en Ceuta y Melilla), en la redacción vigente a 1 de julio de 2025
  - Asked for: Código o documentación de EUROMOD para tin_cons_es de Ceuta (ES63), versión aplicable al sistema 2025, que define el valor del slot no legislado rate8.
- **`$tin_rg63_rate9`** — Region Ceuta: rate 9 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 35/2006
  - Asked for: Artículo 65 de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas (texto vigente a 1 de julio de 2025), que establece la escala autonómica aplicable a los residentes en Ceuta y Melilla.
- **`$tin_rg63_upthres5`** — Region Ceuta: limit 5 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 35/2006
  - Asked for: Texto consolidado de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, artículo 65, en la redacción vigente el 1 de julio de 2025
  - Asked for: Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, artículo 65, texto vigente a 1 de julio de 2025; en particular, la escala aplicable en 2025 a los residentes en Ceuta por remisión de la disposición adicional trigésima segunda.
- **`$tin_rg63_upthres6`** — Region Ceuta: limit 6 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 35/2006
  - Asked for: Artículo 65 del texto refundido de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas (escala estatal general vigente a 1 de julio de 2025).
  - Asked for: EUROMOD Spain model parameter/value record or model specification for euromod://ES/tin_cons_es/def_const/$tin_rg63_upthres6 (the model-side source for this placeholder; no applicable legal document is indicated by the supplied extracts).
- **`$tin_rg63_upthres7`** — Region Ceuta: limit 7 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 35/2006
  - Asked for: artículo 65 de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas (escala autonómica aplicable a Ceuta por remisión de la disposición adicional trigésima segunda); este texto podría confirmar la escala legal efectiva, pero el marcador técnico del séptimo tramo es un valor interno del modelo y no consta como valor fijado por una norma
  - Asked for: EUROMOD Spain 2025 parameter file or model-code specification for tin_cons_es, including the ArithOp that assigns tin_rg63_upthres7 to v_tin_ts_lt7_rg.
- **`$tin_rg63_upthres8`** — Region Ceuta: limit 8 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 35/2006
  - Asked for: artículo 65 de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas (escala autonómica aplicable a Ceuta)
  - Asked for: EUROMOD España technical parameter documentation or source-code/configuration history for tin_cons_es/$tin_rg63_upthres8 (to verify the implementation sentinel; no statutory act in the extracts states this placeholder value).
- **`$tin_rg63_upthres9`** — Region Ceuta: limit 9 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 35/2006
  - Asked for: artículo 65 de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas (escala autonómica aplicable a los residentes en Ceuta conforme a la disposición adicional trigésima segunda)
  - Asked for: Documentación de especificación del sistema EUROMOD para España y archivo de parámetros del sistema ES que definen tin_cons_es/def_const/$tin_rg63_upthres9

### Andalucía (11: 2 name an act not in the corpus, 2 name only acts in the corpus, 2 name no act, 5 not legislation)

- **`$bchrg_reg61_amt1`** — Amount of means-tested child benefit  for children under 3 *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 137/2002
  - Asked for: Decreto 137/2002, de 30 de abril, de apoyo a las familias andaluzas (artículo 4, and any amendments in force as of 1 de julio de 2025)
  - Asked for: Orden de 6 de mayo de 2002, por la que se regulan ayudas económicas por hijos menores de tres años en el momento de un nuevo nacimiento, and any amendments in force as of 1 de julio de 2025
  - (+1 more in the CSV)
- **`$bchrg_reg61_amt2`** — Amount of means-tested child benefit for multiple birth *(Names an act that is not in the corpus.)*
  - Not in the corpus: Decreto 137/2002
  - Asked for: Normativa de la Junta de Andalucía que regula la ayuda económica por parto múltiple, en particular el Decreto 137/2002, de 30 de abril, de apoyo a las familias andaluzas, y su normativa de desarrollo/modificación vigente a 1 de julio de 2025.
  - Asked for: Decreto 137/2002, de 30 de abril, de apoyo a las familias andaluzas, en su redacción vigente, disposiciones relativas a las ayudas económicas por partos múltiples.
  - (+1 more in the CSV)
- **`$poanc_rg61_amt1`** — Region: Andalusia *(Names no act by number or title.)*
  - Asked for: Acuerdo del Consejo de Gobierno de la Junta de Andalucía por el que se determina para el año 2025 la cuantía de la ayuda social de carácter extraordinario a favor de pensionistas por jubilación e invalidez en sus modalidades no contributivas.
- **`$poanc_rg61_amt2`** — Region: Andalusia *(Names no act by number or title.)*
  - Asked for: La Ley del Presupuesto de la Comunidad Autónoma de Andalucía para 2025 y, en su caso, la norma autonómica de desarrollo que regule las ayudas o complementos regionales a pensionistas para 2025.
  - Asked for: La normativa autonómica andaluza vigente en 2025 que regule o establezca ayudas o complementos autonómicos para pensionistas en Andalucía, incluidas las disposiciones sobre cuantías aplicables en 2025.
- **`$tin_rg61_rate10`** — Region Andalusia: rate 10 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: Documentación de EUROMOD para España, sistema 2025, política tin_cons_es: regla de asignación de tipos a los tramos no utilizados de la escala autonómica de Andalucía.
  - Asked for: Documentación de EUROMOD para España, política tin_cons_es, año de sistema 2025: convención de asignación de tipos a los tramos no utilizados de la escala autonómica de Andalucía ($tin_rg61_rate10).
- **`$tin_rg61_rate7`** — Region Andalusia: rate 7 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 5/2021
  - Asked for: Ley 5/2021, de 20 de octubre, de Tributos Cedidos de la Comunidad Autónoma de Andalucía, artículo 23, en su redacción vigente a 1 de julio de 2025; and any later law or decreto-ley of the Comunidad Autónoma de Andalucía amending that article.
- **`$tin_rg61_rate8`** — Region Andalusia: rate 8 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 5/2021
  - Asked for: Texto consolidado vigente a 1 de julio de 2025 de la Ley 5/2021, de 20 de octubre, de Tributos Cedidos de la Comunidad Autónoma de Andalucía, artículo 23 (incluidas las modificaciones posteriores de la escala autonómica del IRPF).
  - Asked for: Texto consolidado de la Ley 5/2021, de 20 de octubre, de Tributos Cedidos de la Comunidad Autónoma de Andalucía, artículo 23 (escala autonómica), vigente a 1 de julio de 2025, incluidas las disposiciones autonómicas posteriores que pudieran modificar dicho artículo.
- **`$tin_rg61_rate9`** — Region Andalusia: rate 9 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: The effective Andalusian regional IRPF scale in chunk 5/2021 Artículo 23 has five brackets, with the fifth applying «En adelante». It does not establish a rate for a ninth bracket or state that an unused EUROMOD array slot must be zero. The zero is a model filler convention, not a value stated by these legal extracts, so it cannot be legally evidenced here.
  - Asked for: Documentación técnica o especificación del modelo EUROMOD para tin_cons_es y la fórmula v_tin_ts_rt9_rg, que establezca el valor de relleno de las posiciones de la matriz de tipos regionales.
- **`$tin_rg61_upthres6`** — Region Andalusia: limit 6 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: Código de conducta/modelo EUROMOD para España, especificación de la matriz de umbrales de tin_cons_es (incluida la fórmula v_tin_ts_lt6_rg y el valor de relleno para tramos inactivos).
  - Asked for: EUROMOD tin_cons_es parameter specification or source code defining the no-upper-limit placeholder for $tin_rg61_upthres6 (the inactive sixth Andalusian regional income-tax band)
- **`$tin_rg61_upthres7`** — Region Andalusia: limit 7 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: Documentación técnica o metadatos de EUROMOD que definan el valor numérico del marcador «no upper limit» para tin_cons_es; los extractos legales disponibles no fijan un umbral de séptimo tramo.
  - Asked for: EUROMOD Spain model parameter specification or implementation documentation for tin_cons_es, defining the numeric encoding of an inactive bracket with no upper limit
- **`$tin_rg61_upthres8`** — Region Andalusia: limit 8 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: Documentación técnica o especificación de tin_cons_es de EUROMOD que defina el valor de relleno para los umbrales de tramos no utilizados.
  - Asked for: EUROMOD documentation or parameter metadata for the Spanish tin_cons_es regional tax-scale threshold array, specifying the padding convention/value for unused bracket slots (including Andalusia's eighth-threshold slot).

### Región de Murcia (11: 7 name only acts in the corpus, 1 name no act, 3 not legislation)

- **`$poanc_rg62_amt1`** — Region: Murcia *(Names no act by number or title.)*
  - Asked for: La Ley de Presupuestos Generales de la Comunidad Autónoma de la Región de Murcia para 2025, en las disposiciones relativas a complementos autonómicos de pensiones no contributivas
  - Asked for: La norma autonómica vigente de la Región de Murcia que regule, en su caso, los complementos a las pensiones no contributivas
- **`$poanc_rg62_amt2`** — Region: Murcia *(Every act it names is in the corpus.)*
  - In the corpus: Ley 3/2025
  - Asked for: La norma autonómica de la Región de Murcia, vigente en 2025, que regule o establezca complementos económicos regionales a pensiones (si existe).
  - Asked for: Ley de Presupuestos Generales de la Comunidad Autónoma de la Región de Murcia para el ejercicio 2025 (Ley 3/2025, de 23 de julio), disposiciones o anexos sobre complementos regionales a pensiones, si los hubiere.
  - (+1 more in the CSV)
- **`$tin_rg62_rate10`** — Region Murcia: rate 10 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: Normativa del Impuesto sobre la Renta de las Personas Físicas de la Región de Murcia que establezca la regla de cumplimentación de los tramos no existentes en la escala autonómica (si existe).
  - Asked for: No se identifica una norma adicional que establezca una tasa para un décimo tramo inexistente en la escala murciana; el cero descrito corresponde a una convención de la matriz de parámetros de EUROMOD, no a un valor fijado por la legislación.
- **`$tin_rg62_rate7`** — Region Murcia: rate 7 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2010
  - Asked for: Texto refundido de las disposiciones legales vigentes en la Región de Murcia en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2010, de 5 de noviembre, artículo 2, en su redacción vigente a 1 de julio de 2025 (para confirmar la escala autonómica aplicable).
  - Asked for: Leyes de medidas tributarias de la Comunidad Autónoma de la Región de Murcia publicadas entre 2023 y el 1 de julio de 2025, en cuanto modifiquen el artículo 2 del Decreto Legislativo 1/2010
- **`$tin_rg62_rate8`** — Region Murcia: rate 8 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2010
  - Asked for: Texto refundido de las disposiciones legales vigentes en la Región de Murcia en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2010, de 5 de noviembre, artículo 2, texto consolidado vigente a 1 de julio de 2025; and any regional law amending that article effective on that date
  - Asked for: Una ley de la Comunidad Autónoma de la Región de Murcia, vigente a 1 de julio de 2025, que modifique el artículo 2 del Texto Refundido de las disposiciones legales vigentes en la Región de Murcia en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2010, y establezca un octavo tramo en la escala autonómica del IRPF.
- **`$tin_rg62_upthres4`** — Region Murcia: limit 4 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2010; Ley 3/2025
  - Asked for: Texto refundido de las disposiciones legales vigentes en la Región de Murcia en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2010, de 5 de noviembre, en su redacción vigente para el ejercicio 2025 (precepto que establece la escala autonómica del IRPF aplicable desde 2023).
  - Asked for: Ley de Presupuestos Generales de la Comunidad Autónoma de la Región de Murcia para el ejercicio 2025, Ley 3/2025, de 23 de julio, en su caso, precepto modificativo de la escala autonómica del IRPF.
  - (+1 more in the CSV)
- **`$tin_rg62_upthres5`** — Region Murcia: limit 5 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: La escala autonómica de Murcia citada establece que el último tramo comienza en 60.000 euros y se aplica «En adelante», por lo que no fija un límite superior finito para el quinto tramo. El valor solicitado es un umbral numérico placeholder del modelo; los extractos no fijan el valor numérico finito que debe usarse como sentinel. No es posible inferirlo de la ley ni reutilizar el valor snapshot como evidencia.
  - Asked for: La especificación de calibración/configuración de EUROMOD para tin_cons_es (no es un documento legislativo; la normativa tributaria establece que el tramo superior es «En adelante», pero no fija el valor numérico sentinel).
- **`$tin_rg62_upthres6`** — Region Murcia: limit 6 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 8/2004; Decreto Legislativo 1/2010
  - Asked for: La normativa autonómica de la Región de Murcia que establezca la escala autonómica del IRPF aplicable en 2025 (incluidas las modificaciones vigentes de la Ley 8/2004, de 28 de diciembre, de Medidas Administrativas, Tributarias, de Tasas y de Función Pública).
  - Asked for: EUROMOD ES tin_cons_es model input/code or parameter-history documentation for euromod://ES/tin_cons_es/def_const/$tin_rg62_upthres6 (source for the effectively infinite placeholder).
  - (+1 more in the CSV)
- **`$tin_rg62_upthres7`** — Region Murcia: limit 7 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2010
  - Asked for: Decreto Legislativo 1/2010, de 5 de noviembre, por el que se aprueba el Texto Refundido de las disposiciones legales vigentes en la Región de Murcia en materia de tributos cedidos, artículo que regula la escala autonómica del IRPF, en la redacción vigente a 1 de julio de 2025.
  - Asked for: Norma de la Comunidad Autónoma de la Región de Murcia publicada antes del 1 de julio de 2025 que, en su caso, modifique para 2025 la escala autonómica del IRPF establecida en el Decreto Legislativo 1/2010
- **`$tin_rg62_upthres8`** — Region Murcia: limit 8 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2010
  - Asked for: Decreto Legislativo 1/2010, de 5 de noviembre, por el que se aprueba el texto refundido de las disposiciones legales vigentes en la Región de Murcia en materia de tributos cedidos (en particular, las disposiciones sobre la escala autonómica del IRPF, en su redacción vigente a 1 de julio de 2025).
  - Asked for: Las leyes de la Región de Murcia de medidas tributarias que modificaron dicho texto refundido y estuvieran vigentes a 1 de julio de 2025, en particular la ley de medidas tributarias correspondiente al ejercicio 2025, si la escala fue modificada para ese ejercicio.
  - (+2 more in the CSV)
- **`$tin_rg62_upthres9`** — Region Murcia: limit 9 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2010
  - Asked for: Texto refundido de las disposiciones legales vigentes en la Región de Murcia en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2010, de 5 de noviembre, en su redacción vigente a 1 de julio de 2025 (disposición relativa a la escala autonómica del IRPF); en su caso, la ley de medidas tributarias de la Región de Murcia para 2025 que lo modifique
  - Asked for: Decreto Legislativo 1/2010, de 5 de noviembre, por el que se aprueba el texto refundido de las disposiciones legales vigentes en la Región de Murcia en materia de tributos cedidos (precepto que regula la escala autonómica del IRPF, en su redacción vigente a 1 de julio de 2025).
  - (+1 more in the CSV)

### Illes Balears (10: 9 name only acts in the corpus, 1 name no act)

- **`$bsarg_rg53_amt1`** — Illes Balears GMI amount, 1 member family *(Every act it names is in the corpus.)*
  - In the corpus: Ley 19/2021
  - Asked for: La normativa estatal que fija o actualiza para 2025 la cuantía garantizada del ingreso mínimo vital de una persona beneficiaria, conforme a la Ley 19/2021, de 20 de diciembre, por la que se establece el ingreso mínimo vital, en su redacción vigente a 1 de julio de 2025.
  - Asked for: El acuerdo del Consejo de Gobierno de las Illes Balears o la resolución de la consejería competente que actualice para 2025 las cuantías de la renta social garantizada conforme al ingreso mínimo vital, si se adoptó una actualización autonómica.
  - (+1 more in the CSV)
- **`$bsarg_rg53_amt2`** — Illes Balears GMI amount, 2 member family *(Names no act by number or title.)*
  - Asked for: La norma estatal de revalorización para 2025 que fija la cuantía del ingreso mínimo vital (Real Decreto-ley o disposición estatal anual de actualización de las cuantías del ingreso mínimo vital para 2025)
  - Asked for: La disposición o resolución de la Comunitat Autònoma de les Illes Balears que actualice para 2025 las cuantías de la renta social garantizada conforme al ingreso mínimo vital, si se aprobó una actualización autonómica específica
  - (+2 more in the CSV)
- **`$bsarg_rg53_amt3`** — Illes Balears GMI amount, 3 member family *(Every act it names is in the corpus.)*
  - In the corpus: Ley 4/2023; Real Decreto-ley 1/2025; Real Decreto 316/2025
  - Asked for: Resolución de la consejera o del consejero competente en servicios sociales de las Illes Balears por la que se actualizan las cuantías de la renta social garantizada para 2025, publicada en el Butlletí Oficial de les Illes Balears; en su caso, acuerdo del Consejo de Gobierno sobre dichas cuantías, conforme al artículo 23 de la Ley 4/2023.
  - Asked for: Normativa estatal de revalorización del ingreso mínimo vital para 2025 y tabla de renta garantizada para 2025 según la composición de la unidad de convivencia.
  - (+3 more in the CSV)
- **`$bsarg_rg53_amt4`** — Illes Balears GMI amount, 4+ member family *(Every act it names is in the corpus.)*
  - In the corpus: Ley 4/2023; Real Decreto 316/2025
  - Asked for: La norma estatal de revalorización del ingreso mínimo vital para 2025, que fija la cuantía aplicable en ese año.
  - Asked for: El acuerdo del Consejo de Gobierno de las Illes Balears o la resolución de la consejera competente que actualice para 2025 las cuantías de la renta social garantizada, si se aprobó una actualización específica conforme al artículo 23 de la Ley 4/2023.
  - (+2 more in the CSV)
- **`$bsarg_rg53_uplim`** — Illes Balears GMI upper limit *(Every act it names is in the corpus.)*
  - In the corpus: Ley 4/2023; Ley 19/2021
  - Asked for: La norma estatal publicada en el BOE que fija o actualiza las cuantías del ingreso mínimo vital aplicables en 2025 (incluidas las cuantías por unidad de convivencia)
  - Asked for: La resolución o el acuerdo del Consejo de Gobierno de las Illes Balears que, en su caso, actualice para 2025 las cuantías de la renta social garantizada conforme al artículo 23 de la Ley 4/2023, de 10 de marzo, de prestaciones sociales de carácter económico de las Illes Balears
  - (+2 more in the CSV)
- **`$poanc_rg53_amt1`** — Region: Illes Balears *(Every act it names is in the corpus.)*
  - In the corpus: Ley 4/2023
  - Asked for: Normativa de desarrollo de la Ley 4/2023, de 27 de febrero, de prestaciones sociales de carácter económico de las Illes Balears, que fije la cuantía del complemento de renta social de las Illes Balears en las pensiones no contributivas vigente en 2025 (en particular, el decreto o acuerdo anual que establezca dicha cuantía).
  - Asked for: Ley de presupuestos generales de la Comunidad Autónoma de las Illes Balears para 2025, en caso de que la cuantía del complemento se determine en los presupuestos.
  - (+1 more in the CSV)
- **`$poanc_rg53_amt2`** — Region: Illes Balears *(Every act it names is in the corpus.)*
  - In the corpus: Ley 4/2023
  - Asked for: Ley 4/2023 de las Illes Balears, artículo 47, texto vigente (importe y cálculo del complemento de renta social a las pensiones no contributivas)
  - Asked for: Ley de presupuestos generales de la comunidad autónoma de las Illes Balears para 2025, incluidas las disposiciones que, en su caso, establezcan otros complementos de apoyo a las unidades de convivencia.
  - (+1 more in the CSV)
- **`$tin_perallrg53_amt1`** — Illes Balears - Personal Tax Allowance (Minimo Personal) *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2014; Ley 35/2006
  - Asked for: Decreto Legislativo 1/2014, de 6 de junio, por el que se aprueba el Texto Refundido de las disposiciones legales de la Comunidad Autónoma de las Illes Balears en materia de tributos cedidos por el Estado, en la redacción vigente a 1 de julio de 2025 (precepto del IRPF sobre el mínimo personal autonómico).
  - Asked for: Artículo 57 de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, en la redacción vigente a 1 de julio de 2025 (mínimo del contribuyente estatal).
  - (+1 more in the CSV)
- **`$tin_perallrg53_amt3`** — Illes Balears - Personal Tax Allowance (Minimo Personal): complement for aged > 75 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2014; Ley 35/2006
  - Asked for: Decret legislatiu 1/2014, de 6 de juny, pel qual s'aprova el Text refós de les disposicions legals de la comunitat autònoma de les Illes Balears en matèria de tributs cedits per l'Estat (provisions vigents a 1 de juliol de 2025 sobre el mínim personal i familiar de l'IRPF)
  - Asked for: Lleis de pressupostos generals de la comunitat autònoma de les Illes Balears i lleis de mesures tributàries que modifiquin el mínim personal i familiar de l'IRPF, vigents fins a l'1 de juliol de 2025
  - (+1 more in the CSV)
- **`$tin_rg53_rate10`** — Region Illes Balears: rate 10 *(Every act it names is in the corpus.)*
  - Note: The 'Ley 1/2014' it names is mis-described: the Balearic Ley 1/2014 is about assistance dogs (ingested on 26 November 2026 before this was noticed). The tax text it means is Decreto Legislativo 1/2014, which is in the corpus.
  - In the corpus: Ley 1/2014; Decreto Legislativo 1/2014
  - Asked for: Texto consolidado vigente de la Ley 1/2014, de 21 de febrero, de modificación del texto refundido de las disposiciones legales de la comunidad autónoma de las Illes Balears en materia de tributos cedidos por el Estado, artículo 1 (escala autonómica del IRPF), con las modificaciones vigentes a 1 de julio de 2025
  - Asked for: Una ley de la Comunidad Autónoma de las Illes Balears que modifique el artículo 1 del Decreto Legislativo 1/2014, de 6 de junio, por el que se aprueba el Texto Refundido de las disposiciones legales de la Comunidad Autónoma de las Illes Balears en materia de tributos cedidos por el Estado, y que establezca expresamente un tipo para un décimo tramo de la escala autonómica del IRPF vigente en 2025.

### Galicia (8: 6 name only acts in the corpus, 1 name no act, 1 not legislation)

- **`$bchrg_reg11_lim2`** *(Names no act by number or title.)*
  - Asked for: La norma de la Xunta de Galicia que regula la prestación económica de pago único por nacimiento o adopción de hijas e hijos (prestación económica por nacimiento), en su redacción vigente a 1 de julio de 2025, incluidas las modificaciones posteriores a su introducción en 2020.
  - Asked for: La orden o resolución de la consellería competente en política social que establezca para 2025 las condiciones y el límite de ingresos familiares de esa prestación económica por nacimiento.
  - (+1 more in the CSV)
- **`$poanc_rg11_amt1`** — Region: Galicia *(Every act it names is in the corpus.)*
  - In the corpus: Ley 4/2024
  - Asked for: Ley 4/2024, de 27 de diciembre, de presupuestos generales de la Comunidad Autónoma de Galicia para el año 2025, disposición adicional que fija el complemento autonómico para las pensiones no contributivas.
  - Asked for: El acuerdo del Consello da Xunta de Galicia, a propuesta de la consellería competente en materia de bienestar social, que establece para 2025 las condiciones y cuantía de la prestación extraordinaria para las personas beneficiarias de pensiones y subsidios no contributivos prevista en la disposición adicional decimotercera de la Ley 4/2024, de 27 de diciembre, de presupuestos generales de la Comunidad Autónoma de Galicia para el año 2025.
- **`$poanc_rg11_amt2`** — Region: Galicia *(Every act it names is in the corpus.)*
  - In the corpus: Ley 5/2024; Ley 4/2024
  - Asked for: La disposición de la normativa tributaria de la Comunidad Autónoma de Galicia aplicable al complemento regional considerado, en su redacción vigente a 1 de julio de 2025 (incluida, en su caso, la Ley 5/2024, de 27 de diciembre, de medidas fiscales y administrativas).
  - Asked for: La Ley 4/2024, de 27 de diciembre, de presupuestos generales de la Comunidad Autónoma de Galicia para el año 2025, en las disposiciones que regulen el complemento regional considerado.
  - (+2 more in the CSV)
- **`$tin_rg11_rate10`** — Region Galicia: rate 10 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2011
  - Asked for: artículo 4 del texto refundido de las disposiciones legales de la Comunidad Autónoma de Galicia en materia de tributos cedidos, aprobado por el Decreto legislativo 1/2011, de 28 de julio (texto vigente a 1 de julio de 2025)
  - Asked for: Cualquier ley de la Comunidad Autónoma de Galicia que, para 2025, modifique el artículo 4 del Decreto legislativo 1/2011, de 28 de julio, por el que se aprueba el texto refundido de las disposiciones legales de la Comunidad Autónoma de Galicia en materia de tributos cedidos, estableciendo una escala autonómica con un décimo tipo; en su defecto, confirmación oficial de la Xunta de Galicia de que no existe tal décimo tipo.
- **`$tin_rg11_rate6`** — Region Galicia: rate 6 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2011; Ley 7/2022
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad Autónoma de Galicia en materia de tributos cedidos, aprobado por el Decreto legislativo 1/2011, de 28 de julio, artículo 4, texto oficial íntegro vigente a 1 de julio de 2025, incluida cualquier modificación posterior a la Ley 7/2022
  - Asked for: La norma gallega que, en su caso, modifique el artículo 4 del texto refundido aprobado por el Decreto Legislativo 1/2011, de 28 de julio, para la escala autonómica del IRPF aplicable en 2025.
- **`$tin_rg11_rate7`** — Region Galicia: rate 7 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2011
  - Asked for: Cualquier ley de la Comunidad Autónoma de Galicia publicada en 2025 que, en su caso, modifique el artículo 4 del texto refundido de las disposiciones legales de Galicia en materia de tributos cedidos, aprobado por el Decreto legislativo 1/2011, de 28 de julio.
  - Asked for: Una ley de la Comunidad Autónoma de Galicia que modifique el artículo 4 del texto refundido de las disposiciones legales de Galicia en materia de tributos cedidos, aprobado por el Decreto Legislativo 1/2011, de 28 de julio, y establezca expresamente un tipo autonómico para un séptimo tramo del IRPF aplicable en 2025.
- **`$tin_rg11_rate8`** — Region Galicia: rate 8 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2011
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad Autónoma de Galicia en materia de tributos cedidos, aprobado por Decreto Legislativo 1/2011, de 28 de julio, artículo 4, en su redacción oficial consolidada vigente a 1 de julio de 2025
  - Asked for: Una ley de la Comunidad Autónoma de Galicia que modifique el artículo 4 del Decreto Legislativo 1/2011 y establezca expresamente el tipo del octavo tramo de la escala autonómica del IRPF vigente a 1 de julio de 2025.
- **`$tin_rg11_rate9`** — Region Galicia: rate 9 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Decreto Legislativo 1/2011
  - Asked for: Normativa de la Comunidad Autónoma de Galicia que establezca un noveno tramo de la escala autonómica del IRPF para 2025, modificando el artículo 4 del Decreto Legislativo 1/2011, de 28 de julio.
  - Asked for: Documentación técnica y configuración de EUROMOD España, sistema 2025: tin_cons_es, tratamiento de los tramos no utilizados de la escala autonómica de Galicia y del parámetro $tin_rg11_rate9.

### Melilla (8: 2 name only acts in the corpus, 6 not legislation)

- **`$tin_rg64_rate6`** — Region Melilla: rate 6 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 35/2006
  - Asked for: artículo 65 de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas (escala autonómica aplicable a residentes en Ceuta y Melilla), en la redacción vigente a 1 de julio de 2025
  - Asked for: La disposición estatal vigente que establezca la escala autonómica aplicable a los residentes en Ceuta y Melilla (Ley 35/2006, de 28 de noviembre, del IRPF, artículo 65, en relación con la disposición adicional trigésima segunda; texto consolidado vigente a 1 de julio de 2025), si existe una disposición que asigne expresamente un tipo al sexto tramo. Si el cero es exclusivamente una convención de almacenamiento del modelo, no existe una fuente legal que lo determine.
- **`$tin_rg64_rate7`** — Region Melilla: rate 7 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 35/2006
  - Asked for: Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, artículo 65 (escala autonómica aplicable a Ceuta y Melilla, conforme a la disposición adicional trigésima segunda)
  - Asked for: No additional legal instrument identified: the seventh-rate slot is an EUROMOD implementation placeholder, not a rate stated by law. The relevant state provisions are Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, artículo 65 y disposición adicional trigésima segunda; the supplied extracts establish the applicable five-band scale but do not assign a value to the placeholder.
- **`$tin_rg64_rate9`** — Region Melilla: rate 9 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 35/2006
  - Asked for: artículo 65 de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas (escala autonómica aplicable a los residentes en Ceuta y Melilla)
  - Asked for: Texto consolidado vigente de la Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, artículo 65 y disposición adicional trigésima segunda, o norma estatal posterior que modifique expresamente la escala autonómica aplicable a los residentes en Ceuta y Melilla.
- **`$tin_rg64_upthres5`** — Region Melilla: limit 5 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 35/2006
  - Asked for: La fuente de la política de constantes de EUROMOD para España, tin_cons_es (constante $tin_rg64_upthres5 / comentario v_tin_ts_lt5_rg), vigente a 1 de julio de 2025.
  - Asked for: Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, artículo 65, en la redacción vigente a 1 de julio de 2025, escala autonómica aplicable a los residentes en Ceuta y Melilla.
  - (+1 more in the CSV)
- **`$tin_rg64_upthres6`** — Region Melilla: limit 6 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 35/2006
  - Asked for: Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, artículo 65 (escala autonómica aplicable a Ceuta y Melilla), texto consolidado vigente a 1 de julio de 2025
  - Asked for: Configuración o archivo de constantes de EUROMOD «tin_cons_es» vigente para el sistema 2025, que fija los parámetros regionales de Melilla (ES64).
- **`$tin_rg64_upthres7`** — Region Melilla: limit 7 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 35/2006
  - Asked for: EUROMOD Spain 2025 system-year model parameter/constants source for tin_cons_es, specifically the Melilla (ES64) regional IRPF schedule's upthres7 constant
  - Asked for: Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, artículo 65 (state IRPF scale applicable to Ceuta and Melilla)
  - (+1 more in the CSV)
- **`$tin_rg64_upthres8`** — Region Melilla: limit 8 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: EUROMOD tin_cons_es policy/parameter source defining the Melilla upthres8 technical placeholder (model source, not a legislative act)
  - Asked for: Documentación técnica o especificación de constantes de la implementación EUROMOD para tin_cons_es, parámetro $tin_rg64_upthres8 de ES64 (valor técnico del placeholder).
- **`$tin_rg64_upthres9`** — Region Melilla: limit 9 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 35/2006
  - Asked for: Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas, artículo 65 (escala estatal aplicable a los residentes en Ceuta y Melilla); comprobar la redacción vigente a 1 de julio de 2025
  - Asked for: The EUROMOD tin_cons_es constants policy or technical parameter documentation for Melilla’s ninth threshold (not a legal source; needed to verify the model placeholder itself)
  - (+1 more in the CSV)

### Extremadura (6: 3 name only acts in the corpus, 1 name no act, 2 not legislation)

- **`$poanc_rg43_amt1`** — Region: Extremadura *(Every act it names is in the corpus.)*
  - In the corpus: Ley 1/2024
  - Asked for: La disposición adicional de la Ley 1/2024, de 5 de diciembre, de Presupuestos Generales de la Comunidad Autónoma de Extremadura para 2025, que fija el complemento adicional a las pensiones no contributivas.
  - Asked for: Ley de Presupuestos Generales de la Comunidad Autónoma de Extremadura para 2025, disposición adicional que fija el complemento extraordinario a la pensión de jubilación e invalidez en su modalidad no contributiva.
- **`$poanc_rg43_amt2`** — Region: Extremadura *(Names no act by number or title.)*
  - Asked for: Ley de Presupuestos Generales de la Comunidad Autónoma de Extremadura para 2025 (including any provision setting an additional regional pension complement/top-up)
  - Asked for: The 2025 Extremadura decree or order establishing the regional complement to non-contributory pensions, if set separately from the annual budget law
  - (+1 more in the CSV)
- **`$tin_rg43_rate10`** — Region Extremadura: rate 10 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: Especificación o documentación de la escala de tipos marginales de Extremadura en el código EUROMOD tin_cons_es, para determinar el valor asignado a una posición de banda no utilizada
  - Asked for: Norma autonómica de Extremadura que establezca expresamente un décimo tipo marginal para la escala autonómica del IRPF, vigente a 1 de julio de 2025 (si existe).
- **`$tin_rg43_upthres9`** — Region Extremadura: limit 9 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: Especificación técnica de EUROMOD de la función tin_cons_es para Extremadura, que establece el valor centinela usado para representar el límite abierto del tramo final.
  - Asked for: EUROMOD tin_cons_es policy implementation/configuration: definition of parameter euromod://ES/tin_cons_es/def_const/$tin_rg43_upthres9 (including the v_tin_ts_lt9_rg ArithOp function)
- **`$tintc_rg43_wid_lim_it`** — Extremadura widowers tax credit lim1 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2018
  - Asked for: Artículo 6 del Texto Refundido de las disposiciones legales de la Comunidad Autónoma de Extremadura en materia de Tributos Cedidos por el Estado, aprobado por Decreto Legislativo 1/2018, de 10 de abril, en su redacción vigente a 1 de julio de 2025 (deducción autonómica para contribuyentes viudos).
  - Asked for: Artículo 4 del Texto Refundido de las disposiciones legales de la Comunidad Autónoma de Extremadura en materia de Tributos Cedidos por el Estado, aprobado por Decreto Legislativo 1/2018, de 10 de abril, en su redacción vigente a 1 de julio de 2025 (deducción autonómica por viudedad).
- **`$tintc_rg43_wid_lim_jt`** — Extremadura widowers tax credit lim2 *(Every act it names is in the corpus.)*
  - In the corpus: Decreto Legislativo 1/2018; Ley 1/2025
  - Asked for: Artículo 6 del Texto Refundido de las disposiciones legales de la Comunidad Autónoma de Extremadura en materia de tributos cedidos por el Estado, aprobado por Decreto Legislativo 1/2018, de 10 de abril (deducción autonómica para contribuyentes viudos), en su redacción vigente a 1 de julio de 2025; y las leyes de la Comunidad Autónoma de Extremadura que lo hayan modificado.
  - Asked for: Texto refundido de las disposiciones legales de la Comunidad Autónoma de Extremadura en materia de tributos cedidos por el Estado, aprobado por Decreto Legislativo 1/2018, de 10 de abril, en su versión consolidada vigente a 1 de julio de 2025: artículo que regula la deducción autonómica por viudedad, incluidos los límites de renta aplicables a la tributación conjunta; buscar también sus modificaciones vigentes, en particular la Ley 1/2025, de 3 de abril.

### La Rioja (5: 1 name an act not in the corpus, 1 name only acts in the corpus, 1 name no act, 2 not legislation)

- **`$poanc_rg23_amt1`** — Region: La Rioja, IMI *(Names an act that is not in the corpus.)*
  - Note: Ingested on 26 November 2026, after this run: Ley 7/2009.
  - Not in the corpus: Ley 1/2000
  - In the corpus: Ley 4/2017; Ley 7/2009; Real Decreto Legislativo 8/2015
  - Asked for: La Rioja: legislación autonómica vigente en 2025 sobre complementos autonómicos a las pensiones no contributivas de jubilación, si existe
  - Asked for: Ley 4/2017, de 28 de abril, de Renta de Ciudadanía de La Rioja
  - (+4 more in the CSV)
- **`$poanc_rg23_amt2`** — Region: La Rioja, IMI *(Names no act by number or title.)*
  - Asked for: Normativa de La Rioja reguladora de las ayudas o complementos autonómicos a las pensiones no contributivas de jubilación e invalidez, texto consolidado vigente a 1 de julio de 2025.
  - Asked for: Orden o resolución de La Rioja que establezca para 2025 las cuantías de las ayudas complementarias autonómicas a perceptores de pensiones no contributivas.
  - (+3 more in the CSV)
- **`$tin_rg23_rate10`** — Region La Rioja: rate 10 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 10/2017
  - Asked for: La Rioja: texto consolidado de la Ley 10/2017, de 27 de octubre, artículo 31 (escala autonómica del IRPF) en la redacción vigente a 1 de julio de 2025; in particular, any amendment or provision establishing a rate for a tenth bracket.
  - Asked for: Una disposición legal autonómica de La Rioja que establezca expresamente un tipo marginal del 0 % para una décima franja de la escala autonómica del IRPF; si no existe tal disposición, documentación técnica de EUROMOD que defina el valor del espacio reservado rate10, pues no es un tipo que establezca el artículo 31 de la Ley 10/2017.
- **`$tin_rg23_upthres8`** — Region La Rioja: limit 8 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Ley 10/2017
  - Asked for: No existe un acto normativo que fije un límite superior finito para el tramo final mientras el artículo 31 de la Ley 10/2017, de 27 de octubre, consolidada, mantenga la expresión «En adelante»; el valor centinela 99.999.999.999 debe verificarse en la especificación o código de EUROMOD para España, no en una fuente legislativa.
  - Asked for: Código o especificación de parámetros de EUROMOD tin_cons_es (incluida la fórmula ArithOp de v_tin_ts_lt8_rg) que documente el centinela técnico asignado a un límite superior legalmente inexistente
- **`$tin_rg23_upthres9`** — Region La Rioja: limit 9 *(Every act it names is in the corpus.)*
  - In the corpus: Ley 10/2017
  - Asked for: No additional legal act is identified as capable of setting a threshold for a ninth La Rioja IRPF bracket: the relevant provision is article 31 of Ley 10/2017, de 27 de octubre, en su redacción vigente, already retrieved here and showing the final band as «En adelante».
  - Asked for: Ninguno para determinar el límite legal vigente: el artículo 31 de la Ley 10/2017, de 27 de octubre, en la redacción vigente aportada, establece que el último tramo se aplica «En adelante». Solo si una futura norma crease un noveno tramo sería pertinente consultar una ley de la Comunidad Autónoma de La Rioja que modificase dicho artículo 31.

### Asturias (4: 1 name only acts in the corpus, 3 not legislation)

- **`$poanc_rg12_amt2`** — Region: Asturias *(Every act it names is in the corpus.)*
  - In the corpus: Ley 3/2021
  - Asked for: La Ley de Presupuestos Generales del Principado de Asturias para 2025, en cuanto a la cuantía mensual garantizada del salario social básico en su módulo básico
  - Asked for: La disposición o norma del Principado de Asturias vigente en 2025 que fija el complemento vital para personas dependientes o con discapacidad
  - (+3 more in the CSV)
- **`$tin_rg12_rate9`** — Region Asturias: rate 9 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: Documentación técnica de EUROMOD para España, parámetro tin_cons_es/def_const/$tin_rg12_rate9 (versión aplicable a 2025), para confirmar el valor asignado al slot de la novena banda no existente.
  - Asked for: La especificación o documentación de parámetros de EUROMOD para euromod://ES/tin_cons_es/def_const/$tin_rg12_rate9 (versión aplicable desde 1 de enero de 2005), pues el valor de esta posición de implementación no aparece establecido como tipo en la escala legal asturiana.
- **`$tin_rg12_upthres8`** — Region Asturias: limit 8 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: The Asturias regional scale in force on 2025-07-01 sets the eighth rate band to apply “En adelante” after the 175,000-euro boundary (chunk 2/2014, Artículo 2). That establishes no statutory upper cap; it does not state the finite EUROMOD sentinel value 99,999,999,999. The later scale extract is expressly marked later in the system year and does not apply on the reference date. I cannot infer the model's finite sentinel from the uncapped statutory band.
  - Asked for: La documentación técnica o el fichero de parametrización de EUROMOD para España que define el límite superior finito («sentinel») del octavo tramo autonómico de Asturias
- **`$tin_rg12_upthres9`** — Region Asturias: limit 9 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: EUROMOD ES tin_cons_es parameter/mapping specification for $tin_rg12_upthres9 (or the source defining v_tin_ts_lt9_rg); Asturias’s Texto Refundido de las Disposiciones Legales del Principado de Asturias en materia de Tributos Cedidos por el Estado, artículo 2, only states the final band as “En adelante” and does not supply a finite sentinel.
  - Asked for: EUROMOD technical model specification or parameter documentation for euromod://ES/tin_cons_es/def_const/$tin_rg12_upthres9 (the statutory Asturias IRPF tariff does not specify this placeholder).

## France: 30 parameters

### `ConstDef_fr` (3)

- **`$UB_QperMin`** — Qualifying period: min no of months in work *(Names an act that is not in the corpus.)*
  - Note: Unédic circular n° 2025-03 (guidance): not found in the corpus by title.
  - Asked for: Circulaire Unédic n° 2025-03 du 1 avril 2025 (or another official Unédic text applicable on 1 July 2025) explicitly specifying the month-equivalent, if any, of the 130 jours travaillés / 910 heures travaillées ARE affiliation condition
  - Asked for: Rapport pays France EUROMOD ou documentation de bunct_fr précisant le codage en mois de la condition d’affiliation ARE prévue à l’article 3 du règlement général annexé à la convention du 15 novembre 2024 relative à l’assurance chômage
- **`$UB_red_thres`** — Gross wage from which a reduction for high salaries from 7th month is applied *(Names an act that is not in the corpus.)*
  - Note: General regulation annexed to the unemployment-insurance convention of 15 November 2024: not found in the corpus by title.
  - Asked for: Règlement général annexé à la convention du 15 novembre 2024 relative à l’assurance chômage, article 17 bis (seuil de salaire ouvrant l’application du coefficient de dégressivité).
  - Asked for: Version consolidée complète de l’article 17 bis, § 1er, du règlement général annexé à la convention du 15 novembre 2024 relative à l’assurance chômage, applicable au 1er juillet 2025, notamment la disposition fixant le seuil de salaire de référence ouvrant la dégressivité.
  - (+1 more in the CSV)
- **`FR:ConstDef_fr:tsc_schedule_3`** *(Names no act by number or title.)*
  - Asked for: Accord national interprofessionnel du 17 novembre 2017 relatif au régime AGIRC-ARRCO de retraite complémentaire, article 37 (version consolidée en vigueur au 1er juillet 2025), relatif à la contribution d’équilibre technique et à sa répartition entre employeur et salarié

### `bdi_fr` (1)

- **`$bdi_lim1`** — Means test: income limit for single adult *(Names an act that is not in the corpus.)*
  - Not in the corpus: Code de la sécurité sociale, art. R821-2
  - In the corpus: Code de la sécurité sociale, art. L821-3; Code de la sécurité sociale, art. R821-4
  - Asked for: Article L. 821-3 du code de la sécurité sociale et ses dispositions réglementaires d’application, notamment l’article R. 821-4 du code de la sécurité sociale, relatifs au plafond de ressources de l’allocation aux adultes handicapés
  - Asked for: Décret fixant le montant de l’allocation aux adultes handicapés applicable au 1er avril 2025 et les textes réglementaires de revalorisation applicables à cette date
  - (+1 more in the CSV)

### `bsa00_fr` (1)

- **`$bsa00_bonus_amt4`** — End of year bonus: Additional amount for each child after the 2nd *(Names no act by number or title.)*
  - Note: The December 2025 year-end aid decree (n° 2025-1212) is in the corpus.
  - Asked for: Décret relatif à l'attribution d'une aide exceptionnelle de fin d'année 2025 aux bénéficiaires du revenu de solidarité active et de certaines allocations, notamment l'allocation de solidarité spécifique (décret annuel fixant les conditions et montants de la prime de fin d'année 2025).
  - Asked for: Le décret relatif à l’attribution d’une aide exceptionnelle de fin d’année aux bénéficiaires du revenu de solidarité active et de l’allocation de solidarité spécifique au titre de l’année 2025 (montants de la prime de fin d’année 2025).

### `bsawk_fr` (5)

- **`$bsawk_hp_amt3`** — Applicable housing package to be deducted: lone parent with 2+ children  - FYA *(Every act it names is in the corpus.)*
  - In the corpus: Code de la sécurité sociale, art. L842-3; Code de la sécurité sociale, art. R844-3
  - Asked for: Le décret de revalorisation applicable en 2025 fixant le montant forfaitaire de la prime d'activité prévu à l'article L. 842-3 du code de la sécurité sociale (montant applicable au 1er juillet 2025).
  - Asked for: Article R. 844-3 du code de la sécurité sociale, dans sa version applicable au 1er juillet 2025, fixant le forfait logement retenu pour la prime d’activité et renvoyant au montant forfaitaire de l’article L. 842-3
  - (+1 more in the CSV)
- **`$bsawk_hp_amt4`** — Applicable housing package to be deducted: couple with no children - FYA *(Every act it names is in the corpus.)*
  - In the corpus: Code de la sécurité sociale, art. L842-3; Code de la sécurité sociale, art. D843-1
  - Asked for: Le décret fixant le montant forfaitaire mensuel de la prime d’activité applicable à compter du 1er avril 2025 (montant prévu à l’article L. 842-3 du code de la sécurité sociale).
  - Asked for: Décret fixant le montant forfaitaire mensuel de la prime d'activité applicable à compter du 1er avril 2025, modifiant l'article D. 843-1 du code de la sécurité sociale
- **`$bsawk_minamt3`** — Extra amount for each child beyond the 2nd - FYA (Weighted Average) *(Every act it names is in the corpus.)*
  - In the corpus: Code de la sécurité sociale, art. L842-3
  - Asked for: Le décret fixant le montant forfaitaire de la prime d’activité mentionné à l’article L. 842-3 du code de la sécurité sociale, applicable à compter du 1er avril 2025 (montant forfaitaire de la prime d’activité pour 2025).
  - Asked for: Le décret fixant, à compter du 1er avril 2025, le montant forfaitaire mensuel de la prime d’activité mentionné à l’article L. 842-3 du code de la sécurité sociale
- **`$bsawk_minamt4`** — Maximum minimum income (montant forfaitaire)- Couple Without children- FYA (Weighted Average) *(Every act it names is in the corpus.)*
  - In the corpus: Code de la sécurité sociale, art. R842-2
  - Asked for: Article R. 842-2 du code de la sécurité sociale (règles de majoration du montant forfaitaire de la prime d’activité selon la composition du foyer)
- **`$bsawk_minamt5`** — Maximum minimum income (montant forfaitaire)- Couple with 1 child- FYA (Weighted Average) *(Every act it names is in the corpus.)*
  - In the corpus: Code de la sécurité sociale, art. L842-3
  - Asked for: Le décret fixant le montant forfaitaire de la prime d’activité prévu au 1° de l’article L. 842-3 du code de la sécurité sociale, applicable à compter du 1er avril 2025 (montant forfaitaire de base pour une personne seule)

### `bunmt_fr` (3)

- **`$bunmt_bonus2`** *(Names no act by number or title.)*
  - Note: The December 2025 year-end aid decree (n° 2025-1212) is in the corpus.
  - Asked for: Le décret annuel attribuant une aide exceptionnelle de fin d’année aux bénéficiaires de l’allocation de solidarité spécifique et le texte réglementaire distinct fixant, à compter de 2023, la majoration destinée aux parents isolés bénéficiaires de l’ASS, notamment le décret applicable en 2025 ou ses dispositions codifiées/consolidées
  - Asked for: Pour une personne seule avec un enfant à charge, le foyer comprend deux personnes : la formule de l'article 4 donne le montant de base majoré de 50 %. L'extrait ne fixe pas séparément le supplément de 2023 décrit dans le paramètre; il permet seulement de calculer le montant de l'aide exceptionnelle ASS selon la règle légale de composition familiale. Je lis donc ici le montant légal calculable pour une personne seule avec un enfant, et non le montant du supplément isolé présenté dans le rapport pays.
- **`$bunmt_bonus3`** *(Names no act by number or title.)*
  - Note: The December 2025 year-end aid decree (n° 2025-1212) is in the corpus.
  - Asked for: Décret relatif à l'aide exceptionnelle de fin d'année 2025 aux bénéficiaires de l'allocation de solidarité spécifique, dispositions relatives à une majoration sur demande pour les personnes seules ayant des enfants à charge.
  - Asked for: Décret relatif aux aides exceptionnelles de fin d'année 2025 aux bénéficiaires de l'allocation de solidarité spécifique, de la prime forfaitaire pour reprise d'activité et de l'allocation équivalent retraite (JORFTEXT000053021069), texte intégral et éventuelles dispositions relatives au complément sur demande pour les personnes seules avec enfants à charge.
  - (+1 more in the CSV)
- **`$bunmt_bonus4`** *(Names no act by number or title.)*
  - Note: The December 2025 year-end aid decree (n° 2025-1212) is in the corpus.
  - Asked for: Le décret fixant le montant de l’aide exceptionnelle de fin d’année et de son supplément pour les bénéficiaires de l’allocation de solidarité spécifique assumant seuls la charge d’enfants, pour 2025 (disposition portant le barème selon le nombre d’enfants à charge).
  - Asked for: Le décret fixant pour 2025 le montant de l'aide exceptionnelle de fin d'année versée aux bénéficiaires de l'allocation de solidarité spécifique, avec les dispositions relatives au supplément sur demande pour les parents isolés (décret de fin d'année 2025, ou texte modificatif applicable au 1er juillet 2025).
  - (+1 more in the CSV)

### `sickcomp_fr` (3)

- **`$bhl_day_thres_pf`** — max. days covered in total - professionals *(Names no act by number or title.)*
  - Asked for: Code de la sécurité sociale, dispositions législatives et réglementaires en vigueur au 1er juillet 2025 relatives à la durée maximale de versement des indemnités journalières maladie des professionnels libéraux réglementés (notamment les articles L. 622-2 et D. 622-1 à D. 622-7).
  - Asked for: La disposition réglementaire du code de la sécurité sociale, prise pour l’application de l’article L. 622-2, qui fixe la durée maximale de versement des indemnités journalières au titre d’une même incapacité de travail pour les assurés mentionnés à l’article L. 640-1 (professionnels libéraux) ; rechercher le décret en Conseil d’État ayant introduit ou modifié cette disposition et sa version en vigueur au 1er juillet 2025.
- **`$bhl_max_amt1`** — maximum ceiling - employees *(Every act it names is in the corpus.)*
  - In the corpus: Code de la sécurité sociale, art. R323-4
  - Asked for: Article R. 323-4 du code de la sécurité sociale, dans sa rédaction en vigueur au 1er juillet 2025 (plafond de l'indemnité journalière maladie des salariés)
  - Asked for: Décret fixant le salaire minimum de croissance applicable au 1er janvier 2025 (pour le plafond calculé en fonction du SMIC)
  - (+2 more in the CSV)
- **`$bhl_std_rate3`** — replacement rate farmers, day 1-28 *(Every act it names is in the corpus.)*
  - In the corpus: Code rural, art. L752-5; Code rural, art. L732-4-1
  - Asked for: L'arrêté fixant pour 2025 le montant du gain forfaitaire annuel mentionné à l'article L. 752-5 du code rural et de la pêche maritime
  - Asked for: Arrêté des ministres chargés de l'agriculture et de la sécurité sociale fixant le gain forfaitaire annuel mentionné à l'article L. 732-4-1 du code rural et de la pêche maritime pour 2025

### `tin_fr` (1)

- **`CDHR rate`** *(Every act it names is in the corpus.)*
  - In the corpus: Code général des impôts, art. 224; Loi n° 2025-127
  - Asked for: Article 224 du code général des impôts, dans sa version applicable à l’imposition des revenus de 2024
  - Asked for: Loi n° 2025-127 du 14 février 2025 de finances pour 2025, article 10 (disposition instituant la contribution différentielle sur les hauts revenus et fixant son champ d’application temporel)
  - (+2 more in the CSV)

### `tpr_fr` (3)

- **`$tpr_threshold1`** — Thresholds for total exemption *(Every act it names is in the corpus.)*
  - In the corpus: Code général des impôts, art. 1417
  - Asked for: BOI-BAREME-000006 relatif aux limites prévues au I de l’article 1417 du CGI pour les impositions de TFPB établies au titre de 2025 (revenus perçus en 2024)
  - Asked for: BOI-BAREME-000006, §A « Limites prévues au I et au I bis de l'article 1417 du CGI », version mise à jour en 2025 (plafonds applicables aux impositions établies au titre de 2025)
  - (+1 more in the CSV)
- **`$tpr_threshold3`** — Thresholds for cap on tax *(Every act it names is in the corpus.)*
  - In the corpus: Code général des impôts, art. 1417
  - Asked for: BOI-BAREME-000006, limites prévues au II de l'article 1417 du CGI pour le plafonnement de la TFPB en fonction du revenu, pour les impositions établies au titre de 2025
  - Asked for: Article 1417, II du code général des impôts, dans sa rédaction applicable aux impositions établies au titre de 2025
  - (+2 more in the CSV)
- **`$tpr_threshold5`** *(Every act it names is in the corpus.)*
  - In the corpus: Code général des impôts, art. 1417
  - Asked for: BOI-BAREME-000006 du millésime 2025, §II, limites prévues au II de l’article 1417 du CGI pour le plafonnement de la TFPB en fonction du revenu (limites applicables aux dégrèvements de TFPB 2025)
  - Asked for: BOI-BAREME-000006, § II, limites prévues au II de l'article 1417 du CGI pour le plafonnement de la TFPB en fonction du revenu — limites prévues pour les dégrèvements de TFPB 2025 (revenus perçus en 2024)
  - (+1 more in the CSV)

### `tscer_fr` (2)

- **`$tscerho_rate2`** — Rate of housing insurance contributions for firms with over 50 employees (20 until 2019) *(Names an act that is not in the corpus.)*
  - Not in the corpus: Code de la sécurité sociale, art. D834-1
  - In the corpus: Code de la sécurité sociale, art. L834-1
  - Asked for: article L. 834-1 du code de la sécurité sociale
  - Asked for: article D. 834-1 du code de la sécurité sociale (version en vigueur au 1er juillet 2025)
- **`$tscerir_rate3`** — Professional training contribution (10-20 employees) *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Code du travail, art. L6331-1; Code du travail, art. L6331-3
  - Asked for: EUROMOD tscer_fr parameter documentation or code defining how the 10–19 employee band is handled in the HHoT Data variant, specifically for employers with exactly 10 employees
  - Asked for: Article L. 6331-1 du code du travail
  - (+1 more in the CSV)

### `tscse_fr` (8)

- **`$tscseir_artisans_rate`** — Professional training contribution rate-Artisans *(Every act it names is in the corpus.)*
  - Note: Code du travail art. L6331-48 is in the corpus (6 versions).
  - Asked for: Code du travail, articles L. 6331-48 et dispositions réglementaires d’application fixant le taux de la contribution à la formation professionnelle des travailleurs indépendants artisans, dans leur rédaction en vigueur au 1er juillet 2025.
  - Asked for: Code du travail, article L. 6331-48 (contribution à la formation professionnelle des travailleurs indépendants non salariés, notamment des artisans), dans sa rédaction consolidée en vigueur au 1er juillet 2025
- **`$tscsepi_farmers_rate3`** — Complementary pension insurance contribution rate-farmers *(Every act it names is in the corpus.)*
  - In the corpus: Décret n° 2024-688; Code rural, art. D732-165
  - Asked for: Article D. 732-165 du code rural et de la pêche maritime, dans sa rédaction applicable aux cotisations dues au titre de l'année 2025, antérieure au décret n° 2024-688 du 5 juillet 2024.
- **`$tscsesi_rate1`** — Sickness insurance rate for agricultural workers up to 2018, revived from 2023 and for artisan since 2026 *(Every act it names is in the corpus.)*
  - In the corpus: Code rural, art. D731-91; Code rural, art. D731-92; Code de la sécurité sociale, art. D621-3
  - Asked for: Article D. 731-91 du code rural et de la pêche maritime, dans sa rédaction applicable aux cotisations dues au titre de l'année 2025
  - Asked for: Article D. 731-92 du code rural et de la pêche maritime, dans sa rédaction applicable aux cotisations dues au titre de l'année 2025
  - (+1 more in the CSV)
- **`$tscsesi_rate10`** — Sickness insurance contribution rate 2 for farmers from 2023 *(Every act it names is in the corpus.)*
  - In the corpus: Code de la sécurité sociale, art. D621-3
  - Asked for: Code de la sécurité sociale, article D. 621-2, rédaction applicable aux travailleurs indépendants agricoles pour les périodes courant du 1er janvier au 31 décembre 2025
  - Asked for: Article D. 621-3 du code de la sécurité sociale, dans sa rédaction consolidée applicable au 1er juillet 2025
- **`$tscsesi_rate13`** — Sickness insurance contribution rate for artisans from 2022 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Code de la sécurité sociale, art. D621-2
  - Asked for: Code de la sécurité sociale, article D. 621-2, dans sa rédaction consolidée en vigueur au 1er juillet 2025 (taux de la cotisation d’assurance maladie-maternité des travailleurs indépendants)
  - Asked for: Code de la sécurité sociale, article L. 621-1, dans sa rédaction consolidée en vigueur au 1er juillet 2025
  - (+1 more in the CSV)
- **`$tscsesi_rate5`** — Sickness insurance contribution rate for farmers  - second rate from 2019 *(Every act it names is in the corpus.)*
  - In the corpus: Code rural, art. D731-91
  - Asked for: Article D. 731-91 du code rural et de la pêche maritime, dans sa rédaction applicable aux périodes courant avant le 1er janvier 2026 (taux de cotisation maladie-maternité des travailleurs indépendants agricoles)
  - Asked for: Articles D. 621-1 et D. 621-2 du code de la sécurité sociale, dans leur rédaction applicable aux travailleurs indépendants agricoles au titre des périodes courant en 2025
  - (+1 more in the CSV)
- **`$tscsesi_rate9`** — Sickness insurance contribution rate for artisans *(Every act it names is in the corpus.)*
  - In the corpus: Code de la sécurité sociale, art. D621-2
  - Asked for: article D. 621-2 du code de la sécurité sociale (version consolidée applicable depuis le 1er janvier 2025)
  - Asked for: Code de la sécurité sociale, articles D. 621-1 à D. 621-3, rédaction consolidée en vigueur au 1er juillet 2025, pour vérifier si une disposition réglementaire distincte fixe un taux spécifiquement applicable aux artisans
- **`FR:tscse_fr:sched_schedule`** *(Every act it names is in the corpus.)*
  - In the corpus: Code rural, art. L731-42
  - Asked for: Article L. 731-42 du code rural et de la pêche maritime, dans sa rédaction applicable aux cotisations dues au titre de 2025
  - Asked for: Dispositions réglementaires du code rural et de la pêche maritime fixant, pour 2025, les taux de cotisation d’assurance vieillesse de base des chefs d’exploitation ou d’entreprise agricole
  - (+1 more in the CSV)

## Ireland: 21 parameters

### `ConstDef_ie` (4)

- **`$tin_RentTC_amt`** — Income tax: rent tax credit (rent relief for private rented accommodation) *(The act is in the corpus, but not in the version needed.)*
  - Note: The Taxes Consolidation Act 1997 is held only as enacted in 1997; no consolidated text is in the corpus.
  - In the corpus: Taxes Consolidation Act 1997; Finance Act 2024
  - Asked for: Taxes Consolidation Act 1997, section 473B (Rent tax credit), consolidated version in force on 1 July 2025, including subsections (1), (2) and (13)
  - Asked for: Finance Act 2024, provision amending section 473B of the Taxes Consolidation Act 1997 (Rent tax credit), including its application and commencement provisions
- **`$tin_StdSingleband_lim`** — Income tax: standard rate band for single persons (except lone parents) *(The act is in the corpus, but not in the version needed.)*
  - Note: The Taxes Consolidation Act 1997 is held only as enacted in 1997; no consolidated text is in the corpus.
  - In the corpus: Taxes Consolidation Act 1997; Finance Act 2024
  - Asked for: Taxes Consolidation Act 1997, section 15, including Part 1 of the Table, as amended and in force for the year of assessment 2025
  - Asked for: Finance Act 2024, provision amending section 15 and its Table of the Taxes Consolidation Act 1997 for the year of assessment 2025
  - (+1 more in the CSV)
- **`$tscee_Thres`** — Employee SICs: threshold *(Every act it names is in the corpus.)*
  - In the corpus: Social Welfare Consolidation Act 2005; S.I. No. 312 of 1996
  - Asked for: Social Welfare Consolidation Act 2005 (Revised), section 13, particularly subsection (2)(b), as in force on 1 July 2025
  - Asked for: Social Welfare (Consolidated Contributions and Insurability) Regulations 1996 (S.I. No. 312 of 1996), provisions on Class A employee contribution exemptions and weekly earnings thresholds, as amended and in force on 1 July 2025
- **`$txcin_exempt_thres`** — USC: exempted income threshold *(The act is in the corpus, but not in the version needed.)*
  - Note: The Taxes Consolidation Act 1997 is held only as enacted in 1997; no consolidated text is in the corpus.
  - In the corpus: Taxes Consolidation Act 1997
  - Asked for: Taxes Consolidation Act 1997, section 531AM(2), consolidated version in force on 1 July 2025

### `bdict_hhot_ie` (1)

- **`$bdict_Qinc`** — Min. income to be liable to SIC *(Every act it names is in the corpus.)*
  - In the corpus: Social Welfare Consolidation Act 2005
  - Asked for: section 13 of the Social Welfare Consolidation Act 2005, as amended, concerning employment contributions and the minimum reckonable weekly earnings threshold
  - Asked for: the Social Welfare (Consolidated Claims, Payments and Control) Regulations or other regulations prescribing the employment-contribution threshold in force for 2026
  - (+1 more in the CSV)

### `bfua2_ie` (1)

- **`$bfua2_age_upper`** *(Asks for something that is not legislation.)*
  - Note: Administrative scheme, not set in an act.
  - Asked for: Department of Social Protection, Fuel Allowance Operational Guidelines — age eligibility and means assessment provisions in force on 1 July 2025
  - Asked for: Department of Social Protection, National Fuel Scheme administrative rules for 2025 — higher means-test limits for older claimants
  - (+1 more in the CSV)

### `bhap_ie` (3)

- **`$bhap_dcded_amt`** *(Asks for something that is not legislation.)*
  - Note: Administrative scheme, not set in an act.
  - Asked for: Dublin City Council Differential Rent Scheme applicable on 1 July 2025, including dependent-child deductions and amendments
  - Asked for: Dublin City Council Housing Assistance Payment (HAP) rent contribution rules applicable in 2025
- **`$bhap_thresh_1`** — Maximum weekly rent for 1 room *(Every act it names is in the corpus.)*
  - In the corpus: S.I. No. 407 of 2014; S.I. No. 142 of 2007
  - Asked for: Housing Assistance Payment Regulations 2014 (S.I. No. 407 of 2014), regulation 10 and its Table, consolidated as at 1 July 2025
  - Asked for: Social Welfare (Consolidated Claims, Payments and Control) Regulations 2007 (S.I. No. 142 of 2007), provisions and schedules prescribing maximum rent limits for Rent Supplement, consolidated as at 1 July 2025
  - (+1 more in the CSV)
- **`$bhap_thresh_3`** — Maximum weekly rent for 2 bedroom (i.e. 3 rooms) *(Every act it names is in the corpus.)*
  - In the corpus: S.I. No. 407 of 2014; Housing (Miscellaneous Provisions) Act 2014
  - Asked for: Housing Assistance Payment Regulations 2014 (S.I. No. 407 of 2014), regulation 10 and its Table, consolidated as amended and in force on 1 July 2026
  - Asked for: Ministerial determination under section 43(2)(b) of the Housing (Miscellaneous Provisions) Act 2014 prescribing any bedroom-based maximum rent limits for Housing Assistance Payment applicable in 2026

### `blumpsumsw2_ie` (2)

- **`$blumpbookss_amt`** — Free School Books (Secondary) *(Asks for something that is not legislation.)*
  - Note: Administrative scheme, not set in an act.
  - Asked for: Department of Education, Free Schoolbooks Scheme for Post-Primary Schools: Guidance for Schools for the 2024/25 school year (junior-cycle per-student allocation)
  - Asked for: Department of Education, Schoolbooks Scheme for Post-Primary Schools: Guidance for Schools for the 2025/26 school year (junior-cycle per-student allocation)
  - (+1 more in the CSV)
- **`$blumpsw_amt`** — Lump sums - bwkmt, pdi, bdinc *(Asks for something that is not legislation.)*
  - Note: Administrative scheme, not set in an act.
  - Asked for: Department of Social Protection Budget 2025 social welfare measures and cost-of-living lump-sum payment schedule for 2025, covering Working Family Payment, Invalidity Pension and Disability Allowance
  - Asked for: Social Welfare temporary payment regulations or ministerial scheme instruments fixing any 2025 cost-of-living lump-sum payments for Working Family Payment, Invalidity Pension and Disability Allowance
  - (+2 more in the CSV)

### `bma_ie` (1)

- **`$bma_amt1`** *(Every act it names is in the corpus.)*
  - In the corpus: Social Welfare Consolidation Act 2005; S.I. No. 142 of 2007
  - Asked for: Social Welfare Consolidation Act 2005 (Revised), section 49 (Rate of maternity benefit), as applicable on 1 July 2025
  - Asked for: Social Welfare (Consolidated Claims, Payments and Control) Regulations 2007 (S.I. No. 142 of 2007), provisions prescribing reduced weekly rates of illness benefit by reckonable weekly earnings, as amended and applicable in 2025

### `bunct_ie` (1)

- **`$bunct_wrkhrs_thres`** *(Every act it names is in the corpus.)*
  - In the corpus: Social Welfare Consolidation Act 2005; S.I. No. 142 of 2007
  - Asked for: Social Welfare Consolidation Act 2005 (Revised), sections 62 and 64, consolidated versions in force on 1 July 2025
  - Asked for: Social Welfare (Consolidated Claims, Payments and Control) Regulations 2007 (S.I. No. 142 of 2007), article 47(1)(c), consolidated version in force on 1 July 2025

### `tin_ie` (1)

- **`$tin_age1`** *(The act is in the corpus, but not in the version needed.)*
  - Note: The Taxes Consolidation Act 1997 is held only as enacted in 1997; no consolidated text is in the corpus.
  - In the corpus: Taxes Consolidation Act 1997
  - Asked for: Taxes Consolidation Act 1997, section 787E (Extent of relief), consolidated version in force on 1 July 2025

### `tpr_ie` (3)

- **`$tpr_LPT_charge_13`** *(Every act it names is in the corpus.)*
  - In the corpus: Finance (Local Property Tax) Act 2012
  - Asked for: Finance (Local Property Tax) Act 2012 (Revised), section 17, as in force on 1 July 2025
- **`$tpr_LPT_charge_16`** *(Every act it names is in the corpus.)*
  - In the corpus: Finance (Local Property Tax) Act 2012; Finance (Local Property Tax) (Amendment) Act 2021
  - Asked for: Finance (Local Property Tax) Act 2012 (Revised), section 17, consolidated version in force on 1 July 2025
  - Asked for: Finance (Local Property Tax) (Amendment) Act 2021, commencement and transitional provisions governing the replacement of section 17 and any continued application of the 1 May 2013 valuation schedule
- **`$tpr_valuation_band_6`** *(Every act it names is in the corpus.)*
  - In the corpus: Finance (Local Property Tax) Act 2012
  - Asked for: Finance (Local Property Tax) Act 2012 (Revised), section 17 and its Table, as in force on 1 July 2025

### `tscee_ie` (1)

- **`$tscee_prsiA_thres2`** — Employee PRSI Class A- Threshold 2 *(Every act it names is in the corpus.)*
  - In the corpus: S.I. No. 312 of 1996; Social Welfare Consolidation Act 2005
  - Asked for: Social Welfare (Consolidated Contributions and Insurability) Regulations, 1996 (S.I. No. 312 of 1996), consolidated provisions on modifications of insurance for low-paid employment (Class J), as amended and in force on 1 July 2025
  - Asked for: Social Welfare Consolidation Act 2005 (Revised), section 14 (regulations modifying employment contributions), version in force on 1 July 2025
  - (+1 more in the CSV)

### `tscer_ie` (1)

- **`IE:tscer_ie:tscer_schedule`** *(Named an act that was missing; ingested on 26 November 2026, re-run needed.)*
  - Note: Ingested on 26 November 2026, after this run: National Training Fund Act 2000.
  - In the corpus: Social Welfare Consolidation Act 2005; National Training Fund Act 2000; S.I. No. 312 of 1996
  - Asked for: Social Welfare Consolidation Act 2005, section 13(2)(d), consolidated version in force on 1 July 2025
  - Asked for: National Training Fund Act 2000, section 4, consolidated version in force on 1 July 2025 (employer levy included in the Class A employer contribution rate)
  - (+2 more in the CSV)

### `txcin_ie` (1)

- **`$txcin_age`** *(The act is in the corpus, but not in the version needed.)*
  - Note: The Taxes Consolidation Act 1997 is held only as enacted in 1997; no consolidated text is in the corpus.
  - In the corpus: Taxes Consolidation Act 1997
  - Asked for: Taxes Consolidation Act 1997, section 531AN (rate of charge), consolidated version in force on 1 July 2025, including the age condition for reduced Universal Social Charge rates.

### `xcc_ie` (1)

- **`$bccfc_maxamt2`** *(Every act it names is in the corpus.)*
  - In the corpus: S.I. No. 378 of 2019; Childcare Support Act 2018
  - Asked for: Childcare Support Act 2018 (Calculation of Amount of Financial Support) Regulations 2019 (S.I. No. 378 of 2019), Schedule 4, consolidated as amended and in force on 1 July 2025

## Lithuania: 8 parameters

### `ConstDef_lt` (8)

- **`$AMSp`** — Country’s average monthly salary of the previous quarter (IV) used for floors and ceilings of maternity/paternity and unemployment benefits since 2017 *(Asks for something that is not legislation.)*
  - Note: A statistic (national average wage), not legislation.
  - Asked for: Valstybės duomenų agentūros paskelbti 2025 m. I ketvirčio šalies vidutinio mėnesinio bruto darbo užmokesčio duomenys, taikomi socialinio draudimo išmokoms apskaičiuoti
  - Asked for: Valstybinio socialinio draudimo fondo valdybos („Sodros“) 2025 m. III ketvirčio tėvystės ir vaiko priežiūros išmokų maksimalių dydžių ir taikomo šalies vidutinio mėnesinio darbo užmokesčio lentelė
- **`$RP`** — pension reference point: boa00 *(Names no act by number or title.)*
  - Asked for: Lietuvos Respublikos Vyriausybės nutarimas dėl 2025 metų socialinio draudimo pensijų indeksavimo koeficiento ir apskaitos vieneto vertės patvirtinimo
- **`$bsa00_scale_coef1`** — Equivalence scale: first *(Every act it names is in the corpus.)*
  - Note: The cash social assistance law is in the corpus.
  - Asked for: Lietuvos Respublikos piniginės socialinės paramos nepasiturintiems gyventojams įstatymo 17 ir 18 straipsnių nuostatos, galiojusios 2025 m. liepos 1 d., dėl bendrai gyvenančių asmenų pajamų priskyrimo ir apskaičiavimo (jei nustato pajamų paskirstymą pagal ekvivalentiškumo skalę)
  - Asked for: Lietuvos Respublikos socialinės apsaugos ir darbo ministro įsakymu patvirtintas Piniginės socialinės paramos nepasiturintiems gyventojams įstatymo įgyvendinimo tvarkos aprašas, galiojęs 2025 m. liepos 1 d., arba atitinkamas socialinės pašalpos pajamų vertinimo metodikos dokumentas
- **`$bsg_amt`** — single pensioner benefit *(Names no act by number or title.)*
  - Asked for: Lietuvos Respublikos 2025 metų Valstybinio socialinio draudimo fondo biudžeto rodiklių patvirtinimo įstatymas
- **`$tinta_basic_WithdRate`** — basic allowance: the withdraw rate of basic allowance for people with income above $tinta_basic_thres *(The act is in the corpus, but not in the version needed.)*
  - Note: Income tax law art. 20 is held from 1 January 2022 only; the 2021 wording asked for is not held.
  - Asked for: Lietuvos Respublikos gyventojų pajamų mokesčio įstatymo Nr. IX-1007 20 straipsnio redakcija, galiojusi 2021 metų mokestiniu laikotarpiu (iki 2022 m. reformos)
- **`$tinta_basic_amt`** — basic allowance: the lower level of basic allowance *(The act is in the corpus, but not in the version needed.)*
  - Note: Income tax law art. 20 is held from 1 January 2022 only; the 2021 wording asked for is not held.
  - Asked for: Lietuvos Respublikos gyventojų pajamų mokesčio įstatymo 20 straipsnio redakcija, galiojusi 2021 m. (iki 2022 m. sausio 1 d. įsigaliojusių pakeitimų).
- **`$tinta_children_amt`** — basic allowance: additional allowance for parents with dependent children *(Every act it names is in the corpus.)*
  - Note: Income tax law art. 20 is in the corpus (9 versions, from 2022).
  - Asked for: Lietuvos Respublikos gyventojų pajamų mokesčio įstatymo Nr. IX-1007 20 straipsnis (2025 m. liepos 1 d. galiojanti suvestinė redakcija, įskaitant nuostatas dėl papildomo neapmokestinamojo pajamų dydžio už vaikus panaikinimo).
- **`$tscerhi_ratec`** — sum for credited health contributions *(Every act it names is in the corpus.)*
  - Note: The Government resolution on the 2025 minimum wage is in the corpus.
  - Asked for: Lietuvos Respublikos Vyriausybės nutarimas dėl 2025 metais taikomo minimaliojo mėnesinio atlyginimo (2025 m. minimaliosios mėnesinės algos nustatymo)
  - Asked for: Lietuvos Respublikos Vyriausybės 2024 m. rugpjūčio 28 d. nutarimas Nr. 709 „Dėl 2025 metais taikomo minimaliojo darbo užmokesčio“ (nuostata, nustatanti 2025 m. minimaliąją mėnesinę algą)

## Netherlands: 34 parameters

### `bhlmt_nl` (3)

- **`$bhlmt_B_amt`** — Parameters used in the calculation of health care allowance (see Country Report for details) *(Every act it names is in the corpus.)*
  - In the corpus: Wet op de zorgtoeslag; Wet minimumloon en minimumvakantiebijslag
  - Asked for: Besluit zorgtoeslag, bepaling waarin voor het berekeningsjaar 2025 het drempelinkomen wordt vastgesteld
  - Asked for: Wet op de zorgtoeslag, artikel 1 (geconsolideerde tekst geldend op 1 juli 2025)
  - (+1 more in the CSV)
- **`$bhlmt_D_amt`** — Parameters used in the calculation of health care allowance (see Country Report for details) *(Every act it names is in the corpus.)*
  - In the corpus: Wet op de zorgtoeslag
  - Asked for: De voor berekeningsjaar 2025 geldende regeling tot vaststelling van het drempelinkomen voor de zorgtoeslag (ministeriële regeling krachtens artikel 2 van de Wet op de zorgtoeslag).
  - Asked for: Besluit zorgtoeslag, bepalingen tot vaststelling van het drempelinkomen voor het berekeningsjaar 2025
- **`$bhlmt_asslim_m`** — asset limit (in terms of asset income per month) *(Every act it names is in the corpus.)*
  - In the corpus: Wet op de zorgtoeslag; Wet inkomstenbelasting 2001; Algemene wet inkomensafhankelijke regelingen
  - Asked for: Wet op de zorgtoeslag, artikel 2a (geconsolideerde tekst zoals geldend op 1 juli 2025)
  - Asked for: Wet inkomstenbelasting 2001, artikel 5.3 en artikel 9.4, eerste lid, onderdeel c (geconsolideerde tekst zoals geldend op 1 juli 2025)
  - (+3 more in the CSV)

### `bho_nl` (1)

- **`$hbo_minbasC`** *(Every act it names is in the corpus.)*
  - In the corpus: Wet op de huurtoeslag
  - Asked for: Wet op de huurtoeslag, artikel 16, geconsolideerde tekst geldend op 1 juli 2025 (berekening van de basishuur)
  - Asked for: De voor 2025 geldende ministeriële regeling tot wijziging van de factoren voor de normhuur op grond van artikel 19, tweede lid, Wet op de huurtoeslag (Regeling huurtoeslag 2025 / wijzigingsregeling)

### `chall_nl` (1)

- **`$chall_asslim`** — asset limit (NB: in terms of taxable income from assets) *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Wet op het kindgebonden budget; Wet inkomstenbelasting 2001
  - Asked for: Geconsolideerde tekst van artikel 1, vierde lid, Wet op het kindgebonden budget, zoals geldend op 1 januari 2025, en de voor 2025 geldende wijzigingsregeling/vaststellingsregeling van de rendementsgrondslaggrenzen
  - Asked for: Wet inkomstenbelasting 2001, artikelen 5.2 en 5.3 en de bepalingen voor 2025 over het forfaitaire of werkelijke rendement uit sparen en beleggen, benodigd om de rendementsgrondslag om te zetten naar een maandelijkse belastbare/deemed income-parameter
  - (+3 more in the CSV)

### `constdef_nl` (2)

- **`$eUB_QperMinDd`** — Plus ... To have worked at least; ... 52 days or more; *(Every act it names is in the corpus.)*
  - In the corpus: Werkloosheidswet
  - Asked for: Werkloosheidswet, artikel 42, en de daarop berustende uitvoeringsregeling betreffende een eventuele omzetting van verloonde uren naar dagen voor de jareneis in 2025
  - Asked for: Eventuele wettelijke omzettingsbepaling van betaalde uren naar dagen voor de jareneis in de Werkloosheidswet of de daarop berustende uitvoeringsregelgeving, geldend op 1 juli 2025.
- **`$mc_my`** — Maximum number of months in compensation scheme *(Every act it names is in the corpus.)*
  - In the corpus: Ziektewet; Burgerlijk Wetboek Boek 7
  - Asked for: Ziektewet, artikel 29b (geconsolideerde tekst geldend op 1 juli 2025)
  - Asked for: Burgerlijk Wetboek Boek 7, artikel 629 (geconsolideerde tekst geldend op 1 juli 2025)
  - (+2 more in the CSV)

### `ersic_NL` (4)

- **`$ersic_disab_r`** — CR T2.22 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: De ministeriële regeling van de Minister van Sociale Zaken en Werkgelegenheid tot vaststelling van de premiepercentages werknemersverzekeringen voor 2025 (gedifferentieerde premie Arbeidsongeschiktheidsfonds/Aof-premie voor kleine en overige werkgevers).
  - Asked for: EUROMOD Country Report Netherlands, 2025, Table 2.23 (the source for the reported average employer contribution rate to disability insurance)
- **`$ersic_unemp_r`** — Table 2.21 *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: EUROMOD Country Report Netherlands, 2025, Table 2.22 (average employer contribution rate to unemployment insurance / WW-premie, werkgeversdeel)
  - Asked for: Netherlands Country Report 2025, Table 2.22 (average employer contribution rate to unemployment insurance / average WW-premie werkgeversdeel)
- **`NL:ersic_NL:ersic_schedule`** *(Every act it names is in the corpus.)*
  - In the corpus: Regeling tot vaststelling premiepercentages werknemers- en volksverzekeringen, maximumpremieloon werknemersverzekeringen en opslag kinderopvangtoeslag 2025
  - Asked for: Country Report Netherlands 2025, Table 2.23 (average employer contribution rate for disability insurance)
  - Asked for: Regeling tot vaststelling premiepercentages werknemers- en volksverzekeringen, maximumpremieloon werknemersverzekeringen en opslag kinderopvangtoeslag 2025, provision fixing the maximum premium wage (maximum premieloon)
  - (+1 more in the CSV)
- **`NL:ersic_NL:ersic_u_schedule`** *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: EUROMOD Country Report Netherlands 2025, Table 2.22 (the reported average employer WW-premie rate)
  - Asked for: Country Report (Netherlands), 2025, Table 2.22 (employer unemployment-insurance contribution rate / average WW-premie rate)

### `peoplesic_nl` (3)

- **`$peoplesic_anw_rate`** — Survivor benefit contribution rate *(Every act it names is in the corpus.)*
  - In the corpus: Wet financiering sociale verzekeringen
  - Asked for: Wet financiering sociale verzekeringen, artikel 11, and the 2025 ministeriële regeling fixing the percentages of national insurance contributions (premiepercentages volksverzekeringen 2025)
  - Asked for: De ministeriële regeling voor 2025 tot vaststelling van de premiepercentages voor de volksverzekeringen op grond van artikel 11 van de Wet financiering sociale verzekeringen
- **`$peoplesic_awbz_rate`** — General act on special health care costs *(Every act it names is in the corpus.)*
  - In the corpus: Regeling tot vaststelling premiepercentages werknemers- en volksverzekeringen, maximumpremieloon werknemersverzekeringen en opslag kinderopvangtoeslag 2025; Wet financiering sociale verzekeringen
  - Asked for: Regeling vaststelling premiepercentages werknemers- en volksverzekeringen en opslag kinderopvangtoeslag 2025 (the annual regulation setting the 2025 volksverzekeringen/WLZ premium percentage)
  - Asked for: Regeling tot vaststelling premiepercentages werknemers- en volksverzekeringen, maximumpremieloon werknemersverzekeringen en opslag kinderopvangtoeslag 2025, provision fixing the premiepercentage voor de verzekering langdurige zorg under article 11, third lid, of the Wet financiering sociale verzekeringen
  - (+1 more in the CSV)
- **`NL:peoplesic_nl:peoplesic_anw_rate_schedule`** *(Every act it names is in the corpus.)*
  - In the corpus: Wet financiering sociale verzekeringen
  - Asked for: Artikel 11, tweede lid, van de Wet financiering sociale verzekeringen (Wfsv), geconsolideerde tekst geldend op 1 juli 2025
  - Asked for: De op 1 juli 2025 geldende tekst van artikel 11, tweede lid, van de Wet financiering sociale verzekeringen (Wfsv)
  - (+1 more in the CSV)

### `poa_nl` (2)

- **`$poa_couple`** — couple (per person) *(Every act it names is in the corpus.)*
  - In the corpus: Algemene Ouderdomswet
  - Asked for: de ministeriële regeling tot vaststelling van de bedragen van de uitkeringen op grond van de Algemene Ouderdomswet per 1 januari 2025
  - Asked for: de ministeriële regeling van de Minister van Sociale Zaken en Werkgelegenheid tot indexatie van het wettelijk minimumloon en vaststelling van de bruto-ouderdomspensioenbedragen op grond van artikel 9, zevende lid, van de Algemene Ouderdomswet, geldend vanaf 1 januari 2025
- **`$poa_single`** — single (incl holiday), CRTable 2.8 *(Every act it names is in the corpus.)*
  - In the corpus: Stcrt. 2024, 39288; Algemene Ouderdomswet
  - Asked for: Stcrt. 2024, 39288, onderdeel C Algemene Ouderdomswet: de bruto-vakantie-uitkering bedoeld in artikel 29 van de Algemene Ouderdomswet met ingang van 1 januari 2025 (volledige tekst).
  - Asked for: SVB, AOW-bedragen per 1 januari 2025: bruto maandbedrag en bruto vakantiegeld voor alleenstaanden
  - (+1 more in the CSV)

### `psu_nl` (1)

- **`$psu_base`** — base amount per month, including holiday and extra allowance (CR Table 2.7). Numbers from  CR_table 2.6 are copied from other policies, and need not be defined here. *(Every act it names is in the corpus.)*
  - In the corpus: Algemene nabestaandenwet
  - Asked for: Algemene nabestaandenwet, artikel 17 (bedrag van de nabestaandenuitkering)
  - Asked for: De ministeriële regeling tot wijziging van de bedragen van de socialezekerheidswetten per 1 januari 2025, voor zover deze de Anw-bedragen indexeert
  - (+2 more in the CSV)

### `sickcomp_nl` (1)

- **`$bhl_max_amt`** — maximum ceiling *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - In the corpus: Burgerlijk Wetboek Boek 7
  - Asked for: Burgerlijk Wetboek Boek 7, artikel 629 (loondoorbetaling bij ziekte), geconsolideerde tekst geldend op 1 januari 2025
  - Asked for: Regeling tot vaststelling van een wettelijk maximumbedrag voor loondoorbetaling door de werkgever bij ziekte voor 2025, indien vastgesteld krachtens artikel 7:629 BW
  - (+2 more in the CSV)

### `tinkt_nl` (3)

- **`$tinkt_assetlim`** *(Every act it names is in the corpus.)*
  - In the corpus: Wet inkomstenbelasting 2001
  - Asked for: Wet inkomstenbelasting 2001, artikel 5.6 (Ouderentoeslag), zoals geldend op 1 januari 2015 en de vervallenverklaring met ingang van 1 januari 2016
  - Asked for: Wet inkomstenbelasting 2001, hoofdstuk 5, afdeling 5.1, zoals geldend op 1 juli 2025 (heffingvrij vermogen en eventuele ouderentoeslag)
  - (+1 more in the CSV)
- **`$tinkt_inclim_l`** *(Every act it names is in the corpus.)*
  - In the corpus: Wet inkomstenbelasting 2001
  - Asked for: Wet inkomstenbelasting 2001, historische tekst zoals geldend in 2015, bepalingen inzake de ouderentoeslag (aanvullend heffingsvrij vermogen voor ouderen; inkomensgrenzen)
  - Asked for: Wet inkomstenbelasting 2001, artikel 5.5, geconsolideerde tekst zoals geldend voor het belastingjaar 2015 (ouderentoeslag; inkomensgrenzen voor de aanvullende vrijstelling voor ouderen)
- **`$tinkt_inclim_u`** *(Every act it names is in the corpus.)*
  - In the corpus: Wet inkomstenbelasting 2001
  - Asked for: Wet inkomstenbelasting 2001, artikel 5.6 (Ouderentoeslag), tekst geldend in 2015 en vervallenverklaring met ingang van 1 januari 2016
  - Asked for: Wet inkomstenbelasting 2001, hoofdstuk 5, afdeling 5.2 (Heffingvrij vermogen), geconsolideerde tekst geldend op 1 juli 2025
  - (+1 more in the CSV)

### `tintc_nl` (9)

- **`$tin_gtc_pred_spa`** *(Every act it names is in the corpus.)*
  - In the corpus: Wet inkomstenbelasting 2001
  - Asked for: Wet inkomstenbelasting 2001, artikel 8.10 (algemene heffingskorting), geconsolideerde tekst geldend op 1 januari 2025
  - Asked for: Wet inkomstenbelasting 2001, artikel 8.17 (ouderenkorting), geconsolideerde tekst geldend op 1 januari 2025
  - (+2 more in the CSV)
- **`$tin_gtc_spa`** *(Every act it names is in the corpus.)*
  - In the corpus: Wet inkomstenbelasting 2001; Wet financiering sociale verzekeringen
  - Asked for: Wet inkomstenbelasting 2001, artikel 8.10 (algemene heffingskorting), tekst geldend voor 2025
  - Asked for: Wet inkomstenbelasting 2001, artikel 8.4, tekst geldend voor 2025
  - (+4 more in the CSV)
- **`$tin_irc_perc_spa`** *(Every act it names is in the corpus.)*
  - In the corpus: Wet inkomstenbelasting 2001
  - Asked for: Wet inkomstenbelasting 2001, artikel 8.14a (Inkomensafhankelijke combinatiekorting), tekst geldend voor 2025
  - Asked for: Wet inkomstenbelasting 2001, artikelen 8.3 tot en met 8.6 (belasting- en premiedelen van de heffingskorting), tekst geldend voor 2025
  - (+4 more in the CSV)
- **`$tin_wtc_p1_spa`** *(Every act it names is in the corpus.)*
  - In the corpus: Wet inkomstenbelasting 2001; Wet op de loonbelasting 1964
  - Asked for: Wet inkomstenbelasting 2001, artikel 8.11 (geconsolideerde tekst geldend in 2025), in het bijzonder de bepalingen over de arbeidskorting voor belastingplichtigen die de pensioengerechtigde leeftijd hebben bereikt
  - Asked for: Geconsolideerde tekst van artikel 8.11 van de Wet inkomstenbelasting 2001, voor het kalenderjaar 2025, met de bepaling van de arbeidskorting voor belastingplichtigen die de pensioengerechtigde leeftijd hebben bereikt
  - (+1 more in the CSV)
- **`$tin_wtc_p2_spa`** *(Every act it names is in the corpus.)*
  - In the corpus: Wet inkomstenbelasting 2001; Wet op de loonbelasting 1964
  - Asked for: Wet inkomstenbelasting 2001, artikel 8.11 (arbeidskorting), geconsolideerde tekst geldend in 2025
  - Asked for: Wet op de loonbelasting 1964, artikel 22a, geconsolideerde tekst geldend in 2025
  - (+2 more in the CSV)
- **`$tin_wtc_p3_spa`** *(Every act it names is in the corpus.)*
  - In the corpus: Wet inkomstenbelasting 2001; Wet op de loonbelasting 1964
  - Asked for: Geconsolideerde Wet inkomstenbelasting 2001, artikel 8.11 (arbeidskorting), geldend op 1 juli 2025
  - Asked for: Wet op de loonbelasting 1964, artikel 22a, geconsolideerde tekst zoals geldend op 1 juli 2025
  - (+1 more in the CSV)
- **`$tin_wtc_pred_spa`** *(Every act it names is in the corpus.)*
  - In the corpus: Wet inkomstenbelasting 2001; Regeling Wfsv
  - Asked for: Handboek Loonheffingen 2025, tabel arbeidskorting voor werknemers die de AOW-leeftijd hebben bereikt
  - Asked for: Wet inkomstenbelasting 2001, artikelen 8.3 en 8.4 (tekst geldend op 1 juli 2025), betreffende de belasting- en premiedelen van de heffingskorting
  - (+4 more in the CSV)
- **`$tin_wtc_spa`** *(Every act it names is in the corpus.)*
  - In the corpus: Wet inkomstenbelasting 2001
  - Asked for: Wet inkomstenbelasting 2001, artikel 8.11 (Arbeidskorting), tekst geldend in 2025
  - Asked for: Wet inkomstenbelasting 2001, artikelen 8.5 en 8.6, tekst geldend in 2025 (premiedelen van de heffingskorting)
  - (+5 more in the CSV)
- **`NL:tintc_nl:tin_wtc_schedule_2`** *(Every act it names is in the corpus.)*
  - In the corpus: Wet inkomstenbelasting 2001; Wet op de loonbelasting 1964
  - Asked for: Wet inkomstenbelasting 2001, artikel 8.11 (arbeidskorting), geconsolideerde tekst geldend op 1 juli 2025
  - Asked for: Wet op de loonbelasting 1964, artikel 22a (arbeidskorting), geconsolideerde tekst geldend op 1 juli 2025
  - (+3 more in the CSV)

### `tpcpe_nl` (2)

- **`$tpcpe_ee_avgRate`** *(Asks for something that is not legislation.)*
  - Note: Asks for EUROMOD's own documentation or Country Report.
  - Asked for: EUROMOD Nederland country report (Direct Taxes section) and the EUROMOD NL tpcpe_nl parameter documentation/source note for the 2025 average employee occupational-pension contribution rate
  - Asked for: CBS StatLine tables or a CBS statistical publication for 2025 on employee-paid occupational-pension contributions and pensionable earnings, if the EUROMOD rate is derived from observed averages
  - (+1 more in the CSV)
- **`NL:tpcpe_nl:tpcpe_schedule`** *(Every act it names is in the corpus.)*
  - In the corpus: Wet inkomstenbelasting 2001
  - Asked for: Wet inkomstenbelasting 2001, artikelen 8.10 en 8.11 (heffingskortingen), tekst en bedragen geldend voor 2025
  - Asked for: Wet inkomstenbelasting 2001, artikel 8.9, in de geconsolideerde tekst geldend op 1 juli 2025 (regeling voor de overdracht van de algemene heffingskorting aan de minstverdienende partner)
  - (+1 more in the CSV)

### `xcc_nl` (1)

- **`$bccfc_child2_thres1`** *(Every act it names is in the corpus.)*
  - In the corpus: Besluit kinderopvangtoeslag
  - Asked for: Het Besluit kinderopvangtoeslag, met de voor 2025 geldende tabel van kinderopvangtoeslagpercentages (bijlage I), inclusief het Besluit tot wijziging van het Besluit kinderopvangtoeslag voor 2025 (indexering van de bedragen en percentages).
  - Asked for: Bijlage I bij het Besluit kinderopvangtoeslag, inkomensgroepen en kinderopvangtoeslagpercentages voor berekeningsjaar 2025 (zoals geldend per 1 januari 2025)

### `yem_nl` (1)

- **`$MinWage_m`** — monthly minimum wage; ; *(Every act it names is in the corpus.)*
  - In the corpus: Regeling minimumloon en minimumvakantiebijslag
  - Asked for: de regeling van de Minister van Sociale Zaken en Werkgelegenheid tot wijziging van het minimumuurloon per 1 juli 2025 (Regeling minimumloon en minimumvakantiebijslag)
  - Asked for: De ministeriële regeling tot aanpassing van het wettelijk minimumuurloon per 1 juli 2025 (voor het geldende minimumuurloon)
  - (+1 more in the CSV)

