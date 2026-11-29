import aiosqlite
from datetime import datetime
from typing import Optional, List, Dict
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "bot.db")


async def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                created_at TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                service_type TEXT,
                price INTEGER,
                date TEXT,
                time TEXT,
                client_name TEXT,
                status TEXT DEFAULT 'pending',
                created_at TEXT,
                paid_at TEXT,
                confirmed_at TEXT,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)
        await db.commit()


async def add_user(user_id: int, username: str = None, full_name: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT OR IGNORE INTO users (user_id, username, full_name, created_at)
            VALUES (?, ?, ?, ?)
        """, (user_id, username, full_name, datetime.now().isoformat()))
        await db.commit()


async def create_booking(user_id: int, service_type: str, price: int,
                         date: str, time: str, client_name: str) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO bookings (user_id, service_type, price, date, time, client_name, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
        """, (user_id, service_type, price, date, time, client_name, datetime.now().isoformat()))
        await db.commit()
        return cursor.lastrowid


async def get_booking(booking_id: int) -> Optional[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def update_booking_status(booking_id: int, status: str):
    async with aiosqlite.connect(DB_PATH) as db:
        now = datetime.now().isoformat()
        if status == "paid":
            await db.execute(
                "UPDATE bookings SET status = ?, paid_at = ? WHERE id = ?",
                (status, now, booking_id)
            )
        elif status == "confirmed":
            await db.execute(
                "UPDATE bookings SET status = ?, confirmed_at = ? WHERE id = ?",
                (status, now, booking_id)
            )
        else:
            await db.execute(
                "UPDATE bookings SET status = ? WHERE id = ?",
                (status, booking_id)
            )
        await db.commit()


async def is_slot_free(date: str, time: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            SELECT COUNT(*) FROM bookings
            WHERE date = ? AND time = ? AND status IN ('pending', 'paid', 'confirmed')
        """, (date, time))
        count = (await cursor.fetchone())[0]
        return count == 0


async def get_user_bookings(user_id: int) -> List[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("""
            SELECT * FROM bookings
            WHERE user_id = ? AND status != 'cancelled'
            ORDER BY date DESC, time DESC
            LIMIT 10
        """, (user_id,))
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_pending_bookings() -> List[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("""
            SELECT * FROM bookings
            WHERE status IN ('pending', 'paid')
            ORDER BY created_at DESC
        """)
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]
