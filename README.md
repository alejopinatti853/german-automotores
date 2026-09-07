# Germán Automotores - Catálogo Digital de Autos Usados

Proyecto web desarrollado con **Django 5** para la concesionaria de autos usados **Germán Automotores**, ubicada en **Río Cuarto, Córdoba**. Diseñado para ofrecer una navegación ágil, moderna y escalable, con integración a **Supabase (PostgreSQL)** y fallback local en **SQLite**.

---

## Características Principales

- **Catálogo Digital Rápido**:
  - Filtros en tiempo real por Marca, Año, Rango de Precios, Kilometraje, Tipo de Combustible (Nafta, Diésel, GNC, Híbrido, Eléctrico), Transmisión (Manual, Automática) y Tipo de Carrocería.
  - Precios expresados en Pesos Argentinos (**ARS $**) con formato legible.
  - Ordenamiento instantáneo por menor/mayor precio, año y kilometraje.
- **Fichas Técnicas Detalladas**:
  - Galería de fotos con selector interactivo.
  - Especificaciones técnicas completas (motor, tracción, puertas, color, estado documental).
  - Vehículos similares sugeridos en showroom.
- **Canal Directo de WhatsApp**:
  - Botón flotante y botones individuales por vehículo con mensaje preformateado indicando el modelo y referencia para agilizar la consulta comercial.
  - Registro interno analítico de clicks como leads.
- **Panel de Control y Administración**:
  - Django Admin en español con previsualización en miniatura de fotografías, carga múltiple y filtros laterales.
- **Base de Datos Escalable con Supabase**:
  - Configuración preparada para PostgreSQL alojado en Supabase con soporte de `sslmode=require` y connection pooling.
  - Fallback automático a SQLite si no se configuran credenciales en `.env`.

---

## Requisitos Previos

- **Python 3.12+** instalado en el sistema.
- Acceso a internet para instalar dependencias y conectar a Supabase.

---

## Instalación y Puesta en Marcha

### 1. Activar el Entorno Virtual

En PowerShell (Windows):
```powershell
.\.venv\Scripts\Activate.ps1
```

*(Si la ejecución de scripts está deshabilitada en PowerShell, podés ejecutar comandos anteponiendo `& ".\.venv\Scripts\python.exe"`).*

### 2. Variables de Entorno (`.env`)

El archivo `.env` ya se encuentra configurado con valores por defecto y fallback a SQLite. Podés personalizar:
```env
SECRET_KEY=tu-clave-secreta
DEBUG=True
ALLOWED_HOSTS=*

# URL de conexión de Supabase (PostgreSQL)
DATABASE_URL=

# Información de la concesionaria
DEALERSHIP_NAME="Germán Automotores"
DEALERSHIP_CITY="Río Cuarto, Córdoba"
DEALERSHIP_ADDRESS="Av. Principal 1234, Río Cuarto, Córdoba"
DEALERSHIP_WHATSAPP="5493584156833"
DEALERSHIP_CURRENCY="ARS"
DEALERSHIP_CURRENCY_SYMBOL="$"
```

### 3. Conexión con Supabase (PostgreSQL)

Para conectar tu base de datos de Supabase:
1. Creá un proyecto en [Supabase](https://supabase.com).
2. Ve a **Project Settings > Database > Connection string**.
3. Selecciona el modo **URI** (Session o Transaction Pooler en puerto `6543` o conexión directa `5432`).
4. Reemplaza `[YOUR-PASSWORD]` con la contraseña de tu base de datos.
5. Copia esa URI en la variable `DATABASE_URL` de tu archivo `.env`:
   ```env
   DATABASE_URL=postgresql://postgres.yourprojectid:yourpassword@aws-0-sa-east-1.pooler.supabase.com:6543/postgres?sslmode=require
   ```
6. Ejecuta las migraciones sobre Supabase:
   ```powershell
   python manage.py migrate
   ```
7. Si deseas sembrar los datos de prueba iniciales en Supabase:
   ```powershell
   python manage.py seed_vehicles
   ```

### 4. Crear Superusuario Administrador

Para acceder al panel `/admin/`:
```powershell
python manage.py createsuperuser
```

### 5. Iniciar el Servidor de Desarrollo

```powershell
python manage.py runserver
```
Abre tu navegador en: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)

---

## Estructura del Proyecto

```
German Automotores/
├── apps/
│   ├── core/                  # Landing page, nosotros, contacto, context processors
│   ├── vehicles/              # Catálogo, marcas, modelos, filtros, fotos y seed command
│   └── inquiries/             # Captura de consultas y seguimiento de WhatsApp
├── german_automotores/        # Configuración principal de Django (settings, urls, wsgi, asgi)
├── templates/                 # Plantillas HTML responsivas (base, catálogo, detalle, home)
├── static/                    # Archivos CSS y JavaScript personalizados
├── media/                     # Fotografías subidas de vehículos
├── manage.py                  # CLI de Django
├── requirements.txt           # Dependencias del proyecto
├── .env                       # Configuración de entorno local
└── .gitignore                 # Exclusiones de Git
```

---

## Ejecución de Pruebas Automatizadas

El proyecto cuenta con una suite completa de pruebas unitarias que validan la navegación, filtros y registro de consultas:
```powershell
python manage.py test
```
