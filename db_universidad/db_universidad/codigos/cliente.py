import socket
import json

# Para la demostración con 2 PCs, cambiar a '192.168.5.11' por la IP de la computadora servidor.
HOST_SERVIDOR = '127.0.0.1' 
PORT_SERVIDOR = 5000

def enviar_peticion(peticion):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as cliente_socket:
        try:
            cliente_socket.connect((HOST_SERVIDOR, PORT_SERVIDOR))
            cliente_socket.sendall(json.dumps(peticion).encode('utf-8'))
            respuesta_bytes = cliente_socket.recv(4096)
            return json.loads(respuesta_bytes.decode('utf-8'))
        except ConnectionRefusedError:
            print("\n[ERROR RED] No se pudo conectar. Verifica que el Servidor esté encendido y la IP sea correcta.")
            return None

def menu_principal():
    while True:
        print("\n" + "="*35)
        print(" SISTEMA CRUD UNIVERSIDAD - TCP ")
        print("="*35)
        print("1. [CREATE] Registrar nuevo estudiante")
        print("2. [READ]   Consultar estudiante")
        print("3. [UPDATE] Actualizar semestre/clase")
        print("4. [DELETE] Dar de baja estudiante")
        print("5. Salir del sistema")
        
        opcion = input("Elige una opción: ").strip()
        
        if opcion == '1':
            print("\n-- REGISTRAR ESTUDIANTE --")
            snum = input("SNum (Ej. S9999): ").strip().upper()
            dni = input("DNI: ").strip()
            nombre = input("Nombre: ").strip()
            ap = input("Apellido Paterno: ").strip()
            am = input("Apellido Materno: ").strip()
            clase = input("Clase/Semestre (Ej. 1er semestre): ").strip()
            
            peticion = {
                "accion": "CREATE",
                "datos": {"snum": snum, "dni": dni, "nombre": nombre, "apellido_paterno": ap, "apellido_materno": am, "clase": clase}
            }
            respuesta = enviar_peticion(peticion)
            
        elif opcion == '2':
            snum = input("\nIngrese SNum a consultar: ").strip().upper()
            peticion = {"accion": "READ", "snum": snum}
            respuesta = enviar_peticion(peticion)
            if respuesta and respuesta.get('status') == 'success':
                d = respuesta['data']
                print(f"\n[DATOS] {d[0]} | DNI: {d[1]} | Nombre: {d[2]} {d[3]} {d[4]} | Clase: {d[5]}")
                continue

        elif opcion == '3':
            snum = input("\nIngrese SNum a modificar: ").strip().upper()
            nueva_clase = input("Nuevo semestre/clase: ").strip()
            peticion = {"accion": "UPDATE", "snum": snum, "nueva_clase": nueva_clase}
            respuesta = enviar_peticion(peticion)

        elif opcion == '4':
            snum = input("\nIngrese SNum a ELIMINAR (Esta acción es irreversible): ").strip().upper()
            peticion = {"accion": "DELETE", "snum": snum}
            respuesta = enviar_peticion(peticion)

        elif opcion == '5':
            print("Cerrando cliente TCP...")
            break
        else:
            print("Opción inválida.")
            continue

        # Mostrar el resultado de la operación (CREATE, UPDATE, DELETE)
        if respuesta:
            if respuesta.get('status') == 'success':
                print(f"\n[ÉXITO] {respuesta.get('message')}")
            else:
                print(f"\n[FALLO DB] {respuesta.get('message')}")

menu_principal()
