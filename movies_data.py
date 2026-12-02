"""Operaciones de datos utilizadas por el cuaderno y el dashboard."""
import hashlib
import json
import pandas as pd

CAMPOS = ['name', 'genre', 'director', 'company']
COLECCION = 'movies'


def preparar_datos(df):
    faltantes = set(CAMPOS) - set(df.columns)
    if faltantes:
        raise ValueError(f'Columnas faltantes: {sorted(faltantes)}')
    return df[CAMPOS].fillna('').astype(str).apply(lambda col: col.str.strip())


def id_documento(filme):
    # ID estable: repetir la migracion no agrega copias del mismo filme.
    valores = [str(filme[c]).strip().casefold() for c in CAMPOS]
    return hashlib.sha256(json.dumps(valores, ensure_ascii=False).encode()).hexdigest()


def migrar_csv(db, df):
    coleccion = db.collection(COLECCION)
    registros = preparar_datos(df).to_dict(orient='records')
    for inicio in range(0, len(registros), 400):
        lote = db.batch()
        for filme in registros[inicio:inicio + 400]:
            lote.set(coleccion.document(id_documento(filme)), filme)
        lote.commit()
    return len(registros)


def leer_filmes(db):
    registros = [doc.to_dict() for doc in db.collection(COLECCION).stream()]
    return preparar_datos(pd.DataFrame(registros, columns=CAMPOS))


def buscar_titulo(df, titulo):
    return df.loc[df['name'].str.contains(titulo.strip(), case=False,
                                         regex=False, na=False)].copy()


def filtrar_director(df, director):
    return df.loc[df['director'].eq(director)].copy()
