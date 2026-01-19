# Sistema Web de Gestión para Veterinaria

Sistema web integral para la gestión de clínicas veterinarias con control de acceso por roles, autenticación de usuarios y chatbot asistente para consultas. Permite administrar citas, historiales clínicos, inventario de medicamentos y gestión de clientes/mascotas.

## Descripción

Este sistema facilita la administración completa de una clínica veterinaria, desde la gestión de citas y expedientes médicos hasta el control de inventario y atención al cliente. Incluye un chatbot inteligente que responde consultas frecuentes sobre servicios, horarios y cuidados básicos de mascotas, mejorando la experiencia del usuario.

## Características

- **Autenticación y Autorización**: Sistema de login con roles diferenciados
- **Gestión de Citas**: Programación, edición y seguimiento de citas veterinarias
- **Historiales Clínicos**: Registro completo de consultas, diagnósticos y tratamientos
- **Gestión de Mascotas**: Base de datos de pacientes con información detallada
- **Gestión de Clientes**: Administración de propietarios y sus datos de contacto
- **Control de Inventario**: Seguimiento de medicamentos, insumos y productos
- **Chatbot Asistente**: Respuestas automáticas a consultas frecuentes
- **Reportes**: Generación de informes de actividad y estadísticas
- **Panel Personalizado**: Interfaz adaptada según el rol del usuario

## Roles y Permisos

### Administrador
- Acceso completo al sistema
- Gestión de usuarios y roles
- Configuración del sistema
- Reportes y estadísticas completas
- Gestión de inventario
- Administración de citas y clientes

### Veterinario
- Gestión de historiales clínicos
- Registro de consultas y diagnósticos
- Prescripción de tratamientos
- Visualización de citas asignadas
- Acceso a información de mascotas y clientes
- Consulta de inventario de medicamentos

### Recepcionista
- Programación y gestión de citas
- Registro de nuevos clientes y mascotas
- Actualización de información de contacto
- Visualización de agenda veterinaria
- Acceso al chatbot para orientación al cliente

## Tecnologías

- **Frontend**: HTML5, CSS3, JavaScript
- **Backend**: Node.js, Express.js (o tu stack específico)
- **Base de Datos**: MongoDB / MySQL / PostgreSQL
- **Autenticación**: JWT (JSON Web Tokens)
- **Chatbot**: Dialogflow / Rasa / Custom NLP
- **API**: RESTful API

## Requisitos

- Node.js >= 14.x
- npm >= 6.x
- MongoDB >= 4.x (o el motor de BD que uses)
- Navegador web moderno

## Instalación

1. Clona el repositorio:
```bash
git clone https://github.com/tu-usuario/veterinaria-sistema.git
cd veterinaria-sistema
```

2. Instala las dependencias:
```bash
npm install
```

3. Configura las variables de entorno:
```bash
cp .env.example .env
```

Edita `.env` con tus configuraciones:
```
PORT=3000
DB_URI=mongodb://localhost:27017/veterinaria
JWT_SECRET=tu_clave_secreta
CHATBOT_API_KEY=tu_api_key
```

4. Inicia la base de datos:
```bash
# Para MongoDB
mongod
```

5. Ejecuta las migraciones (si aplica):
```bash
npm run migrate
```

6. Inicia el servidor:
```bash
npm run dev
```

7. Accede a la aplicación:
```
http://localhost:3000
```

## Uso

### Usuarios Predeterminados
```
Administrador:
- Usuario: admin@veterinaria.com
- Contraseña: admin123

Veterinario:
- Usuario: vet@veterinaria.com
- Contraseña: vet123

Recepcionista:
- Usuario: recepcion@veterinaria.com
- Contraseña: recep123
```

### Funcionalidades Principales

#### Gestión de Citas
- Crear nuevas citas con fecha, hora y veterinario asignado
- Editar citas existentes
- Cancelar o reagendar citas
- Ver calendario de citas por día/semana/mes
- Notificaciones de recordatorio

#### Historiales Clínicos
- Crear expediente inicial de mascota
- Registrar consultas con síntomas y diagnóstico
- Documentar tratamientos y medicamentos prescritos
- Adjuntar archivos (análisis, radiografías)
- Historial completo de visitas

#### Gestión de Mascotas
- Registro de nuevas mascotas
- Información detallada: especie, raza, edad, peso
- Asociación con propietarios
- Historial de vacunación
- Alergias y condiciones especiales

#### Chatbot Asistente
- Consultas sobre servicios disponibles
- Información de horarios de atención
- Preguntas frecuentes sobre cuidados de mascotas
- Orientación para emergencias
- Costos de servicios básicos

#### Inventario
- Registro de medicamentos e insumos
- Control de stock y alertas de bajo inventario
- Registro de entradas y salidas
- Fechas de vencimiento
- Proveedores

## Estructura del Proyecto
```
├── client/               # Frontend
│   ├── public/          # Archivos estáticos
│   ├── src/
│   │   ├── components/  # Componentes reutilizables
│   │   ├── pages/       # Páginas principales
│   │   ├── services/    # Servicios API
│   │   └── utils/       # Utilidades
├── server/              # Backend
│   ├── controllers/     # Controladores
│   ├── models/          # Modelos de datos
│   ├── routes/          # Rutas de la API
│   ├── middleware/      # Middleware (auth, validación)
│   └── config/          # Configuración
├── chatbot/             # Configuración del chatbot
├── .env.example         # Variables de entorno ejemplo
├── package.json         # Dependencias del proyecto
└── README.md           # Documentación
```

## API Endpoints

### Autenticación
```
POST /api/auth/register  - Registrar usuario
POST /api/auth/login     - Iniciar sesión
GET  /api/auth/profile   - Obtener perfil de usuario
```

### Citas
```
GET    /api/citas           - Listar todas las citas
POST   /api/citas           - Crear nueva cita
GET    /api/citas/:id       - Obtener cita específica
PUT    /api/citas/:id       - Actualizar cita
DELETE /api/citas/:id       - Cancelar cita
```

### Mascotas
```
GET    /api/mascotas        - Listar mascotas
POST   /api/mascotas        - Registrar mascota
GET    /api/mascotas/:id    - Obtener información de mascota
PUT    /api/mascotas/:id    - Actualizar datos de mascota
```

### Historiales
```
GET    /api/historiales/:mascotaId  - Obtener historial completo
POST   /api/historiales             - Crear registro médico
PUT    /api/historiales/:id         - Actualizar registro
```

### Chatbot
```
POST   /api/chatbot/message  - Enviar mensaje al chatbot
GET    /api/chatbot/history  - Historial de conversación
```

## Seguridad

- Autenticación mediante JWT
- Encriptación de contraseñas con bcrypt
- Validación de datos en frontend y backend
- Protección contra inyección SQL
- CORS configurado
- Rate limiting en endpoints críticos
- Sanitización de inputs

## Contribución

1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/nueva-funcionalidad`)
3. Commit tus cambios (`git commit -m 'Agregar nueva funcionalidad'`)
4. Push a la rama (`git push origin feature/nueva-funcionalidad`)
5. Abre un Pull Request

## Roadmap

- [ ] Integración con sistema de pagos
- [ ] Aplicación móvil (React Native)
- [ ] Notificaciones por email/SMS
- [ ] Integración con laboratorios externos
- [ ] Sistema de telemedicina
- [ ] Portal del cliente
- [ ] Historial de vacunación automatizado

## Autor

Juan Felipe Garavito

## Licencia

Este proyecto está bajo la Licencia MIT.

## Soporte

Para reportar problemas o sugerir mejoras:
- Abre un issue en GitHub
- Contacta al equipo de desarrollo

---

**Nota**: Este proyecto está en desarrollo continuo. Algunas funcionalidades pueden estar en fase de implementación.
