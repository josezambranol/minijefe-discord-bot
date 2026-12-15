import asyncio
import os
import sys

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from database import (
    init_db,
    add_periodic_reminder,
    get_active_periodic_reminders,
    complete_periodic_reminder,
    get_guild_settings,
    update_guild_setting,
    add_daily_plan,
    get_daily_plans_for_date,
    log_bot_activity,
    get_activities_since,
    get_activity_stats_since,
    record_voice_join,
    record_voice_leave,
    get_user_voice_data,
    get_top_voice_users,
    get_user_voice_rank,
    add_manual_voice_time,
    reset_user_voice_time,
    get_total_guild_voice_seconds,
    get_tracked_users_count
)
from utils.reporting import ACTION_STYLES
from utils.image_generator import generate_welcome_card
from utils.embeds import (
    create_server_rules_embeds,
    create_project_template_embed,
    create_roadmap_template_embed,
    create_presentation_template_embed,
    create_roles_panel_embed,
    create_anniversary_embed,
    format_seconds_human,
    format_membership_duration,
    get_dev_activity_tier,
    create_leaderboard_embed,
    create_user_time_embed,
    create_time_panel_embed
)
from utils.ai_service import get_gemini_api_key

async def run_tests():
    print("=" * 60)
    print("🤖 PRUEBAS UNITARIAS DE MINIJEFE — SUITE DE VALIDACIÓN")
    print("=" * 60)

    # 1. Base de datos SQLite
    print("\n[1/5] Inicializando y verificando base de datos y auditoría...")
    await init_db()
    rem_id = await add_periodic_reminder(
        guild_id=123456789,
        channel_id=987654321,
        creator_id=710931815271235645,
        assigned_user_id=111222333,
        title="Test: Revisar endpoints de la API",
        interval_minutes=60,
        send_dm=0
    )
    assert rem_id > 0, "Fallo al insertar recordatorio periódico"
    active = await get_active_periodic_reminders(123456789)
    assert any(r["id"] == rem_id for r in active), "No se encontró el recordatorio activo"
    await complete_periodic_reminder(rem_id)

    # Probar registro de actividad (#reportes)
    log_id = await log_bot_activity(
        guild_id=123456789,
        action_type="setup",
        title="Test de Auditoría",
        description="Verificación del sistema de reportes",
        user_id=710931815271235645
    )
    assert log_id > 0, "Fallo al registrar actividad en bot_activity_logs"
    recent = await get_activities_since(123456789, "2000-01-01T00:00:00")
    assert any(a["id"] == log_id for a in recent), "No se encontró la actividad en get_activities_since"
    stats = await get_activity_stats_since(123456789, "2000-01-01T00:00:00")
    assert stats.get("setup", 0) > 0, "Fallo en conteo de estadísticas por acción"
    print("  ✅ Base de datos SQLite, Auditoría y Recordatorios Periódicos: OK")

    # 2. Generador gráfico de tarjetas de bienvenida (Pillow)
    print("\n[2/5] Probando generador de tarjetas de bienvenida...")
    card_buf = await generate_welcome_card(
        username="JordyDev",
        member_count=142,
        avatar_url=None
    )
    assert len(card_buf.getvalue()) > 10000, "La tarjeta generada está vacía o es muy pequeña"
    print(f"  ✅ Tarjeta de bienvenida generada exitosamente ({len(card_buf.getvalue())} bytes): OK")

    # 3. Embeds de comunidad (Reglas, Proyectos, Roadmaps, Presentaciones, Roles)
    print("\n[3/5] Validando generadores de Embeds...")
    rules = create_server_rules_embeds()
    assert len(rules) == 1, "Debe generarse 1 embed conciso de reglas"
    proj = create_project_template_embed()
    assert "PROYECTOS" in proj.title, "Fallo en plantilla de proyectos"
    road = create_roadmap_template_embed()
    assert "ROADMAP" in road.title, "Fallo en plantilla de roadmap"
    pres = create_presentation_template_embed()
    assert "PRESENTACIÓN" in pres.title, "Fallo en plantilla de presentación"
    roles = create_roles_panel_embed()
    assert "ROLES" in roles.title, "Fallo en panel de roles"

    # Mock member for anniversary test
    class MockMember:
        display_name = "CarlosDev"
        mention = "<@123456789>"
        display_avatar = None
        class GuildMock:
            name = "Comunidad Dev"
            icon = None
            def get_member(self, uid):
                return None
            def get_channel(self, cid):
                return None
        guild = GuildMock()

    from datetime import datetime
    anni = create_anniversary_embed(MockMember(), 1, datetime(2025, 10, 28))
    assert "Aniversario" in anni.title, "Fallo en embed de aniversario"
    print("  ✅ Todos los embeds y plantillas construidos correctamente (incluye aniversario de miembros): OK")

    # 4. Estado de la IA (Gemini)
    print("\n[4/5] Verificando clave de API de Gemini...")
    key = get_gemini_api_key()
    if key:
        print("  ✅ Clave de Gemini API detectada y configurada: OK")
    else:
        print("  ⚠️ Clave de Gemini API no configurada en .env (se usará fallback offline): OK")

    # 5. Carga de Cogs
    print("\n[5/6] Verificando importación limpia de todos los Cogs (incluye time_tracking_cog)...")
    import cogs.periodic_reminders_cog
    import cogs.ai_chat_cog
    import cogs.welcome_cog
    import cogs.roles_cog
    import cogs.community_cog
    import cogs.moderation_cog
    import cogs.daily_plans_cog
    import cogs.admin_cog
    import cogs.reports_cog
    import cogs.time_tracking_cog
    print("  ✅ Todos los 10 cogs se importan limpiamente sin errores de sintaxis: OK")

    # 6. Sistema de Registro de Horas y Tabla de Clasificación
    print("\n[6/6] Probando sistema de registro de horas, clasificación y permanencia...")
    test_guild_id = 999888777
    user_a = 1001
    user_b = 1002

    # Probar formateadores de tiempo
    assert format_seconds_human(45) == "45s"
    assert format_seconds_human(3660) == "1h 01m"
    assert format_seconds_human(3660, detailed=True) == "1h 01m 00s"
    assert format_seconds_human(90000) == "25h 00m"

    tier_legend = get_dev_activity_tier(101 * 3600)
    assert tier_legend["badge"] == "👑", "Fallo en badge de leyenda"
    tier_init = get_dev_activity_tier(300)
    assert tier_init["badge"] == "🌱", "Fallo en badge de novato"

    # Simular entrada y salida de voz
    from datetime import datetime, timezone, timedelta
    t_start = datetime.now(timezone.utc) - timedelta(minutes=45)
    t_end = datetime.now(timezone.utc)

    await record_voice_join(test_guild_id, user_a, 555, t_start.isoformat())
    dur_a = await record_voice_leave(test_guild_id, user_a, t_end.isoformat())
    assert 2690 <= dur_a <= 2710, f"Duración esperada ~2700s, se obtuvo {dur_a}"

    # Añadir horas manuales a user_b
    await add_manual_voice_time(test_guild_id, user_b, 7200) # 2 horas

    # Consultar top y ranking
    top = await get_top_voice_users(test_guild_id, limit=10)
    assert len(top) >= 2, "Debe haber al menos 2 usuarios en la tabla"
    assert top[0]["user_id"] == user_b, "User B debe ser #1 con 2 horas"
    assert top[1]["user_id"] == user_a, "User A debe ser #2 con 45 minutos"

    rank_b, total_ranked = await get_user_voice_rank(test_guild_id, user_b)
    assert rank_b == 1, f"User B debe tener rank 1, tiene {rank_b}"
    assert total_ranked >= 2

    # Embeds de horas y tabla
    lb_embed = create_leaderboard_embed(
        guild=MockMember.guild,
        top_users=top,
        total_guild_seconds=dur_a + 7200,
        page=1,
        page_size=10,
        total_users_count=total_ranked
    )
    assert "TABLA DE CLASIFICACIÓN" in lb_embed.title

    mock_member = MockMember()
    mock_member.joined_at = datetime.now(timezone.utc) - timedelta(days=95)
    mock_member.id = user_b
    user_b_data = await get_user_voice_data(test_guild_id, user_b)
    time_embed = create_user_time_embed(mock_member, user_b_data, rank_b, total_ranked)
    assert "REGISTRO DE HORAS" in time_embed.title
    assert any("Antigüedad en el Servidor" in f.name for f in time_embed.fields)

    panel_embed = create_time_panel_embed(MockMember.guild, 10000, 2)
    assert "PANEL DE ASISTENCIA" in panel_embed.title

    # Limpieza
    await reset_user_voice_time(test_guild_id, user_a)
    await reset_user_voice_time(test_guild_id, user_b)
    print("  ✅ Registro de horas, cálculo de antigüedad, clasificación en tiempo real y embeds: OK")

    print("\n" + "=" * 60)
    print("🎉 ¡TODAS LAS PRUEBAS PASARON EXITOSAMENTE! MINIJEFE ESTÁ 100% PULIDO")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(run_tests())
