"""Dashboard: la red de pymes chilenas en Instagram (Examen · Aprendizaje no supervisado · Grupo 2).

Lee los CSV que exporta el notebook (sección 10) desde data_dashboard/ y el contorno de las regiones desde data/.
El recomendador se calcula en vivo sobre la red (184 pymes), con las mismas reglas del notebook (sección 6).
"""
import json
import math

import networkx as nx
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Red de pymes chilenas en Instagram", layout="wide")

TINTA, ROJO, GRIS = "#1d3557", "#c9184a", "#5b6475"
SIN_UBICACION = "Sin ubicación declarada"
COLOR_GRUPO = {"Ropa urbana y zapatillas": "#1d3557", "Moda, joyería y belleza": "#c9184a", "Perfumes": "#e9c46a",
               "Cafeterías y restaurantes": "#8a5a44", "Cerveza artesanal": "#f77f00", "Alimentos, artesanía y otros": "#2a9d8f"}
COLOR_ROL = {"Núcleo": "#1d3557", "Racimo cerrado": "#2a9d8f", "Puente": "#c9184a", "Periferia": "#8d99ae", "Aislada": "#d9d9d9"}
ORDEN_ROLES = list(COLOR_ROL)
ZONAS = {"Chile completo": ((-80, -62), (-56, -17)), "Norte (Arica a Coquimbo)": ((-73, -67.5), (-31, -17.5)),
         "Centro (Valparaíso a O'Higgins)": ((-72.4, -70.2), (-34.7, -32.5)),
         "Centro sur (Maule a Araucanía)": ((-74, -71), (-39.2, -34.9)),
         "Sur (Los Ríos a Magallanes)": ((-76, -69), (-54, -39.4))}
METODOS = {"Adamic-Adar": "adamic_adar", "PageRank personalizado": "pagerank_personalizado",
           "Vecinos comunes": "vecinos_comunes", "Jaccard": "jaccard"}
VARIANTES = {"Todas las comunidades": "todas", "Dentro de su comunidad (colaboración segura)": "dentro",
             "Puente hacia otra comunidad (audiencia nueva)": "puente"}
COORD = {"Arica": (-18.48, -70.31), "Iquique": (-20.21, -70.15), "Tocopilla": (-22.09, -70.20),
         "Antofagasta": (-23.65, -70.40), "La Serena": (-29.90, -71.25), "Los Vilos": (-31.91, -71.51),
         "Valparaíso": (-33.047, -71.613), "V Región": (-32.88, -71.25), "Viña del Mar": (-33.025, -71.55),
         "Concón": (-32.93, -71.52), "Villa Alemana": (-33.04, -71.37), "Limache": (-33.00, -71.27),
         "San Felipe": (-32.75, -70.725), "Santiago": (-33.45, -70.66), "Curacaví": (-33.40, -71.13),
         "Talagante": (-33.66, -70.93), "Rancagua": (-34.17, -70.74), "Rengo": (-34.40, -70.86), "Pichilemu": (-34.39, -72.00),
         "Talca": (-35.43, -71.66), "Chillán": (-36.61, -72.10), "Concepción": (-36.827, -73.050),
         "San Pedro de la Paz": (-36.84, -73.11), "Penco": (-36.74, -72.995), "Chiguayante": (-36.92, -73.02),
         "Los Ángeles": (-37.47, -72.35), "Temuco": (-38.74, -72.60), "Valdivia": (-39.81, -73.245),
         "Puerto Varas": (-41.32, -72.98), "Ancud": (-41.87, -73.83), "Castro": (-42.48, -73.76), "Chiloé": (-42.48, -73.76),
         "Dalcahue": (-42.38, -73.65), "Puerto Aysén": (-45.40, -72.69), "Coyhaique": (-45.57, -72.07),
         "Punta Arenas": (-53.16, -70.92)}

st.markdown(f"""
<style>
  h1, h2, h3 {{ color: {TINTA}; }}
  [data-testid="stMetricValue"] {{ color: {ROJO}; }}
  .pie {{ color: {GRIS}; font-size: 0.85rem; }}
</style>""", unsafe_allow_html=True)


def num(x, d=3):
    """Número con coma decimal (formato chileno)."""
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


@st.cache_data
def cargar():
    nodos = pd.read_csv("data_dashboard/nodos.csv").set_index("usuario")
    lee = lambda f: pd.read_csv(f"data_dashboard/{f}.csv")
    with open("data/chile_regiones.geojson", encoding="utf-8") as f:
        geo = json.load(f)
    return (nodos, lee("aristas"), lee("hitrate"), lee("whatif"), lee("escenarios"), lee("colaboraciones_sugeridas"),
            lee("resumen_red").iloc[0], geo)


@st.cache_resource
def red(_aristas, _nodos):
    G = nx.Graph()
    G.add_nodes_from(_nodos.index)
    for r in _aristas.itertuples():
        G.add_edge(r.pyme_a, r.pyme_b, weight=int(r.peso))
    return G


nodos, aristas, hitrate, whatif, escenarios, colabs, resumen, geojson = cargar()
G = red(aristas, nodos)
NOMBRE = nodos["nombre"].to_dict()
COMUNIDAD = nodos["comunidad"].astype(int).to_dict()
POR_NOMBRE = {f"{NOMBRE[n]} (@{n})": n for n in sorted(G.nodes(), key=lambda n: NOMBRE[n].lower())}


# ---------- Recomendador (mismas reglas que el notebook, sección 6) ----------
def _puntajes(pyme, metodo):
    vecinos = set(G[pyme])
    if metodo == "pagerank_personalizado":
        return nx.pagerank(G, alpha=0.85, personalization={pyme: 1.0}, weight="weight") if vecinos else {}
    out = {}
    for c in G.nodes():
        comunes = vecinos & set(G[c])
        if c == pyme or not comunes:
            continue
        if metodo == "vecinos_comunes":
            out[c] = len(comunes)
        elif metodo == "jaccard":
            out[c] = len(comunes) / len(vecinos | set(G[c]))
        else:
            out[c] = sum(1 / math.log(G.degree(w)) for w in comunes if G.degree(w) > 1)
    return out


def recomendar(pyme, top, metodo, variante, misma_region):
    vecinos = set(G[pyme])
    excluir = {pyme} | vecinos
    com, reg, rubro = COMUNIDAD[pyme], nodos.loc[pyme, "region"], nodos.loc[pyme, "rubro"]

    def permitido(c):
        if variante == "dentro" and COMUNIDAD[c] != com:
            return False
        if variante == "puente" and COMUNIDAD[c] == com:
            return False
        if misma_region and (reg == SIN_UBICACION or nodos.loc[c, "region"] != reg):
            return False
        return c not in excluir

    frio = len(vecinos) <= 1
    punt = {} if frio else _puntajes(pyme, metodo)
    cand = sorted([(c, s) for c, s in punt.items() if s > 0 and permitido(c)], key=lambda x: (-x[1], x[0]))
    filas = []
    for c, s in cand[:top]:
        comunes = sorted(set(G[c]) & vecinos, key=lambda w: -G.degree(w))
        motivo = (f"{len(comunes)} vínculo{'s' if len(comunes) != 1 else ''} en común: " + ", ".join(NOMBRE[w] for w in comunes[:3])
                  if comunes else "cercana en la red (paseo aleatorio)")
        filas.append({"Pyme sugerida": NOMBRE[c], "Usuario": "@" + c, "Rubro": nodos.loc[c, "rubro"],
                      "Ciudad": nodos.loc[c, "ciudad"], "Puntaje": round(s, 4), "Motivo": motivo,
                      "Comunidad de destino": nodos.loc[c, "nombre_comunidad"], "Otra comunidad": COMUNIDAD[c] != com,
                      "Respaldo": False})
    respaldo = sorted(G.nodes(), key=lambda n: (nodos.loc[n, "rubro"] != rubro, -G.degree(n), n))
    for c in respaldo:
        if len(filas) >= top:
            break
        if permitido(c) and NOMBRE[c] not in {f["Pyme sugerida"] for f in filas}:
            filas.append({"Pyme sugerida": NOMBRE[c], "Usuario": "@" + c, "Rubro": nodos.loc[c, "rubro"],
                          "Ciudad": nodos.loc[c, "ciudad"], "Puntaje": None,
                          "Motivo": f"respaldo: pyme con {G.degree(c)} vínculo{'s' if G.degree(c) != 1 else ''}"
                                    + (" del mismo rubro" if nodos.loc[c, "rubro"] == rubro else ""),
                          "Comunidad de destino": nodos.loc[c, "nombre_comunidad"], "Otra comunidad": COMUNIDAD[c] != com,
                          "Respaldo": True})
    tabla = pd.DataFrame(filas)
    tabla.index = range(1, len(tabla) + 1)
    return tabla, frio


# ---------- Dibujos ----------
def dibujar_red(H, color_por, tamano_por, titulo, alto=650, resaltar=None):
    pos = nx.spring_layout(H, seed=42, k=0.22 if H.number_of_nodes() > 50 else 0.8, iterations=200)
    ex, ey = [], []
    for u, v in H.edges():
        ex += [pos[u][0], pos[v][0], None]
        ey += [pos[u][1], pos[v][1], None]
    fig = go.Figure(go.Scatter(x=ex, y=ey, mode="lines", line=dict(width=0.4, color="#c9ccd3"), hoverinfo="skip",
                               showlegend=False))
    datos = nodos.loc[list(H.nodes())]
    tam = datos[tamano_por].astype(float)
    if tamano_por == "seguidores":
        tam = tam.apply(lambda x: math.log10(x + 10))
    escala = (tam - tam.min()) / max(tam.max() - tam.min(), 1e-9)
    grupos = datos[color_por].astype(str)
    mapa_color = COLOR_GRUPO if color_por == "grupo" else COLOR_ROL if color_por == "rol" else {}
    paleta = px.colors.qualitative.Bold + px.colors.qualitative.Safe
    for i, g in enumerate(sorted(grupos.unique())):
        ns = grupos[grupos == g].index
        fig.add_trace(go.Scatter(
            x=[pos[n][0] for n in ns], y=[pos[n][1] for n in ns], mode="markers+text",
            text=[NOMBRE[n] if (resaltar and n in resaltar) or escala[n] > 0.9 else "" for n in ns],
            textposition="top center", textfont=dict(size=10),
            marker=dict(size=[6 + 22 * escala[n] for n in ns], color=mapa_color.get(g, paleta[i % len(paleta)]),
                        line=dict(width=0.5, color="white")),
            name=g, hovertext=[f"<b>{NOMBRE[n]}</b> (@{n})<br>{nodos.loc[n, 'rubro']} · {nodos.loc[n, 'ciudad']}<br>"
                               f"Seguidores: {nodos.loc[n, 'seguidores']:,}".replace(",", ".") +
                               f"<br>Rol: {nodos.loc[n, 'rol']} · grado {nodos.loc[n, 'grado']}" for n in ns],
            hoverinfo="text"))
    fig.update_layout(title=titulo, height=alto, template="plotly_white", xaxis=dict(visible=False),
                      yaxis=dict(visible=False), legend=dict(title=""))
    return fig


def posiciones(sub, esc=0.06):
    """Pymes de una misma ciudad en anillos alrededor de su coordenada (la más seguida al centro)."""
    p = {}
    for c, grp in sub[sub["ciudad"].isin(COORD)].groupby("ciudad"):
        lat, lon = COORD[c]
        for j, u in enumerate(grp.sort_values("seguidores", ascending=False).index):
            if j == 0:
                p[u] = (lon, lat)
                continue
            anillo, cupo, jj = 1, 6, j - 1
            while jj >= cupo:
                jj -= cupo
                anillo += 1
                cupo = 6 * anillo
            ang = 2 * math.pi * jj / cupo + anillo * 0.5
            p[u] = (lon + esc * anillo * math.cos(ang) / math.cos(math.radians(lat)), lat + esc * anillo * math.sin(ang))
    return p


def mapa(sub, H, color_por, extra=None, alto=850, titulo="", zona="Chile completo"):
    fig = go.Figure()
    for f in geojson["features"]:
        g = f["geometry"]
        for poli in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]):
            xs, ys = zip(*poli[0])
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(width=0.6, color="#555"), fill="toself",
                                     fillcolor="#fafafa", hoverinfo="skip", showlegend=False))
    p = posiciones(nodos)
    for misma, color, ancho, nombre in [(True, "rgba(141,153,174,0.55)", 0.6, "Conexión dentro de la región"),
                                        (False, "rgba(208,0,0,0.45)", 0.8, "Conexión entre regiones")]:
        lx, ly = [], []
        for u, v in H.edges():
            if u in p and v in p and u in sub.index and v in sub.index and \
                    (nodos.loc[u, "region"] == nodos.loc[v, "region"]) == misma:
                lx += [p[u][0], p[v][0], None]
                ly += [p[u][1], p[v][1], None]
        fig.add_trace(go.Scatter(x=lx, y=ly, mode="lines", line=dict(width=ancho, color=color), name=nombre,
                                    hoverinfo="skip"))
    if extra:
        lx, ly = [], []
        for u, v in extra:
            if u in p and v in p:
                lx += [p[u][0], p[v][0], None]
                ly += [p[u][1], p[v][1], None]
        fig.add_trace(go.Scatter(x=lx, y=ly, mode="lines", line=dict(width=3, color="#2a9d8f", dash="dash"),
                                    name="Colaboración sugerida", hoverinfo="skip"))
    mapa_color = COLOR_GRUPO if color_por == "grupo" else COLOR_ROL
    for g, color in mapa_color.items():
        us = [u for u in p if u in sub.index and nodos.loc[u, color_por] == g]
        if not us:
            continue
        fig.add_trace(go.Scatter(
            x=[p[u][0] for u in us], y=[p[u][1] for u in us], mode="markers", name=g,
            marker=dict(size=[4 + 2 * math.log10(nodos.loc[u, "seguidores"] + 10) ** 1.3 for u in us], color=color,
                        line=dict(width=0.5, color="white")),
            text=[f"<b>{NOMBRE[u]}</b> (@{u})<br>{nodos.loc[u, 'rubro']} · {nodos.loc[u, 'ciudad']}<br>"
                  f"Seguidores: {nodos.loc[u, 'seguidores']:,}".replace(",", ".") +
                  f"<br>Rol: {nodos.loc[u, 'rol']} · grado {nodos.loc[u, 'grado']}" for u in us],
            hoverinfo="text"))
    xr, yr = ZONAS[zona]
    fig.update_xaxes(range=xr, visible=False)
    fig.update_yaxes(range=yr, visible=False, scaleanchor="x", scaleratio=1 / math.cos(math.radians(sum(yr) / 2)))
    fig.update_layout(title=titulo, height=alto, template="plotly_white", plot_bgcolor="#eef3f7",
                      margin=dict(l=10, r=10, t=50, b=10), legend=dict(x=1.02, y=1))
    return fig


# ---------- Interfaz ----------
st.title("La red de pymes chilenas en Instagram")
st.markdown("**¿Qué une a las pymes chilenas en Instagram (rubro, ciudad o tamaño), con quién le conviene colaborar a "
            "una marca y qué pymes funcionan como puente entre rubros y regiones?**")
st.markdown('<p class="pie">184 perfiles comerciales públicos recolectados por el grupo en noviembre de 2026. Dos pymes se '
            'unen si Instagram muestra a una entre las "cuentas similares" de la otra (peso 2 si la sugerencia va en ambos '
            'sentidos). Grupo 2 · Lucas Torres Baeza y María Jesús Salinas · Aprendizaje no supervisado (UDD).</p>',
            unsafe_allow_html=True)

t1, t2, t3, t4, t5, t6 = st.tabs(["Resumen de la red", "Explorador y mapa", "Roles y comunidades",
                                  "Recomendador de colaboraciones", "Evaluación", "Simulador what-if"])

with t1:
    c = st.columns(6)
    c[0].metric("Pymes (nodos)", f"{int(resumen['Nodos'])}")
    c[1].metric("Conexiones (aristas)", f"{int(resumen['Aristas'])}")
    c[2].metric("Componentes", f"{int(resumen['Componentes'])}")
    c[3].metric("En la gigante", f"{num(resumen['Pymes en la gigante (%)'], 1)} %")
    c[4].metric("Modularidad", num(resumen["Modularidad (Louvain)"]))
    c[5].metric("Misma región", f"{num(resumen['Aristas misma región (%)'], 1)} %")
    a, b = st.columns([1, 1])
    with a:
        st.subheader("Comparación con una red aleatoria")
        st.caption("Erdős–Rényi con el mismo número de nodos y aristas, promedio de 20 repeticiones.")
        comp = pd.DataFrame({"Medida": ["Densidad", "Componentes", "Clustering medio", "Asortatividad por grado"],
                             "Red de pymes": [num(resumen["Densidad"]), num(resumen["Componentes"], 0),
                                              num(resumen["Clustering medio"]), num(resumen["Asortatividad por grado"])],
                             "Aleatoria": [num(resumen["Densidad"]), num(resumen["Componentes ER"], 1),
                                           num(resumen["Clustering ER"]), "≈ 0"]})
        st.dataframe(comp, hide_index=True, width="stretch")
        st.markdown(f"- **La red es un archipiélago:** {int(resumen['Componentes'])} componentes, contra "
                    f"{num(resumen['Componentes ER'], 1)} en una red aleatoria del mismo tamaño.\n"
                    f"- **Grupos cerrados:** el clustering es {num(resumen['Clustering medio'] / resumen['Clustering ER'], 0)} "
                    "veces el del azar.\n"
                    f"- **Dentro de la isla grande es un mundo pequeño:** distancia media de "
                    f"{num(resumen['Distancia media (gigante)'], 1)} pasos.")
    with b:
        st.subheader("Pymes por rubro y por región")
        cnt = nodos.groupby(["grupo", "region"]).size().reset_index(name="pymes")
        fig = px.bar(cnt, y="region", x="pymes", color="grupo", orientation="h", color_discrete_map=COLOR_GRUPO,
                     category_orders={"region": nodos["region"].value_counts().index.tolist()})
        fig.update_layout(height=430, template="plotly_white", legend=dict(title="", orientation="h", y=-0.15),
                          yaxis_title="", margin=dict(t=10))
        st.plotly_chart(fig, width="stretch")
    st.plotly_chart(px.histogram(nodos, x="grado", nbins=32, color_discrete_sequence=[TINTA],
                                 title="Distribución de grado: la mayoría tiene de 1 a 6 vínculos; pocas marcas superan 20",
                                 labels={"grado": "Grado (pymes conectadas)"}).update_layout(template="plotly_white"),
                    width="stretch")

with t2:
    vista = st.radio("Vista", ["Mapa de Chile", "Red", "Una pyme y sus vínculos"], horizontal=True)
    a, b, c = st.columns(3)
    grupos_sel = a.multiselect("Grupos de rubro", list(COLOR_GRUPO), default=list(COLOR_GRUPO))
    regiones = sorted(nodos["region"].unique())
    reg_sel = b.multiselect("Regiones", regiones, default=regiones)
    color_por = c.selectbox("Color por", ["grupo", "rol"], format_func={"grupo": "Grupo de rubro", "rol": "Rol estructural"}.get)
    sub = nodos[nodos["grupo"].isin(grupos_sel) & nodos["region"].isin(reg_sel)]
    if vista == "Mapa de Chile":
        zona = st.radio("Zona", list(ZONAS), horizontal=True)
        st.caption(f"Se muestran {sum(sub['ciudad'].isin(COORD))} pymes con ciudad conocida; las que venden solo online no "
                   "aparecen. Las de una misma ciudad se ordenan en anillos alrededor de ella. Tamaño = seguidores.")
        fig_m = mapa(sub, G, color_por, titulo="Pymes situadas en el mapa de Chile", zona=zona,
                     alto=950 if zona == "Chile completo" else 700)
        if zona == "Chile completo":
            izq, der = st.columns([1, 1])
            fig_m.update_layout(legend=dict(x=0.62, y=0.35, bgcolor="rgba(255,255,255,0.8)"))
            izq.plotly_chart(fig_m, width="stretch")
            con = sub[sub["region"] != SIN_UBICACION]
            ar = [(u, v) for u, v in G.edges() if u in con.index and v in con.index]
            fuera = [(u, v) for u, v in ar if nodos.loc[u, "region"] != nodos.loc[v, "region"]]
            der.metric("Conexiones entre pymes con ubicación", len(ar))
            der.metric("Cruzan regiones", f"{len(fuera)} ({num(100 * len(fuera) / max(len(ar), 1), 0)} %)")
            der.markdown("**Conexiones que cruzan regiones**")
            tabla_c = pd.DataFrame([{"Pyme A": f"{NOMBRE[u]} ({nodos.loc[u, 'ciudad']})",
                                     "Pyme B": f"{NOMBRE[v]} ({nodos.loc[v, 'ciudad']})",
                                     "Rubros": " / ".join(dict.fromkeys([nodos.loc[u, "rubro"], nodos.loc[v, "rubro"]]))}
                                    for u, v in fuera])
            der.dataframe(tabla_c, hide_index=True, width="stretch", height=640)
        else:
            st.plotly_chart(fig_m, width="stretch")
    elif vista == "Red":
        tam = st.selectbox("Tamaño por", ["seguidores", "degree", "betweenness", "pagerank", "participacion"])
        H = G.subgraph(sub.index)
        st.plotly_chart(dibujar_red(H, color_por, tam, f"Red filtrada: {H.number_of_nodes()} pymes y "
                                                         f"{H.number_of_edges()} conexiones"), width="stretch")
        cols = ["nombre", "rubro", "ciudad", "seguidores", "rol", "nombre_comunidad", "grado", "sugerida", "degree",
                "betweenness", "eigenvector", "pagerank", "clustering", "participacion"]
        tabla = sub[cols].sort_values("degree", ascending=False)
        st.dataframe(tabla.round(4), width="stretch", height=340)
        st.download_button("Descargar tabla (CSV)", tabla.to_csv().encode("utf-8"), "centralidades_pymes.csv", "text/csv")
    else:
        elegida = POR_NOMBRE[st.selectbox("Pyme", list(POR_NOMBRE), index=list(POR_NOMBRE).index("Treino (@treinoficial)"))]
        f = nodos.loc[elegida]
        c = st.columns(6)
        c[0].metric("Seguidores", f"{int(f['seguidores']):,}".replace(",", "."))
        c[1].metric("Grado", int(f["grado"]))
        c[2].metric("Veces sugerida", int(f["sugerida"]))
        c[3].metric("Betweenness", num(f["betweenness"], 4))
        c[4].metric("Rol", f["rol"])
        c[5].metric("Ciudad", f["ciudad"] if f["ciudad"] != SIN_UBICACION else "Online")
        st.caption(f"Comunidad: {f['nombre_comunidad']}")
        ego = nx.ego_graph(G, elegida, radius=1)
        if ego.number_of_nodes() > 1:
            st.plotly_chart(dibujar_red(ego, "grupo", "seguidores", f"{NOMBRE[elegida]} y sus {ego.number_of_nodes() - 1} vínculos",
                                        alto=520, resaltar=set(ego.nodes())), width="stretch")
        else:
            st.info("Esta pyme no tiene vínculos con otras pymes de la muestra (aislada).")

with t3:
    datos = nodos.dropna(subset=["CP1"]).reset_index()
    fig = px.scatter(datos, x="CP1", y="CP2", color="rol", hover_name="nombre", color_discrete_map=COLOR_ROL,
                     category_orders={"rol": ORDEN_ROLES}, hover_data={"rubro": True, "ciudad": True, "grado": True, "usuario": False},
                     title="Mapa ACP de las pymes por rol estructural (k-means, k = 4; × = centro del rol)",
                     labels={"CP1": "CP1: centralidad y alcance", "CP2": "CP2: grupo cerrado vs. puente"})
    cent = datos.groupby("rol")[["CP1", "CP2"]].mean()
    fig.add_trace(go.Scatter(x=cent["CP1"], y=cent["CP2"], mode="markers+text", text=cent.index, textposition="top center",
                             marker=dict(symbol="x", size=16, color="black"), showlegend=False))
    fig.update_layout(height=520, template="plotly_white")
    st.plotly_chart(fig, width="stretch")
    st.markdown("- **Núcleo:** muy conectadas y en islas grandes (Bang Gang, Atmósfera, Nube Brand).\n"
                "- **Racimo cerrado:** sus vecinos se conocen entre sí; aquí están casi todas las cafeterías.\n"
                "- **Puente:** reparten sus vínculos entre comunidades (Raw District, Under, Cerveza Bundor).\n"
                "- **Periferia:** uno o dos vínculos, casi siempre negocios locales.\n"
                "- **Aislada:** sin vínculos con la muestra.")
    a, b = st.columns(2)
    a.subheader("Perfil de cada rol (medianas)")
    perfil = nodos.groupby("rol")[["grado", "betweenness", "clustering", "participacion", "seguidores"]].median()
    perfil.insert(0, "pymes", nodos["rol"].value_counts())
    a.dataframe(perfil.loc[ORDEN_ROLES].round(3), width="stretch")
    b.subheader("Rol por grupo de rubro")
    b.dataframe(pd.crosstab(nodos["rol"], nodos["grupo"]).loc[ORDEN_ROLES], width="stretch")
    st.subheader("Comunidades (Louvain)")
    com = (nodos.groupby("nombre_comunidad")
           .agg(pymes=("nombre", "size"), mas_conectadas=("nombre", lambda s: ", ".join(
               nodos.loc[s.index].sort_values("grado", ascending=False)["nombre"].head(4))))
           .sort_values("pymes", ascending=False))
    st.dataframe(com.rename(columns={"pymes": "Pymes", "mas_conectadas": "Más conectadas"}), width="stretch")

with t4:
    st.markdown("Elige una pyme y el sistema sugiere con quién colaborar (pymes con las que todavía no está conectada), "
                "con el motivo y la comunidad de destino.")
    a, b, c = st.columns([3, 2, 3])
    pyme = POR_NOMBRE[a.selectbox("Pyme", list(POR_NOMBRE), index=list(POR_NOMBRE).index("Treino (@treinoficial)"))]
    metodo = METODOS[b.selectbox("Método", list(METODOS))]
    variante = VARIANTES[c.selectbox("Estrategia", list(VARIANTES))]
    a, b = st.columns([1, 3])
    top = a.number_input("Cantidad de sugerencias", 1, 20, 10)
    region = b.checkbox(f"Solo pymes de su misma región ({nodos.loc[pyme, 'region']}), para una colaboración presencial")
    f = nodos.loc[pyme]
    st.caption(f"{f['nombre']}: {f['rubro']}, {f['ciudad']} · rol {f['rol']} · {int(f['grado'])} vínculos · "
               f"comunidad {f['nombre_comunidad']}")
    tabla, frio = recomendar(pyme, int(top), metodo, variante, region)
    if region and f["region"] == SIN_UBICACION:
        st.warning("Esta pyme no declara ciudad, así que no se puede filtrar por región.")
    elif tabla.empty:
        st.warning("No hay pymes que cumplan los filtros.")
    else:
        if frio:
            st.warning("Arranque en frío: la pyme tiene 0 o 1 vínculos, así que se sugieren las más conectadas de su mismo rubro.")
        elif tabla["Respaldo"].any():
            st.info("La lista se completó con pymes de respaldo porque no había suficientes candidatas con puntaje.")
        st.dataframe(tabla, width="stretch")
        st.caption("Evaluación offline (sección 7): la estrategia 'dentro' es la más precisa; la estrategia 'puente' abre "
                   "audiencias nuevas, pero su valor hay que medirlo después de la colaboración.")

with t5:
    st.markdown("Se ocultó el **20 % de las conexiones** (102 de 514, semilla 42, sin aislar a ninguna pyme) y se midió si "
                "cada método las recupera entre sus N primeras sugerencias.")
    cols_hr = [c for c in hitrate.columns if c.startswith("HitRate@") and c[8:].isdigit()]
    largo = hitrate.melt(id_vars="método", value_vars=cols_hr, var_name="N", value_name="HitRate")
    largo["N"] = largo["N"].str.replace("HitRate@", "").astype(int)
    fig = px.line(largo, x="N", y="HitRate", color="método", markers=True, title="HitRate@N por método")
    fig.update_layout(height=430, template="plotly_white", yaxis_tickformat=".0%", xaxis=dict(tickvals=[1, 3, 5, 10]))
    st.plotly_chart(fig, width="stretch")
    a, b = st.columns(2)
    con_auc = hitrate.dropna(subset=["AUC"])
    a.plotly_chart(px.bar(con_auc, x="método", y="AUC", color_discrete_sequence=[ROJO], range_y=[0.5, 1],
                          title="AUC: conexiones ocultas vs. pares sin conexión").update_layout(template="plotly_white"),
                   width="stretch")
    fig = px.scatter(hitrate, x="Novedad", y="HitRate@10", text="método", size="Cobertura",
                     title="Precisión vs. novedad (tamaño = cobertura)")
    fig.update_traces(textposition="top center")
    fig.update_layout(xaxis_tickformat=".0%", yaxis_tickformat=".0%", template="plotly_white")
    b.plotly_chart(fig, width="stretch")
    dv = hitrate[["método", "HitRate@10 doble vínculo", "HitRate@10 vínculo simple"]].melt(
        id_vars="método", var_name="Tipo", value_name="HitRate@10")
    st.plotly_chart(px.bar(dv, x="método", y="HitRate@10", color="Tipo", barmode="group",
                           color_discrete_sequence=[ROJO, "#8d99ae"],
                           title="El doble vínculo (sugerencia en ambos sentidos) se predice mejor")
                    .update_layout(template="plotly_white", yaxis_tickformat=".0%"), width="stretch")
    st.dataframe(hitrate.round(3), hide_index=True, width="stretch")

with t6:
    a, b = st.columns([1, 2])
    medida = a.selectbox("Medida", ["pares_regiones", "gigante", "eficiencia"],
                         format_func={"pares_regiones": "Pares de regiones conectados", "gigante": "Componente gigante",
                                      "eficiencia": "Eficiencia global"}.get)
    estrategia = a.selectbox("Estrategia de remoción", sorted(whatif["estrategia"].unique()))
    frac = a.select_slider("Pymes quitadas", options=sorted(whatif["fraccion"].unique()), value=0.05,
                           format_func=lambda x: f"{x:.1%}".replace(".0%", "%").replace(".", ","))
    medias = whatif.groupby(["estrategia", "fraccion"])[["gigante", "componentes", "eficiencia", "pares_regiones"]].mean().reset_index()
    p = medias[(medias["estrategia"] == estrategia) & (medias["fraccion"] == frac)].iloc[0]
    a.metric("Pares de regiones conectados", f"{num(100 * p['pares_regiones'], 1)} %")
    a.metric("Componente gigante", f"{num(100 * p['gigante'], 1)} %")
    a.metric("Eficiencia global", num(p["eficiencia"]))
    fig = px.line(medias, x="fraccion", y=medida, color="estrategia", markers=True,
                  title="Al quitar pymes (al azar = promedio de 20 repeticiones)",
                  labels={"fraccion": "Pymes quitadas", medida: ""})
    fig.add_vline(x=frac, line_dash="dash", line_color="#e9c46a")
    fig.update_layout(height=460, template="plotly_white", xaxis_tickformat=".0%",
                      yaxis_tickformat=".0%" if medida != "eficiencia" else ".3f")
    b.plotly_chart(fig, width="stretch")
    st.subheader("Escenarios")
    st.markdown("**A.** Perder las 5 pymes más conectadas no cambia la conexión entre regiones; perder las 5 puentes sí. "
                "**B.** Tres colaboraciones nuevas (una por isla, del mismo rubro o de la misma región) unen todas las "
                "regiones.")
    esc = escenarios.copy()
    for col in ["gigante", "pares_regiones"]:
        esc[col] = (100 * esc[col]).map(lambda v: f"{num(v, 1)} %")
    esc["eficiencia"] = esc["eficiencia"].map(num)
    st.dataframe(esc.rename(columns={"escenario": "Escenario", "pymes": "Pymes", "gigante": "Gigante",
                                     "componentes": "Componentes", "eficiencia": "Eficiencia",
                                     "pares_regiones": "Pares de regiones conectados"}), hide_index=True, width="stretch")
    nuevas = list(zip(colabs["pyme_isla"], colabs["pyme_gigante"]))
    G2 = G.copy()
    G2.add_edges_from(nuevas, weight=1)
    st.plotly_chart(mapa(nodos, G2, "grupo", extra=nuevas, alto=760,
                         titulo="Escenario B: las tres colaboraciones sugeridas (línea verde punteada)"), width="stretch")

st.markdown('<p class="pie">Datos recolectados por el grupo desde perfiles comerciales públicos de Instagram; uso académico. '
            'Recolección y código preparados con ayuda de Claude (Anthropic).</p>', unsafe_allow_html=True)
