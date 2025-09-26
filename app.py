from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import jwt
import datetime
import mysql.connector
from config import Config
from functools import wraps
import traceback

app = Flask(__name__)
CORS(app)

config = Config()

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        
        if not token:
            return jsonify({'error': 'Token de autenticación requerido'}), 401
        
        try:
            if token.startswith('Bearer '):
                token = token[7:]
            
            data = jwt.decode(token, config.JWT_SECRET, algorithms=['HS256'])
            current_user_id = data['user_id']
        except Exception as e:
            return jsonify({'error': f'Token inválido: {str(e)}'}), 401
        
        return f(current_user_id, *args, **kwargs)
    
    return decorated

def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host=config.MYSQL_HOST,
            user=config.MYSQL_USER,
            password=config.MYSQL_PASSWORD,
            database=config.MYSQL_DB,
            port=config.MYSQL_PORT
        )
        return connection
    except mysql.connector.Error as e:
        print(f"❌ Error de conexión MySQL: {e}")
        return None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/health')
def health_check():
    try:
        conn = get_db_connection()
        if conn and conn.is_connected():
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.close()
            conn.close()
            return jsonify({'status': 'healthy', 'database': 'connected'})
        return jsonify({'status': 'unhealthy', 'database': 'disconnected'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== AUTENTICACIÓN ====================
@app.route('/api/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        email = data.get('email', '').strip()
        password = data.get('password', '').strip()
        
        if not email or not password:
            return jsonify({'error': 'Email y contraseña requeridos'}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Error de conexión a la base de datos'}), 500
            
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, nombre, email, clave FROM usuarios WHERE email = %s AND activo = 1", (email,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if user and password == user['clave']:
            token = jwt.encode({
                'user_id': user['id'],
                'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
            }, config.JWT_SECRET, algorithm='HS256')
            
            return jsonify({
                'success': True,
                'token': token,
                'user': {
                    'id': user['id'],
                    'nombre': user['nombre'],
                    'email': user['email']
                }
            })
        
        return jsonify({'error': 'Credenciales inválidas'}), 401
        
    except Exception as e:
        return jsonify({'error': f'Error interno: {str(e)}'}), 500

@app.route('/api/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        nombre = data.get('nombre', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '').strip()
        
        if not all([nombre, email, password]):
            return jsonify({'error': 'Todos los campos son requeridos'}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Error de conexión a la base de datos'}), 500
            
        cursor = conn.cursor()
        
        try:
            cursor.execute("SELECT id FROM usuarios WHERE email = %s", (email,))
            if cursor.fetchone():
                return jsonify({'error': 'El email ya está registrado'}), 400
            
            cursor.execute(
                "INSERT INTO usuarios (nombre, email, clave, rol_id) VALUES (%s, %s, %s, 2)",
                (nombre, email, password)
            )
            conn.commit()
            user_id = cursor.lastrowid
            
            cursor.close()
            conn.close()
            
            return jsonify({'success': True, 'message': 'Usuario registrado correctamente'})
            
        except mysql.connector.IntegrityError:
            return jsonify({'error': 'El email ya está registrado'}), 400
            
    except Exception as e:
        return jsonify({'error': f'Error interno: {str(e)}'}), 500

# ==================== INGRESOS ====================
@app.route('/api/ingresos', methods=['POST'])
@token_required
def set_ingresos(current_user_id):
    try:
        data = request.get_json()
        salario_mensual = data.get('salario_mensual')
        
        if salario_mensual is None or salario_mensual < 0:
            return jsonify({'error': 'El salario mensual debe ser un número positivo'}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Error de conexión a la base de datos'}), 500
            
        cursor = conn.cursor()
        
        # Verificar si ya existe un registro de ingresos para este usuario
        cursor.execute("SELECT id FROM ingresos WHERE usuario_id = %s", (current_user_id,))
        existing = cursor.fetchone()
        
        if existing:
            cursor.execute(
                "UPDATE ingresos SET monto = %s, fecha_actualizacion = NOW() WHERE usuario_id = %s",
                (salario_mensual, current_user_id)
            )
        else:
            cursor.execute(
                "INSERT INTO ingresos (usuario_id, concepto, monto, categoria_id, fecha) VALUES (%s, %s, %s, %s, %s)",
                (current_user_id, 'Salario mensual', salario_mensual, 1, datetime.date.today())
            )
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Salario actualizado correctamente'})
        
    except Exception as e:
        return jsonify({'error': f'Error interno: {str(e)}'}), 500

@app.route('/api/ingresos', methods=['GET'])
@token_required
def get_ingresos(current_user_id):
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Error de conexión a la base de datos'}), 500
            
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT monto FROM ingresos WHERE usuario_id = %s ORDER BY fecha_actualizacion DESC LIMIT 1", (current_user_id,))
        ingreso = cursor.fetchone()
        cursor.close()
        conn.close()
        
        salario_mensual = float(ingreso['monto']) if ingreso else 0.0
        return jsonify({'salario_mensual': salario_mensual})
        
    except Exception as e:
        return jsonify({'error': f'Error interno: {str(e)}'}), 500

# ==================== GASTOS ====================
@app.route('/api/gastos', methods=['GET'])
@token_required
def get_gastos(current_user_id):
    try:
        month = request.args.get('month', '')
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Error de conexión a la base de datos'}), 500
            
        cursor = conn.cursor(dictionary=True)
        
        if month:
            query = """
                SELECT g.*, cg.nombre as categoria, cg.color 
                FROM gastos g 
                LEFT JOIN categorias_gastos cg ON g.categoria_id = cg.id 
                WHERE g.usuario_id = %s AND DATE_FORMAT(g.fecha, '%%Y-%%m') = %s
                ORDER BY g.fecha DESC
            """
            cursor.execute(query, (current_user_id, month))
        else:
            query = """
                SELECT g.*, cg.nombre as categoria, cg.color 
                FROM gastos g 
                LEFT JOIN categorias_gastos cg ON g.categoria_id = cg.id 
                WHERE g.usuario_id = %s 
                ORDER BY g.fecha DESC
            """
            cursor.execute(query, (current_user_id,))
        
        expenses = cursor.fetchall()
        cursor.close()
        conn.close()
        
        for expense in expenses:
            if 'monto' in expense and expense['monto'] is not None:
                expense['monto'] = float(expense['monto'])
        
        return jsonify(expenses)
        
    except Exception as e:
        print(f"Error obteniendo gastos: {traceback.format_exc()}")
        return jsonify({'error': f'Error interno: {str(e)}'}), 500

@app.route('/api/gastos', methods=['POST'])
@token_required
def add_gasto(current_user_id):
    try:
        data = request.get_json()
        concepto = data.get('concepto', '').strip()
        monto = data.get('monto')
        categoria_id = data.get('categoria_id')
        fecha = data.get('fecha', '')
        
        print(f"📝 Intentando agregar gasto: {concepto}, {monto}, {categoria_id}, {fecha}")
        
        if not all([concepto, monto is not None, categoria_id, fecha]):
            return jsonify({'error': 'Concepto, monto, categoría y fecha son requeridos'}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Error de conexión a la base de datos'}), 500
            
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO gastos (usuario_id, concepto, monto, categoria_id, fecha, descripcion, esencial)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            current_user_id, 
            concepto, 
            float(monto), 
            int(categoria_id), 
            fecha,
            data.get('descripcion', ''), 
            data.get('esencial', True)
        ))
        
        conn.commit()
        expense_id = cursor.lastrowid
        cursor.close()
        conn.close()
        
        print(f"✅ Gasto agregado exitosamente. ID: {expense_id}")
        return jsonify({'success': True, 'id': expense_id})
        
    except Exception as e:
        print(f"❌ Error agregando gasto: {traceback.format_exc()}")
        return jsonify({'error': f'Error interno: {str(e)}'}), 500

@app.route('/api/gastos/<int:expense_id>', methods=['DELETE'])
@token_required
def delete_gasto(current_user_id, expense_id):
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Error de conexión a la base de datos'}), 500
            
        cursor = conn.cursor()
        cursor.execute("DELETE FROM gastos WHERE id = %s AND usuario_id = %s", (expense_id, current_user_id))
        conn.commit()
        success = cursor.rowcount > 0
        cursor.close()
        conn.close()
        
        return jsonify({'success': success})
        
    except Exception as e:
        return jsonify({'error': f'Error interno: {str(e)}'}), 500

# ==================== RESUMEN ====================
@app.route('/api/resumen', methods=['GET'])
@token_required
def get_resumen(current_user_id):
    try:
        month = request.args.get('month', '')
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Error de conexión a la base de datos'}), 500
            
        cursor = conn.cursor(dictionary=True)
        
        # Obtener ingresos
        cursor.execute("SELECT monto FROM ingresos WHERE usuario_id = %s LIMIT 1", (current_user_id,))
        ingreso = cursor.fetchone()
        salario_mensual = float(ingreso['monto']) if ingreso and ingreso['monto'] else 0.0
        
        # Obtener gastos totales
        if month:
            cursor.execute("SELECT SUM(monto) as total FROM gastos WHERE usuario_id = %s AND DATE_FORMAT(fecha, '%%Y-%%m') = %s", (current_user_id, month))
        else:
            cursor.execute("SELECT SUM(monto) as total FROM gastos WHERE usuario_id = %s", (current_user_id,))
        
        total_result = cursor.fetchone()
        total_gastos = float(total_result['total']) if total_result and total_result['total'] else 0.0
        
        # Obtener gastos por categoría
        if month:
            cursor.execute("""
                SELECT cg.nombre, cg.color, SUM(g.monto) as total 
                FROM gastos g 
                LEFT JOIN categorias_gastos cg ON g.categoria_id = cg.id 
                WHERE g.usuario_id = %s AND DATE_FORMAT(g.fecha, '%%Y-%%m') = %s
                GROUP BY cg.id, cg.nombre, cg.color
            """, (current_user_id, month))
        else:
            cursor.execute("""
                SELECT cg.nombre, cg.color, SUM(g.monto) as total 
                FROM gastos g 
                LEFT JOIN categorias_gastos cg ON g.categoria_id = cg.id 
                WHERE g.usuario_id = %s
                GROUP BY cg.id, cg.nombre, cg.color
            """, (current_user_id,))
        
        gastos_por_categoria = cursor.fetchall()
        cursor.close()
        conn.close()
        
        # Convertir decimal a float
        for item in gastos_por_categoria:
            if item['total']:
                item['total'] = float(item['total'])
        
        balance = salario_mensual - total_gastos
        porcentaje_utilizado = (total_gastos / salario_mensual * 100) if salario_mensual > 0 else 0
        
        print(f"📊 Resumen para usuario {current_user_id}: Salario=${salario_mensual}, Gastos=${total_gastos}, Balance=${balance}")
        
        return jsonify({
            'salario_mensual': salario_mensual,
            'total_gastos': total_gastos,
            'balance': balance,
            'porcentaje_utilizado': porcentaje_utilizado,
            'gastos_por_categoria': gastos_por_categoria
        })
        
    except Exception as e:
        print(f"❌ Error obteniendo resumen: {traceback.format_exc()}")
        return jsonify({'error': f'Error interno del servidor: {str(e)}'}), 500


@app.route('/api/categorias-gastos', methods=['GET'])
@token_required
def get_categorias(current_user_id):
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Error de conexión a la base de datos'}), 500
            
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM categorias_gastos ORDER BY nombre")
        categories = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return jsonify(categories)
        
    except Exception as e:
        return jsonify({'error': f'Error interno: {str(e)}'}), 500

if __name__ == '__main__':
    print("🚀 Iniciando servidor Flask...")
    print(f"📊 Conectando a MySQL: {config.MYSQL_HOST}:{config.MYSQL_PORT}")
    print(f"🔗 Base de datos: {config.MYSQL_DB}")
    
    conn = get_db_connection()
    if conn and conn.is_connected():
        print("✅ Conexión a MySQL establecida correctamente")
        conn.close()
    else:
        print("❌ No se pudo conectar a MySQL")
    
    app.run(debug=config.DEBUG, host='0.0.0.0', port=5000)