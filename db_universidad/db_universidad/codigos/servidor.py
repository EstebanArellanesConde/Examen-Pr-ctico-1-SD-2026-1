import socket
import json
import psycopg2

HOST = '0.0.0.0' #IP y Puerto temporal, modificar a los establecidos (192.168.5.20 y 192.168.5.11)
PORT = 5000

def procesar_crud(peticion, cur, conn):
    accion = peticion.get('accion')
    
    try:
        # READ: Consultar un estudiante
        if accion == 'READ':
            snum = peticion.get('snum')
            cur.execute("SELECT snum, dni, nombre, apellido_paterno, apellido_materno, clase FROM Estudiantes WHERE snum = %s", (snum,))
            estudiante = cur.fetchone()
            if estudiante:
                return {"status": "success", "data": estudiante}
            return {"status": "error", "message": "Estudiante no encontrado."}

        # CREATE: Insertar un estudiante nuevo
        elif accion == 'CREATE':
            datos = peticion.get('datos')
            cur.execute("""
                INSERT INTO Estudiantes (snum, dni, nombre, apellido_paterno, apellido_materno, clase) 
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (datos['snum'], datos['dni'], datos['nombre'], datos['apellido_paterno'], datos['apellido_materno'], datos['clase']))
            conn.commit()
            return {"status": "success", "message": "Estudiante creado exitosamente."}

        # UPDATE: Actualizar la clase (semestre) de un estudiante
        elif accion == 'UPDATE':
            snum = peticion.get('snum')
            nueva_clase = peticion.get('nueva_clase')
            cur.execute("UPDATE Estudiantes SET clase = %s WHERE snum = %s", (nueva_clase, snum))
            if cur.rowcount > 0:
                conn.commit()
                return {"status": "success", "message": f"Clase actualizada a {nueva_clase}."}
            return {"status": "error", "message": "No se encontró al estudiante para actualizar."}

        # DELETE: Eliminar un estudiante (Gracias al ON DELETE CASCADE, borrará también sus teléfonos y direcciones)
        elif accion == 'DELETE':
            snum = peticion.get('snum')
            cur.execute("DELETE FROM Estudiantes WHERE snum = %s", (snum,))
            if cur.rowcount > 0:
                conn.commit()
                return {"status": "success", "message": "Estudiante eliminado de la base de datos."}
            return {"status": "error", "message": "Estudiante no encontrado."}

        else:
            return {"status": "error", "message": "Acción CRUD no reconocida."}

    except psycopg2.IntegrityError as e:
        conn.rollback()
        return {"status": "error", "message": "Error de integridad (ej. DNI duplicado o llave foránea)."}
    except Exception as e:
        conn.rollback()
        return {"status": "error", "message": str(e)}

def iniciar_servidor():
    try:
        conn = psycopg2.connect(dbname="universidad")
        cur = conn.cursor()
        print("[DB] Conexión a PostgreSQL BCNF/4NF exitosa.")
    except Exception as e:
        print(f"[ERROR] No se pudo conectar a la base de datos: {e}")
        return

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind((HOST, PORT))
        server_socket.listen()
        print(f"[RELOJ] Servidor TCP escuchando en el puerto {PORT}...")

        while True:
            conexion_cliente, direccion = server_socket.accept()
            with conexion_cliente:
                print(f"[RED] Conexión entrante desde: {direccion}")
                datos_recibidos = conexion_cliente.recv(4096).decode('utf-8')
                
                if datos_recibidos:
                    try:
                        peticion = json.loads(datos_recibidos)
                        respuesta = procesar_crud(peticion, cur, conn)
                    except json.JSONDecodeError:
                        respuesta = {"status": "error", "message": "Petición malformada."}
                    
                    conexion_cliente.sendall(json.dumps(respuesta).encode('utf-8'))

iniciar_servidor()
