import pandas as pd
import sqlite3
import re

# Leer el archivo Excel
file_path = 'asistencia.xlsx'
df = pd.read_excel(file_path, header=0)  # Salta la primera fila vacía

# Limpiar el nombre de las columnas
df.columns = df.columns.str.strip()

# Filtrar solo las filas que tienen datos útiles (evitar filas de resumen o notas)
# Suponemos que las filas útiles tienen un valor numérico en la columna 'No'
# df = df[pd.to_numeric(df['No'], errors='coerce').notnull()]

# Renombrar columnas para evitar espacios y acentos (opcional, pero recomendado para BD)
column_renames = {
    'No': 'id_registro',
    'SUPERVISOR': 'supervisor',
    'PERIODO': 'periodo',
    'CLIENTE SERVICIO': 'cliente_servicio',
    'ECONOMICO': 'economico',
    'PLACA': 'placa',
    'NOMBRE COMPLETO': 'nombre_completo',
    'RUTA': 'ruta',
    'SERVICIO\nEXTRA': 'servicio_extra',
    'LUNES': 'lunes',
    'MARTES': 'martes',
    'MIÉRCOLES': 'miercoles',
    'JUEVES': 'jueves',
    'VIERNES': 'viernes',
    'SÁBADO': 'sabado',
    'DOMINGO': 'domingo',
    'OBSERVACIONES': 'observaciones'
}

df = df.rename(columns=column_renames)

# Seleccionar solo las columnas renombradas (evitar columnas extra como 'Unnamed')
df = df[list(column_renames.values())]

# Conectar a la base de datos SQLite (se crea si no existe)
conn = sqlite3.connect('epilog.db')
cursor = conn.cursor()

# Crear la tabla
cursor.execute('''
CREATE TABLE IF NOT EXISTS asistencia (
    id_registro TEXT,
    supervisor TEXT,
    periodo TEXT,
    cliente_servicio TEXT,
    economico TEXT,
    placa TEXT,
    nombre_completo TEXT,
    ruta TEXT,
    servicio_extra TEXT,
    lunes TEXT,
    martes TEXT,
    miercoles TEXT,
    jueves TEXT,
    viernes TEXT,
    sabado TEXT,
    domingo TEXT,
    observaciones TEXT
)
''')

# Insertar los datos
df.to_sql('asistencia', conn, if_exists='replace', index=False)

# Cerrar conexión
conn.close()

print("✅ Datos cargados exitosamente en la base de datos 'asistencia.db'")
