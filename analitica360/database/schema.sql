-- ============================================================
-- Analitica360 - Esquema de Base de Datos (PostgreSQL)
-- ============================================================

-- 1. Tabla de administradores (separación de permisos por rol)
CREATE TABLE IF NOT EXISTS usuarios_admin (
    id              SERIAL PRIMARY KEY,
    email           VARCHAR(180) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL, -- Hash bcrypt/Argon2, nunca texto plano
    rol             VARCHAR(30)  NOT NULL DEFAULT 'admin'
                    CHECK (rol IN ('admin')),
    creado_en       TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 2. Tabla de proyectos del portafolio
CREATE TABLE IF NOT EXISTS proyectos (
    id              SERIAL PRIMARY KEY,
    titulo          VARCHAR(120) NOT NULL,
    categoria       VARCHAR(60)  NOT NULL, -- Ej: 'E-commerce', 'Landing Page', 'Catálogo WhatsApp'
    descripcion     TEXT         NOT NULL,
    sitio_url       VARCHAR(255) NOT NULL,
    imagen_url      VARCHAR(255),          -- Opcional: ruta o URL de captura
    destacado       BOOLEAN      NOT NULL DEFAULT FALSE,
    orden           INT          NOT NULL DEFAULT 1,
    activo          BOOLEAN      NOT NULL DEFAULT TRUE,
    creado_en       TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 3. Tabla de encuestas / diagnósticos de clientes
CREATE TABLE IF NOT EXISTS encuestas (
    id                  SERIAL PRIMARY KEY,
    nombre_cliente      VARCHAR(120) NOT NULL,
    negocio             VARCHAR(150),
    telefono_whatsapp   VARCHAR(30)  NOT NULL,
    correo              VARCHAR(180),
    -- Preguntas filtro clave para cotizar
    tipo_proyecto       VARCHAR(80)  NOT NULL, -- 'Sitio informativo', 'Catálogo WhatsApp', 'Tienda en línea', 'Landing page', 'Otro'
    requiere_pagos      BOOLEAN      NOT NULL DEFAULT FALSE,
    requiere_whatsapp   BOOLEAN      NOT NULL DEFAULT TRUE,
    tiene_dominio_logo  VARCHAR(40)  NOT NULL DEFAULT 'No', -- 'Si', 'Solo logo', 'Solo dominio', 'No'
    secciones_estimadas VARCHAR(40),           -- '1 (One page)', '2-4', '5 o más'
    plazo_deseado       VARCHAR(50),           -- 'Urgente (1-2 semanas)', '1 mes', 'Sin prisa'
    presupuesto_aprox   VARCHAR(60),           -- Rango elegido por el cliente
    notas_adicionales   TEXT,
    -- Control interno (solo admin)
    estado              VARCHAR(25)  NOT NULL DEFAULT 'nuevo'
                        CHECK (estado IN ('nuevo', 'contactado', 'cotizado', 'cerrado', 'descartado')),
    ip_origen           VARCHAR(64),           -- Hash o IP para control anti-spam
    creado_en           TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- Índices para que las consultas del portafolio y panel admin sean rápidas
CREATE INDEX IF NOT EXISTS idx_proyectos_orden     ON proyectos (activo, destacado DESC, orden ASC);
CREATE INDEX IF NOT EXISTS idx_encuestas_estado    ON encuestas (estado, creado_en DESC);

-- ============================================================
-- Dato inicial real proporcionado por el usuario
-- ============================================================
INSERT INTO proyectos (titulo, categoria, descripcion, sitio_url, imagen_url, destacado, orden)
VALUES (
    'Lust Healthy',
    'Sitio Web',
    'Tienda en línea de productos saludables diseñada para carga rápida, navegación intuitiva en celular y un proceso de compra sin fricciones.',
    'https://lusthealthy.com',
    NULL,
    TRUE,
    1
)
ON CONFLICT DO NOTHING;
