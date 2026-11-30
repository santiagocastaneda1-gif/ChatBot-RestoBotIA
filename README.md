# 🍽️ RestoBot IA

### Plataforma web de gestión de restaurantes, pedidos y atención al cliente

RestoBot IA es una plataforma web diseñada para facilitar la interacción entre restaurantes y clientes mediante un entorno digital que integra administración de menús, gestión de pedidos, seguimiento de órdenes, un asistente conversacional y atención humana.

El sistema proporciona una experiencia pública para los clientes y un panel privado para la administración de cada restaurante. Su arquitectura permite gestionar la información de los establecimientos de manera independiente, manteniendo la asociación de usuarios, productos, pedidos y conversaciones con el restaurante correspondiente.

**Versión del proyecto:** 1.7  
**Tipo de aplicación:** Plataforma web  
**Arquitectura:** Frontend y backend independientes  
**Idioma de la interfaz:** Español

---

## 📑 Tabla de contenido

1. [Descripción general](#-descripción-general)
2. [Funcionalidades principales](#-funcionalidades-principales)
3. [Tecnologías utilizadas](#-tecnologías-utilizadas)
4. [Arquitectura del proyecto](#-arquitectura-del-proyecto)
5. [Requisitos previos](#-requisitos-previos)
6. [Instalación y configuración](#-instalación-y-configuración)
7. [Ejecución del proyecto](#-ejecución-del-proyecto)
8. [Base de datos](#-base-de-datos)
9. [Pruebas automatizadas](#-pruebas-automatizadas)
10. [Seguridad y tratamiento de datos](#-seguridad-y-tratamiento-de-datos)
11. [Despliegue](#-despliegue)
12. [Consideraciones funcionales](#-consideraciones-funcionales)
13. [Equipo de desarrollo](#-equipo-de-desarrollo)

---

## 📌 Descripción general

RestoBot IA busca centralizar diferentes procesos operativos de un restaurante en una sola plataforma.

Desde el entorno público, los clientes pueden consultar establecimientos disponibles, explorar sus menús, comunicarse con el asistente, agregar productos al carrito, registrar pedidos y consultar su estado.

Por otro lado, los administradores y miembros del equipo pueden acceder a un panel privado desde el cual gestionan la información del restaurante, los productos, los pedidos y las conversaciones que requieren intervención humana.

El sistema integra un asistente conversacional basado en reglas y procesamiento de texto, que permite responder consultas relacionadas con el catálogo y orientar al cliente durante su experiencia de compra.

## 🚀 Funcionalidades principales

### 1. Experiencia pública

- Exploración de restaurantes disponibles.
- Búsqueda y filtrado de establecimientos.
- Consulta de menús y productos.
- Filtrado de productos por categoría.
- Búsqueda de productos dentro del catálogo.
- Visualización ampliada de los productos mediante una ventana de detalles.
- Consulta de imágenes, nombres, categorías, descripciones, precios y disponibilidad.
- Carrito de compras con gestión de productos y cantidades.
- Registro de pedidos mediante el proceso de checkout.
- Consulta del estado de los pedidos mediante un token privado de seguimiento.

### 2. Asistente conversacional

El sistema incorpora un chatbot que permite a los clientes interactuar con el restaurante mediante lenguaje natural dentro de los casos contemplados por su motor de procesamiento.

Entre sus capacidades se encuentran:

- Normalización de mensajes.
- Reconocimiento de patrones e intenciones.
- Identificación de sinónimos.
- Coincidencia aproximada de términos.
- Consulta de información del catálogo.
- Conservación de contexto conversacional reciente.
- Orientación sobre productos, precios y disponibilidad.
- Apoyo en las acciones relacionadas con el carrito.

El asistente utiliza un motor determinístico implementado en Python. No depende de un modelo generativo externo de inteligencia artificial.

### 3. Gestión de pedidos

- Registro de pedidos desde la experiencia pública.
- Validación de productos y cantidades desde el backend.
- Cálculo del total del pedido.
- Almacenamiento de la información correspondiente.
- Generación de un token privado para consultar el pedido.
- Actualización del estado de las órdenes.
- Consulta periódica de los cambios de estado.
- Registro de notificaciones asociadas a las transiciones del pedido.

### 4. Atención humana

RestoBot IA permite que el personal del restaurante intervenga en conversaciones iniciadas por los clientes.

El módulo contempla:

- Bandeja de conversaciones que requieren atención.
- Consulta de conversaciones activas.
- Asignación de conversaciones a miembros del equipo.
- Intercambio bidireccional de mensajes.
- Persistencia del historial de conversación.
- Cierre de la atención humana.
- Reactivación del asistente automatizado después del cierre.

La actualización de los mensajes y las conversaciones se realiza mediante consultas periódicas al backend.

### 5. Panel administrativo

El entorno privado proporciona herramientas para administrar la operación del restaurante.

Incluye:

- Panel principal de administración.
- Consulta de información operativa.
- Gestión de productos y categorías del menú.
- Administración de pedidos.
- Configuración de información del restaurante.
- Gestión de conversaciones y atención humana.
- Acceso según la autenticación y los permisos del usuario.

### 6. Interfaz y experiencia de usuario

La plataforma incorpora diferentes mejoras visuales y de interacción:

- Diseño adaptable a dispositivos móviles y escritorio.
- Modo claro y modo oscuro.
- Navegación entre las diferentes secciones.
- Búsqueda y filtros en los catálogos.
- Ventanas de detalle de productos.
- Elementos visuales de carga y respuesta.
- Favicon e identidad visual del proyecto.
- Ajustes de presentación para los paneles y formularios.

### 7. Política de tratamiento de datos personales

La aplicación incorpora una página pública independiente para consultar la política de tratamiento de datos personales.

Esta sección contempla:

- Identificación y alcance del tratamiento.
- Tipos de datos personales.
- Finalidades del tratamiento.
- Autorización y derechos de los titulares.
- Almacenamiento, conservación y seguridad.
- Encargados y transmisión de información.
- Cookies y almacenamiento local.
- Procedimientos de consultas y reclamos.
- Modificaciones de la política.

La política está disponible desde diferentes puntos de navegación y se encuentra vinculada al proceso de registro de restaurantes, donde se solicita su aceptación.

---

## 🛠️ Tecnologías utilizadas

| Tecnología | Aplicación |
|---|---|
| React | Construcción de interfaces |
| Vite | Entorno de desarrollo y compilación frontend |
| React Router | Navegación entre páginas |
| JavaScript | Lógica del frontend |
| Python | Desarrollo del backend |
| FastAPI | API y servicios del sistema |
| SQLAlchemy | ORM y persistencia |
| PostgreSQL | Base de datos relacional |
| Supabase | Autenticación y servicios de base de datos |
| Pytest | Pruebas automatizadas del backend |
| Vercel | Plataforma contemplada para despliegue |

---

## 🏗️ Arquitectura del proyecto

RestoBot IA utiliza una arquitectura cliente-servidor dividida en dos componentes principales:

**Frontend**

Desarrollado con React y Vite. Se encarga de presentar las interfaces públicas y privadas, gestionar la navegación y comunicarse con los servicios del backend.

**Backend**

Desarrollado con FastAPI y Python. Procesa las solicitudes, ejecuta las reglas de negocio, valida la información y administra las operaciones relacionadas con usuarios, menús, pedidos y conversaciones.

**Persistencia y autenticación**

SQLAlchemy permite interactuar con PostgreSQL, mientras que Supabase Auth proporciona los servicios de autenticación y gestión de sesiones.

### Flujo general de comunicación

```text
                  CLIENTE / ADMINISTRADOR
                            |
                            v
                  +-------------------+
                  |     FRONTEND      |
                  |   React + Vite    |
                  +-------------------+
                            |
                      Solicitudes API
                            |
                            v
                  +-------------------+
                  |      BACKEND      |
                  |   FastAPI / Python|
                  +-------------------+
                            |
              +-------------+-------------+
              |             |             |
              v             v             v
        +-----------+ +-----------+ +-----------+
        |  Chatbot  | |  Pedidos  | | Atención  |
        |           | |           | |  humana   |
        +-----------+ +-----------+ +-----------+
              |             |             |
              +-------------+-------------+
                            |
                            v
                  +-------------------+
                  |    SQLAlchemy     |
                  +-------------------+
                            |
                            v
                  +-------------------+
                  |    PostgreSQL     |
                  |     Supabase      |
                  +-------------------+
```

### Organización de directorios

La estructura general del repositorio se organiza de la siguiente manera:

```text
RestoBot-IA/
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── assets/
│   │   └── App.jsx
│   ├── package.json
│   └── ...
│
├── backend/
│   ├── app/
│   │   ├── routers/
│   │   ├── services/
│   │   ├── models/
│   │   └── ...
│   ├── tests/
│   ├── requirements.txt
│   └── ...
│
├── supabase/
│   └── migrations/
│
└── README.md
```

La estructura representa la organización general de los componentes principales del proyecto.

---

## 💻 Requisitos previos

Antes de ejecutar el proyecto, es necesario contar con:

- **Node.js y npm:** para instalar y ejecutar el frontend.
- **Python:** para ejecutar el backend.
- **PostgreSQL:** como motor de base de datos.
- **Proyecto de Supabase:** para configurar autenticación y servicios asociados.
- **Git:** para clonar y administrar el repositorio.

También se requiere acceso a las credenciales y variables de entorno correspondientes a los servicios utilizados.

---

## ⚙️ Instalación y configuración

### 1. Clonar el repositorio

```bash
git clone URL_DEL_REPOSITORIO
```

Ingresar al directorio:

```bash
cd RestoBot-IA
```

### 2. Configurar el frontend

Ingresar a la carpeta:

```bash
cd frontend
```

Instalar las dependencias:

```bash
npm install
```

Crear el archivo `.env` a partir del archivo de ejemplo proporcionado por el proyecto, si está disponible.

Completar las variables requeridas para conectar el frontend con el backend y los servicios de autenticación.

### 3. Configurar el backend

Desde la raíz del repositorio:

```bash
cd backend
```

Crear un entorno virtual:

**Windows:**

```bash
python -m venv venv
```

Activarlo:

```bash
venv\Scripts\activate
```

**Linux / macOS:**

```bash
python3 -m venv venv
```

Activarlo:

```bash
source venv/bin/activate
```

Instalar las dependencias:

```bash
pip install -r requirements.txt
```

### 4. Configurar las variables de entorno

El backend requiere configurar la conexión a la base de datos y los servicios de autenticación.

La variable de conexión de base de datos utilizada por el proyecto es:

```env
DATABASE_URL=
```

También deben configurarse las variables de Supabase y las demás que estén definidas en el archivo de ejemplo de entorno del proyecto.

**Importante:** utiliza los nombres exactos de las variables definidos en los archivos de configuración. No compartas claves privadas, contraseñas, tokens ni credenciales de producción.

---

## ▶️ Ejecución del proyecto

Para trabajar localmente se deben ejecutar el frontend y el backend en terminales independientes.

### Ejecutar el backend

Desde la carpeta `backend`, con el entorno virtual activado:

```bash
uvicorn app.main:app --reload
```

El backend quedará disponible en la dirección local configurada por Uvicorn, normalmente:

```text
http://127.0.0.1:8000
```

La documentación interactiva de FastAPI puede consultarse en:

```text
http://127.0.0.1:8000/docs
```

### Ejecutar el frontend

Desde otra terminal:

```bash
cd frontend
```

Iniciar el servidor de desarrollo:

```bash
npm run dev
```

Vite mostrará en la terminal la dirección local para acceder a la aplicación, normalmente:

```text
http://localhost:5173
```

---

## 🗄️ Base de datos

RestoBot IA utiliza PostgreSQL para almacenar la información del sistema y SQLAlchemy para gestionar las operaciones de persistencia.

Supabase proporciona los servicios de autenticación y la infraestructura de base de datos configurada para el proyecto.

Entre las entidades administradas se encuentran:

- Restaurantes.
- Usuarios y perfiles administrativos.
- Productos y categorías.
- Pedidos.
- Artículos asociados a pedidos.
- Notificaciones.
- Conversaciones.
- Mensajes e información de atención humana.

### Migraciones

El proyecto incluye migraciones SQL para configurar y actualizar el esquema de la base de datos.

Estas migraciones deben aplicarse en el proyecto de Supabase correspondiente, respetando el orden requerido y verificando que la conexión `DATABASE_URL` apunte a la misma base de datos.

La funcionalidad de atención humana utiliza una migración específica:

```text
20261129190000_add_live_human_conversations.sql
```

Antes de ejecutar el sistema, es importante verificar que las migraciones necesarias estén aplicadas y que las tablas y columnas requeridas existan.

---

## 🧪 Pruebas automatizadas

El backend incorpora una suite de pruebas automatizadas desarrollada con Pytest.

Las pruebas cubren diferentes áreas funcionales:

| Archivo | Área evaluada |
|---|---|
| `test_public_chat.py` | Funcionamiento del chatbot público |
| `test_order_flow.py` | Flujo de creación y gestión de pedidos |
| `test_human_conversations.py` | Atención humana y mensajería |
| `test_startup.py` | Inicialización del backend |
| `test_cors.py` | Configuración de CORS |
| `test_schema_report.py` | Verificación del esquema de datos |

Para ejecutar las pruebas, ingresar a la carpeta `backend`, activar el entorno virtual y ejecutar:

```bash
pytest -v
```

La ejecución local documentada para la versión 1.7 reportó:

- **31 pruebas aprobadas.**
- **0 pruebas fallidas.**

Estos resultados corresponden a los escenarios automatizados ejecutados en el entorno local.

---

## 🔐 Seguridad y tratamiento de datos

La aplicación incorpora mecanismos de autenticación y control de acceso para proteger las operaciones administrativas y la información asociada a cada restaurante.

Entre los aspectos considerados se encuentran:

- Autenticación mediante Supabase Auth.
- Validación de tokens de acceso en el backend.
- Asociación de perfiles con su restaurante.
- Restricción de acceso a pedidos y conversaciones.
- Validación de las operaciones sobre el catálogo.
- Protección de los identificadores privados de seguimiento.
- Gestión de sesiones conversacionales.

La plataforma también dispone de una política pública de tratamiento de datos personales, accesible desde la interfaz.

Las credenciales y variables sensibles deben mantenerse fuera del control de versiones. Los archivos `.env` no deben subirse al repositorio.

---

## ☁️ Despliegue

El proyecto contempla una configuración compatible con Vercel para el despliegue de sus componentes.

La publicación requiere:

1. Configurar el proyecto frontend.
2. Configurar el servicio backend.
3. Definir las variables de entorno correspondientes.
4. Configurar las conexiones con Supabase.
5. Aplicar las migraciones SQL necesarias.
6. Verificar las direcciones de comunicación entre frontend y backend.
7. Comprobar la autenticación y los flujos principales después del despliegue.

La dirección pública indicada por el equipo para la plataforma es:

**[RestoBot IA – Aplicación web](https://chat-bot-resto-bot-ia.vercel.app/)**

---

## ℹ️ Consideraciones funcionales

Para interpretar correctamente el alcance del sistema, se deben tener en cuenta los siguientes aspectos:

- El chatbot utiliza un motor determinístico basado en reglas y procesamiento de texto; no es un modelo generativo de lenguaje.
- La atención humana se actualiza mediante consultas periódicas al backend.
- Los pagos disponibles corresponden a un flujo de demostración y no realizan cobros reales.
- La evolución automática de los pedidos corresponde a un flujo simulado.
- El seguimiento permite consultar los estados registrados mediante un token privado.

---

## 👥 Equipo de desarrollo

Proyecto desarrollado en el contexto académico de la **Universidad Tecnológica de Pereira**, Facultad de Ingeniería.

**Integrantes:**

- Santiago Castañeda Pérez.
- Santiago Florez.
- David Fernando Benavides.

**Asignatura:** Laboratorio de Software.

---

## 📄 Licencia

Este repositorio corresponde a un proyecto académico. No se especifica una licencia de distribución independiente en esta documentación.
