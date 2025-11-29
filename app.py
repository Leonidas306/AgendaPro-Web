from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify 
import sqlite3
import os
import json # Agrega 

app = Flask(__name__)
app.secret_key = 'clave_secreta_super_segura' # Necesario para sesiones (login)
DB_NAME = "agendapro.db"

# --- Función para conectar a BD ---
def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row # Permite acceder a columnas por nombre
    return conn

# --- RUTAS ---

# 1. Ruta Principal (Si no está logueado -> Login, si sí -> Agenda)
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('agenda'))
    return redirect(url_for('login'))

# 2. Login (Sprint 1)
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        usuario = request.form['usuario']
        password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM PROFESIONAL WHERE NombreUsuario = ?', (usuario,)).fetchone()
        conn.close()

        # NOTA: En producción usa hash (bcrypt), aquí simplificado para el ejemplo
        if user and user['ContrasenaHash'] == password: 
            session['user_id'] = user['ProfesionalID']
            session['nombre'] = user['NombreCompleto']
            return redirect(url_for('agenda'))
        else:
            flash('Usuario o contraseña incorrectos')
            
    return render_template('auth/login.html')

# 3. Agenda / Calendario (Sprint 1 - Dashboard)
@app.route('/agenda')
def agenda():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    
    # Obtenemos las citas del profesional logueado
    # Hacemos un JOIN para saber el nombre del cliente y del servicio
    query = '''
        SELECT c.CitaID, c.Fecha, c.HoraInicio, c.HoraFin, c.Estado, 
               cli.Nombre as Cliente, s.NombreServicio
        FROM CITA c
        JOIN CLIENTE cli ON c.ClienteID = cli.ClienteID
        JOIN SERVICIO s ON c.ServicioID = s.ServicioID
        WHERE c.ProfesionalID = ? AND c.Estado != 'Cancelada'
    '''
    citas_db = conn.execute(query, (session['user_id'],)).fetchall()
    conn.close()

    # Convertimos los datos al formato que le gusta a FullCalendar
    eventos = []
    # Definimos un diccionario de colores según el estado
    colores_estado = {
        'Pendiente': '#f39c12',   # 🟡 Naranja (Atención)
        'Confirmada': '#3498db',  # 🔵 Azul (Estándar)
        'Completada': '#27ae60',  # 🟢 Verde (Éxito)
        'Cancelada': '#c0392b'    # 🔴 Rojo (Alerta)
    }
    for cita in citas_db:
        # Buscamos el estado en el diccionario, si no existe, usamos azul por defecto
        color_evento = colores_estado.get(cita['Estado'], '#3498db')
        eventos.append({
            'id': cita['CitaID'],  # <--- AGREGAR ESTA LÍNEA (El ID es vital)
            'title': f"{cita['Cliente']} - {cita['NombreServicio']}",
            'start': f"{cita['Fecha']}T{cita['HoraInicio']}",
            'end': f"{cita['Fecha']}T{cita['HoraFin']}",
            'color': color_evento  # <--- ¡AQUÍ ESTÁ EL TRUCO!
        })

    # Enviamos los eventos a la página HTML
    return render_template('agenda/calendario.html', 
                           nombre=session['nombre'], 
                           eventos=eventos)

# 4. Cerrar Sesión
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# --- MÓDULO DE CLIENTES (SPRINT 2) ---

# 4. Listado de Clientes
@app.route('/clientes')
def clientes_lista():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    # Seleccionamos todos los clientes ordenados por nombre
    clientes = conn.execute('SELECT * FROM CLIENTE ORDER BY Nombre').fetchall()
    conn.close()
    
    return render_template('clientes/lista.html', clientes=clientes)

# 5. Nuevo Cliente
@app.route('/clientes/nuevo', methods=('GET', 'POST'))
def clientes_nuevo():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        nombre = request.form['nombre']
        telefono = request.form['telefono']
        email = request.form['email']
        notas = request.form['notas']
        
        if not nombre or not telefono:
            flash('El nombre y teléfono son obligatorios.')
        else:
            conn = get_db_connection()
            try:
                conn.execute('INSERT INTO CLIENTE (Nombre, Telefono, Email, Notas) VALUES (?, ?, ?, ?)',
                             (nombre, telefono, email, notas))
                conn.commit()
                flash('Cliente registrado exitosamente.')
                return redirect(url_for('clientes_lista'))
            except sqlite3.IntegrityError:
                flash('Error: Ese correo electrónico ya está registrado.')
            finally:
                conn.close()
    
    return render_template('clientes/nuevo.html')
# --- MÓDULO DE SERVICIOS (HU6 - Adelantada) ---

# 6. Listado de Servicios
@app.route('/servicios')
def servicios_lista():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    servicios = conn.execute('SELECT * FROM SERVICIO ORDER BY NombreServicio').fetchall()
    conn.close()
    
    return render_template('servicios/lista.html', servicios=servicios)

# 7. Nuevo Servicio
@app.route('/servicios/nuevo', methods=('GET', 'POST'))
def servicios_nuevo():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        nombre = request.form['nombre']
        duracion = request.form['duracion']
        precio = request.form['precio']
        descripcion = request.form['descripcion']
        
        if not nombre or not duracion or not precio:
            flash('Nombre, Duración y Precio son obligatorios.')
        else:
            conn = get_db_connection()
            try:
                conn.execute('''
                    INSERT INTO SERVICIO (NombreServicio, Descripcion, DuracionMinutos, Precio)
                    VALUES (?, ?, ?, ?)
                ''', (nombre, descripcion, duracion, precio))
                conn.commit()
                flash('Servicio creado exitosamente.')
                return redirect(url_for('servicios_lista'))
            except sqlite3.IntegrityError:
                flash('Error: Ya existe un servicio con ese nombre.')
            finally:
                conn.close()
    
    return render_template('servicios/nuevo.html')

# --- MÓDULO DE CITAS (HU2 - Final) ---

@app.route('/citas/nueva', methods=('GET', 'POST'))
def citas_nueva():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()

    if request.method == 'POST':
        # 1. Recibimos los datos del formulario
        fecha = request.form['fecha']
        hora_inicio = request.form['hora_inicio']
        hora_fin = request.form['hora_fin']
        cliente_id = request.form['cliente_id']
        servicio_id = request.form['servicio_id']
        
        # 2. Validaciones básicas
        if not fecha or not hora_inicio or not cliente_id or not servicio_id:
            flash('Por favor completa todos los campos obligatorios.')
        else:
            try:
                # 3. Guardamos la cita (Estado inicial: 'Pendiente')
                conn.execute('''
                    INSERT INTO CITA (Fecha, HoraInicio, HoraFin, Estado, ClienteID, ProfesionalID, ServicioID)
                    VALUES (?, ?, ?, 'Pendiente', ?, ?, ?)
                ''', (fecha, hora_inicio, hora_fin, cliente_id, session['user_id'], servicio_id))
                conn.commit()
                flash('¡Cita agendada correctamente!')
                return redirect(url_for('agenda')) # Al terminar, volvemos al calendario
            except Exception as e:
                flash(f'Error al guardar: {str(e)}')
            finally:
                conn.close()

    # GET: Preparamos los datos para los menús desplegables
    clientes = conn.execute('SELECT * FROM CLIENTE ORDER BY Nombre').fetchall()
    servicios = conn.execute('SELECT * FROM SERVICIO ORDER BY NombreServicio').fetchall()
    conn.close()
    
    return render_template('citas/nueva.html', clientes=clientes, servicios=servicios)

# --- MÓDULO DE EDICIÓN DE CITAS (HU5) ---

@app.route('/citas/editar/<int:id>', methods=('GET', 'POST'))
def citas_editar(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    
    # 1. Buscar la cita actual
    cita = conn.execute('SELECT * FROM CITA WHERE CitaID = ?', (id,)).fetchone()

    if request.method == 'POST':
        accion = request.form.get('accion') # Guardar o Eliminar

        if accion == 'eliminar':
            conn.execute('DELETE FROM CITA WHERE CitaID = ?', (id,))
            conn.commit()
            flash('Cita eliminada correctamente.')
            return redirect(url_for('agenda'))
        
        else:
            # Actualizar datos
            fecha = request.form['fecha']
            hora_inicio = request.form['hora_inicio']
            hora_fin = request.form['hora_fin']
            estado = request.form['estado']
            
            conn.execute('''
                UPDATE CITA 
                SET Fecha = ?, HoraInicio = ?, HoraFin = ?, Estado = ?
                WHERE CitaID = ?
            ''', (fecha, hora_inicio, hora_fin, estado, id))
            conn.commit()
            flash('Cita actualizada.')
            return redirect(url_for('agenda'))
            
    conn.close()
    return render_template('citas/editar.html', cita=cita)

# --- MÓDULO DE INFORMES (Historial y Seguimiento) ---

@app.route('/informes')
def informes_lista():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    # Traemos todos los clientes para que selecciones a cuál revisar
    clientes = conn.execute('SELECT * FROM CLIENTE ORDER BY Nombre').fetchall()
    conn.close()
    
    return render_template('informes/lista.html', clientes=clientes)

@app.route('/informes/cliente/<int:cliente_id>')
def informes_historial(cliente_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    
    # 1. Buscamos quién es el cliente
    cliente = conn.execute('SELECT * FROM CLIENTE WHERE ClienteID = ?', (cliente_id,)).fetchone()
    
    # 2. Buscamos TODAS sus citas (pasadas y futuras), uniendo con la tabla de Servicios
    query = '''
        SELECT c.CitaID, c.Fecha, c.HoraInicio, c.Estado, s.NombreServicio, s.Precio
        FROM CITA c
        JOIN SERVICIO s ON c.ServicioID = s.ServicioID
        WHERE c.ClienteID = ?
        ORDER BY c.Fecha DESC
    '''
    citas = conn.execute(query, (cliente_id,)).fetchall()
    conn.close()
    
    return render_template('informes/historial.html', cliente=cliente, citas=citas)


if __name__ == '__main__':
    # Ejecutar primero el setup de la DB si no existe
    if not os.path.exists(DB_NAME):
        import setup_db
        setup_db.create_database()
        
    app.run(debug=True)