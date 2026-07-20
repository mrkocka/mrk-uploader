import sqlite3
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ServerProfile:
    id: int
    name: str
    ip: str
    port: int
    user: str
    password: str
    remote_path: str


class ServerRepository:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.init_database()

    def connect(self):
        return sqlite3.connect(self.db_path)

    def init_database(self) -> None:
        with self.connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS servers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    ip TEXT NOT NULL,
                    port INTEGER NOT NULL,
                    user TEXT NOT NULL,
                    password TEXT NOT NULL,
                    remote_path TEXT NOT NULL DEFAULT ''
                )
                """
            )
            cursor.execute("PRAGMA table_info(servers)")
            columns = {row[1] for row in cursor.fetchall()}
            if "remote_path" not in columns:
                cursor.execute("ALTER TABLE servers ADD COLUMN remote_path TEXT NOT NULL DEFAULT ''")

    def list_profiles(self) -> list[ServerProfile]:
        with self.connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, name, ip, port, user, password, remote_path
                FROM servers
                ORDER BY name COLLATE NOCASE
                """
            )
            return [ServerProfile(*row) for row in cursor.fetchall()]

    def get_profile_by_name(self, name: str) -> ServerProfile | None:
        with self.connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, name, ip, port, user, password, remote_path
                FROM servers
                WHERE name = ?
                """,
                (name,),
            )
            row = cursor.fetchone()
            return ServerProfile(*row) if row else None

    def get_profile(self, profile_id: int) -> ServerProfile | None:
        with self.connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, name, ip, port, user, password, remote_path
                FROM servers
                WHERE id = ?
                """,
                (profile_id,),
            )
            row = cursor.fetchone()
            return ServerProfile(*row) if row else None

    def add_profile(self, name: str, ip: str, port: int, user: str, password: str, remote_path: str) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO servers (name, ip, port, user, password, remote_path)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (name, ip, port, user, password, remote_path),
            )

    def update_profile(
        self,
        profile_id: int,
        name: str,
        ip: str,
        port: int,
        user: str,
        password: str,
        remote_path: str,
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE servers
                SET name = ?, ip = ?, port = ?, user = ?, password = ?, remote_path = ?
                WHERE id = ?
                """,
                (name, ip, port, user, password, remote_path, profile_id),
            )

    def delete_profile(self, profile_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM servers WHERE id = ?", (profile_id,))
