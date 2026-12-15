import discord
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import pytz

# Paleta de colores sobria y profesional para MiniJefe
COLOR_SUCCESS = 0x2ECC71  # Verde confirmación
COLOR_WARNING = 0xF39C12  # Ámbar advertencia
COLOR_DANGER  = 0xE74C3C  # Rojo alerta
COLOR_INFO    = 0x3B82F6  # Azul técnico
COLOR_PURPLE  = 0x6366F1  # Índigo
COLOR_DARK    = 0x1E293B  # Gris pizarra oscuro (sobrio y sin ruido)
COLOR_PRIMARY = 0x1E293B  # Pizarra ejecutivo principal
COLOR_CYAN    = 0x0EA5E9  # Azul acero

def get_discord_timestamp_str(date_iso: str, tz_name: str = "America/Bogota") -> str:
    """Convierte una fecha ISO a tag de timestamp relativo de Discord (<t:UNIX:R>)."""
    try:
        tz = pytz.timezone(tz_name)
        dt = datetime.fromisoformat(date_iso)
        if dt.tzinfo is None:
            dt = tz.localize(dt)
        else:
            dt = dt.astimezone(tz)
        unix_ts = int(dt.timestamp())
        return f"<t:{unix_ts}:R>"
    except Exception:
        return ""

def create_server_rules_embeds() -> List[discord.Embed]:
    """Crea el reglamento oficial en un solo bloque conciso, con reglas de una sola línea fáciles de leer."""
    embed = discord.Embed(
        title="REGLAS DEL SERVIDOR",
        description=(
            "Comunidad enfocada en desarrollo de software, aprendizaje y creación de proyectos.\n\n"
            "**1. Respeto profesional:** Trato cordial con todos sin importar su nivel de experiencia; cero insultos, acoso o toxicidad.\n\n"
            "**2. Consultas directas:** Explica tu problema de código directamente usando bloques de texto o repositorios, sin subir fotos borrosas de celular.\n\n"
            "**3. Cero credenciales:** Nunca publiques claves de API, archivos `.env`, tokens ni contraseñas en ningún canal.\n\n"
            "**4. Orden de canales:** Publica cada tema en su canal correspondiente y mantén la prioridad en programación.\n\n"
            "**5. Proyectos:** Toda búsqueda de equipo o propuesta debe publicarse en el canal de proyectos indicando tecnologías y objetivo.\n\n"
            "**6. Cero spam:** Prohibido el spam, la autopromoción no autorizada y enviar mensajes privados (DM) con fines comerciales.\n\n"
            "**7. Ética y legalidad:** Prohibido compartir malware, piratería, exploits o contenido ilegal.\n\n"
            "**8. Sanciones:** El incumplimiento de estas reglas conlleva advertencia, silencio temporal o expulsión del servidor."
        ),
        color=COLOR_DARK
    )
    embed.set_footer(text="Normativa oficial • Lectura rápida y cumplimiento obligatorio")
    return [embed]

def create_project_template_embed() -> discord.Embed:
    """Plantilla limpia y estructurada para la publicación de proyectos."""
    raw_template = (
        "```markdown\n"
        "NOMBRE DEL PROYECTO: [Nombre o título provisional]\n"
        "MODALIDAD: [Aprendizaje / Open Source / Portafolio / Freelance / Startup]\n"
        "RESUMEN TÉCNICO: [Descripción clara del problema que resuelve y su alcance]\n\n"
        "ARQUITECTURA Y STACK:\n"
        "- Backend: [Ej: Java 21, Spring Boot, Python, Node.js]\n"
        "- Frontend: [Ej: React, Angular, Next.js, Flutter]\n"
        "- Datos e Infraestructura: [Ej: PostgreSQL, Docker, Linux, AWS]\n\n"
        "PERFILES REQUERIDOS:\n"
        "- [Ej: 1 Desarrollador Backend con conocimientos en APIs REST]\n"
        "- [Ej: 1 Desarrollador Frontend para integración de interfaz]\n\n"
        "DEDICACIÓN ESTIMADA: [Ej: 6 horas semanales]\n"
        "REPOSITORIO O DOCUMENTACIÓN: [Enlace opcional a GitHub o documento de diseño]\n"
        "CONTACTO: [Responder en este canal o abrir hilo de seguimiento]\n"
        "```"
    )
    embed = discord.Embed(
        title="ESTÁNDAR PARA PUBLICACIÓN Y BÚSQUEDA DE PROYECTOS",
        description=(
            "Este espacio está destinado a presentar propuestas de desarrollo, buscar colaboradores técnicos y "
            "compartir avances de proyectos de software.\n\n"
            "Para publicar una convocatoria, copia y completa la siguiente estructura:\n"
            f"{raw_template}"
        ),
        color=COLOR_DARK
    )
    embed.set_footer(text="Desarrollo de Proyectos • Estructura técnica obligatoria")
    return embed

def create_roadmap_template_embed() -> discord.Embed:
    """Plantilla sobria para compartir rutas de aprendizaje en la categoría Estudio."""
    raw_template = (
        "```markdown\n"
        "OBJETIVO PROFESIONAL: [Ej: Backend Developer con Java y Spring Boot]\n"
        "NIVEL ACTUAL: [Inicial / Intermedio / Avanzado]\n\n"
        "ETAPAS DEL PLAN DE ESTUDIO:\n"
        "1. [Completado] Fundamentos del lenguaje, estructuras de datos y POO\n"
        "2. [En curso] Desarrollo de servicios REST, Spring Boot y seguridad\n"
        "3. [Pendiente] Modelado de bases de datos SQL, optimización y ORM\n"
        "4. [Pendiente] Pruebas unitarias, contenedores Docker y despliegue\n\n"
        "FUENTES Y DOCUMENTACIÓN:\n"
        "- [Libros, documentación oficial o cursos técnicos que estás utilizando]\n\n"
        "PROYECTO DE PRÁCTICA ACTUAL:\n"
        "- [Qué estás construyendo para aplicar lo estudiado]\n"
        "```"
    )
    embed = discord.Embed(
        title="GUÍA Y FORMATO DE ROADMAPS DE ESTUDIO",
        description=(
            "Utiliza este canal para documentar tu plan de formación técnica, compartir tu progreso y recibir "
            "recomendaciones de arquitectura o bibliografía por parte de otros desarrolladores.\n\n"
            "Formato de referencia sugerido:\n"
            f"{raw_template}"
        ),
        color=COLOR_DARK
    )
    embed.set_footer(text="Área de Estudio • Planificación y formación continua")
    return embed

def create_presentation_template_embed() -> discord.Embed:
    """Plantilla formal y directa para el canal de presentaciones."""
    raw_template = (
        "```markdown\n"
        "Nombre o alias: [Cómo prefieres que te llamen]\n"
        "Perfil actual: [Ej: Estudiante de Ingeniería / Backend Developer / Autodidacta]\n"
        "Tecnologías principales: [Ej: Java, Python, TypeScript, SQL, Git]\n"
        "Enfoque actual: [Qué tecnología o arquitectura estás profundizando]\n"
        "Interés en la comunidad: [Ej: Colaborar en proyectos, estudio técnico, código abierto]\n"
        "GitHub o Portafolio: [Enlace opcional]\n"
        "```"
    )
    embed = discord.Embed(
        title="PRESENTACIÓN DE INTEGRANTES",
        description=(
            "Espacio para que los miembros se presenten ante la comunidad técnica y den a conocer las tecnologías "
            "con las que trabajan.\n\n"
            "Estructura de referencia:\n"
            f"{raw_template}\n"
            "**Ejemplo de presentación:**\n"
            "> Nombre: Carlos\n"
            "> Perfil actual: Desarrollador Backend\n"
            "> Tecnologías principales: Java, Spring Boot, PostgreSQL y Docker.\n"
            "> Enfoque actual: Arquitectura de microservicios y pruebas automatizadas.\n"
            "> Interés en la comunidad: Participar en proyectos colaborativos y compartir recursos técnicos."
        ),
        color=COLOR_DARK
    )
    embed.set_footer(text="Comunidad de Desarrollo • Presentaciones")
    return embed

def create_roles_panel_embed() -> discord.Embed:
    """Embed limpio y directo para el panel de asignación de roles."""
    embed = discord.Embed(
        title="CONFIGURACIÓN DE PERFIL Y ROLES TÉCNICOS",
        description=(
            "Selecciona tus áreas de desarrollo, lenguajes principales y preferencias de notificación para identificar "
            "tu perfil técnico dentro del servidor.\n\n"
            "**Instrucciones de uso:**\n"
            "1. Abre cualquiera de los menús desplegables inferiores y elige las opciones que correspondan a tu perfil.\n"
            "2. **Asignar o retirar un rol:** Si seleccionas un rol que no tienes, se te asignará de inmediato. "
            "Si seleccionas un rol que ya posees, se te retirará automáticamente.\n"
            "3. **Restablecer perfil:** Si deseas retirar todos tus roles técnicos de una sola vez, utiliza el botón **Retirar todos mis roles**."
        ),
        color=COLOR_DARK
    )
    embed.add_field(
        name="1. Especialidades de Ingeniería",
        value="Frontend, Backend, Fullstack, Mobile, DevOps & Cloud, UI/UX, Data & IA, QA & Testing.",
        inline=False
    )
    embed.add_field(
        name="2. Lenguajes y Tecnologías",
        value="Java, Spring Boot, Python, JavaScript / TypeScript, C / C++, C# / .NET, Go, SQL.",
        inline=False
    )
    embed.add_field(
        name="3. Avisos de Actividad",
        value="Notificaciones Anuncios, Notificaciones Proyectos, Notificaciones Eventos.",
        inline=False
    )
    embed.set_footer(text="Gestión de Perfil • Actualización instantánea")
    return embed

def create_anniversary_embed(member: discord.Member, years: int, joined_date: datetime) -> discord.Embed:
    """Crea un embed sobrio y conmemorativo para el aniversario de un miembro en la comunidad."""
    guild = member.guild
    plural = "año" if years == 1 else "años"
    formatted_date = f"{joined_date.day:02d}/{joined_date.month:02d}/{joined_date.year}"

    embed = discord.Embed(
        title=f"Reconocimiento de Aniversario — {member.display_name}",
        description=(
            f"Hoy celebramos el aniversario de {member.mention} en **{guild.name}**.\n\n"
            f"Cumple **{years} {plural}** formando parte de esta familia y comunidad de desarrollo.\n\n"
            f"> *Agradecemos tu permanencia, constancia y contribución al crecimiento de este espacio.*"
        ),
        color=0xD4AF37
    )
    embed.add_field(
        name="Trayectoria",
        value=f"**{years} {plural}** en la comunidad",
        inline=True
    )
    embed.add_field(
        name="Fecha de ingreso",
        value=f"`{formatted_date}`",
        inline=True
    )
    if member.display_avatar:
        embed.set_thumbnail(url=member.display_avatar.url)
    embed.set_footer(
        text=f"{guild.name} • Mérito y Agradecimiento",
        icon_url=guild.icon.url if guild.icon else None
    )
    return embed


# ===================================================================
# FORMATO Y EMBEDS DE REGISTRO DE HORAS Y TABLA DE CLASIFICACIÓN
# ===================================================================

def format_seconds_human(seconds: int, detailed: bool = False) -> str:
    """Convierte segundos a un formato amigable y legible (ej: '48h 20m' o '1h 15m 30s')."""
    sec = max(0, int(seconds))
    hours = sec // 3600
    minutes = (sec % 3600) // 60
    s = sec % 60

    if detailed:
        if hours > 0:
            return f"{hours}h {minutes:02d}m {s:02d}s"
        if minutes > 0:
            return f"{minutes}m {s:02d}s"
        return f"{s}s"
    else:
        if hours > 0:
            return f"{hours}h {minutes:02d}m"
        if minutes > 0:
            return f"{minutes}m"
        return f"{s}s"


def format_membership_duration(joined_at: Optional[datetime]) -> Tuple[str, str]:
    """Retorna el tiempo transcurrido desde que el usuario se unió y la fecha formateada."""
    if not joined_at:
        return ("No disponible", "Fecha desconocida")

    try:
        if joined_at.tzinfo is None:
            joined_at = joined_at.replace(tzinfo=pytz.UTC)
        now = datetime.now(pytz.UTC)
        diff = now - joined_at
        days = max(0, diff.days)
        formatted_date = f"{joined_at.day:02d}/{joined_at.month:02d}/{joined_at.year}"

        if days >= 365:
            years = days // 365
            rem_months = (days % 365) // 30
            txt = f"{years} año{'s' if years != 1 else ''}"
            if rem_months > 0:
                txt += f" y {rem_months} mes{'es' if rem_months != 1 else ''}"
            return (txt, formatted_date)
        elif days >= 30:
            months = days // 30
            rem_days = days % 30
            txt = f"{months} mes{'es' if months != 1 else ''}"
            if rem_days > 0:
                txt += f" y {rem_days} día{'s' if rem_days != 1 else ''}"
            return (txt, formatted_date)
        else:
            return (f"{days} día{'s' if days != 1 else ''}", formatted_date)
    except Exception:
        return ("No disponible", "Fecha desconocida")


def get_dev_activity_tier(total_seconds: int) -> Dict[str, Any]:
    """Determina la categoría o rango de constancia del usuario según sus horas acumuladas."""
    hours = max(0, total_seconds) / 3600.0
    if hours >= 100:
        return {
            "badge": "👑",
            "name": "Leyenda del Servidor",
            "desc": "100+ horas acumuladas de participación comunitaria",
            "color": 0xD4AF37
        }
    elif hours >= 50:
        return {
            "badge": "💎",
            "name": "Tech Lead Comunitario",
            "desc": "50+ horas de presencia técnica y colaboración",
            "color": 0x9B59B6
        }
    elif hours >= 25:
        return {
            "badge": "🔥",
            "name": "Hacker Dedicado",
            "desc": "25+ horas de constancia y trabajo en el servidor",
            "color": 0xE67E22
        }
    elif hours >= 10:
        return {
            "badge": "⚡",
            "name": "Desarrollador Constante",
            "desc": "10+ horas de actividad en salas y proyectos",
            "color": 0x3498DB
        }
    elif hours >= 2:
        return {
            "badge": "💻",
            "name": "Programador Activo",
            "desc": "2+ horas de presencia comunitaria",
            "color": 0x2ECC71
        }
    else:
        return {
            "badge": "🌱",
            "name": "Miembro Iniciando",
            "desc": "Primeras horas de trayectoria en el servidor",
            "color": 0x95A5A6
        }


def create_leaderboard_embed(
    guild: discord.Guild,
    top_users: List[Dict[str, Any]],
    total_guild_seconds: int,
    page: int = 1,
    page_size: int = 10,
    total_users_count: int = 0
) -> discord.Embed:
    """Crea un embed profesional con la tabla de clasificación de horas registradas en el servidor."""
    total_time_str = format_seconds_human(total_guild_seconds)
    total_pages = max(1, (total_users_count + page_size - 1) // page_size) if total_users_count > 0 else 1

    embed = discord.Embed(
        title="🏆 TABLA DE CLASIFICACIÓN — HORAS EN EL SERVIDOR",
        description=(
            f"Registro oficial de horas y tiempo acumulado de los usuarios en **{guild.name}**.\n"
            f"*El tiempo se contabiliza automáticamente al participar en salas y canales de voz del servidor.*\n"
        ),
        color=COLOR_DARK
    )

    if not top_users:
        embed.description += "\n\n*(Aún no hay horas registradas en el servidor. Conéctate a un canal de voz para empezar a sumar tiempo).* "
    else:
        medals = {1: "🥇", 2: "🥈", 3: "🥉"}
        lines = []

        for user in top_users:
            rank = user.get("rank", 1)
            uid = user["user_id"]
            sec = user.get("effective_total_seconds", user.get("total_seconds", 0))
            time_str = format_seconds_human(sec)
            tier = get_dev_activity_tier(sec)

            # Obtener nombre o mención del miembro
            member = guild.get_member(uid) if hasattr(guild, "get_member") else None
            user_display = member.display_name if member else f"Usuario #{uid}"
            user_tag = f"**{user_display}**"

            medal_icon = medals.get(rank, f"`#{rank:02d}`")

            # Indicador de estado en vivo
            status_tag = ""
            if user.get("is_active_now"):
                ch_id = user.get("active_channel_id")
                ch = guild.get_channel(ch_id) if (ch_id and hasattr(guild, "get_channel")) else None
                ch_name = ch.name if ch else "Voz"
                live_time = format_seconds_human(user.get("current_session_seconds", 0))
                status_tag = f" — 🟢 *En voz: #{ch_name} ({live_time})*"

            line = f"{medal_icon} {user_tag} • `{time_str}` {tier['badge']}{status_tag}"
            lines.append(line)

        embed.add_field(
            name="Top Miembros por Horas Registradas",
            value="\n".join(lines),
            inline=False
        )

    # Resumen de estadísticas
    embed.add_field(
        name="📊 Resumen Comunitario",
        value=(
            f"👥 **Miembros con Registro:** `{total_users_count}`\n"
            f"⏱️ **Tiempo Total Colectivo:** `{total_time_str}`"
        ),
        inline=False
    )

    embed.set_footer(
        text=f"Página {page}/{total_pages} • MiniJefe Tiempo & Clasificación • 24/7",
        icon_url=guild.icon.url if guild.icon else None
    )
    return embed


def create_user_time_embed(
    member: discord.Member,
    user_data: Dict[str, Any],
    rank: int,
    total_ranked: int,
    active_channel_name: Optional[str] = None
) -> discord.Embed:
    """Crea un embed detallado con el perfil de tiempo del usuario y su antigüedad en el servidor."""
    guild = member.guild
    total_sec = user_data.get("effective_total_seconds", user_data.get("total_seconds", 0))
    time_str = format_seconds_human(total_sec, detailed=True)
    sessions = user_data.get("sessions_count", 0)
    is_active = user_data.get("is_active_now", False)
    tier = get_dev_activity_tier(total_sec)

    # Cálculo de antigüedad en el servidor
    tenure_str, joined_date_str = format_membership_duration(member.joined_at)
    joined_unix = int(member.joined_at.timestamp()) if member.joined_at else None
    joined_relative = f"<t:{joined_unix}:R>" if joined_unix else "No disponible"

    rank_str = f"**#{rank}** de `{total_ranked}` miembros" if rank > 0 else "*Sin clasificar*"

    embed = discord.Embed(
        title=f"⏱️ REGISTRO DE HORAS — {member.display_name}",
        description=(
            f"Historial oficial de tiempo y permanencia en la comunidad **{guild.name}**.\n"
        ),
        color=tier["color"]
    )

    embed.add_field(
        name="⏱️ Tiempo Total Registrado",
        value=f"**`{time_str}`**",
        inline=True
    )
    embed.add_field(
        name="🏆 Posición en Clasificación",
        value=rank_str,
        inline=True
    )
    embed.add_field(
        name="🎖️ Rango de Constancia",
        value=f"{tier['badge']} **{tier['name']}**\n*{tier['desc']}*",
        inline=False
    )

    # Estado en vivo
    if is_active:
        live_dur = format_seconds_human(user_data.get("current_session_seconds", 0))
        ch_str = f"#{active_channel_name}" if active_channel_name else "Canal de voz"
        embed.add_field(
            name="🎙️ Estado de Conexión en Vivo",
            value=f"🟢 **Conectado en {ch_str}**\n*Sesión actual activa: `{live_dur}`*",
            inline=False
        )
    else:
        embed.add_field(
            name="🎙️ Estado de Conexión",
            value="⚪ **Desconectado de canales de voz**",
            inline=False
        )

    # Antigüedad en el servidor
    embed.add_field(
        name="📅 Antigüedad en el Servidor",
        value=(
            f"• **Tiempo como Miembro:** `{tenure_str}`\n"
            f"• **Fecha de Ingreso:** `{joined_date_str}` ({joined_relative})\n"
            f"• **Sesiones Registradas:** `{sessions} conexiones`"
        ),
        inline=False
    )

    if member.display_avatar:
        embed.set_thumbnail(url=member.display_avatar.url)

    embed.set_footer(
        text=f"{guild.name} • Sistema de Asistencia de MiniJefe",
        icon_url=guild.icon.url if guild.icon else None
    )
    return embed


def create_time_panel_embed(
    guild: discord.Guild,
    total_seconds: int,
    tracked_members_count: int
) -> discord.Embed:
    """Embed para el panel interactivo permanente en el canal de clasificación."""
    total_hours_str = format_seconds_human(total_seconds)

    embed = discord.Embed(
        title="🎙️ PANEL DE ASISTENCIA Y CLASIFICACIÓN DE HORAS",
        description=(
            f"Bienvenido al registro de actividad de **{guild.name}**.\n\n"
            "**¿Cómo funciona?**\n"
            "• **Registro Automático:** Cada vez que te unes a un canal de voz, MiniJefe contabiliza tus horas y minutos de forma precisa.\n"
            "• **Tabla de Clasificación:** Los miembros con mayor constancia ascienden en el ranking de la comunidad.\n"
            "• **Rangos Técnicos:** Desbloquea reconocimientos de constancia desde *Miembro Iniciando* hasta *Leyenda del Servidor*.\n\n"
            "Haz clic en los botones inferiores para consultar tu tiempo acumulado o ver la tabla de clasificación."
        ),
        color=COLOR_DARK
    )

    embed.add_field(
        name="📊 Estadísticas Globales del Servidor",
        value=(
            f"⏱️ **Tiempo Total Registrado:** `{total_hours_str}`\n"
            f"👥 **Usuarios Participantes:** `{tracked_members_count}` miembros"
        ),
        inline=False
    )

    embed.set_footer(
        text="MiniJefe • Tablero Oficial de Horas y Asistencia",
        icon_url=guild.icon.url if guild.icon else None
    )
    return embed
