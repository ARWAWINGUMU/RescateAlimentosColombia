# PL-IAM-30 — Golden Dataset y referencias IAM

Inicio 2026-12-13; continuación 2026-12-14 COT · Yeiner · Codex (modelo específico no verificado).

Solicitudes literales: «Listo sigamos trabajando» y «termina». Se continúa el bloque de cinco tareas IAM, separado del PR #35 de seguridad. Rama feature/iam-evals-e3 desde develop 77f8b16.

Se aplica eval-task-writer, leyendo pipeline y criterios. Base elegida: 77f8b168f73fb7a1e7090e198a8a95afd4abbbcd, porque incluye controles del grader y la UI ya integrada. 19d098d sigue siendo la base antes/después de seguridad; no contiene el pipeline E3, por lo que no se usa como si lo incluyera.

Cinco tareas: tres casos borde de sesión/autorización, una regla nueva de nombre NFC/longitud/controles y una refactorización del patrón de correo. La regla nueva es un ejercicio aislado del dataset, no una modificación aceptada de producción. Los nodos son nuevos y cada prompt delimita datos, errores, archivos y regresiones.

Validación del dataset: 0 errores/0 avisos estáticos; con --base, 0 errores/5 avisos que confirman nodos ausentes, no nodos aprobados sin cambios. Se generan cinco referencias en worktrees separados, por esta sesión interactiva de Codex; no se atribuyen a un generador CLI independiente. Un E501 en la cuarta referencia se corrige formateando antes de volver a validar.

Aceptación de las cinco referencias verde. Para las tres tareas de casos borde se introduce temporalmente un mutante (límite inferior de sesión, inclusividad de expiración y rol de membresía). Para regla/refactor se restaura solo src de la base. En todos los casos la prueba nueva falla y, tras restaurar la referencia, pasa. Los cambios quedan en parches de evaluación, no en src de esta rama.

Se instala el entorno declarado por el lock vigente con TLS verificado y coverage 7.8.2 para comparaciones homogéneas. Resultados completos de grader/cobertura se conservan en los reportes al ejecutarlos. La rúbrica/calificación de Gemini y la revisión humana no se inventan ni se derivan de que una prueba pase.

Resultado final: reproducción determinista 5/5 aprobadas, 0 errores, sin regresiones de cobertura. Cobertura base 96,04 % global y 94,02 % IAM. Se conserva plantilla humana con huellas de los parches; Gemini y calificación humana quedan pendientes.
