import os
import pymysql
from dotenv import load_dotenv

load_dotenv()

try:
    conexion = pymysql.connect(
        host=os.getenv('TIDB_HOST'),
        port=int(os.getenv('TIDB_PORT')),
        user=os.getenv('TIDB_USER'),
        password=os.getenv('TIDB_PASSWORD'),
        database=os.getenv('TIDB_DB_NAME'),
        ssl={
            'ca': os.getenv('CA_PATH'),
        },
        ssl_verify_cert=True,
        ssl_verify_identity=True,
        connect_timeout=15
    )

    print("¡Conexión exitosa con TiDB Cloud!")

    with conexion.cursor() as cursor:
        cursor.execute("SELECT VERSION()")
        resultado = cursor.fetchone()
        print("Versión de TiDB:", resultado[0])

    conexion.close()

except Exception as error:
    print("No se pudo establecer la conexión.")
    print("Tipo de error:", type(error).__name__)
    print("Detalle:", error)