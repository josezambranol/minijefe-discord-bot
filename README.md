# 🤖 MiniJefe — Bot Comunitario para Desarrolladores (24/7)

[![MiniJefe CI](https://github.com/josezambranol/minijefe-discord-bot/actions/workflows/ci.yml/badge.svg)](https://github.com/josezambranol/minijefe-discord-bot/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-blue?style=flat-square&logo=python&logoColor=white)
![Discord.py](https://img.shields.io/badge/Discord.py-v2.7-5865F2?style=flat-square&logo=discord&logoColor=white)
![AI Powered](https://img.shields.io/badge/AI-Google%20Gemini-orange?style=flat-square&logo=google&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-aiosqlite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-0b2d6b?style=flat-square)

**MiniJefe** es un bot asíncrono 24/7 en Python (`discord.py` + `aiosqlite`) diseñado en producción para automatizar la gestión, moderación y seguimiento de tareas en comunidades de desarrolladores y equipos académicos.

Equipado con **Google Gemini Function Calling** y generación dinámica de gráficos con **Pillow**, MiniJefe recibe a nuevos miembros con tarjetas visuales estilo terminal, administra roles en lote sin latencia (`<100ms`), modera el spam con auditoría en SQLite, organiza agendas diarias y permite a administradores y líderes delegar tareas mediante lenguaje natural en español con **recordatorios periódicos automáticos** hasta su cierre.

<p align="center">
  <img src="./assets/welcome-card-preview.png" width="760" alt="Vista previa de tarjeta dinámica generada con Pillow por MiniJefe" />
</p>

---

## 🌟 Funcionalidades Principales

### 🎭 1. Selector de Roles de Alta Velocidad (Sin Latencia)
- **Menús desplegables (`Select Menus`) interactivos y por categorías:**
  - 💼 **Especialidades:** Frontend, Backend, Fullstack, Mobile, DevOps, UI/UX, Data & IA, QA.
  - 💻 **Lenguajes:** Java, Python, JavaScript/TypeScript, C/C++, C#, Rust, Go, PHP.
  - 🔔 **Notificaciones:** Anuncios, Proyectos & Colaboración, Eventos & Talleres.
- **Respuesta instantánea (<100ms):** Procesa selecciones por lote en memoria, eliminando la latencia y los bloqueos típicos de los bots de reacciones.
- **Vistas Persistentes:** Siguen funcionando incluso después de que el bot se reinicie o se actualice.
- **Comandos:**
  - `/panel-roles`: Publica el panel interactivo en el canal oficial de `#roles`.
  - `/crear-roles-default`: Crea automáticamente en Discord los roles dev que falten con sus colores correspondientes.

---

### 🎨 2. Tarjetas de Bienvenida Gráficas (Estilo Dev)
- **Generación dinámica de imágenes con Pillow:**
  - Renderiza una tarjeta de alta resolución (960x360 px) con fondo moderno de código y terminal.
  - Recorta el avatar del nuevo usuario en un círculo perfecto con anillo neón brillante.
  - Incluye el nombre, número de miembro oficial y un saludo personalizado con IA.
- **Comandos:**
  - `/config-bienvenida canal #canal`: Establece el canal de bienvenida.
  - `/probar-bienvenida`: Simula una bienvenida contigo mismo para previsualizar la tarjeta gráfica.

---

### 📜 3. Recursos de Comunidad y Plantillas
- **Reglamento adaptado a programadores:** Publica directrices claras sobre convivencia, formato de código (no fotos al monitor), no spam de DMs y sanciones escalonadas.
- **Comandos oficiales:**
  - `/publicar-reglas [canal]`: Publica el reglamento oficial en `#reglas`.
  - `/plantilla-proyecto`: Muestra o publica el formato estructurado para el foro `#proyectos-colaboracion`.
  - `/plantilla-roadmap`: Muestra o publica la plantilla de ruta de estudio para `#roadmaps-aprendizaje`.
  - `/plantilla-presentacion`: Muestra o publica el formato de presentación para `#presentaciones`.

---

### ⏰ 4. Recordatorios Periódicos y Tareas Delegadas
Permite a los **Administradores y Staff** asignar tareas a cualquier miembro con intervalos personalizados:
- **Por chat en lenguaje natural:**
  > `@MiniJefe recuérdale a @usuario subir el informe cada 2 horas`  
  > MiniJefe procesa la intención con IA y registra el recordatorio periódico en SQLite.
- **Por comando slash:**
  > `/recordar usuario:@pepito tarea:Optimizar queries de PostgreSQL cada_horas:2 por_md:True`
- **Botón `[✅ Marcar como Listo]`:** Completa la tarea y apaga los avisos automáticamente.
- **Botón `[🛑 Cancelar]`:** Exclusivo para Administradores, Staff o el creador de la tarea.
- **Gestión:** `/recordatorios-activos`, `/tarea-lista [id]`, `/tarea-cancelar [id]`.

---

### 🧠 5. Inteligencia Artificial (Gemini) y Charla Viva
- **Mención directa:** Menciona a `@MiniJefe` para consultas técnicas rápidas, soporte del servidor o gestión conversacional de tareas con fallback determinista offline cuando no hay cuota de API.
- **Reconocimiento de roles y contexto:** Adapta el tono de respuesta según los permisos del miembro (Fundador/Admin, Staff o Comunidad).
- **Personalidades:** `/personalidad [amigable | jefe_motivador | programador | tranquilo]`.
- **Comando:** `/hablar [mensaje]`.

---

### 🛡️ 6. Escudo Anti-Spam y Limpieza
- Detecta ráfagas (flood), mensajes idénticos repetidos, mayúsculas sostenidas y menciones masivas.
- Responde con avisos amigables que se auto-eliminan a los 12 segundos.
- **Comandos:**
  - `/limpiar cantidad:10 usuario:@usuario`: Purga mensajes del canal.
  - `@MiniJefe borra 5 mensajes`: Orden rápida por chat para moderadores.
  - `/config-antispam activar:True`: Activa o desactiva la protección.

---

### 📅 7. Agenda Comunitaria & Briefing Matutino
- Cada mañana publica un briefing con IA con saludo motivador y retos de programación.
- **Comandos:** `/plan-agregar`, `/plan-hoy`, `/config-plan-diario`.

---

### ⏱️ 8. Control de Horas, Tabla de Clasificación y Antigüedad en el Servidor
Registra automáticamente el tiempo que los miembros pasan en las salas de voz y proyectos comunitarios:
- **Seguimiento Automático 24/7:**
  - Registra las entradas y salidas de voz sin requerir comandos manuales.
  - Suma en vivo los segundos de llamadas activas para reflejar estadísticas en tiempo real.
  - Ignora automáticamente los canales AFK configurados en Discord.
- **Tabla de Clasificación (`Leaderboard`):**
  - Muestra el Top 10 con medallas (🥇, 🥈, 🥉), tiempo acumulado en formato dev (`48h 25m`) y estado en directo (🟢 *En voz: #sala*).
  - Paginación interactiva con botones para navegar por todos los miembros.
- **Perfil de Tiempo del Usuario:**
  - Mide las **horas totales registradas en salas/actividades** del servidor.
  - Muestra la **antigüedad en el servidor** (días, meses o años desde su fecha de ingreso `joined_at`).
  - Asigna rangos de constancia técnica (🌱 *Iniciando*, 💻 *Activo*, ⚡ *Constante*, 🔥 *Dedicado*, 💎 *Tech Lead*, 👑 *Leyenda*).
- **Comandos Oficiales:**
  - `/top-horas [pagina]`: Visualiza la tabla de clasificación con paginación interactiva.
  - `/horas [usuario]`: Consulta tu tiempo total, rango, antigüedad y estado en vivo (o el de otro miembro).
  - `/panel-horas [canal]`: Publica el panel interactivo persistente con botones directos `[🏆 Ver Clasificación]` y `[⏱️ Mis Horas]`.
  - `/horas-admin sumar [usuario] [horas] [minutos]`: Suma tiempo manualmente a un miembro.
  - `/horas-admin restar [usuario] [horas] [minutos]`: Descuenta tiempo si hubo un error.
  - `/horas-admin reiniciar-usuario [usuario]`: Restablece el contador de un miembro.
  - `/horas-admin reiniciar-servidor confirmar:True`: Restablece todas las estadísticas del servidor.
- **Por Chat IA:**
  - Pregúntale a MiniJefe: `@MiniJefe cuántas horas llevo?` o `@MiniJefe quién tiene más horas?`.

---

## 🚀 Despliegue y Ejecución

### Ejecución Local en Windows
```powershell
.\iniciar_bot.bat
```
O bien:
```powershell
.\.venv\Scripts\python bot.py
```

### Ejecutar Pruebas Unitarias
```powershell
.\.venv\Scripts\python test_bot.py
```

### Despliegue en Render.com (24/7)
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `python bot.py`
- **Variables de Entorno (Environment Variables):**
  - `DISCORD_TOKEN`: Token de Discord Developer Portal
  - `GEMINI_API_KEY`: API Key de Google AI Studio
  - `PORT`: 8080 (servidor web interno de salud incluido)
