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
    
    # Lectura a prueba de errores de codificación
    try:
        with open(archivo_csv, mode='r', encoding='utf-8', errors='replace', newline='') as file:
            lineas = file.readlines()
    except Exception as e:
        print(f"Error leyendo el archivo CSV: {e}")
        return

    # Buscar inicio real de los datos
    inicio_header = 0
    for i, linea in enumerate(lineas):
        if 'SNum' in linea and 'DNI' in linea:
            inicio_header = i
            break
    
    departamentos, carreras, profesores = {}, {}, {}
    cursos, secciones = {}, {}
    codigos_postales = {}
    grados = {}
    
    print("Extrayendo catálogos y diccionarios...")
    reader = csv.DictReader(lineas[inicio_header:])
    
    # FASE 1: Extraer Catálogos Únicos
    for row in reader:
        # Deptos, Carreras, Profesores, Cursos, Secciones...
        id_depto = row.get('Depto', '').strip()
        if id_depto and id_depto not in departamentos:
            departamentos[id_depto] = (id_depto, row.get('Departamento', ''), row.get('Facultad', ''), row.get('Oficina', ''), row.get('Telefono_Oficina', ''))
        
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
            cursos[num_curso] = (num_curso, row.get('Nombre Curso', ''), row.get('Descripción', ''), horas, row.get('Nivel', ''), id_depto)
        
        id_seccion = row.get('ID_Seccion_Seccion', '').strip()
        if id_seccion and id_seccion not in secciones:
            s_num = row.get('Numero Seccion', '0').strip()
            s_anio = row.get('Año', '0').strip()
            secciones[id_seccion] = (id_seccion, num_curso, int(s_num) if s_num.isdigit() else 0, row.get('Semester', ''), int(s_anio) if s_anio.isdigit() else 0, nombre_prof)
        
        # Extraer Códigos Postales 
        cp = row.get('CP', '').strip()
        if cp and cp not in codigos_postales:
            codigos_postales[cp] = (cp, row.get('Ciudad', '').strip(), row.get('Estado', '').strip())
            
        # Extraer Grados
        grados_lista = row.get('ID_Grado', '').split(',')
        letra = row.get('LetterGrade', '').strip()
        for g_id in grados_lista:
            g_id = g_id.strip()
            if g_id and g_id not in grados:
                grados[g_id] = (g_id, letra)

    print("Insertando catálogos en la base de datos...")
    # FASE 2: Inserción de Catálogos (con validación de llaves foráneas)
    for dept in departamentos.values():
        cur.execute("INSERT INTO Departamentos VALUES (%s, %s, %s, %s, %s) ON CONFLICT DO NOTHING", dept)
        
    for carr in carreras.values():
        if carr[2] in departamentos: 
            cur.execute("INSERT INTO Carreras VALUES (%s, %s, %s) ON CONFLICT DO NOTHING", carr)
        
    prof_ids = {}
    for prof_nombre, dept in profesores.items():
        if dept in departamentos:
            cur.execute("INSERT INTO Profesores (nombre_profesor, id_depto) VALUES (%s, %s) RETURNING id_profesor", (prof_nombre, dept))
            res = cur.fetchone()
            if res: prof_ids[prof_nombre] = res[0]
        
    for curso in cursos.values():
        if curso[5] in departamentos:
            cur.execute("INSERT INTO Cursos VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING", curso)
        
    for sec in secciones.values():
        id_prof = prof_ids.get(sec[5], None)
        if sec[1] in cursos:
            cur.execute("INSERT INTO Secciones VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING", (sec[0], sec[1], sec[2], sec[3], sec[4], id_prof))

    # Inserción CP y Grados 
    for cp_data in codigos_postales.values():
        cur.execute("INSERT INTO Codigos_Postales VALUES (%s, %s, %s) ON CONFLICT DO NOTHING", cp_data)
        
    for grado_data in grados.values():
        cur.execute("INSERT INTO Grados VALUES (%s, %s) ON CONFLICT DO NOTHING", grado_data)

    print("Insertando Estudiantes y Entidades 4NF...")
    # FASE 3: Entidades Principales y Tablas Puente
    reader = csv.DictReader(lineas[inicio_header:])
    estudiantes_insertados = set()
    
    for row in reader:
        snum = row.get('SNum', '').strip()
        if not snum: continue
        
        if snum not in estudiantes_insertados:
            sexo = row.get('Sexo', '').strip()[:1] if row.get('Sexo') else None
            fecha = row.get('Fecha', '').strip()
            if not fecha or fecha == '00:00:00': fecha = None
            
            id_carrera = row.get('Major', '').strip()
            if id_carrera not in carreras: id_carrera = None # Prevenir error FK si la carrera no existe
            
            # V2: Estudiante reducido 
            cur.execute("""
                INSERT INTO Estudiantes (snum, dni, nombre, apellido_paterno, apellido_materno, fecha_nac, sexo, clase, id_carrera)
                VALUES (%s, crypt(%s, gen_salt('bf')), %s, %s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING
            """, (
                snum, row.get('DNI', '').strip(), row.get('Nombre', '').strip(), 
                row.get('Apellido Paterno', '').strip(), row.get('Apellido Materno', '').strip(), 
                fecha, sexo, row.get('Clase', '').strip(), id_carrera
            ))
            estudiantes_insertados.add(snum)
            
            # Direcciones
            cp_val = row.get('CP', '').strip()
            if not cp_val or cp_val not in codigos_postales: cp_val = None
            
            domicilio_actual = row.get('Domicilio', '').strip()
            if domicilio_actual:
                cur.execute("INSERT INTO Direcciones_Estudiante (snum, tipo, direccion, cp) VALUES (%s, %s, %s, %s)", 
                            (snum, 'actual', domicilio_actual, cp_val))
                            
            domicilio_perm = row.get('Domicilio Permanente', '').strip()
            if domicilio_perm:
                cur.execute("INSERT INTO Direcciones_Estudiante (snum, tipo, direccion, cp) VALUES (%s, %s, %s, %s)", 
                            (snum, 'permanente', domicilio_perm, None)) # Usamos None porque el CSV no trae CP permanente
                            
            # Teléfonos
            telefono = row.get('Telefono Permanente', '').strip()
            if telefono:
                cur.execute("INSERT INTO Telefonos_Estudiante (snum, telefono) VALUES (%s, %s) ON CONFLICT DO NOTHING", 
                            (snum, telefono))
        
        # Minors
        for minor_col in ['MinorDept_1', 'MinorDept_2', 'MinorDept_3']:
            minor_val = row.get(minor_col, '').strip()
            if minor_val and minor_val in departamentos:
                cur.execute("INSERT INTO Estudiantes_Minors VALUES (%s, %s) ON CONFLICT DO NOTHING", (snum, minor_val))
        
        # Inscripciones (Ahora solo enlaza id_grado, la calificación letra está en la tabla Grados)
        secciones_lista = row.get('ID_Sección', '').split(',')
        grados_lista = row.get('ID_Grado', '').split(',')
        
        for i, sec_id in enumerate(secciones_lista):
            sec_id = sec_id.strip()
            grado_id = grados_lista[i].strip() if i < len(grados_lista) else None
            
            if sec_id and sec_id in secciones and grado_id and grado_id in grados:
                cur.execute("INSERT INTO Inscripciones (snum, id_seccion, id_grado) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING", 
                            (snum, sec_id, grado_id))

    conn.commit()
    cur.close()
    conn.close()
    print("¡MIGRACIÓN BCNF/4NF COMPLETADA EXITOSAMENTE!")

if __name__ == '__main__':
    migrar_datos()
