"""Consulta y registro de peliculas en Firestore."""
import json

# Altair se instala como dependencia de Streamlit.
import altair as alt
import streamlit as st
from firebase_admin import credentials, firestore, initialize_app, get_app
from google.api_core.exceptions import AlreadyExists
from movies_data import (
    COLECCION, leer_filmes, buscar_titulo, filtrar_director, id_documento,
)

st.set_page_config(page_title='Filmoteca', layout='wide',
                   initial_sidebar_state='expanded')

st.markdown('''
<style>
    .block-container {
        max-width: 1380px;
        padding-top: 2.6rem;
        padding-bottom: 2rem;
    }
    [data-testid="stSidebar"] {
        border-right: 1px solid color-mix(in srgb, currentColor 12%, transparent);
    }
    h1 {font-size: 2.2rem; font-weight: 600; letter-spacing: -.04em;}
    h2, h3 {letter-spacing: -.025em; font-weight: 600;}
    [data-testid="stSidebar"] h2 {font-size: 1.16rem;}
    [data-testid="stSidebar"] h3 {font-size: .98rem;}
    [data-testid="stMetricValue"] {
        font-size: clamp(1.4rem, 2.7vw, 2rem);
        font-weight: 550;
        font-variant-numeric: tabular-nums;
        letter-spacing: -.025em;
    }
    [data-testid="stMetricLabel"] {font-size: .85rem;}
    [data-testid="stBaseButton-primary"] {
        background: #3E7163;
        color: white;
        border-color: #3E7163;
        font-weight: 600;
    }
    [data-testid="stBaseButton-primary"]:hover {
        background: #315D52;
        border-color: #315D52;
        color: white;
    }
    [data-testid="stBaseButton-primary"]:focus-visible {
        outline: 2px solid currentColor;
        outline-offset: 3px;
    }
    @media (prefers-reduced-motion: no-preference) {
        button {transition: background-color 120ms ease-out, border-color 120ms ease-out;}
    }
    @media (max-width: 640px) {
        .block-container {padding-top: 2rem; padding-left: 1rem; padding-right: 1rem;}
    }
</style>
''', unsafe_allow_html=True)


@st.cache_resource
def conectar():
    info = json.loads(st.secrets['FIREBASE_CREDENTIALS_JSON'])
    try:
        app = get_app('filmoteca-2026')
    except ValueError:
        app = initialize_app(credentials.Certificate(info), name='filmoteca-2026')
    return firestore.client(app=app)


@st.cache_data(ttl=120, show_spinner='Cargando catálogo...')
def cargar_datos():
    return leer_filmes(conectar())


def mostrar_catalogo():
    st.session_state.vista = 'todos'
    st.session_state.consulta = ''


def buscar():
    st.session_state.vista = 'titulo'
    st.session_state.consulta = st.session_state.texto.strip()
    st.session_state.ver_todos = False


def filtrar():
    st.session_state.vista = 'director'
    st.session_state.consulta = st.session_state.director_seleccionado
    st.session_state.ver_todos = False


def opciones(datos, campo):
    return sorted((v for v in datos[campo].unique() if v), key=str.casefold)


def campo_catalogo(etiqueta, valores, clave):
    if valores:
        return st.selectbox(etiqueta, valores, index=None,
                            placeholder='Seleccionar', key=clave)
    return st.text_input(etiqueta, key=clave + '_texto', max_chars=150).strip()


st.title('Filmoteca')
try:
    datos = cargar_datos()
except Exception:
    st.error('No se pudo cargar el catálogo.')
    if st.button('Volver a intentar'):
        cargar_datos.clear()
        st.rerun()
    st.stop()

if 'vista' not in st.session_state:
    st.session_state.vista = 'todos'
    st.session_state.consulta = ''
    st.session_state.ver_todos = True

if st.session_state.pop('guardado', False):
    st.session_state.vista = 'todos'
    st.session_state.consulta = ''
    st.session_state.ver_todos = True
    st.session_state.nombre_nuevo = ''
    for clave in ('compania_nueva', 'director_nuevo', 'genero_nuevo',
                  'compania_nueva_texto', 'director_nuevo_texto', 'genero_nuevo_texto'):
        st.session_state.pop(clave, None)
    st.success('Película guardada.')


directores = opciones(datos, 'director')
with st.sidebar:
    st.header('Catálogo')
    st.checkbox('Mostrar todas las películas', key='ver_todos',
                on_change=mostrar_catalogo)

    st.subheader('Por título')
    st.text_input('Título', key='texto', placeholder='Ej. love', max_chars=200)
    st.button('Buscar películas', on_click=buscar, use_container_width=True)

    st.subheader('Por director')
    if directores:
        st.selectbox('Director', directores, index=None,
                     placeholder='Seleccionar director', key='director_seleccionado')
        st.button('Filtrar por director', on_click=filtrar, use_container_width=True,
                  disabled=not st.session_state.director_seleccionado)
    else:
        st.info('No hay directores registrados.')

    st.divider()
    st.header('Agregar película')
    with st.form('nuevo_filme', clear_on_submit=False, border=False):
        nombre = st.text_input('Nombre de la película', key='nombre_nuevo', max_chars=200)
        compania = campo_catalogo('Compañía', opciones(datos, 'company'), 'compania_nueva')
        director = campo_catalogo('Director', directores, 'director_nuevo')
        genero = campo_catalogo('Género', opciones(datos, 'genre'), 'genero_nuevo')
        guardar = st.form_submit_button('Guardar película', type='primary',
                                         use_container_width=True)
    if guardar:
        if not all((nombre.strip(), compania, director, genero)):
            st.warning('Completa los cuatro campos.')
        else:
            nuevo = dict(name=nombre.strip(), genre=genero, director=director,
                         company=compania)
            try:
                conectar().collection(COLECCION).document(id_documento(nuevo)).create(nuevo)
            except AlreadyExists:
                st.warning('Esta película ya está registrada.')
            except Exception:
                st.error('No se pudo guardar. Intenta de nuevo.')
            else:
                cargar_datos.clear()
                st.session_state.guardado = True
                st.rerun()

    if st.button('Actualizar catálogo', use_container_width=True):
        cargar_datos.clear()
        st.rerun()

# Indicadores del catalogo completo.
columnas = st.columns(4)
for columna, etiqueta, valor in zip(columnas,
        ('Películas', 'Directores', 'Géneros', 'Compañías'),
        (len(datos), datos.director.nunique(), datos.genre.nunique(), datos.company.nunique())):
    columna.metric(etiqueta, f'{valor:,}')
st.divider()

vista = st.session_state.vista
consulta = st.session_state.consulta
resultado = None
if vista == 'titulo':
    st.header('Resultados de búsqueda')
    if consulta:
        resultado = buscar_titulo(datos, consulta)
        st.caption(f'Título: {consulta}')
    else:
        st.info('Escribe el título o parte de él.')
elif vista == 'director':
    st.header(f'Películas de {consulta}')
    resultado = filtrar_director(datos, consulta)
elif st.session_state.ver_todos:
    st.header('Todas las películas')
    resultado = datos
else:
    st.header('Catálogo de películas')
    st.info('Selecciona una opción en la barra lateral.')

if resultado is not None:
    cantidad = len(resultado)
    st.caption(f'{cantidad:,} película encontrada' if cantidad == 1 else f'{cantidad:,} películas encontradas')
    if resultado.empty:
        st.info('No se encontraron películas.')
    else:
        tabla = resultado[['name', 'director', 'genre', 'company']].sort_values(
            'name', key=lambda s: s.str.casefold())
        st.dataframe(tabla, hide_index=True, use_container_width=True, height=372,
                     column_config={
                         'name': st.column_config.TextColumn('Película', width='large'),
                         'director': 'Director', 'genre': 'Género', 'company': 'Compañía',
                     })
        st.download_button('Descargar CSV', tabla.to_csv(index=False).encode('utf-8-sig'),
                           file_name='peliculas.csv', mime='text/csv')

if not datos.empty:
    st.divider()
    st.subheader('Películas por género')
    st.caption('Catálogo completo')
    conteo = datos.genre.value_counts().rename_axis('Género').reset_index(name='Películas')
    base = alt.Chart(conteo).encode(
        y=alt.Y('Género:N', sort='-x', title=None, axis=alt.Axis(labelLimit=150)),
        x=alt.X('Películas:Q', title=None,
                scale=alt.Scale(domain=[0, max(1, int(conteo['Películas'].max()) * 1.12)]),
                axis=alt.Axis(format='d', grid=True)),
        tooltip=[alt.Tooltip('Género:N'), alt.Tooltip('Películas:Q', format=',d')],
    )
    barras = base.mark_bar(color='#508577', size=14, cornerRadiusEnd=2)
    etiquetas = base.mark_text(align='left', dx=7, fontSize=11).encode(
        text=alt.Text('Películas:Q', format=',d'))
    grafica = (barras + etiquetas).properties(height=max(240, 24 * len(conteo)))
    st.altair_chart(grafica, use_container_width=True)
else:
    st.info('Aún no hay películas en el catálogo.')
