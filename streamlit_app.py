"""Reto de Data Science Senior: explorador de filmes en Firestore."""
import json
import pandas as pd
import streamlit as st
from firebase_admin import credentials, firestore, initialize_app, get_app
from google.api_core.exceptions import AlreadyExists
from movies_data import CAMPOS, COLECCION, leer_filmes, buscar_titulo, filtrar_director, id_documento

st.set_page_config(page_title='Filmoteca | Explorador de filmes', page_icon='🎬', layout='wide')


@st.cache_resource
def conectar():
    """Las credenciales se leen desde Secrets, nunca desde GitHub."""
    info = json.loads(st.secrets['FIREBASE_CREDENTIALS_JSON'])
    try:
        app = get_app('filmoteca-2026')
    except ValueError:
        app = initialize_app(credentials.Certificate(info), name='filmoteca-2026')
    return firestore.client(app=app)


@st.cache_data(ttl=120, show_spinner='Recuperando el catálogo...')
def cargar_datos():
    return leer_filmes(conectar())


def mostrar_catalogo():
    st.session_state.vista = 'todos'


def buscar():
    st.session_state.vista = 'titulo'
    st.session_state.consulta = st.session_state.texto.strip()
    st.session_state.ver_todos = False


def filtrar():
    st.session_state.vista = 'director'
    st.session_state.consulta = st.session_state.director_seleccionado
    st.session_state.ver_todos = False


st.title('Filmoteca')
st.caption('Explorador de películas | Python · Streamlit · Cloud Firestore')
try:
    datos = cargar_datos()
except Exception:
    st.error('No fue posible leer Firestore. Verifica las credenciales y los permisos del proyecto.')
    st.stop()

if 'vista' not in st.session_state:
    st.session_state.vista = 'todos'
    st.session_state.consulta = ''
    st.session_state.ver_todos = True
if st.session_state.pop('guardado', False):
    st.session_state.vista = 'todos'
    st.session_state.ver_todos = True
    st.success('El nuevo filme se registró correctamente en Firestore.')


def opciones(campo):
    return sorted(v for v in datos[campo].unique() if v)


with st.sidebar:
    st.header('Explorar filmes')
    st.checkbox('Mostrar todos los filmes', key='ver_todos', on_change=mostrar_catalogo)
    st.subheader('Búsqueda por título')
    st.text_input('Título del filme', key='texto', placeholder='Ejemplo: love')
    st.button('Buscar filmes', on_click=buscar, use_container_width=True)
    st.subheader('Filtro por director')
    directores = opciones('director')
    if directores:
        st.selectbox('Seleccionar director', directores, key='director_seleccionado')
        st.button('Filtrar director', on_click=filtrar, use_container_width=True)
    else:
        st.info('No hay directores disponibles.')
    st.divider()
    st.subheader('Nuevo filme')
    with st.form('nuevo_filme', clear_on_submit=False):
        nombre = st.text_input('Nombre del filme')
        compania = st.selectbox('Compañía', opciones('company') or ['Sin compañía'])
        director = st.selectbox('Director', directores or ['Sin director'])
        genero = st.selectbox('Género', opciones('genre') or ['Sin género'])
        guardar = st.form_submit_button('Crear nuevo filme', use_container_width=True)
    if guardar:
        if not nombre.strip():
            st.warning('El nombre del filme es obligatorio.')
        else:
            nuevo = dict(name=nombre.strip(), genre=genero, director=director, company=compania)
            try:
                conectar().collection(COLECCION).document(id_documento(nuevo)).create(nuevo)
            except AlreadyExists:
                st.warning('Ya existe un filme con esos datos.')
            except Exception:
                st.error('No se pudo registrar el filme. Revisa los permisos de Firestore.')
            else:
                cargar_datos.clear()
                st.session_state.guardado = True
                st.rerun()
    if st.button('Actualizar datos'):
        cargar_datos.clear()
        st.rerun()

c1, c2, c3, c4 = st.columns(4)
c1.metric('Filmes', len(datos))
c2.metric('Directores', datos.director.nunique())
c3.metric('Géneros', datos.genre.nunique())
c4.metric('Compañías', datos.company.nunique())

vista = st.session_state.vista
consulta = st.session_state.consulta
if vista == 'titulo':
    st.header('Resultados por título')
    if consulta:
        resultado = buscar_titulo(datos, consulta)
        st.caption(f'Coincidencias que contienen: {consulta}')
    else:
        resultado = datos.iloc[0:0]
        st.info('Escribe un título para realizar la búsqueda.')
elif vista == 'director':
    st.header(f'Filmes de {consulta}')
    resultado = filtrar_director(datos, consulta)
elif st.session_state.ver_todos:
    st.header('Todos los filmes')
    resultado = datos
else:
    resultado = None
    st.info('Activa el catálogo o realiza una búsqueda desde la barra lateral.')

if resultado is not None:
    st.write(f'Total de filmes encontrados: **{len(resultado)}**')
    if resultado.empty:
        st.info('No se encontraron registros.')
    else:
        st.dataframe(resultado.sort_values('name', key=lambda s: s.str.casefold()),
                     hide_index=True, use_container_width=True,
                     column_config={'name':'Título', 'genre':'Género',
                                    'director':'Director', 'company':'Compañía'})
if not datos.empty:
    st.subheader('Distribución del catálogo por género')
    st.bar_chart(datos.genre.value_counts().rename('Filmes'))
else:
    st.warning('Colección vacía. Ejecuta la migración desde el cuaderno.')
st.caption('Proyecto académico. Para un servicio público permanente, restringe las operaciones de escritura con autenticación y controles de acceso.')
