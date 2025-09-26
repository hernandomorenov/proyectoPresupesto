import mysql.connector
from config import Config

def init_database():
    try:
        config = Config()
        
        connection = mysql.connector.connect(
            host=config.MYSQL_HOST,
            user=config.MYSQL_USER,
            password=config.MYSQL_PASSWORD,
            port=config.MYSQL_PORT
        )
        
        cursor = connection.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {config.MYSQL_DB}")
        cursor.execute(f"USE {config.MYSQL_DB}")
        
        print("✅ Base de datos verificada/creada")
        
        tables_sql = [
            """
            CREATE TABLE IF NOT EXISTS roles (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nombre VARCHAR(50) NOT NULL UNIQUE,
                descripcion VARCHAR(255),
                fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nombre VARCHAR(100) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                clave VARCHAR(255) NOT NULL,
                rol_id INT NOT NULL DEFAULT 2,
                activo BOOLEAN DEFAULT TRUE,
                fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS categorias_ingresos (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nombre VARCHAR(50) NOT NULL UNIQUE,
                descripcion VARCHAR(255),
                color VARCHAR(7) DEFAULT '#4361ee',
                icono VARCHAR(50) DEFAULT '💰'
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS categorias_gastos (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nombre VARCHAR(50) NOT NULL UNIQUE,
                descripcion VARCHAR(255),
                color VARCHAR(7) DEFAULT '#f72585',
                icono VARCHAR(50) DEFAULT '💸'
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS ingresos (
                id INT AUTO_INCREMENT PRIMARY KEY,
                usuario_id INT NOT NULL,
                concepto VARCHAR(100) NOT NULL,
                monto DECIMAL(12,2) NOT NULL CHECK (monto > 0),
                categoria_id INT,
                fecha DATE NOT NULL,
                descripcion TEXT,
                fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS gastos (
                id INT AUTO_INCREMENT PRIMARY KEY,
                usuario_id INT NOT NULL,
                concepto VARCHAR(100) NOT NULL,
                monto DECIMAL(12,2) NOT NULL CHECK (monto > 0),
                categoria_id INT,
                fecha DATE NOT NULL,
                descripcion TEXT,
                esencial BOOLEAN DEFAULT TRUE,
                fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        ]
        
        for sql in tables_sql:
            cursor.execute(sql)
        
        # Insertar datos por defecto
        categorias_gastos = [
            ('Alimentación', 'Gastos en comida y bebida', '#4361ee'),
            ('Transporte', 'Transporte público, gasolina, etc.', '#3a0ca3'),
            ('Vivienda', 'Renta, hipoteca, servicios', '#4cc9f0'),
            ('Entretenimiento', 'Cine, restaurantes, hobbies', '#f72585'),
            ('Salud', 'Medicinas, consultas médicas', '#7209b7'),
            ('Educación', 'Cursos, libros, material', '#560bad'),
            ('Otros', 'Otros gastos varios', '#480ca8')
        ]
        
        categorias_ingresos = [
            ('Salario', 'Ingresos por salario mensual', '#10b981'),
            ('Freelance', 'Trabajos independientes', '#059669'),
            ('Inversiones', 'Dividendos, intereses', '#047857'),
            ('Otros', 'Otros ingresos', '#065f46')
        ]
        
        for cat in categorias_gastos:
            cursor.execute("INSERT IGNORE INTO categorias_gastos (nombre, descripcion, color) VALUES (%s, %s, %s)", cat)
        
        for cat in categorias_ingresos:
            cursor.execute("INSERT IGNORE INTO categorias_ingresos (nombre, descripcion, color) VALUES (%s, %s, %s)", cat)
        
        cursor.execute("INSERT IGNORE INTO roles (id, nombre, descripcion) VALUES (2, 'usuario', 'Usuario estándar')")
        
        connection.commit()
        cursor.close()
        connection.close()
        
        print("✅ Tablas y datos iniciales creados correctamente")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    init_database()