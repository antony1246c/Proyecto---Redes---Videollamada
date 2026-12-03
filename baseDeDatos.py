import hashlib
import sqlite3


class DatabaseSubsystem:
    def __init__(self, db_name="redes_videollamada.db"):
        self.db_name = db_name
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_name) as conn:
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS usuarios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS registro_llamadas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario_origen TEXT NOT NULL,
                    destino TEXT NOT NULL,
                    fecha DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()

    def _hash_password(self, password: str) -> str:
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    def register_user(self, username: str, password: str) -> bool:
        try:
            with sqlite3.connect(self.db_name) as conn:
                conn.execute(
                    "INSERT INTO usuarios (username, password_hash) VALUES (?, ?)",
                    (username, self._hash_password(password)),
                )
            return True
        except sqlite3.IntegrityError:
            return False

    def verify_user(self, username: str, password: str) -> bool:
        with sqlite3.connect(self.db_name) as conn:
            cur = conn.cursor()
            cur.execute("SELECT password_hash FROM usuarios WHERE username = ?", (username,))
            row = cur.fetchone()
            return bool(row and row[0] == self._hash_password(password))

    def log_call(self, caller: str, target: str):
        with sqlite3.connect(self.db_name) as conn:
            conn.execute(
                "INSERT INTO registro_llamadas (usuario_origen, destino) VALUES (?, ?)",
                (caller, target),
            )