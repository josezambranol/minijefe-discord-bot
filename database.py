import aiosqlite
import os
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any, Tuple

DB_PATH = os.path.join(os.path.dirname(__file__), "tasks.db")

async def init_db():
    """Inicializa las tablas de la base de datos si no existen."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                channel_id INTEGER NOT NULL,
                creator_id INTEGER NOT NULL,
                assigned_user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                due_date TEXT NOT NULL,
                due_date_text TEXT,
                status TEXT DEFAULT 'pending',
                reminder_time TEXT DEFAULT '09:00',
                last_reminded_date TEXT DEFAULT '',
                overdue_alert_sent INTEGER DEFAULT 0,
                grade_notes TEXT,
                completed_by_id INTEGER,
                created_at TEXT NOT NULL,
                completed_at TEXT
            )
        """)
        
        await db.execute("""
            CREATE TABLE IF NOT EXISTS guild_settings (
                guild_id INTEGER PRIMARY KEY,
                reminder_channel_id INTEGER,
                timezone TEXT DEFAULT 'America/Bogota',
                default_reminder_hour INTEGER DEFAULT 9,
                send_dm INTEGER DEFAULT 1
            )
        """)

        # Tabla para evitar spam y mensajes duplicados
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sent_notifications (
                notification_key TEXT PRIMARY KEY,
                sent_at TEXT NOT NULL
            )
        """)
        
        # Tabla para registrar el último mensaje de cada panel/comando y auto-borrar los anteriores
        await db.execute("""
            CREATE TABLE IF NOT EXISTS last_panel_messages (
                guild_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                channel_id INTEGER NOT NULL,
                message_id INTEGER NOT NULL,
                PRIMARY KEY (guild_id, category)
            )
        """)

        # Tabla para planes y actividades diarias de la comunidad
        await db.execute("""
            CREATE TABLE IF NOT EXISTS daily_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                creator_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                time_text TEXT,
                plan_date TEXT NOT NULL,
                is_completed INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)

        # Tabla para recordatorios periódicos y tareas delegadas (cada X horas/minutos)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS periodic_reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                channel_id INTEGER NOT NULL,
                creator_id INTEGER NOT NULL,
                assigned_user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                interval_minutes INTEGER NOT NULL,
                send_dm INTEGER DEFAULT 0,
                status TEXT DEFAULT 'active',
                last_reminded_at TEXT NOT NULL,
                created_at TEXT NOT NULL,
                completed_at TEXT
            )
        """)

        # Tabla para auditoría y reportes de actividades de MiniJefe
        await db.execute("""
            CREATE TABLE IF NOT EXISTS bot_activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                action_type TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                user_id INTEGER,
                created_at TEXT NOT NULL
            )
        """)

        # Tablas para registro y tabla de clasificación de tiempo/horas de usuarios en el servidor
        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_voice_time (
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                total_seconds INTEGER DEFAULT 0,
                sessions_count INTEGER DEFAULT 0,
                first_joined_at TEXT,
                last_active_at TEXT,
                PRIMARY KEY (guild_id, user_id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS active_voice_sessions (
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                channel_id INTEGER NOT NULL,
                joined_at TEXT NOT NULL,
                PRIMARY KEY (guild_id, user_id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS voice_time_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                channel_id INTEGER NOT NULL,
                started_at TEXT NOT NULL,
                ended_at TEXT NOT NULL,
                duration_seconds INTEGER NOT NULL
            )
        """)
        
        # Índices para consultas rápidas
        await db.execute("CREATE INDEX IF NOT EXISTS idx_tasks_guild_status ON tasks(guild_id, status)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_tasks_assigned ON tasks(assigned_user_id, status)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_tasks_due_date ON tasks(due_date)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_daily_plans ON daily_plans(guild_id, plan_date)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_periodic_reminders ON periodic_reminders(guild_id, status)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_activity_logs_guild_time ON bot_activity_logs(guild_id, created_at)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_user_voice_time_guild ON user_voice_time(guild_id, total_seconds DESC)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_voice_time_history_guild ON voice_time_history(guild_id, user_id)")
        
        # Migraciones automáticas de columnas
        migrations = [
            "ALTER TABLE tasks ADD COLUMN overdue_alert_sent INTEGER DEFAULT 0",
            "ALTER TABLE tasks ADD COLUMN due_date_text TEXT",
            "ALTER TABLE tasks ADD COLUMN grade_notes TEXT",
            "ALTER TABLE tasks ADD COLUMN completed_by_id INTEGER",
            "ALTER TABLE guild_settings ADD COLUMN welcome_channel_id INTEGER",
            "ALTER TABLE guild_settings ADD COLUMN spam_shield_enabled INTEGER DEFAULT 1",
            "ALTER TABLE guild_settings ADD COLUMN daily_plan_channel_id INTEGER",
            "ALTER TABLE guild_settings ADD COLUMN daily_plan_hour INTEGER DEFAULT 8",
            "ALTER TABLE guild_settings ADD COLUMN ai_chat_enabled INTEGER DEFAULT 1",
            "ALTER TABLE guild_settings ADD COLUMN ai_personality TEXT DEFAULT 'amigable'",
            "ALTER TABLE guild_settings ADD COLUMN reports_channel_id INTEGER",
            "ALTER TABLE guild_settings ADD COLUMN daily_report_hour INTEGER DEFAULT 9",
            "ALTER TABLE guild_settings ADD COLUMN leaderboard_channel_id INTEGER"
        ]
        for mig in migrations:
            try:
                await db.execute(mig)
            except Exception:
                pass

        await db.commit()


async def has_notification_been_sent(notification_key: str) -> bool:
    """Verifica si una notificación específica ya fue enviada (Anti-Spam)."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT 1 FROM sent_notifications WHERE notification_key = ?", (notification_key,)) as cursor:
            row = await cursor.fetchone()
            return row is not None

async def record_notification_sent(notification_key: str) -> bool:
    """Registra una clave de notificación para no volver a repetirla."""
    now_iso = datetime.now(timezone.utc).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR REPLACE INTO sent_notifications (notification_key, sent_at) VALUES (?, ?)",
            (notification_key, now_iso)
        )
        await db.commit()
        return True

async def mark_overdue_alert_sent(task_id: int) -> bool:
    """Marca que la alerta roja de vencimiento ya fue enviada para esta tarea."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE tasks SET overdue_alert_sent = 1 WHERE id = ?", (task_id,))
        await db.commit()
        return True


async def create_task(
    guild_id: int,
    channel_id: int,
    creator_id: int,
    assigned_user_id: int,
    title: str,
    description: Optional[str],
    due_date_iso: str,
    due_date_text: Optional[str] = None,
    reminder_time: str = "09:00"
) -> int:
    """Crea una nueva tarea y retorna su ID."""
    created_at_iso = datetime.now(timezone.utc).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO tasks (
                guild_id, channel_id, creator_id, assigned_user_id,
                title, description, due_date, due_date_text, status,
                reminder_time, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
        """, (
            guild_id, channel_id, creator_id, assigned_user_id,
            title, description or "", due_date_iso, due_date_text or "",
            reminder_time, created_at_iso
        ))
        await db.commit()
        return cursor.lastrowid

async def get_task(task_id: int) -> Optional[Dict[str, Any]]:
    """Obtiene una tarea por su ID."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

async def get_tasks(
    guild_id: Optional[int] = None,
    user_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = 50
) -> List[Dict[str, Any]]:
    """Obtiene una lista de tareas con filtros opcionales."""
    query = "SELECT * FROM tasks WHERE 1=1"
    params = []

    if guild_id is not None:
        query += " AND guild_id = ?"
        params.append(guild_id)
    if user_id is not None:
        query += " AND assigned_user_id = ?"
        params.append(user_id)
    if status is not None:
        query += " AND status = ?"
        params.append(status)

    query += " ORDER BY due_date ASC LIMIT ?"
    params.append(limit)

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(query, tuple(params)) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def get_overdue_tasks(guild_id: Optional[int] = None, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """Obtiene todas las tareas con estado 'overdue' o vencidas."""
    return await get_tasks(guild_id=guild_id, user_id=user_id, status='overdue')

async def get_pending_tasks_due_for_overdue_check(now_iso: str) -> List[Dict[str, Any]]:
    """Obtiene tareas que siguen en estado 'pending' pero cuya fecha límite ya pasó."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM tasks 
            WHERE status = 'pending' AND due_date <= ?
        """, (now_iso,)) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def mark_task_overdue(task_id: int) -> bool:
    """Marca una tarea como vencida ('overdue')."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE tasks SET status = 'overdue' WHERE id = ?", (task_id,))
        await db.commit()
        return True

async def mark_task_completed(task_id: int, completed_by_id: Optional[int] = None, grade_notes: Optional[str] = None) -> bool:
    """Marca una tarea como completada por cualquier usuario y silencia recordatorios."""
    completed_at = datetime.now(timezone.utc).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            UPDATE tasks 
            SET status = 'completed', completed_at = ?, completed_by_id = ?, grade_notes = ?
            WHERE id = ?
        """, (completed_at, completed_by_id, grade_notes, task_id))
        await db.commit()
        return cursor.rowcount > 0


async def postpone_task(task_id: int, new_due_date_iso: str) -> bool:
    """Pospone una tarea cambiando su fecha límite y restaurando estado a 'pending'."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            UPDATE tasks 
            SET due_date = ?, status = 'pending' 
            WHERE id = ?
        """, (new_due_date_iso, task_id))
        await db.commit()
        return cursor.rowcount > 0

async def delete_task(task_id: int) -> bool:
    """Elimina una tarea permanentemente."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        await db.commit()
        return cursor.rowcount > 0

async def update_last_reminded(task_id: int, today_str: str) -> bool:
    """Actualiza la fecha del último recordatorio diario enviado."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE tasks SET last_reminded_date = ? WHERE id = ?", (today_str, task_id))
        await db.commit()
        return True

async def get_all_active_tasks() -> List[Dict[str, Any]]:
    """Obtiene todas las tareas pendientes de todos los servidores para el ciclo de recordatorios."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM tasks WHERE status = 'pending'") as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def get_guild_settings(guild_id: int) -> Dict[str, Any]:
    """Obtiene la configuración de un servidor (o los valores por defecto)."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM guild_settings WHERE guild_id = ?", (guild_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                return dict(row)
            # Insertar configuración por defecto si no existe
            default_tz = os.getenv("DEFAULT_TIMEZONE", "America/Bogota")
            await db.execute("""
                INSERT OR IGNORE INTO guild_settings (guild_id, timezone, default_reminder_hour, send_dm)
                VALUES (?, ?, 9, 1)
            """, (guild_id, default_tz))
            await db.commit()
            return {
                "guild_id": guild_id,
                "reminder_channel_id": None,
                "timezone": default_tz,
                "default_reminder_hour": 9,
                "send_dm": 1
            }

async def update_guild_setting(guild_id: int, key: str, value: Any) -> bool:
    """Actualiza una propiedad en la configuración del servidor."""
    # Asegurar que el registro exista
    await get_guild_settings(guild_id)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(f"UPDATE guild_settings SET {key} = ? WHERE guild_id = ?", (value, guild_id))
        await db.commit()
        return True

async def get_task_stats(guild_id: int, user_id: Optional[int] = None) -> Dict[str, int]:
    """Obtiene estadísticas de tareas (total, pendientes, vencidas, completadas)."""
    base_where = "WHERE guild_id = ?"
    params = [guild_id]
    if user_id:
        base_where += " AND assigned_user_id = ?"
        params.append(user_id)

    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(f"""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending,
                SUM(CASE WHEN status = 'overdue' THEN 1 ELSE 0 END) as overdue,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed
            FROM tasks {base_where}
        """, tuple(params)) as cursor:
            row = await cursor.fetchone()
            return {
                "total": row[0] or 0,
                "pending": row[1] or 0,
                "overdue": row[2] or 0,
                "completed": row[3] or 0
            }

async def save_last_panel_message(guild_id: int, category: str, channel_id: int, message_id: int) -> bool:
    """Guarda o actualiza el ID del último mensaje enviado de una categoría para auto-borrarlo al enviar uno nuevo."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT OR REPLACE INTO last_panel_messages (guild_id, category, channel_id, message_id)
            VALUES (?, ?, ?, ?)
        """, (guild_id, category, channel_id, message_id))
        await db.commit()
        return True

async def get_last_panel_message(guild_id: int, category: str) -> Optional[Dict[str, Any]]:
    """Obtiene los datos del mensaje anterior de una categoría para eliminarlo."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM last_panel_messages WHERE guild_id = ? AND category = ?
        """, (guild_id, category)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None


# ===================================================================
# GESTIÓN DE PLANES Y ACTIVIDADES DIARIAS DEL SERVIDOR
# ===================================================================

async def add_daily_plan(guild_id: int, creator_id: int, title: str, time_text: str, plan_date: str) -> int:
    """Registra una nueva actividad o plan en la agenda diaria."""
    now_iso = datetime.now(timezone.utc).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO daily_plans (guild_id, creator_id, title, time_text, plan_date, is_completed, created_at)
            VALUES (?, ?, ?, ?, ?, 0, ?)
        """, (guild_id, creator_id, title, time_text, plan_date, now_iso))
        await db.commit()
        return cursor.lastrowid

async def get_daily_plans_for_date(guild_id: int, plan_date: str) -> List[Dict[str, Any]]:
    """Obtiene todos los planes para una fecha específica (YYYY-MM-DD)."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM daily_plans 
            WHERE guild_id = ? AND plan_date = ?
            ORDER BY id ASC
        """, (guild_id, plan_date)) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def toggle_daily_plan(plan_id: int) -> bool:
    """Alterna el estado completado/pendiente de un plan diario."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE daily_plans
            SET is_completed = CASE WHEN is_completed = 1 THEN 0 ELSE 1 END
            WHERE id = ?
        """, (plan_id,))
        await db.commit()
        return True

async def delete_daily_plan(plan_id: int) -> bool:
    """Elimina un plan de la agenda diaria."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("DELETE FROM daily_plans WHERE id = ?", (plan_id,))
        await db.commit()
        return cursor.rowcount > 0


# ===================================================================
# GESTIÓN DE RECORDATORIOS PERIÓDICOS Y TAREAS DELEGADAS
# ===================================================================

async def add_periodic_reminder(
    guild_id: int,
    channel_id: int,
    creator_id: int,
    assigned_user_id: int,
    title: str,
    interval_minutes: int,
    send_dm: int = 0
) -> int:
    """Crea un recordatorio recurrente cada X minutos."""
    now_iso = datetime.now(timezone.utc).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO periodic_reminders (
                guild_id, channel_id, creator_id, assigned_user_id,
                title, interval_minutes, send_dm, status,
                last_reminded_at, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)
        """, (guild_id, channel_id, creator_id, assigned_user_id, title, interval_minutes, send_dm, now_iso, now_iso))
        await db.commit()
        return cursor.lastrowid

async def get_active_periodic_reminders(guild_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """Obtiene todos los recordatorios periódicos activos."""
    query = "SELECT * FROM periodic_reminders WHERE status = 'active'"
    params = []
    if guild_id:
        query += " AND guild_id = ?"
        params.append(guild_id)
    query += " ORDER BY id DESC"

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(query, tuple(params)) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def get_periodic_reminder(reminder_id: int) -> Optional[Dict[str, Any]]:
    """Obtiene un recordatorio periódico por su ID."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM periodic_reminders WHERE id = ?", (reminder_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

async def update_periodic_reminder_sent(reminder_id: int, now_iso: str) -> bool:
    """Actualiza la fecha y hora del último aviso enviado."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE periodic_reminders
            SET last_reminded_at = ?
            WHERE id = ?
        """, (now_iso, reminder_id))
        await db.commit()
        return True

async def complete_periodic_reminder(reminder_id: int) -> bool:
    """Marca un recordatorio periódico como completado y detiene futuros avisos."""
    now_iso = datetime.now(timezone.utc).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            UPDATE periodic_reminders
            SET status = 'completed', completed_at = ?
            WHERE id = ? AND status = 'active'
        """, (now_iso, reminder_id))
        await db.commit()
        return cursor.rowcount > 0

async def cancel_periodic_reminder(reminder_id: int) -> bool:
    """Cancela un recordatorio periódico."""
    now_iso = datetime.now(timezone.utc).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            UPDATE periodic_reminders
            SET status = 'cancelled', completed_at = ?
            WHERE id = ? AND status = 'active'
        """, (now_iso, reminder_id))
        await db.commit()
        return cursor.rowcount > 0


# ===================================================================
# AUDITORÍA Y REGISTRO DE ACTIVIDADES DE MINIJEFE (#reportes)
# ===================================================================

async def log_bot_activity(
    guild_id: int,
    action_type: str,
    title: str,
    description: str,
    user_id: Optional[int] = None
) -> int:
    """Registra una acción, cambio o actividad de MiniJefe en la base de datos para auditoría y reportes diarios."""
    now_iso = datetime.now(timezone.utc).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO bot_activity_logs (guild_id, action_type, title, description, user_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (guild_id, action_type, title, description, user_id, now_iso))
        await db.commit()
        return cursor.lastrowid

async def get_activities_since(guild_id: int, since_iso: str) -> List[Dict[str, Any]]:
    """Obtiene las actividades registradas desde una fecha ISO específica."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM bot_activity_logs
            WHERE guild_id = ? AND created_at >= ?
            ORDER BY id DESC
        """, (guild_id, since_iso)) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def get_activity_stats_since(guild_id: int, since_iso: str) -> Dict[str, int]:
    """Obtiene estadísticas de conteo agrupadas por tipo de acción desde una fecha ISO."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("""
            SELECT action_type, COUNT(*) as cnt
            FROM bot_activity_logs
            WHERE guild_id = ? AND created_at >= ?
            GROUP BY action_type
        """, (guild_id, since_iso)) as cursor:
            rows = await cursor.fetchall()
            stats = {}
            for row in rows:
                stats[row[0]] = row[1]
            return stats


# ===================================================================
# REGISTRO DE HORAS Y TABLA DE CLASIFICACIÓN DE USUARIOS
# ===================================================================

def _parse_utc_iso(iso_str: Optional[str]) -> datetime:
    """Parsea una cadena ISO a objeto datetime UTC."""
    if not iso_str:
        return datetime.now(timezone.utc)
    try:
        dt = datetime.fromisoformat(iso_str)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return datetime.now(timezone.utc)


async def record_voice_join(
    guild_id: int,
    user_id: int,
    channel_id: int,
    joined_at_iso: Optional[str] = None
) -> bool:
    """Registra la entrada de un usuario a un canal de voz para iniciar el conteo de tiempo."""
    now_iso = joined_at_iso or datetime.now(timezone.utc).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        # Asegurar registro base en user_voice_time
        await db.execute("""
            INSERT INTO user_voice_time (guild_id, user_id, total_seconds, sessions_count, first_joined_at, last_active_at)
            VALUES (?, ?, 0, 0, ?, ?)
            ON CONFLICT(guild_id, user_id) DO UPDATE SET last_active_at = excluded.last_active_at
        """, (guild_id, user_id, now_iso, now_iso))

        # Registrar o actualizar sesión activa en active_voice_sessions
        await db.execute("""
            INSERT OR REPLACE INTO active_voice_sessions (guild_id, user_id, channel_id, joined_at)
            VALUES (?, ?, ?, ?)
        """, (guild_id, user_id, channel_id, now_iso))

        await db.commit()
        return True


async def record_voice_leave(
    guild_id: int,
    user_id: int,
    ended_at_iso: Optional[str] = None
) -> int:
    """Registra la salida de un usuario de voz, acumula los segundos transcurridos y retorna la duración de la sesión."""
    now_iso = ended_at_iso or datetime.now(timezone.utc).isoformat()
    now_dt = _parse_utc_iso(now_iso)

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM active_voice_sessions
            WHERE guild_id = ? AND user_id = ?
        """, (guild_id, user_id)) as cursor:
            session = await cursor.fetchone()

        if not session:
            return 0

        channel_id = session["channel_id"]
        joined_at_str = session["joined_at"]
        joined_dt = _parse_utc_iso(joined_at_str)

        duration = int((now_dt - joined_dt).total_seconds())
        # Sanitizar duración (mínimo 0s, máximo 7 días para evitar desajustes extremos de reloj)
        duration = max(0, min(duration, 7 * 86400))

        # Eliminar sesión activa
        await db.execute("""
            DELETE FROM active_voice_sessions
            WHERE guild_id = ? AND user_id = ?
        """, (guild_id, user_id))

        if duration > 0:
            # Acumular segundos en user_voice_time
            await db.execute("""
                INSERT INTO user_voice_time (guild_id, user_id, total_seconds, sessions_count, first_joined_at, last_active_at)
                VALUES (?, ?, ?, 1, ?, ?)
                ON CONFLICT(guild_id, user_id) DO UPDATE SET
                    total_seconds = total_seconds + excluded.total_seconds,
                    sessions_count = sessions_count + 1,
                    last_active_at = excluded.last_active_at
            """, (guild_id, user_id, duration, joined_at_str, now_iso))

            # Guardar en histórico de sesiones
            await db.execute("""
                INSERT INTO voice_time_history (guild_id, user_id, channel_id, started_at, ended_at, duration_seconds)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (guild_id, user_id, channel_id, joined_at_str, now_iso, duration))

        await db.commit()
        return duration


async def get_active_voice_session(guild_id: int, user_id: int) -> Optional[Dict[str, Any]]:
    """Obtiene la sesión de voz activa actual de un usuario si está conectado."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM active_voice_sessions
            WHERE guild_id = ? AND user_id = ?
        """, (guild_id, user_id)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None


async def get_all_active_voice_sessions(guild_id: int) -> List[Dict[str, Any]]:
    """Obtiene todas las sesiones de voz activas en el servidor."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM active_voice_sessions
            WHERE guild_id = ?
        """, (guild_id,)) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]


async def get_user_voice_data(guild_id: int, user_id: int) -> Dict[str, Any]:
    """Obtiene las estadísticas de tiempo acumulado de un usuario, sumando en vivo la sesión actual si está conectado."""
    now_dt = datetime.now(timezone.utc)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        # Datos acumulados
        async with db.execute("""
            SELECT * FROM user_voice_time
            WHERE guild_id = ? AND user_id = ?
        """, (guild_id, user_id)) as cursor:
            user_row = await cursor.fetchone()

        # Sesión activa actual
        async with db.execute("""
            SELECT * FROM active_voice_sessions
            WHERE guild_id = ? AND user_id = ?
        """, (guild_id, user_id)) as cursor:
            active_row = await cursor.fetchone()

    total_seconds = user_row["total_seconds"] if user_row else 0
    sessions_count = user_row["sessions_count"] if user_row else 0
    first_joined_at = user_row["first_joined_at"] if user_row else None
    last_active_at = user_row["last_active_at"] if user_row else None

    is_active_now = False
    current_session_seconds = 0
    active_channel_id = None

    if active_row:
        is_active_now = True
        active_channel_id = active_row["channel_id"]
        joined_dt = _parse_utc_iso(active_row["joined_at"])
        current_session_seconds = max(0, int((now_dt - joined_dt).total_seconds()))

    effective_total_seconds = total_seconds + current_session_seconds

    return {
        "guild_id": guild_id,
        "user_id": user_id,
        "total_seconds": total_seconds,
        "sessions_count": sessions_count,
        "first_joined_at": first_joined_at,
        "last_active_at": last_active_at,
        "is_active_now": is_active_now,
        "current_session_seconds": current_session_seconds,
        "effective_total_seconds": effective_total_seconds,
        "active_channel_id": active_channel_id
    }


async def get_top_voice_users(guild_id: int, limit: int = 10, offset: int = 0) -> List[Dict[str, Any]]:
    """
    Retorna la lista de usuarios con más horas acumuladas en el servidor,
    calculando en tiempo real los segundos de los usuarios que están actualmente en llamada.
    """
    now_dt = datetime.now(timezone.utc)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        # Todos los usuarios registrados
        async with db.execute("""
            SELECT * FROM user_voice_time
            WHERE guild_id = ?
        """, (guild_id,)) as cursor:
            user_rows = await cursor.fetchall()

        # Todas las sesiones activas en el servidor
        async with db.execute("""
            SELECT * FROM active_voice_sessions
            WHERE guild_id = ?
        """, (guild_id,)) as cursor:
            active_rows = await cursor.fetchall()

    user_map: Dict[int, Dict[str, Any]] = {}
    for r in user_rows:
        u_dict = dict(r)
        u_dict["is_active_now"] = False
        u_dict["current_session_seconds"] = 0
        u_dict["active_channel_id"] = None
        u_dict["effective_total_seconds"] = u_dict["total_seconds"]
        user_map[u_dict["user_id"]] = u_dict

    for a in active_rows:
        uid = a["user_id"]
        joined_dt = _parse_utc_iso(a["joined_at"])
        live_sec = max(0, int((now_dt - joined_dt).total_seconds()))

        if uid in user_map:
            user_map[uid]["is_active_now"] = True
            user_map[uid]["current_session_seconds"] = live_sec
            user_map[uid]["active_channel_id"] = a["channel_id"]
            user_map[uid]["effective_total_seconds"] += live_sec
        else:
            user_map[uid] = {
                "guild_id": guild_id,
                "user_id": uid,
                "total_seconds": 0,
                "sessions_count": 0,
                "first_joined_at": a["joined_at"],
                "last_active_at": a["joined_at"],
                "is_active_now": True,
                "current_session_seconds": live_sec,
                "active_channel_id": a["channel_id"],
                "effective_total_seconds": live_sec
            }

    # Ordenar por tiempo efectivo acumulado descendente
    sorted_users = sorted(
        user_map.values(),
        key=lambda x: x["effective_total_seconds"],
        reverse=True
    )

    # Asignar posición de ranking general (1, 2, 3...)
    for idx, user in enumerate(sorted_users, start=1):
        user["rank"] = idx

    return sorted_users[offset:offset + limit]


async def get_user_voice_rank(guild_id: int, user_id: int) -> Tuple[int, int]:
    """Retorna la posición en el ranking (1-indexed) y el total de usuarios registrados con tiempo."""
    all_top = await get_top_voice_users(guild_id, limit=100000)
    total_users = len(all_top)
    for u in all_top:
        if u["user_id"] == user_id:
            return u["rank"], total_users
    return 0, total_users


async def add_manual_voice_time(guild_id: int, user_id: int, seconds: int) -> int:
    """Añade o descuenta segundos manualmente al contador de un usuario (para administradores)."""
    now_iso = datetime.now(timezone.utc).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO user_voice_time (guild_id, user_id, total_seconds, sessions_count, first_joined_at, last_active_at)
            VALUES (?, ?, MAX(0, ?), 1, ?, ?)
            ON CONFLICT(guild_id, user_id) DO UPDATE SET
                total_seconds = MAX(0, total_seconds + excluded.total_seconds),
                last_active_at = excluded.last_active_at
        """, (guild_id, user_id, seconds, now_iso, now_iso))

        await db.commit()

        async with db.execute("""
            SELECT total_seconds FROM user_voice_time
            WHERE guild_id = ? AND user_id = ?
        """, (guild_id, user_id)) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0


async def reset_user_voice_time(guild_id: int, user_id: int) -> bool:
    """Restablece a 0 el tiempo acumulado de un usuario en un servidor."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE user_voice_time
            SET total_seconds = 0, sessions_count = 0
            WHERE guild_id = ? AND user_id = ?
        """, (guild_id, user_id))
        await db.execute("""
            DELETE FROM voice_time_history
            WHERE guild_id = ? AND user_id = ?
        """, (guild_id, user_id))
        await db.commit()
        return True


async def reset_all_guild_voice_time(guild_id: int) -> bool:
    """Restablece las estadísticas de tiempo de todos los miembros del servidor."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM user_voice_time WHERE guild_id = ?", (guild_id,))
        await db.execute("DELETE FROM active_voice_sessions WHERE guild_id = ?", (guild_id,))
        await db.execute("DELETE FROM voice_time_history WHERE guild_id = ?", (guild_id,))
        await db.commit()
        return True


async def get_total_guild_voice_seconds(guild_id: int) -> int:
    """Calcula la suma total de segundos acumulados por todos los miembros del servidor."""
    top = await get_top_voice_users(guild_id, limit=100000)
    return sum(u["effective_total_seconds"] for u in top)


async def get_tracked_users_count(guild_id: int) -> int:
    """Obtiene el número total de miembros que tienen tiempo registrado en el servidor."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("""
            SELECT COUNT(DISTINCT user_id) FROM (
                SELECT user_id FROM user_voice_time WHERE guild_id = ? AND total_seconds > 0
                UNION
                SELECT user_id FROM active_voice_sessions WHERE guild_id = ?
            )
        """, (guild_id, guild_id)) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0


async def clean_stale_active_sessions(guild_id: int, current_connected_user_ids: List[int]) -> int:
    """Cierra y liquida de forma segura sesiones activas huérfanas tras reinicios del bot."""
    now_iso = datetime.now(timezone.utc).isoformat()
    now_dt = datetime.now(timezone.utc)
    cleaned = 0

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM active_voice_sessions WHERE guild_id = ?
        """, (guild_id,)) as cursor:
            active_sessions = await cursor.fetchall()

        for s in active_sessions:
            uid = s["user_id"]
            if uid not in current_connected_user_ids:
                joined_dt = _parse_utc_iso(s["joined_at"])
                dur = max(0, min(int((now_dt - joined_dt).total_seconds()), 4 * 3600))  # Max 4h de salvaguarda

                await db.execute("""
                    DELETE FROM active_voice_sessions WHERE guild_id = ? AND user_id = ?
                """, (guild_id, uid))

                if dur > 0:
                    await db.execute("""
                        INSERT INTO user_voice_time (guild_id, user_id, total_seconds, sessions_count, first_joined_at, last_active_at)
                        VALUES (?, ?, ?, 1, ?, ?)
                        ON CONFLICT(guild_id, user_id) DO UPDATE SET
                            total_seconds = total_seconds + excluded.total_seconds,
                            sessions_count = sessions_count + 1,
                            last_active_at = excluded.last_active_at
                    """, (guild_id, uid, dur, s["joined_at"], now_iso))

                cleaned += 1

        await db.commit()
    return cleaned


