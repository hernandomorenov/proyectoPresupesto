import mysql.connector
from config import Config
import jwt
import datetime
from functools import wraps
from flask import request, jsonify

class Database:
    def __init__(self):
        self.config = Config()
    
    def get_connection(self):
        try:
            connection = mysql.connector.connect(
                host=self.config.MYSQL_HOST,
                user=self.config.MYSQL_USER,
                password=self.config.MYSQL_PASSWORD,
                database=self.config.MYSQL_DB,
                port=self.config.MYSQL_PORT
            )
            return connection
        except mysql.connector.Error as e:
            print(f"❌ Error de conexión MySQL: {e}")
            return None

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        
        if not token:
            return jsonify({'error': 'Token de autenticación requerido'}), 401
        
        try:
            if token.startswith('Bearer '):
                token = token[7:]
            
            data = jwt.decode(token, Config().JWT_SECRET, algorithms=['HS256'])
            current_user_id = data['user_id']
        except Exception as e:
            return jsonify({'error': f'Token inválido: {str(e)}'}), 401
        
        return f(current_user_id, *args, **kwargs)
    
    return decorated