#app.py
#

from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

class KanpekiItem:
    def __init__(self, id, es, en, ja):
        self.id = id
        self.es = es
        self.en = en
        self.ja = ja

class DimKanpeki8:
    def __init__(self):
        self.items = self._init_items()

    def _init_items(self):
        return [
            KanpekiItem(1, "Leer", "Read", "読む (yomu)"),
            KanpekiItem(2, "Programar", "Code", "プログラムする (puroguramu suru)"),
            KanpekiItem(3, "Tocar", "Play instrument", "演奏する (ensou suru)"),
            KanpekiItem(4, "Cantar", "Sing", "歌う (utau)"),
            KanpekiItem(5, "Escribir", "Write", "書く (kaku)"),
            KanpekiItem(6, "Ejercitar", "Exercise", "運動する (undou suru)"),
            KanpekiItem(7, "Meditar", "Meditate", "瞑想する (meisou suru)"),
            KanpekiItem(8, "Conversar", "Talk", "話す (hanasu)")
        ]

    def get_all(self):
        return self.items

    def get_by_id(self, id):
        return next((x for x in self.items if x.id == id), None)


dim = DimKanpeki8()

@app.route("/")
def index():
    return render_template("index.html", items=dim.get_all())

@app.route("/traducir", methods=["POST"])
def traducir():
    data = request.json
    print("VARIABLES:" + str(data) )
    item = dim.get_by_id(int(data["id"]))
    idioma = data["idioma"]

    if idioma == "ja":
        texto = item.ja
    elif idioma == "en":
        texto = item.en
    else:
        texto = item.es

    return jsonify({"texto": texto})



import sqlite3

DB_NAME = "kanpeki.db"

class FraseRepository:

    @staticmethod
    def get_frases(dim_id):
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()

        cur.execute("SELECT texto FROM Frase WHERE dim_id = ?", (dim_id,))
        rows = cur.fetchall()

        conn.close()
        return [r[0] for r in rows]

class MenuRepository:

    @staticmethod
    def get_opciones():
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()

        cur.execute("""
        SELECT nombre, ruta, icono
        FROM Opcion
        ORDER BY orden
        """)

        rows = cur.fetchall()
        conn.close()

        return [{"nombre": r[0], "ruta": r[1], "icono": r[2]} for r in rows]


@app.context_processor
def inject_menu():
    return dict(menu_opciones=MenuRepository.get_opciones())
        
@app.route("/frases", methods=["POST"])
def frases():
    data = request.json
    dim_id = int(data["id"])

    frases = FraseRepository.get_frases(dim_id)

    if not frases:
        return jsonify({
            "ok": False,
            "mensaje": f"No hay frases. Inserta con:\nINSERT INTO Frase (dim_id, texto) VALUES ({dim_id}, 'Tu frase aquí');"
        })

    return jsonify({
        "ok": True,
        "frases": frases
    })

if __name__ == "__main__":
    app.run(debug=True)