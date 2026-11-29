from pathlib import Path
import aiosqlite

DB_PATH = Path("data") / "bot.db"

ACTIVE_STATUSES = (
    "pending",
    "payment_submitted",
    "confirmed",
)


async def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA foreign_keys = ON")

        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                service TEXT NOT NULL,
                booking_date TEXT NOT NULL,
                booking_time TEXT NOT NULL,
                client_name TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(user_id)
            )
        """)

        await db.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS unique_active_slot
            ON bookings(booking_date, booking_time)
            WHERE status IN (
                'pending',
                'payment_submitted',
                'confirmed'
            )
        """)

        await db.commit()


async def add_user(user_id, username, full_name):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO users(user_id, username, full_name)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                full_name = excluded.full_name
        """, (user_id, username, full_name))

        await db.commit()


async def create_booking(
    user_id,
    service,
    booking_date,
    booking_time,
    client_name,
):
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            cursor = await db.execute("""
                INSERT INTO bookings (
                    user_id,
                    service,
                    booking_date,
                    booking_time,
                    client_name,
                    status
                )
                VALUES (?, ?, ?, ?, ?, 'pending')
            """, (
                user_id,
                service,
                booking_date,
                booking_time,
                client_name,
            ))

            await db.commit()
            return cursor.lastrowid

    except aiosqlite.IntegrityError:
        return None


async def get_booking(booking_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        cursor = await db.execute(
            "SELECT * FROM bookings WHERE id = ?",
            (booking_id,),
        )

        row = await cursor.fetchone()
        return dict(row) if row else None


async def update_booking_status(booking_id, status):
    allowed = {
        "pending",
        "payment_submitted",
        "confirmed",
        "cancelled",
    }

    if status not in allowed:
        raise ValueError("Недопустимый статус записи")

    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "UPDATE bookings SET status = ? WHERE id = ?",
            (status, booking_id),
        )

        await db.commit()
        return cursor.rowcount > 0


async def is_slot_free(booking_date, booking_time):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            SELECT 1 FROM bookings
            WHERE booking_date = ?
            AND booking_time = ?
            AND status IN (
                'pending',
                'payment_submitted',
                'confirmed'
            )
            LIMIT 1
        """, (booking_date, booking_time))

        return await cursor.fetchone() is None


async def get_user_bookings(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        cursor = await db.execute("""
            SELECT * FROM bookings
            WHERE user_id = ?
            ORDER BY booking_date DESC, booking_time DESC
        """, (user_id,))

        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_pending_bookings():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        cursor = await db.execute("""
            SELECT * FROM bookings
            WHERE status = 'payment_submitted'
            ORDER BY created_at
        """)

        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
