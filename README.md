# La red de pymes chilenas en Instagram

Examen final de **Aprendizaje no supervisado** (Universidad del Desarrollo, 2026) · Grupo 2: Lucas Torres Baeza y
María Jesús Salinas · Docente: Danilo Gómez Correa.

**Dashboard en línea:** https://redes-pymes-grupo-2.streamlit.app

## Pregunta

¿Qué une a las pymes chilenas en Instagram: el rubro, la ciudad o el tamaño? ¿Con qué pymes le conviene colaborar a una
marca para llegar a una audiencia afín pero nueva, y qué pymes funcionan como puente entre rubros y entre regiones?

## La red

| Elemento | Definición |
|---|---|
| Nodo | Una pyme chilena con perfil comercial público en Instagram (184), con su rubro, ciudad, región y seguidores |
| Arista | Instagram muestra a una pyme entre las "cuentas similares" de la otra |
| Peso | 1 si la sugerencia va en un solo sentido; 2 si va en ambos (doble vínculo) |

Los datos los recolectó el grupo en noviembre de 2026. La red (184 nodos y 514 aristas) queda bajo el mínimo de 300 nodos
y 1.000 aristas de la pauta, porque se construyó desde cero después del Hito 1, cuando el profesor pidió cambiar la red de
notas olfativas por la de pymes chilenas. Su fragmentación en 19 componentes es uno de los hallazgos. Solo se guardaron perfiles comerciales públicos y, de cada lista
de cuentas similares, solo las cuentas que también son pymes de la muestra.

## Resultados principales

- **El rubro manda y la ciudad lo acompaña:** la asortatividad es 0,77 por rubro y 0,68 por región, y el 88 % de las
  conexiones que cruzan regiones son del mismo rubro.
- **La red es un archipiélago:** tiene 19 componentes, y la gigante reúne al 54 % de las pymes. Arica y Chiloé no están
  conectadas.
- **Cuatro roles estructurales** (ACP y k-means): Núcleo, Racimo cerrado, Puente y Periferia, más las aisladas.
- **El recomendador de colaboraciones** recupera el 74 % de las conexiones ocultas entre sus 10 sugerencias; recomendar
  las marcas populares recupera el 34 %. El mejor AUC es 0,957, con PageRank personalizado.
- **What-if:**
  - Sin las 5 pymes puente se pierde el 21 % de los pares de regiones conectados; sin las 5 marcas más conectadas, ninguno.
  - Tres colaboraciones nuevas bastan para unir todas las regiones.

## Contenido

| Archivo | Qué es |
|---|---|
| `Examen_Grupo_2_Pymes.ipynb` | Notebook completo (secciones 0 a 10), ya ejecutado. Corre de punta a punta en Colab |
| `app.py` | Dashboard en Streamlit con 6 módulos |
| `data/` | Datos de entrada: `nodos.csv`, `aristas.csv`, `sugerencias.csv`, `chile_regiones.geojson` y `ubicaciones_log.tsv` (evidencia de la ciudad de cada pyme) |
| `data_dashboard/` | Salidas del notebook (sección 10) que lee el dashboard |
| `figuras/` | Gráficos usados en la presentación |
| `requirements.txt` | Dependencias del dashboard |

## Cómo correrlo

**Notebook.** Abrirlo en Google Colab y ejecutar todo. Si los datos no están en la sesión, la celda de carga los
descarga de este repositorio.

**Dashboard.** Está publicado en Streamlit Community Cloud (https://redes-pymes-grupo-2.streamlit.app). Para correrlo
en local:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Módulos:
1. Resumen de la red.
2. Explorador y mapa de Chile.
3. Roles y comunidades.
4. Recomendador de colaboraciones.
5. Evaluación offline.
6. Simulador what-if.

## Fuentes

- Contorno de las regiones: cartografía de la Biblioteca del Congreso Nacional, vía
  [jlhonora/geo](https://github.com/jlhonora/geo). Es la división anterior a 2018, así que el contorno de Ñuble aparece
  dentro del Biobío.
- Trabajos relacionados:
  - Culotta y Cutler (2016), *Mining brand perceptions from Twitter social networks*, Marketing Science.
  - Backstrom, Sun y Marlow (2010), *Find me if you can*, WWW.
  - Ferrara, Interdonato y Tagarelli (2014), *Online popularity and topical interests through the lens of Instagram*,
    ACM Hypertext.

## Uso de IA

Usamos Claude (Anthropic) como asistente en la recolección (revisión de perfiles en el navegador), en el código y en la
redacción. El grupo definió la pregunta, la red y los criterios, y revisó los resultados.

Los datos se usan solo con fines académicos.
