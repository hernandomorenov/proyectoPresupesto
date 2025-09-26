import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '')
    MYSQL_DB = os.getenv('MYSQL_DB', 'presupuesto_db')
    MYSQL_PORT = int(os.getenv('MYSQL_PORT', 3306))
    JWT_SECRET = os.getenv('JWT_SECRET', 'clave_secreta_por_defecto')
    DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'