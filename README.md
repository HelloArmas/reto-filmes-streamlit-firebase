# Filmoteca

Reto de Data Science Senior | Tecnológico de Monterrey.

Dashboard de películas con Python, Streamlit y Firestore. Permite consultar el catálogo, buscar por título, filtrar por director y registrar nuevos filmes.

## Ejecutar

1. Abre `Reto_Filmes_Josue_Armas.ipynb` en Colab y carga `movies.csv`.
2. Crea una base de datos Firestore en un proyecto de prueba. Usa permisos de cliente restrictivos y una cuenta de servicio con los permisos necesarios.
3. Configura el secreto `FIREBASE_CREDENTIALS_JSON` en Colab y ejecuta la migración y las consultas.
4. Publica en Streamlit Cloud desde `main`, archivo `streamlit_app.py`, y configura el mismo secreto usando el TOML generado por la libreta.

No subas credenciales privadas. Para un uso público permanente, protege el formulario con autenticación y límites de escritura.
