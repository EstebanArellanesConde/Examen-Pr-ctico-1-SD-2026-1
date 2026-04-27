-- ==========================================
-- LIMPIEZA
-- ==========================================

DROP TABLE IF EXISTS Inscripciones,
                    Estudiantes_Minors,
                    Telefonos_Estudiante,
                    Direcciones_Estudiante,
                    Estudiantes,
                    Secciones,
                    Cursos,
                    Profesores,
                    Carreras,
                    Departamentos,
                    Codigos_Postales,
                    Grados
CASCADE;

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ==========================================
-- CATÁLOGOS
-- ==========================================

CREATE TABLE Departamentos (
    id_depto VARCHAR(10) PRIMARY KEY,
    nombre_departamento VARCHAR(100) NOT NULL,
    facultad VARCHAR(100),
    edificio_oficina VARCHAR(100),
    telefono_oficina VARCHAR(50)
);

CREATE TABLE Carreras (
    id_carrera VARCHAR(10) PRIMARY KEY,
    nombre_carrera VARCHAR(100) NOT NULL,
    id_depto VARCHAR(10) REFERENCES Departamentos(id_depto)
);

CREATE TABLE Profesores (
    id_profesor SERIAL PRIMARY KEY,
    nombre_profesor VARCHAR(100) NOT NULL,
    id_depto VARCHAR(10) REFERENCES Departamentos(id_depto)
);

CREATE TABLE Cursos (
    numero_curso VARCHAR(20) PRIMARY KEY,
    nombre_curso VARCHAR(150) NOT NULL,
    descripcion TEXT,
    horas INTEGER,
    nivel VARCHAR(50),
    id_depto VARCHAR(10) REFERENCES Departamentos(id_depto)
);

-- ==========================================
-- RECOMENDADO PARA BNCN
-- ==========================================

CREATE TABLE Codigos_Postales (
    cp VARCHAR(20) PRIMARY KEY,
    ciudad VARCHAR(100),
    estado VARCHAR(100)
);

CREATE TABLE Grados (
    id_grado VARCHAR(20) PRIMARY KEY,
    calificacion_letra VARCHAR(2)
);

-- ==========================================
-- ENTIDADES PRINCIPALES
-- ==========================================

CREATE TABLE Estudiantes (
    snum VARCHAR(20) PRIMARY KEY,
    dni VARCHAR(60) UNIQUE NOT NULL,
    nombre VARCHAR(100),
    apellido_paterno VARCHAR(100),
    apellido_materno VARCHAR(100),
    fecha_nac DATE,
    sexo CHAR(1),
    clase VARCHAR(50),
    id_carrera VARCHAR(10) REFERENCES Carreras(id_carrera)
);

-- ==========================================
-- 4FN (MULTIVALUADOS)
-- ==========================================

CREATE TABLE Telefonos_Estudiante (
    snum VARCHAR(20) REFERENCES Estudiantes(snum) ON DELETE CASCADE,
    telefono VARCHAR(50),
    PRIMARY KEY (snum, telefono)
);

CREATE TABLE Direcciones_Estudiante (
    id_direccion SERIAL PRIMARY KEY,
    snum VARCHAR(20) REFERENCES Estudiantes(snum) ON DELETE CASCADE,
    tipo VARCHAR(20), -- 'actual', 'permanente', etc.
    direccion VARCHAR(200),
    cp VARCHAR(20) REFERENCES Codigos_Postales(cp)
);

-- ==========================================
-- SECCIONES
-- ==========================================

CREATE TABLE Secciones (
    id_seccion VARCHAR(20) PRIMARY KEY,
    numero_curso VARCHAR(20) REFERENCES Cursos(numero_curso),
    numero_seccion INTEGER,
    semestre VARCHAR(20),
    anio INTEGER,
    id_profesor INTEGER REFERENCES Profesores(id_profesor),
    UNIQUE(numero_curso, numero_seccion, semestre, anio)
);

-- ==========================================
-- RELACIONES N:M (4FN)
-- ==========================================

CREATE TABLE Estudiantes_Minors (
    snum VARCHAR(20) REFERENCES Estudiantes(snum) ON DELETE CASCADE,
    id_depto VARCHAR(10) REFERENCES Departamentos(id_depto),
    PRIMARY KEY (snum, id_depto)
);

CREATE TABLE Inscripciones (
    snum VARCHAR(20) REFERENCES Estudiantes(snum) ON DELETE CASCADE,
    id_seccion VARCHAR(20) REFERENCES Secciones(id_seccion),
    id_grado VARCHAR(20) REFERENCES Grados(id_grado),
    PRIMARY KEY (snum, id_seccion)
);
