# AlbertIQ Research — CoffeeGPT

Notas de esta charla para revisar antes de decidir qué incorporar al backlog. Los identificadores son provisionales. No se incorporó ninguna idea al plan.

## 1. Punto de partida

La computadora de la Enterprise es la referencia para Albert. En esta charla acordamos priorizar la interfaz por voz, especialmente el reconocimiento del español, las frases cortas como «Albert, sí», la indicación de cuándo escucha, la visualización de las transcripciones y la comparación de motores. Las ideas nuevas quedan para revisar sin interrumpir ese trabajo.

## 2. Laboratorio disponible

Preferimos diagnosticar y reparar la MSI antes de gastar USD 1.500 en una MacBook Air M4 de 24 GB y 512 GB.

| Equipo | Configuración conversada | Uso posible |
|---|---|---|
| MAXIOMEN | Intel Core Ultra 9, RTX 5070 de 8 GB, 32 GB de RAM, Windows 11 | Primer nodo y simulación de varios nodos lógicos |
| MSI | Ryzen 7, RTX 4060 de 8 GB, 32 GB de RAM | Segundo nodo físico con Linux si queda estable |
| MacBook Air M4 | ARM, memoria unificada, Metal y MLX | Evaluación futura si surge una necesidad concreta de comparar arquitecturas |

La MSI requiere revisar ventiladores, disipadores y temperaturas, y comprobar estabilidad bajo carga. También se habló de ampliar la OMEN a 64 GB. Los 16 GB de VRAM sumados entre las dos máquinas seguirían siendo memorias separadas.

## 3. IDEA-001 — Distributed Cognitive Intelligence

**¿Pueden varios Alberts pequeños, autónomos y coordinados resolver determinados problemas mejor que una sola IA de mayor tamaño?**

Distinguimos dos caminos. En la inteligencia distribuida cada Albert ejecuta su propio modelo y coopera con otros. En la inferencia distribuida varios dispositivos ejecutan partes de un mismo modelo. Nos interesó explorar primero la cooperación entre modelos independientes.

Un ejemplo sencillo sería delegar el reconocimiento de voz a la MSI y el razonamiento a la OMEN. Eso probaría la delegación de trabajo. Para demostrar una mejora del razonamiento colectivo habría que comparar la calidad de las soluciones.

### Comparación propuesta

| Escenario | Configuración |
|---|---|
| A | Un modelo de 8B como referencia |
| B | Un modelo de 32B |
| C | Cuatro Alberts con modelos de 8B |
| D | Cuatro Alberts con modelos pequeños especializados |

Cuatro modelos de 8B no equivalen automáticamente a uno de 32B. La comparación requiere controlar el presupuesto de tokens, tiempo de inferencia y recursos disponibles. Las configuraciones son tentativas.

La cooperación podría incluir descomponer problemas, negociar responsabilidades, compartir resultados parciales, cuestionar conclusiones, reformular estrategias y construir una solución conjunta. También se discutió la diferencia con elegir la mejor entre varias respuestas independientes.

### Secuencia experimental tentativa

| Referencia | Pregunta |
|---|---|
| DCI-001 | ¿Pueden comunicarse dos nodos autónomos? |
| DCI-002 | ¿Pueden descubrir dinámicamente las capacidades disponibles? |
| DCI-003 | ¿Pueden delegar tareas según capacidad y disponibilidad? |
| DCI-004 | ¿Mejora la solución cuando razonan juntos? |
| DCI-005 | ¿La verificación cruzada permite detectar y corregir errores? |
| DCI-006 | ¿Se recuperan las tareas cuando un nodo se desconecta? |
| DCI-007 | ¿Cómo varían la calidad y el costo al sumar nodos? |

Medir precisión, calidad, tiempo de resolución, consumo energético, memoria, tráfico de red y recuperación ante fallos. Si hay empate en calidad, comparar costos. Si el equipo pierde, estudiar cuánto influyeron la coordinación y los errores compartidos. Si depende del problema, identificar qué tareas se benefician. Podría existir un tamaño óptimo de equipo.

## 4. IDEA-002 — Hardware Cooperative Computing

**¿Puede Albert aprovechar mejor cada componente si decide cómo combinar sus capacidades según el problema?**

| Componente | Papel posible |
|---|---|
| CPU | Coordinación, procesamiento general y preparación de datos |
| GPU | Procesamiento paralelo, embeddings e inferencia |
| NPU | Clasificación e inferencia compatible de bajo consumo |
| DSP | Procesamiento de audio y señales |
| RAM y VRAM | Datos de trabajo y resultados intermedios |
| SSD | Persistencia, índices, recuperación de conocimiento y extensión del espacio de trabajo |
| Interfaz de red | Intercambio de tareas y resultados entre nodos |

El ejemplo conversado fue analizar 100 GB de documentación científica. El SSD aporta los documentos e índices, la CPU prepara los datos, la GPU genera embeddings, la NPU podría clasificar y otros Alberts podrían colaborar con análisis especializados.

La propuesta combina cooperación dentro de cada equipo y entre equipos. Se vinculó con EXP-002, Node Capability Discovery, como punto de partida para conocer los recursos disponibles. Queda por comparar una distribución dinámica frente a una asignación fija. Una mayor utilización del hardware podría incluso empeorar la eficiencia.

## 5. IDEA-003 — Adaptive Cognitive Coordination and Scalable Topologies

**¿Puede la red elegir cómo organizarse según la tarea y ahorrar más de lo que cuesta tomar esa decisión?**

Coordinar cien nodos y coordinar un millón son problemas de escalas distintas. En una malla completa hay n(n−1)/2 enlaces posibles y en un árbol simple hay n−1. Esa cuenta describe la topología. El tráfico real depende del protocolo y de la tarea.

| Organización | Uso o límite discutido |
|---|---|
| Paralela | Tareas independientes |
| Directa | Debate y contraste dentro de grupos pequeños |
| Escalonada | División en grupos y niveles. Riesgo de cuellos de botella y pérdida de información al resumir |
| Híbrida | Grupos autónomos con comunicación directa cuando convenga |
| Adaptativa | Cambiar participantes, responsabilidades y estrategia según el problema o la desconexión de nodos |

Un Albert podría coordinar una tarea y colaborar en otra. Las responsabilidades serían temporales y transferibles. El grupo conservaría el objetivo aunque un integrante se desconectara.

Comparamos conceptualmente tres mecanismos de decisión. El primero usa reglas convencionales, el segundo utiliza modelos de IA y el tercero reserva la IA para decisiones complejas. La coordinación inteligente también consume tiempo y recursos. Su ventaja sigue abierta.

Se propuso comenzar con 2, 4, 8 y 16 nodos lógicos y estudiar escalas mayores mediante simulación. Simular el protocolo no demuestra que la inferencia real escale a millones de dispositivos.

## 6. Otras ideas del café

- Aprendizaje federado para investigar mejoras colectivas sin reunir todos los datos privados en un lugar.
- Confianza, privacidad, seguridad y verificación de resultados en una red de nodos autónomos.
- Disponibilidad energética como criterio para decidir dónde y cuándo ejecutar tareas. También surgieron renovables, baterías y aprovechamiento del calor residual.
- Investigación científica colaborativa como aspiración a largo plazo, incluyendo longevidad humana y viajes intergalácticos. Lo de usar humanos como baterías fue el chiste de Matrix.

## 7. Cómo evaluar las ideas

Mantener este espacio como cuaderno de exploración. Cuestionar tanto las ideas de Max como las propuestas del asistente. Revisar antecedentes y originalidad, factibilidad técnica, recursos, complejidad, utilidad y oportunidad antes de implementar.

1. Registrar la observación y formular una hipótesis que pueda resultar falsa.
2. Definir variables, controles, referencias y métricas.
3. Ejecutar pruebas pequeñas y reproducibles.
4. Conservar código, versiones, configuraciones, datos y resultados originales, incluidos los fallos.
5. Separar simulaciones, mediciones reales y conjeturas. Intentar reproducir los resultados.
6. Aceptar provisionalmente, rechazar o reformular la hipótesis. Evaluar después si merece incorporarse al proyecto.

La regla «anti-Hurd» que surgió en el café fue evitar abstracciones sin necesidad concreta, exigir beneficios medibles para justificar la complejidad y reutilizar lo existente. Primero comprobar si dos Alberts cooperan. La arquitectura para un millón puede esperar.

**Estado al cierre de esta charla.** Las tres ideas quedan abiertas para revisión. No se presentaron resultados experimentales que demuestren sus hipótesis.
