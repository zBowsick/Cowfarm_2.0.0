# CowFarm - Despliegue en Vercel + Supabase

Guía completa para desplegar CowFarm (FastAPI + React) usando **Vercel** para el frontend/backend serverless y **Supabase** para PostgreSQL + Auth, similar a la arquitectura de Spotify Payments.

---

## 📋 Requisitos Previos

- Cuenta en [GitHub](https://github.com)
- Cuenta en [Vercel](https://vercel.com) (conectada a GitHub)
- Cuenta en [Supabase](https://supabase.com) (conectada a GitHub)
- Node.js 18+ y Python 3.11+ instalados localmente

---

## 🗄️ Paso 1: Configurar Supabase (Base de Datos + Auth)

### 1.1 Crear proyecto en Supabase

1. Ve a [supabase.com](https://supabase.com) y crea un nuevo proyecto
2. Elige una organización y nombre: `cowfarm`
3. **Guarda la contraseña de la base de datos** (no se muestra de nuevo)
4. Espera a que el proyecto se aprovisione (~2 min)

### 1.2 Obtener credenciales de conexión

En **Settings → Database**:

- **Connection string (URI)**: `postgresql://postgres:[PASSWORD]@db.[REF].supabase.co:5432/postgres`
- **Host**: `db.[REF].supabase.co`
- **Port**: `5432`
- **Database**: `postgres`
- **User**: `postgres`
- **Password**: *la que guardaste*

En **Settings → API**:
- **Project URL**: `https://[REF].supabase.co`
- **Anon public key**: `eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...`
- **Service role key**: `eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...` (¡secreto!)

### 1.3 Ejecutar migraciones

```bash
# Opción A: Desde Supabase Dashboard (recomendado)
# Ve a SQL Editor → New Query → Pega el contenido de backend/migrations/versions/001_initial_schema.py
# Pero convertido a SQL puro (ver abajo)

# Opción B: Localmente con Alembic (requiere .env configurado)
cd COWAFRM_2.0/backend
pip install -r requirements.txt
alembic upgrade head
```

### 1.4 SQL para ejecutar en Supabase SQL Editor

Copia y pega esto en **SQL Editor → New Query → RUN**:

```sql
-- Habilitar extensiones necesarias
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Tipos enum
CREATE TYPE user_role AS ENUM ('comprador', 'vendedor', 'administrador', 'distribuidor');
CREATE TYPE pedido_estado AS ENUM ('PENDIENTE', 'ACEPTADO', 'EN_PREPARACION', 'EN_CAMINO', 'ENTREGADO', 'CANCELADO');
CREATE TYPE pago_metodo AS ENUM ('EFECTIVO', 'NEQUI', 'DAVIPLATA', 'TRANSFERENCIA', 'TARJETA');
CREATE TYPE pago_estado AS ENUM ('PENDIENTE', 'PAGADO', 'RECHAZADO');
CREATE TYPE gasto_tipo AS ENUM ('TRANSPORTE', 'EMPAQUE', 'LOGISTICA', 'OTRO');

-- Tabla usuarios
CREATE TABLE usuarios (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    apellido VARCHAR(100) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    telefono VARCHAR(20),
    password VARCHAR(255) NOT NULL,
    rol user_role NOT NULL,
    fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    proveedor_auth VARCHAR(20) DEFAULT 'local',
    proveedor_id VARCHAR(255),
    avatar_url VARCHAR(500)
);

-- Tabla categorias
CREATE TABLE categorias (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    slug VARCHAR(120),
    descripcion VARCHAR(500),
    imagen_url VARCHAR(500)
);

-- Tabla productos
CREATE TABLE productos (
    id SERIAL PRIMARY KEY,
    productor_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
    categoria_id INTEGER NOT NULL REFERENCES categorias(id) ON DELETE RESTRICT,
    nombre VARCHAR(150) NOT NULL,
    descripcion TEXT,
    precio NUMERIC(12,2) NOT NULL,
    stock INTEGER NOT NULL,
    unidad_medida VARCHAR(50),
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    activo BOOLEAN DEFAULT TRUE
);

-- Tabla producto_imagenes
CREATE TABLE producto_imagenes (
    id SERIAL PRIMARY KEY,
    producto_id INTEGER NOT NULL REFERENCES productos(id) ON DELETE CASCADE,
    url_imagen VARCHAR(500) NOT NULL
);

-- Tabla direcciones
CREATE TABLE direcciones (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    departamento VARCHAR(100) NOT NULL,
    municipio VARCHAR(100) NOT NULL,
    vereda VARCHAR(100),
    direccion VARCHAR(255)
);

-- Tabla metodos_pago
CREATE TABLE metodos_pago (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) UNIQUE NOT NULL,
    descripcion VARCHAR(255),
    activo BOOLEAN DEFAULT TRUE
);

-- Tabla metodos_pago_catalogo
CREATE TABLE metodos_pago_catalogo (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) UNIQUE NOT NULL,
    activo BOOLEAN NOT NULL
);

-- Tabla pedidos
CREATE TABLE pedidos (
    id SERIAL PRIMARY KEY,
    comprador_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
    fecha_pedido TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    estado pedido_estado NOT NULL,
    total NUMERIC(12,2) NOT NULL,
    distribuidor_id INTEGER REFERENCES usuarios(id) ON DELETE SET NULL,
    direccion_entrega VARCHAR(400)
);

-- Tabla detalle_pedido
CREATE TABLE detalle_pedido (
    id SERIAL PRIMARY KEY,
    pedido_id INTEGER NOT NULL REFERENCES pedidos(id) ON DELETE CASCADE,
    producto_id INTEGER NOT NULL REFERENCES productos(id) ON DELETE RESTRICT,
    cantidad INTEGER NOT NULL,
    precio_unitario NUMERIC(12,2) NOT NULL,
    subtotal NUMERIC(12,2) NOT NULL
);

-- Tabla pagos
CREATE TABLE pagos (
    id SERIAL PRIMARY KEY,
    pedido_id INTEGER NOT NULL REFERENCES pedidos(id) ON DELETE CASCADE,
    metodo_pago pago_metodo NOT NULL,
    monto NUMERIC(12,2) NOT NULL,
    estado pago_estado NOT NULL,
    fecha_pago TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla ventas
CREATE TABLE ventas (
    id SERIAL PRIMARY KEY,
    pedido_id INTEGER UNIQUE NOT NULL REFERENCES pedidos(id) ON DELETE CASCADE,
    fecha_venta TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    valor_total NUMERIC(12,2) NOT NULL
);

-- Tabla ajustes_inventario
CREATE TABLE ajustes_inventario (
    id SERIAL PRIMARY KEY,
    producto_id INTEGER NOT NULL REFERENCES productos(id) ON DELETE RESTRICT,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
    cantidad INTEGER NOT NULL,
    motivo VARCHAR(255) NOT NULL,
    stock_resultante INTEGER NOT NULL,
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla gastos_operativos
CREATE TABLE gastos_operativos (
    id SERIAL PRIMARY KEY,
    venta_id INTEGER NOT NULL REFERENCES ventas(id) ON DELETE CASCADE,
    vendedor_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
    tipo gasto_tipo NOT NULL,
    descripcion VARCHAR(255),
    monto NUMERIC(12,2) NOT NULL,
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla impuestos
CREATE TABLE impuestos (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    porcentaje NUMERIC(5,2) NOT NULL,
    activo BOOLEAN NOT NULL
);

-- Tabla promociones
CREATE TABLE promociones (
    id SERIAL PRIMARY KEY,
    producto_id INTEGER NOT NULL REFERENCES productos(id) ON DELETE CASCADE,
    porcentaje_descuento NUMERIC(5,2) NOT NULL,
    fecha_inicio DATE NOT NULL,
    fecha_fin DATE NOT NULL,
    activo BOOLEAN NOT NULL
);

-- Tabla proveedores
CREATE TABLE proveedores (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(150) NOT NULL,
    tipo_insumo VARCHAR(100),
    contacto_nombre VARCHAR(150),
    telefono VARCHAR(20),
    email VARCHAR(150),
    direccion VARCHAR(255),
    fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla resenas
CREATE TABLE resenas (
    id SERIAL PRIMARY KEY,
    producto_id INTEGER NOT NULL REFERENCES productos(id) ON DELETE CASCADE,
    comprador_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
    calificacion INTEGER NOT NULL,
    comentario VARCHAR(500),
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Índices para performance
CREATE INDEX idx_productos_productor ON productos(productor_id);
CREATE INDEX idx_productos_categoria ON productos(categoria_id);
CREATE INDEX idx_pedidos_comprador ON pedidos(comprador_id);
CREATE INDEX idx_pedidos_distribuidor ON pedidos(distribuidor_id);
CREATE INDEX idx_detalle_pedido_pedido ON detalle_pedido(pedido_id);
CREATE INDEX idx_pagos_pedido ON pagos(pedido_id);

-- Datos iniciales: métodos de pago
INSERT INTO metodos_pago (nombre, descripcion, activo) VALUES
('nequi', 'Billetera digital Nequi', TRUE),
('daviplata', 'Billetera digital DaviPlata', TRUE),
('efectivo', 'Pago en efectivo', TRUE),
('transferencia', 'Transferencia bancaria', TRUE),
('tarjeta', 'Tarjeta de crédito/débito', TRUE)
ON CONFLICT (nombre) DO NOTHING;

-- Categorías iniciales
INSERT INTO categorias (nombre, slug, descripcion) VALUES
('Ganado', 'ganado', 'Animales de granja'),
('Insumos', 'insumos', 'Insumos agrícolas'),
('Cultivos', 'cultivos', 'Semillas y cultivos'),
('Maquinaria', 'maquinaria', 'Equipos y maquinaria'),
('Fertilizantes', 'fertilizantes', 'Fertilizantes y abonos')
ON CONFLICT DO NOTHING;
```

### 1.5 Configurar Supabase Auth (Opcional)

En **Authentication → Providers**:
- Habilita **Email** (magic link / password)
- Habilita **Google** (agrega Client ID/Secret de Google Cloud Console)
- Habilita **GitHub** (para login de desarrolladores)

En **Authentication → URL Configuration**:
- **Site URL**: `https://tu-proyecto.vercel.app`
- **Redirect URLs**: `https://tu-proyecto.vercel.app/auth/callback`

---

## 🚀 Paso 2: Desplegar en Vercel

### 2.1 Conectar repositorio

1. Ve a [vercel.com/new](https://vercel.com/new)
2. Importa `zBowsick/Cowfarm_2.0.0`
3. Vercel detectará automáticamente que es un proyecto Vite + Python

### 2.2 Configurar variables de entorno en Vercel

En **Settings → Environment Variables**, agrega:

| Variable | Valor | Entorno |
|----------|-------|---------|
| `DATABASE_URL` | `postgresql://postgres:[PASS]@db.[REF].supabase.co:5432/postgres` | Production, Preview, Development |
| `DB_TYPE` | `postgresql` | All |
| `SECRET_KEY` | `genera-con: python -c "import secrets; print(secrets.token_urlsafe(32))"` | All |
| `ALGORITHM` | `HS256` | All |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | All |
| `ALLOWED_ORIGINS` | `https://tu-proyecto.vercel.app,http://localhost:5173` | All |
| `GOOGLE_CLIENT_ID` | (opcional) | All |
| `GOOGLE_CLIENT_SECRET` | (opcional) | All |
| `SMTP_HOST` | `smtp.gmail.com` | All |
| `SMTP_PORT` | `587` | All |
| `SMTP_USER` | (opcional) | All |
| `SMTP_PASSWORD` | (opcional) | All |
| `EMAIL_FROM` | `CowFarm <noreply@tudominio.com>` | All |

### 2.3 Configurar Build Settings

Vercel debería detectar automáticamente:
- **Framework Preset**: Vite
- **Build Command**: `cd frontend && npm install && npm run build`
- **Output Directory**: `frontend/dist`
- **Install Command**: `pip install -r requirements.txt && cd frontend && npm install`

Si no, configura manualmente en **Settings → General → Build & Development Settings**.

### 2.4 Desplegar

1. Haz clic en **Deploy**
2. Espera a que termine el build (~3-5 min)
3. Vercel te dará una URL: `https://cowfarm-xxx.vercel.app`

---

## 🔧 Paso 3: Configurar Dominio Personalizado (Opcional)

1. En Vercel: **Settings → Domains** → Add `cowfarm.com` / `www.cowfarm.com`
2. Configura DNS en tu proveedor:
   - Type: `CNAME`, Name: `www`, Value: `cname.vercel-dns.com`
   - Type: `A`, Name: `@`, Value: `76.76.21.21` (IP de Vercel)
3. Actualiza `ALLOWED_ORIGINS` en Vercel con tu dominio nuevo

---

## 📁 Estructura del Proyecto para Vercel

```
Cowfarm/
├── api/
│   └── index.py          # Entry point serverless (Mangum + FastAPI)
├── COWAFRM_2.0/
│   ├── backend/          # FastAPI app
│   │   ├── main.py
│   │   ├── core/
│   │   ├── models/
│   │   ├── routers/
│   │   ├── services/
│   │   ├── schemas/
│   │   ├── migrations/   # Alembic para PostgreSQL
│   │   └── requirements.txt
│   └── frontend/         # React + Vite
│       ├── src/
│       ├── package.json
│       └── vite.config.js
├── vercel.json           # Configuración Vercel
├── requirements.txt      # Dependencias Python raíz
└── .env.example          # Template de variables
```

---

## 🔑 Archivos Clave Creados

| Archivo | Propósito |
|---------|-----------|
| `vercel.json` | Configuración de rewrites, functions, build |
| `api/index.py` | Entry point serverless (Mangum) |
| `requirements.txt` | Dependencias Python para Vercel |
| `backend/core/database.py` | Soporte dual MySQL/PostgreSQL |
| `backend/alembic.ini` | Configuración migraciones |
| `backend/migrations/versions/001_initial_schema.py` | Schema inicial PostgreSQL |
| `.env.example` | Template de variables de entorno |

---

## 🧪 Desarrollo Local con Supabase

```bash
# 1. Copia .env.example a .env
cp .env.example .env

# 2. Edita .env con tus credenciales de Supabase
# DATABASE_URL=postgresql://postgres:PASS@db.REF.supabase.co:5432/postgres
# DB_TYPE=postgresql
# SECRET_KEY=tu-clave-secreta
# ALLOWED_ORIGINS=http://localhost:5173

# 3. Backend
cd COWAFRM_2.0/backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py  # corre en http://localhost:8000

# 4. Frontend (en otra terminal)
cd ../frontend
npm install
npm run dev  # corre en http://localhost:5173
```

---

## 📦 Comandos Útiles

```bash
# Generar migración nueva (después de cambiar modelos)
cd COWAFRM_2.0/backend
alembic revision --autogenerate -m "descripcion"

# Aplicar migraciones
alembic upgrade head

# Ver historial
alembic history

# Rollback
alembic downgrade -1

# Build frontend manualmente
cd COWAFRM_2.0/frontend
npm run build

# Ver logs en Vercel
vercel logs [deployment-url]

# Desplegar desde CLI
vercel --prod
```

---

## 🔒 Seguridad en Producción

1. **NUNCA** commitees `.env` real (está en `.gitignore`)
2. Usa **Service Role Key** de Supabase solo en server-side (backend)
3. `SECRET_KEY` debe ser única y segura (32+ chars aleatorios)
4. `ALLOWED_ORIGINS` debe incluir solo tus dominios reales
5. Habilita **Row Level Security (RLS)** en Supabase para tablas sensibles
6. Configura **Rate Limiting** en Vercel (Edge Middleware)

---

## 🐛 Troubleshooting

### Error: "relation does not exist"
→ Ejecuta las migraciones en Supabase SQL Editor o `alembic upgrade head`

### Error: "CORS policy"
→ Verifica `ALLOWED_ORIGINS` en Vercel incluye tu dominio exacto

### Error: "Database connection failed"
→ Verifica `DATABASE_URL` y que Supabase acepte conexiones (Settings → Database → Connection pooling)

### Build falla en Vercel
→ Revisa logs en Vercel Dashboard; común: dependencias faltantes en `requirements.txt`

### Timeout en funciones
→ Vercel Hobby: 10s max, Pro: 60s. Optimiza queries o usa Edge Functions.

---

## 📚 Recursos

- [Vercel Python Docs](https://vercel.com/docs/functions/serverless-functions/runtimes/python)
- [Supabase Python Client](https://supabase.com/docs/reference/python)
- [FastAPI en Vercel](https://github.com/vercel/examples/tree/main/python/fastapi)
- [Alembic Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html)

---

## ✅ Checklist de Despliegue

- [ ] Proyecto Supabase creado
- [ ] Migraciones SQL ejecutadas en Supabase
- [ ] Repositorio conectado a Vercel
- [ ] Variables de entorno configuradas en Vercel
- [ ] Build exitoso en Vercel
- [ ] Frontend accesible en URL de Vercel
- [ ] API responde en `/api` (ej: `/api/productos`)
- [ ] CORS funciona (frontend llama a backend)
- [ ] Auth funciona (login/registro)
- [ ] Dominio personalizado configurado (opcional)
- [ ] RLS habilitado en Supabase (recomendado)