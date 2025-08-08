import streamlit as st
import pandas as pd
import folium
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium

st.set_page_config(page_title="StreamlitMap", layout="wide")

st.title("🗺️ Streamlit Map - CSV a Mapa Interactivo")

st.markdown(
    """
    Sube un **CSV** y selecciona las columnas de **latitud** y **longitud**.
    Opcionalmente, elige columnas para **nombre** y **descripción** del marcador.
    """
)

# ---------- 1) Cargar datos ----------
with st.sidebar:
    st.header("1) Datos")
    file = st.file_uploader("Subir CSV", type=["csv"])
    sep = st.text_input("Separador (por ej. , ; |)", value=",")
    decimal = st.text_input("Decimal (por ej. . o ,)", value=".")
    st.caption("Si no subes archivo, se carga un ejemplo mínimo.")

def load_sample():
    return pd.DataFrame({
        "name": ["Punto A", "Punto B", "Punto C"],
        "latitude": [40.7128, 40.706, 40.7306],
        "longitude": [-74.0060, -74.0086, -73.9352],
        "projdesc": ["Ejemplo 1", "Ejemplo 2", "Ejemplo 3"],
        "constype": ["CIP", "Capacity", "CIP"]
    })

if file is not None:
    try:
        df = pd.read_csv(file, sep=sep, decimal=decimal)
    except Exception as e:
        st.error(f"No pude leer el CSV: {e}")
        df = load_sample()
else:
    df = load_sample()

st.write("Vista previa de datos:", df.head())

# ---------- 2) Selección de columnas ----------
with st.sidebar:
    st.header("2) Columnas")
    cols = list(df.columns)
    lat_col = st.selectbox("Columna latitud", options=cols, index=(cols.index("latitude") if "latitude" in cols else 0))
    lon_col = st.selectbox("Columna longitud", options=cols, index=(cols.index("longitude") if "longitude" in cols else 1))
    name_col = st.selectbox("Columna nombre (opcional)", options=["(ninguna)"] + cols, index=(cols.index("name")+1 if "name" in cols else 0))
    desc_col = st.selectbox("Columna descripción (opcional)", options=["(ninguna)"] + cols, index=(cols.index("projdesc")+1 if "projdesc" in cols else 0))
    color_col = st.selectbox("Columna color/categoría (opcional)", options=["(ninguna)"] + cols, index=(cols.index("constype")+1 if "constype" in cols else 0))

# Filtra filas válidas
def coerce_float(s):
    return pd.to_numeric(s, errors="coerce")

df["_lat"] = coerce_float(df[lat_col])
df["_lon"] = coerce_float(df[lon_col])
valid = df.dropna(subset=["_lat", "_lon"]).copy()

if valid.empty:
    st.warning("No hay filas válidas con lat/lon. Revisa columnas o separadores.")
    st.stop()

# ---------- 3) Filtros rápidos ----------
with st.sidebar:
    st.header("3) Filtros (opc)")
    if color_col != "(ninguna)":
        cats = ["(todas)"] + sorted(valid[color_col].astype(str).unique().tolist())
        sel_cat = st.selectbox("Categoría", cats, index=0)
        if sel_cat != "(todas)":
            valid = valid[valid[color_col].astype(str) == sel_cat]

# ---------- 4) Crear mapa ----------
center_lat = valid["_lat"].mean()
center_lon = valid["_lon"].mean()
m = folium.Map(location=[center_lat, center_lon], zoom_start=12, tiles="OpenStreetMap")

cluster = MarkerCluster().add_to(m)

# Paleta básica si hay categorías
def color_for(cat: str) -> str:
    palette = ["blue", "green", "red", "purple", "orange", "darkred", "lightred", "beige",
               "darkblue", "darkgreen", "cadetblue", "darkpurple", "white", "pink",
               "lightblue", "lightgreen", "gray", "black", "lightgray"]
    if cat is None:
        return "blue"
    idx = abs(hash(cat)) % len(palette)
    return palette[idx]

for _, row in valid.iterrows():
    nm = "" if name_col == "(ninguna)" else str(row.get(name_col, ""))
    ds = "" if desc_col == "(ninguna)" else str(row.get(desc_col, ""))
    cat = None if color_col == "(ninguna)" else str(row.get(color_col, ""))
    color = color_for(cat)

    popup_html = f"<b>{nm}</b><br>{ds}<br><i>{cat if cat else ''}</i>"
    tooltip = nm or f"{row['_lat']:.5f}, {row['_lon']:.5f}"

    folium.Marker(
        location=[row["_lat"], row["_lon"]],
        popup=popup_html,
        tooltip=tooltip,
        icon=folium.Icon(color=color, icon="info-sign")
    ).add_to(cluster)

# ---------- 5) Mostrar ----------
st.subheader("Mapa")
st_folium(m, width=1000, height=600, returned_objects=[])

st.caption("Tip: si tu CSV tiene muchas filas, filtra por categoría para que el mapa sea más rápido.")
