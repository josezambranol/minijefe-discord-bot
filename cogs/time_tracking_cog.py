import discord
from discord.ext import commands
from discord import app_commands
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone

from database import (
    record_voice_join,
    record_voice_leave,
    get_user_voice_data,
    get_top_voice_users,
    get_user_voice_rank,
    add_manual_voice_time,
    reset_user_voice_time,
    reset_all_guild_voice_time,
    get_total_guild_voice_seconds,
    get_tracked_users_count,
    clean_stale_active_sessions
)
from utils.embeds import (
    create_leaderboard_embed,
    create_user_time_embed,
    create_time_panel_embed,
    format_seconds_human,
    COLOR_SUCCESS,
    COLOR_WARNING,
    COLOR_DANGER,
    COLOR_INFO,
    COLOR_DARK
)
from utils.reporting import log_to_reports

logger = logging.getLogger("MiniJefe.TimeTracking")


class TimePanelView(discord.ui.View):
    """Vista persistente para el panel interactivo de horas y clasificación fijado en el servidor."""

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Ver Clasificación",
        style=discord.ButtonStyle.primary,
        emoji="🏆",
        custom_id="time_panel_leaderboard_btn"
    )
    async def view_leaderboard(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        if not guild:
            await interaction.response.send_message("Este comando solo puede usarse en un servidor.", ephemeral=True)
            return

        top_users = await get_top_voice_users(guild.id, limit=10, offset=0)
        total_sec = await get_total_guild_voice_seconds(guild.id)
        total_count = await get_tracked_users_count(guild.id)

        embed = create_leaderboard_embed(
            guild=guild,
            top_users=top_users,
            total_guild_seconds=total_sec,
            page=1,
            page_size=10,
            total_users_count=total_count
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(
        label="Mis Horas",
        style=discord.ButtonStyle.secondary,
        emoji="⏱️",
        custom_id="time_panel_my_hours_btn"
    )
    async def view_my_hours(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        member = interaction.user
        if not guild or not isinstance(member, discord.Member):
            await interaction.response.send_message("No se pudo obtener tu información.", ephemeral=True)
            return

        user_data = await get_user_voice_data(guild.id, member.id)
        rank, total_ranked = await get_user_voice_rank(guild.id, member.id)

        active_ch_name = None
        if user_data.get("is_active_now") and user_data.get("active_channel_id"):
            ch = guild.get_channel(user_data["active_channel_id"])
            if ch:
                active_ch_name = ch.name

        embed = create_user_time_embed(
            member=member,
            user_data=user_data,
            rank=rank,
            total_ranked=total_ranked,
            active_channel_name=active_ch_name
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(
        label="Actualizar Panel",
        style=discord.ButtonStyle.secondary,
        emoji="🔄",
        custom_id="time_panel_refresh_btn"
    )
    async def refresh_panel(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        if not guild:
            return

        total_sec = await get_total_guild_voice_seconds(guild.id)
        total_count = await get_tracked_users_count(guild.id)
        embed = create_time_panel_embed(guild, total_sec, total_count)

        try:
            await interaction.response.edit_message(embed=embed, view=self)
        except Exception:
            await interaction.response.send_message("Panel actualizado con éxito.", ephemeral=True)


class LeaderboardPaginationView(discord.ui.View):
    """Vista con paginación interactiva para navegar por la tabla de clasificación."""

    def __init__(self, guild: discord.Guild, page: int = 1, page_size: int = 10, total_count: int = 0):
        super().__init__(timeout=180)
        self.guild = guild
        self.page = page
        self.page_size = page_size
        self.total_count = total_count
        self.max_pages = max(1, (total_count + page_size - 1) // page_size) if total_count > 0 else 1
        self._update_button_states()

    def _update_button_states(self):
        self.prev_btn.disabled = (self.page <= 1)
        self.next_btn.disabled = (self.page >= self.max_pages)

    @discord.ui.button(label="Anterior", style=discord.ButtonStyle.secondary, emoji="◀️")
    async def prev_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.page > 1:
            self.page -= 1
            await self._render(interaction)

    @discord.ui.button(label="Siguiente", style=discord.ButtonStyle.secondary, emoji="▶️")
    async def next_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.page < self.max_pages:
            self.page += 1
            await self._render(interaction)

    @discord.ui.button(label="Actualizar", style=discord.ButtonStyle.primary, emoji="🔄")
    async def refresh_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._render(interaction)

    async def _render(self, interaction: discord.Interaction):
        offset = (self.page - 1) * self.page_size
        top_users = await get_top_voice_users(self.guild.id, limit=self.page_size, offset=offset)
        total_sec = await get_total_guild_voice_seconds(self.guild.id)
        self.total_count = await get_tracked_users_count(self.guild.id)
        self.max_pages = max(1, (self.total_count + self.page_size - 1) // self.page_size) if self.total_count > 0 else 1
        self._update_button_states()

        embed = create_leaderboard_embed(
            guild=self.guild,
            top_users=top_users,
            total_guild_seconds=total_sec,
            page=self.page,
            page_size=self.page_size,
            total_users_count=self.total_count
        )
        await interaction.response.edit_message(embed=embed, view=self)


class TimeTrackingCog(commands.Cog, name="Registro de Horas y Clasificación"):
    """
    Sistema automatizado de control de tiempo en el servidor:
    - Registro en vivo de horas de usuarios en canales de voz y trabajo.
    - Tabla de clasificación oficial con rangos y medallas.
    - Medición del tiempo total acumulado y antigüedad de los miembros en la comunidad.
    """

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._initialized = False

    async def sync_voice_states_on_startup(self):
        """Sincroniza y repara sesiones de voz al iniciar el bot para que no se pierdan usuarios conectados."""
        for guild in self.bot.guilds:
            connected_ids = []
            for vc in guild.voice_channels:
                for member in vc.members:
                    if not member.bot:
                        # Si no es canal AFK
                        if guild.afk_channel and vc.id == guild.afk_channel.id:
                            continue
                        connected_ids.append(member.id)
                        await record_voice_join(guild.id, member.id, vc.id)

            # Limpiar sesiones huérfanas en la base de datos
            try:
                cleaned = await clean_stale_active_sessions(guild.id, connected_ids)
                if cleaned > 0:
                    logger.info(f"Limpiadas {cleaned} sesiones de voz huérfanas en '{guild.name}'.")
            except Exception as e:
                logger.warning(f"Error al limpiar sesiones huérfanas en {guild.name}: {e}")

    @commands.Cog.listener()
    async def on_ready(self):
        if not self._initialized:
            self._initialized = True
            await self.sync_voice_states_on_startup()
            logger.info("Sistema de registro de horas y clasificación de MiniJefe sincronizado.")

    @commands.Cog.listener()
    async def on_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState
    ):
        """Detecta entradas, salidas y cambios de canal de voz para contabilizar el tiempo con exactitud."""
        if member.bot:
            return

        guild = member.guild
        if not guild:
            return

        afk_id = guild.afk_channel.id if guild.afk_channel else None

        # 1. El usuario se unió a un canal de voz
        if before.channel is None and after.channel is not None:
            if afk_id and after.channel.id == afk_id:
                return  # Ignorar canal AFK
            await record_voice_join(guild.id, member.id, after.channel.id)
            logger.debug(f"{member.display_name} se conectó a voz: #{after.channel.name}")

        # 2. El usuario se desconectó completamente de voz
        elif before.channel is not None and after.channel is None:
            dur = await record_voice_leave(guild.id, member.id)
            logger.debug(f"{member.display_name} salió de voz tras {dur}s.")

        # 3. El usuario cambió de canal de voz
        elif before.channel is not None and after.channel is not None and before.channel.id != after.channel.id:
            # Caso A: Cambió hacia AFK (pausar/cerrar sesión)
            if afk_id and after.channel.id == afk_id:
                await record_voice_leave(guild.id, member.id)
            # Caso B: Salió de AFK hacia un canal normal (iniciar sesión)
            elif afk_id and before.channel.id == afk_id:
                await record_voice_join(guild.id, member.id, after.channel.id)
            # Caso C: Cambio normal de sala (cerrar anterior y abrir nueva en el nuevo canal)
            else:
                await record_voice_leave(guild.id, member.id)
                await record_voice_join(guild.id, member.id, after.channel.id)

    # =========================================================================
    # COMANDOS SLASH (/) PÚBLICOS
    # =========================================================================

    @app_commands.command(
        name="top-horas",
        description="Muestra la tabla de clasificación con los miembros que más horas tienen en el servidor"
    )
    @app_commands.describe(
        pagina="Número de página de la tabla de clasificación (por defecto: 1)"
    )
    async def top_horas(self, interaction: discord.Interaction, pagina: Optional[int] = 1):
        """Consulta la tabla de clasificación en tiempo real."""
        guild = interaction.guild
        if not guild:
            await interaction.response.send_message("Este comando solo puede ejecutarse en un servidor.", ephemeral=True)
            return

        await interaction.response.defer()

        page = max(1, pagina or 1)
        page_size = 10
        offset = (page - 1) * page_size

        top_users = await get_top_voice_users(guild.id, limit=page_size, offset=offset)
        total_sec = await get_total_guild_voice_seconds(guild.id)
        total_count = await get_tracked_users_count(guild.id)

        view = LeaderboardPaginationView(guild, page=page, page_size=page_size, total_count=total_count)
        embed = create_leaderboard_embed(
            guild=guild,
            top_users=top_users,
            total_guild_seconds=total_sec,
            page=page,
            page_size=page_size,
            total_users_count=total_count
        )
        await interaction.followup.send(embed=embed, view=view)

    @app_commands.command(
        name="horas",
        description="Consulta las horas registradas, posición en el ranking y tiempo total en el servidor"
    )
    @app_commands.describe(
        usuario="Miembro del servidor a consultar (por defecto tú mismo)"
    )
    async def mis_horas(self, interaction: discord.Interaction, usuario: Optional[discord.Member] = None):
        """Muestra el perfil completo de horas y permanencia de un usuario."""
        guild = interaction.guild
        if not guild:
            await interaction.response.send_message("Este comando solo puede ejecutarse en un servidor.", ephemeral=True)
            return

        target_member = usuario or interaction.user
        if not isinstance(target_member, discord.Member):
            target_member = guild.get_member(target_member.id) or interaction.user

        await interaction.response.defer()

        user_data = await get_user_voice_data(guild.id, target_member.id)
        rank, total_ranked = await get_user_voice_rank(guild.id, target_member.id)

        active_ch_name = None
        if user_data.get("is_active_now") and user_data.get("active_channel_id"):
            ch = guild.get_channel(user_data["active_channel_id"])
            if ch:
                active_ch_name = ch.name

        embed = create_user_time_embed(
            member=target_member,
            user_data=user_data,
            rank=rank,
            total_ranked=total_ranked,
            active_channel_name=active_ch_name
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(
        name="panel-horas",
        description="Publica el panel interactivo oficial de control de horas y clasificación en un canal"
    )
    @app_commands.describe(
        canal="Canal donde se publicará el panel permanente (por defecto: canal actual)"
    )
    @app_commands.default_permissions(administrator=True)
    async def panel_horas(self, interaction: discord.Interaction, canal: Optional[discord.TextChannel] = None):
        """Publica el panel permanente de horas y asistencia."""
        guild = interaction.guild
        target_channel = canal or interaction.channel
        if not isinstance(target_channel, discord.TextChannel):
            await interaction.response.send_message("Debes indicar un canal de texto válido.", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)

        total_sec = await get_total_guild_voice_seconds(guild.id)
        total_count = await get_tracked_users_count(guild.id)
        embed = create_time_panel_embed(guild, total_sec, total_count)
        view = TimePanelView()

        msg = await target_channel.send(embed=embed, view=view)

        await interaction.followup.send(
            f"✅ **Panel de horas y clasificación publicado exitosamente** en {target_channel.mention}.",
            ephemeral=True
        )

        try:
            await log_to_reports(
                guild=guild,
                title="Panel de Horas Publicado",
                description=f"El panel interactivo de horas se publicó en {target_channel.mention}.",
                action_type="setup",
                user=interaction.user
            )
        except Exception:
            pass

    # =========================================================================
    # GRUPO DE COMANDOS DE ADMINISTRACIÓN (/horas-admin)
    # =========================================================================

    horas_admin_group = app_commands.Group(
        name="horas-admin",
        description="Gestión administrativa del sistema de registro de horas",
        default_permissions=discord.Permissions(administrator=True)
    )

    @horas_admin_group.command(
        name="sumar",
        description="Añade horas y minutos manualmente al registro de un usuario"
    )
    @app_commands.describe(
        usuario="Usuario a quien se le sumarán horas",
        horas="Cantidad de horas a sumar",
        minutos="Cantidad de minutos a sumar (opcional)",
        razon="Motivo de la asignación manual"
    )
    async def admin_add_time(
        self,
        interaction: discord.Interaction,
        usuario: discord.Member,
        horas: int,
        minutos: Optional[int] = 0,
        razon: Optional[str] = "Ajuste manual de administración"
    ):
        guild = interaction.guild
        if not guild:
            return

        total_seconds_to_add = (horas * 3600) + ((minutos or 0) * 60)
        if total_seconds_to_add <= 0:
            await interaction.response.send_message("Debes ingresar un valor positivo de tiempo.", ephemeral=True)
            return

        new_total = await add_manual_voice_time(guild.id, usuario.id, total_seconds_to_add)
        new_total_str = format_seconds_human(new_total)
        added_str = format_seconds_human(total_seconds_to_add)

        embed = discord.Embed(
            title="✅ Tiempo Añadido Correctamente",
            description=(
                f"Se han sumado **{added_str}** al registro de {usuario.mention}.\n\n"
                f"• **Nuevo Tiempo Total:** `{new_total_str}`\n"
                f"• **Motivo:** {razon}"
            ),
            color=COLOR_SUCCESS
        )
        await interaction.response.send_message(embed=embed)

        try:
            await log_to_reports(
                guild=guild,
                title="Horas Añadidas Manualmente",
                description=f"{interaction.user.mention} añadió {added_str} a {usuario.mention}. Nuevo total: {new_total_str}.",
                action_type="moderation",
                user=interaction.user
            )
        except Exception:
            pass

    @horas_admin_group.command(
        name="restar",
        description="Descuenta horas o minutos del registro de un usuario"
    )
    @app_commands.describe(
        usuario="Usuario a quien se le descontarán horas",
        horas="Cantidad de horas a restar",
        minutos="Cantidad de minutos a restar (opcional)",
        razon="Motivo del descuento"
    )
    async def admin_subtract_time(
        self,
        interaction: discord.Interaction,
        usuario: discord.Member,
        horas: int,
        minutos: Optional[int] = 0,
        razon: Optional[str] = "Corrección manual de administración"
    ):
        guild = interaction.guild
        if not guild:
            return

        total_seconds_to_sub = (horas * 3600) + ((minutos or 0) * 60)
        if total_seconds_to_sub <= 0:
            await interaction.response.send_message("Debes ingresar un valor positivo de tiempo.", ephemeral=True)
            return

        new_total = await add_manual_voice_time(guild.id, usuario.id, -total_seconds_to_sub)
        new_total_str = format_seconds_human(new_total)
        sub_str = format_seconds_human(total_seconds_to_sub)

        embed = discord.Embed(
            title="⚠️ Tiempo Descontado",
            description=(
                f"Se han restado **{sub_str}** al registro de {usuario.mention}.\n\n"
                f"• **Nuevo Tiempo Total:** `{new_total_str}`\n"
                f"• **Motivo:** {razon}"
            ),
            color=COLOR_WARNING
        )
        await interaction.response.send_message(embed=embed)

        try:
            await log_to_reports(
                guild=guild,
                title="Horas Descontadas Manualmente",
                description=f"{interaction.user.mention} restó {sub_str} a {usuario.mention}. Nuevo total: {new_total_str}.",
                action_type="moderation",
                user=interaction.user
            )
        except Exception:
            pass

    @horas_admin_group.command(
        name="reiniciar-usuario",
        description="Restablece a 0 las horas registradas de un miembro específico"
    )
    @app_commands.describe(usuario="Usuario cuyo contador se restablecerá a cero")
    async def admin_reset_user(self, interaction: discord.Interaction, usuario: discord.Member):
        guild = interaction.guild
        if not guild:
            return

        await reset_user_voice_time(guild.id, usuario.id)
        embed = discord.Embed(
            title="🔄 Contador de Horas Reiniciado",
            description=f"El registro de tiempo de {usuario.mention} ha sido restablecido a `0h 00m`.",
            color=COLOR_WARNING
        )
        await interaction.response.send_message(embed=embed)

        try:
            await log_to_reports(
                guild=guild,
                title="Contador de Miembro Reiniciado",
                description=f"{interaction.user.mention} restableció las horas de {usuario.mention}.",
                action_type="moderation",
                user=interaction.user
            )
        except Exception:
            pass

    @horas_admin_group.command(
        name="reiniciar-servidor",
        description="⚠️ Restablece a 0 el contador de horas de TODOS los miembros del servidor"
    )
    @app_commands.describe(confirmar="Escribe True para confirmar la eliminación de todas las estadísticas de tiempo")
    async def admin_reset_all(self, interaction: discord.Interaction, confirmar: bool):
        guild = interaction.guild
        if not guild:
            return

        if not confirmar:
            await interaction.response.send_message(
                "❌ Acción cancelada. Debes seleccionar `confirmar: True` para proceder con el reinicio global.",
                ephemeral=True
            )
            return

        await reset_all_guild_voice_time(guild.id)
        embed = discord.Embed(
            title="🚨 Tabla de Clasificación Reiniciada",
            description=f"Se han restablecido a cero todas las estadísticas y registros de horas de **{guild.name}**.",
            color=COLOR_DANGER
        )
        await interaction.response.send_message(embed=embed)

        try:
            await log_to_reports(
                guild=guild,
                title="Reinicio Global de Horas y Clasificación",
                description=f"{interaction.user.mention} restableció todas las estadísticas de tiempo del servidor.",
                action_type="moderation",
                user=interaction.user
            )
        except Exception:
            pass


async def setup(bot: commands.Bot):
    await bot.add_cog(TimeTrackingCog(bot))
