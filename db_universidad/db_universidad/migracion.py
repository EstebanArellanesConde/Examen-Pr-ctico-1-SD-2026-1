import csv
import psycopg2

def migrar_datos():
    try:
        conn = psycopg2.connect(dbname="universidad")
        cur = conn.cursor()
        print("Conexión exitosa a PostgreSQL.")
    except Exception as e:
        print(f"Error conectando: {e}")
        return

    archivo_csv = 'Universidad.csv'
    
    # Leemos todas las líneas a la memoria primero
    try:
        with open(archivo_csv, mode='r', encoding='utf-8', errors='replace',  newline='') as file:
            lineas = file.readlines()
    except Exception as e:
        print(f"Error leyendo el archivo CSV: {e}")
        return

    # Buscar dinámicamente dónde están los encabezados reales
    inicio_header = 0
    for i, linea in enumerate(lineas):
        if 'SNum' in linea and 'DNI' in linea:
            inicio_header = i
            break
    
    print(f"[INFO] Encabezados correctos detectados en la línea {inicio_header + 1}")
    
    departamentos = {}
    carreras = {}
    profesores = {}
    cursos = {}
    secciones = {}
    
    # Primer ciclo: Catálogos
    reader = csv.DictReader(lineas[inicio_header:])
    filas_leidas = 0
    
    for row in reader:
        filas_leidas += 1
        id_depto = row.get('Depto', '').strip()
        if id_depto and id_depto not in departamentos:
            departamentos[id_depto] = (
                id_depto, row.get('Departamento', ''), row.get('Facultad', ''), 
                row.get('Oficina', ''), row.get('Telefono_Oficina', '')
            )
        
        id_carrera = row.get('Major', '').strip()
        if id_carrera and id_carrera not in carreras:
            carreras[id_carrera] = (id_carrera, row.get('Carrera', ''), id_depto)

        nombre_prof = row.get('Profesor', '').strip()
        if nombre_prof and nombre_prof not in profesores:
            profesores[nombre_prof] = id_depto

        num_curso = row.get('Número_Curso', '').strip()
        if num_curso and num_curso not in cursos:
            h_str = row.get('Horas', '0').strip()
            horas = int(h_str) if h_str.isdigit() else 0
            cursos[num_curso] = (
                num_curso, row.get('Nombre Curso', ''), row.get('Descripción', ''),
                horas, row.get('Nivel', ''), id_depto
            )
        
        id_seccion = row.get('ID_Seccion_Seccion', '').strip()
        if id_seccion and id_seccion not in secciones:
            s_num = row.get('Numero Seccion', '0').strip()
            s_anio = row.get('Año', '0').strip()
            secciones[id_seccion] = (
                id_seccion, num_curso, 
                int(s_num) if s_num.isdigit() else 0,
                row.get('Semester', ''), 
                int(s_anio) if s_anio.isdigit() else 0,
                nombre_prof
            )

    print(f"[INFO] Se procesaron {filas_leidas} filas del CSV.")
    print(f" -> Departamentos listos para insertar: {len(departamentos)}")
    
    if len(departamentos) == 0:
        print("[ERROR] No se detectaron datos. Revisa el archivo CSV.")
        return

    print("Insertando catálogos en PostgreSQL...")
    for dept in departamentos.values():
        cur.execute("INSERT INTO Departamentos VALUES (%s, %s, %s, %s, %s) ON CONFLICT DO NOTHING", dept)
    for carr in carreras.values():
        cur.execute("INSERT INTO Carreras VALUES (%s, %s, %s) ON CONFLICT DO NOTHING", carr)
        
    prof_ids = {}
    for prof_nombre, dept in profesores.items():
        cur.execute("INSERT INTO Profesores (nombre_profesor, id_depto) VALUES (%s, %s) RETURNING id_profesor", (prof_nombre, dept))
        res = cur.fetchone()
        if res: prof_ids[prof_nombre] = res[0]
        
    for curso in cursos.values():
        cur.execute("INSERT INTO Cursos VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING", curso)
        
    for sec in secciones.values():
        id_prof = prof_ids.get(sec[5], None)
        cur.execute("INSERT INTO Secciones VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING", 
                    (sec[0], sec[1], sec[2], sec[3], sec[4], id_prof))

    print("Insertando Estudiantes e Inscripciones...")
    reader = csv.DictReader(lineas[inicio_header:])
    estudiantes_insertados = set()
    inscripciones_insertadas = 0
    
    for row in reader:
        snum = row.get('SNum', '').strip()
        if not snum: continue
        
        if snum not in estudiantes_insertados:
            sexo = row.get('Sexo', '').strip()[:1] if row.get('Sexo') else None
            fecha = row.get('Fecha', '').strip()
            if not fecha or fecha == '00:00:00': fecha = None
            
            cur.execute("""
                INSERT INTO Estudiantes VALUES 
                (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) 
                ON CONFLICT DO NOTHING
            """, (
                snum, row.get('DNI', '').strip(), row.get('Nombre', '').strip(), 
                row.get('Apellido Paterno', '').strip(), row.get('Apellido Materno', '').strip(), 
                fecha, sexo, row.get('Clase', '').strip(), row.get('Domicilio', '').strip(), 
                row.get('Ciudad', '').strip(), row.get('Estado', '').strip(), 
                row.get('CP', '').strip(), row.get('Domicilio Permanente', '').strip(), 
                row.get('Telefono Permanente', '').strip(), row.get('Major', '').strip()
            ))
            estudiantes_insertados.add(snum)
        
        for minor_col in ['MinorDept_1', 'MinorDept_2', 'MinorDept_3']:
            minor_val = row.get(minor_col, '').strip()
            if minor_val and minor_val in departamentos:
                cur.execute("INSERT INTO Estudiantes_Minors VALUES (%s, %s) ON CONFLICT DO NOTHING", (snum, minor_val))
        
        secciones_lista = row.get('ID_Sección', '').split(',')
        grados_lista = row.get('ID_Grado', '').split(',')
        letra = row.get('LetterGrade', '').strip()
        
        for i, sec_id in enumerate(secciones_lista):
            sec_id = sec_id.strip()
            grado_id = grados_lista[i].strip() if i < len(grados_lista) else None
            if sec_id and sec_id in secciones:
                cur.execute("""
                    INSERT INTO Inscripciones (snum, id_seccion, id_grado, calificacion_letra) 
                    VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING
                """, (snum, sec_id, grado_id, letra))
                inscripciones_insertadas += 1

    print(f"[INFO] Estudiantes únicos insertados: {len(estudiantes_insertados)}")
    print(f"[INFO] Inscripciones separadas y registradas: {inscripciones_insertadas}")
    
    conn.commit()
    cur.close()
    conn.close()
    print("¡MIGRACIÓN REALIZADA EXITOSAMENTE! Los datos ya están guardados.")

if __name__ == '__main__':
    migrar_datos()
