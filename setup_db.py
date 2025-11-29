import sqlite3
import os

# Nombre del archivo de base de datos
DB_NAME = "agendapro.db"

def create_database():
    # Asegurar que la carpeta database exista
    
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Habilitar soporte para llaves foráneas en SQLite
    cursor.execute("PRAGMA foreign_keys = ON;")

    # 1. Tabla PROFESIONAL
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS PROFESIONAL (
        ProfesionalID INTEGER PRIMARY KEY AUTOINCREMENT,
        NombreUsuario VARCHAR(50) NOT NULL UNIQUE,
        ContrasenaHash VARCHAR(255) NOT NULL,
        NombreCompleto VARCHAR(100) NOT NULL,
        Email VARCHAR(100) UNIQUE,
        Rol VARCHAR(20) NOT NULL
    );
    ''')

    # 2. Tabla CLIENTE
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS CLIENTE (
        ClienteID INTEGER PRIMARY KEY AUTOINCREMENT,
        Nombre VARCHAR(100) NOT NULL,
        Telefono VARCHAR(15) NOT NULL,
        Email VARCHAR(100) UNIQUE,
        Notas TEXT
    );
    ''')

    # 3. Tabla SERVICIO
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS SERVICIO (
        ServicioID INTEGER PRIMARY KEY AUTOINCREMENT,
        NombreServicio VARCHAR(100) NOT NULL UNIQUE,
        Descripcion TEXT,
        DuracionMinutos INTEGER NOT NULL,
        Precio DECIMAL(10, 2)
    );
    ''')

    # 4. Tabla CITA (Con validación de Estado)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS CITA (
        CitaID INTEGER PRIMARY KEY AUTOINCREMENT,
        Fecha DATE NOT NULL,
        HoraInicio TIME NOT NULL,
        HoraFin TIME,
        Estado VARCHAR(20) NOT NULL CHECK (Estado IN ('Pendiente', 'Confirmada', 'Cancelada', 'Completada')),
        ClienteID INTEGER NOT NULL,
        ProfesionalID INTEGER NOT NULL,
        ServicioID INTEGER NOT NULL,
        FOREIGN KEY (ClienteID) REFERENCES CLIENTE(ClienteID) ON DELETE RESTRICT ON UPDATE CASCADE,
        FOREIGN KEY (ProfesionalID) REFERENCES PROFESIONAL(ProfesionalID) ON DELETE RESTRICT ON UPDATE CASCADE,
        FOREIGN KEY (ServicioID) REFERENCES SERVICIO(ServicioID) ON DELETE RESTRICT ON UPDATE CASCADE
    );
    ''')

    # Insertar usuario admin por defecto (Como en tu script original)
    try:
        cursor.execute('''
        INSERT INTO PROFESIONAL (NombreUsuario, ContrasenaHash, NombreCompleto, Email, Rol)
        VALUES ('admin', '123456', 'Juan Leonardo Rivera', 'juan.rivera@agendapro.com', 'Administrador')
        ''')
        print("Usuario admin creado exitosamente.")
    except sqlite3.IntegrityError:
        print("El usuario admin ya existe.")

    conn.commit()
    conn.close()
    print("Base de datos inicializada correctamente.")

if __name__ == "__main__":
    create_database()