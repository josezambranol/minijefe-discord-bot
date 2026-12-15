import discord
from discord.ext import commands
from discord import app_commands
import random
import time
import re
import logging
from collections import defaultdict, deque
from typing import Dict, Deque, Optional

from database import (
    get_guild_settings,
    update_guild_setting,
    add_periodic_reminder,
    get_user_voice_data,
    get_user_voice_rank,
    get_top_voice_users
)
from utils.ai_service import ask_gemini_smart, ask_gemini
from utils.embeds import (
    COLOR_INFO,
    COLOR_SUCCESS,
    COLOR_WARNING,
    format_seconds_human,
    format_membership_duration
)
from utils.reporting import log_to_reports
from cogs.periodic_reminders_cog import PeriodicReminderActionView, format_interval

logger = logging.getLogger("MiniJefe.AIChat")

class AIChatCog(commands.Cog, name="IA y Gestión Inteligente"):
    """Permite interactuar con MiniJefe, resolver dudas y agendar tareas automáticamente con IA."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.channel_conversations: Dict[int, Deque[dict]] = defaultdict(lambda: deque(maxlen=8))
        self.user_last_ai_time: Dict[int, float] = {}

    def clean_mentions(self, content: str) -> str:
        """Remueve menciones al bot del texto para pasarlo limpio a la IA."""
        if not self.bot.user:
            return content
        clean = content.replace(f"<@{self.bot.user.id}>", "").replace(f"<@!{self.bot.user.id}>", "").strip()
        return clean

    async def execute_task_registration(
        self,
        message: discord.Message,
        task_title: str,
        interval_minutes: int,
        target_username_hint: Optional[str] = None
    ) -> bool:
        """Registra efectivamente la tarea en la base de datos y envía el panel interactivo."""
        # 1. Determinar el usuario asignado
        target_user = message.author
        target_members = [m for m in message.mentions if m.id != self.bot.user.id]
        if target_members:
            target_user = target_members[0]
        elif target_username_hint and target_username_hint.lower() not in ["autor", "yo", "mismo", "mi"]:
            # Buscar coincidencia en el servidor
            clean_hint = target_username_hint.lower().replace("@", "").strip()
            match = discord.utils.find(lambda m: clean_hint in m.display_name.lower() or clean_hint in m.name.lower(), message.guild.members)
            if match:
                target_user = match

        # 2. Guardar en SQLite
        clean_title = task_title.strip() if task_title else "Tarea asignada por chat"
        interval_mins = max(interval_minutes or 120, 5)

        try:
            rem_id = await add_periodic_reminder(
                guild_id=message.guild.id,
                channel_id=message.channel.id,
                creator_id=message.author.id,
                assigned_user_id=target_user.id,
                title=clean_title,
                interval_minutes=interval_mins,
                send_dm=0
            )

            interval_display = format_interval(interval_mins)
            embed = discord.Embed(
                title="📋 Tarea Registrada en el Sistema",
                description=(
                    f"He registrado la siguiente tarea solicitada por {message.author.mention}:\n\n"
                    f"📌 **Tarea:** {clean_title}\n"
                    f"👤 **Asignada a:** {target_user.mention}\n"
                    f"🔄 **Frecuencia:** Cada **{interval_display}**\n\n"
                    f"*(Se enviarán recordatorios periódicos por este canal hasta que sea marcada como completada).*"
                ),
                color=COLOR_SUCCESS
            )
            embed.set_footer(text=f"ID de Tarea: #{rem_id} • Servidor: {message.guild.name}")
            view = PeriodicReminderActionView(reminder_id=rem_id, assigned_user_id=target_user.id, creator_id=message.author.id)

            await message.reply(embed=embed, view=view, mention_author=False)
            logger.info(f"Tarea #{rem_id} registrada vía IA para {target_user.display_name} en {message.guild.name}")

            # Registrar en #reportes
            try:
                await log_to_reports(
                    guild=message.guild,
                    title="Tarea Registrada vía Asistente IA",
                    description=f"Se registró la tarea **#{rem_id}** solicitada por {message.author.mention}.",
                    action_type="recordatorio",
                    user=message.author,
                    fields=[
                        ("Descripción", clean_title, False),
                        ("Asignada a", target_user.mention, True),
                        ("Frecuencia", interval_display, True)
                    ]
                )
            except Exception as e:
                logger.warning(f"Error al reportar tarea de IA en #reportes: {e}")

            return True
        except Exception as e:
            logger.error(f"Error registrando tarea vía IA: {e}", exc_info=True)
            await message.reply("❌ Ocurrió un error al registrar la tarea en la base de datos.", mention_author=False)
            return False

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        """Atiende menciones al bot y ejecuta acciones de IA o registro de tareas."""
        if message.author.bot or not message.guild:
            return
        if not self.bot.user or self.bot.user not in message.mentions:
            return

        settings = await get_guild_settings(message.guild.id)
        if not settings.get("ai_chat_enabled", 1):
            return

        clean_text = self.clean_mentions(message.content)
        author_name = message.author.display_name

        # Si solo lo mencionan sin texto
        if not clean_text:
            professional_calls = [
                f"Hola {author_name}, estoy a tu disposición en **{message.guild.name}**. ¿En qué puedo colaborarte?",
                f"Saludos {author_name}. Indícame qué consulta técnica tienes o qué tarea deseas registrar.",
                f"Hola {author_name}. ¿En qué te puedo apoyar el día de hoy?",
                f"Presente en **{message.guild.name}**. ¿Qué actividad o duda tienes?"
            ]
            await message.reply(random.choice(professional_calls), mention_author=False)
            return

        # Cooldown anti-abuso de 3 segundos por usuario para proteger la cuota de la API
        now = time.time()
        is_admin = message.author.guild_permissions.administrator
        if not is_admin:
            last_call = self.user_last_ai_time.get(message.author.id, 0)
            if now - last_call < 3.0:
                await message.reply(
                    f"⏳ Por favor espera un momento, {author_name}. Procesa las consultas con un intervalo de 3 segundos.",
                    mention_author=False
                )
                return
            self.user_last_ai_time[message.author.id] = now

        personality = settings.get("ai_personality", "profesional")
        history = list(self.channel_conversations[message.channel.id])

        # Consultar Gemini con herramientas (Function Calling)
        async with message.channel.typing():
            text_response, tool_call = await ask_gemini_smart(
                prompt=f"[{author_name}]: {clean_text}",
                personality=personality,
                chat_history=history,
                guild_name=message.guild.name,
                enable_tools=True
            )

        # 1. Si la IA detectó la intención de registrar una tarea
        if tool_call and tool_call.get("name") == "crear_recordatorio":
            args = tool_call.get("args", {})
            tarea_desc = args.get("tarea", clean_text)
            intervalo = args.get("intervalo_minutos", 120)
            usuario_hint = args.get("usuario")
            await self.execute_task_registration(message, tarea_desc, intervalo, usuario_hint)
            return

        # 2. Si no hubo llamada a herramienta, verificar si coincide con regex local de tareas (fallback seguro)
        text_lower = clean_text.lower()
        task_intent_keywords = ["recuérdale a", "recuerdale a", "ponle una tarea", "asigna una tarea", "recuérdame", "recuerdame", "anota una tarea", "registra una tarea", "pon una tarea"]
        if any(k in text_lower for k in task_intent_keywords):
            # Parsear minutos
            mins = 120
            match = re.search(r"cada\s+(\d+)\s*(hora|horas|h|minuto|minutos|min|m)", text_lower)
            if match:
                val = int(match.group(1))
                unit = match.group(2)
                mins = val * 60 if "h" in unit else max(val, 5)

            # Limpiar texto para extraer título
            clean_title = clean_text
            for k in task_intent_keywords:
                clean_title = re.sub(rf"(?i)\b{k}\b", "", clean_title)
            clean_title = re.sub(r"(?i)cada\s+(\d+)?\s*(hora|horas|h|minuto|minutos|min|m)?", "", clean_title).strip()

            await self.execute_task_registration(message, clean_title, mins)
            return

        # 3. Consultas sobre horas registradas y clasificación
        hours_query_keywords = [
            "cuantas horas", "cuántas horas", "mis horas", "mi tiempo",
            "tiempo en el servidor", "cuanto tiempo llevo", "cuánto tiempo llevo",
            "tiempo registrado"
        ]
        leaderboard_query_keywords = [
            "top horas", "tabla de clasificacion", "tabla de clasificación",
            "leaderboard", "quien tiene mas horas", "quién tiene más horas",
            "ranking de horas", "quien va de primero", "quién va de primero"
        ]

        if any(k in text_lower for k in hours_query_keywords):
            user_data = await get_user_voice_data(message.guild.id, message.author.id)
            rank, total_ranked = await get_user_voice_rank(message.guild.id, message.author.id)
            total_sec = user_data.get("effective_total_seconds", 0)
            time_str = format_seconds_human(total_sec, detailed=True)
            tenure_str, joined_date = format_membership_duration(message.author.joined_at)

            rank_text = f"puesto **#{rank}** de {total_ranked} miembros" if rank > 0 else "aún sin clasificar"
            resp = (
                f"⏱️ Hola **{author_name}**, tienes registradas **{time_str}** en el servidor ({rank_text}).\n"
                f"📅 Eres miembro de **{message.guild.name}** desde hace **{tenure_str}** (`{joined_date}`).\n\n"
                f"💡 Puedes consultar tu ficha completa con `/horas` o ver la tabla con `/top-horas`."
            )
            await message.reply(resp, mention_author=False)
            return

        if any(k in text_lower for k in leaderboard_query_keywords):
            top_users = await get_top_voice_users(message.guild.id, limit=3)
            if not top_users:
                await message.reply(
                    "🏆 Aún no hay horas registradas en la tabla de clasificación. Conéctate a un canal de voz para ser el primero.",
                    mention_author=False
                )
            else:
                medals = {1: "🥇", 2: "🥈", 3: "🥉"}
                top_lines = []
                for u in top_users:
                    m = message.guild.get_member(u["user_id"])
                    name = m.display_name if m else f"Usuario #{u['user_id']}"
                    t_str = format_seconds_human(u.get("effective_total_seconds", 0))
                    top_lines.append(f"{medals.get(u['rank'], '•')} **{name}** — `{t_str}`")

                resp = (
                    f"🏆 **Top Líderes por Horas en {message.guild.name}:**\n"
                    + "\n".join(top_lines) + "\n\n"
                    f"📊 Consulta la tabla completa con el comando `/top-horas`."
                )
                await message.reply(resp, mention_author=False)
            return

        # 4. Respuesta conversacional estándar
        if text_response:
            self.channel_conversations[message.channel.id].append({"role": "user", "content": clean_text})
            self.channel_conversations[message.channel.id].append({"role": "model", "content": text_response})

            if len(text_response) <= 2000:
                await message.reply(text_response, mention_author=False)
            else:
                chunks = [text_response[i:i+1950] for i in range(0, len(text_response), 1950)]
                for chunk in chunks:
                    await message.channel.send(chunk)

async def setup(bot: commands.Bot):
    await bot.add_cog(AIChatCog(bot))
