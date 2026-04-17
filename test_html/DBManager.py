#DBManager.py


import sqlite3

class DBManager:
    def __init__(self, db_name="kanpeki.db"):
        self.db_name = db_name

    def connect(self):
        return sqlite3.connect(self.db_name)

    def init_db(self):
        conn = self.connect()
        cur = conn.cursor()

        # Tabla base (dimensión)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS DimKanpeki8 (
            id INTEGER PRIMARY KEY,
            nombre TEXT
        )
        """)

        # Tabla frases
        cur.execute("""
        CREATE TABLE IF NOT EXISTS Frase (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dim_id INTEGER,
            texto TEXT,
            FOREIGN KEY(dim_id) REFERENCES DimKanpeki8(id)
        )
        """)

        # Insert base (8 elementos)
        cur.executemany("""
        INSERT OR IGNORE INTO DimKanpeki8 (id, nombre) VALUES (?,?)
        """, [
            (1,"Leer"),
            (2,"Programar"),
            (3,"Tocar"),
            (4,"Cantar"),
            (5,"Escribir"),
            (6,"Ejercitar"),
            (7,"Meditar"),
            (8,"Conversar")
        ])

        conn.commit()
        conn.close()


    def init_menu(self):
        conn = self.connect()
        cur = conn.cursor()

        # Tabla menú
        cur.execute("""
        CREATE TABLE IF NOT EXISTS Menu (
            id INTEGER PRIMARY KEY,
            nombre TEXT
        )
        """)

        # Tabla opciones
        cur.execute("""
        CREATE TABLE IF NOT EXISTS Opcion (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            menu_id INTEGER,
            nombre TEXT,
            ruta TEXT,
            icono TEXT,
            orden INTEGER,
            FOREIGN KEY(menu_id) REFERENCES Menu(id)
        )
        """)

        # Insert menú base
        cur.execute("INSERT OR IGNORE INTO Menu (id, nombre) VALUES (1, 'Principal')")

        # 8 opciones (regla cumplida)
        cur.executemany("""
        INSERT OR IGNORE INTO Opcion (id, menu_id, nombre, ruta, icono, orden)
        VALUES (?,?,?,?,?,?)
        """, [
            (1,1,'Dashboard','/','🏠',1),
            (2,1,'Kanpeki','/kanpeki','🧠',2),
            (3,1,'Frases','/frases_view','💬',3),
            (4,1,'Tracking','/tracking','📊',4),
            (5,1,'Voz','/voz','🎤',5),
            (6,1,'Config','/config','⚙️',6),
            (7,1,'DBA','/dba','🗄️',7),
            (8,1,'Logs','/logs','📜',8)
        ])

        conn.commit()
        conn.close()

if __name__ == "__main__":
    DBManager().init_db()
    DBManager().init_menu()
