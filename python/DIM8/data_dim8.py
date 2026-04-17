#data_dim8.py
"""
las ideas fluyen más rápido que los dedos
y fluyen más rápido que la voz
y fluyen más rápido que la mente
y fluyen más rápido que las ondas que percibe el cerebro
 fluyen más rápido que su conjunto, 
 las ideas cuando son complejas no logran sincronizar con el cerebro que no pueda crear los vínculos,
 para poder crear los vínculos y para que exista el dato, primero debe haber una base sensitiva previa.
El software solo se carga cuando tiene configurado un set de datos compatible.
Esto es a modo binario en máquinas y a modo TriDimiensional
  con la metada de ese conocimiento
"""

import os
import datetime
from typing import Dict, List
import pyttsx3
from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker

# =========================
# SQLALCHEMY BASE
# =========================
Base = declarative_base()


class LogModel(Base):
    __tablename__ = "logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_name = Column(String(100), nullable=False)
    message = Column(String(1000), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.now)


# =========================
# LOGGER (TXT + SQLITE)
# =========================
class Logger:
    def __init__(self, session_name: str, log_dir: str, db_path: str):
        self.session_name = session_name
        self.log_dir = log_dir
        self.db_path = db_path

        os.makedirs(self.log_dir, exist_ok=True)

        now = datetime.datetime.now()
        self.log_filename = now.strftime("%Y%m%d_%H%M") + ".log"
        self.log_full_path = os.path.join(self.log_dir, self.log_filename)

        self.engine = create_engine(f"sqlite:///{self.db_path}", echo=False)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def l(self, message: str):
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        formatted = f"[{timestamp}] [{self.session_name}] {message}"

        # TXT
        with open(self.log_full_path, "a", encoding="utf-8") as f:
            f.write(formatted + "\n")

        # SQLITE
        session = self.Session()
        try:
            row = LogModel(
                session_name=self.session_name,
                message=message
            )
            session.add(row)
            session.commit()
        finally:
            session.close()

        print(formatted)


# =========================
# BASIC VOICE BOT
# =========================
class BasicVoiceBot:
    def __init__(self, logger: Logger, commands_file: str):
        self.logger = logger
        self.commands_file = commands_file

        # Propiedades solicitadas (diccionarios)
        self.txt_commands: Dict[str, List[str]] = {}   # KEY -> frases
        self.commands_dict: Dict[str, int] = {}       # KEY -> index interno
        self.voices_dict: Dict[int, str] = {}         # ID -> nombre voz

        self.engine_tts = pyttsx3.init()
        self.current_voice_id = None

    # =========================
    # BUSCAR Y GUARDAR VOCES DEL SISTEMA
    # =========================
    def voces_disponibles(self) -> Dict[int, str]:
        voices = self.engine_tts.getProperty("voices")

        self.voices_dict.clear()

        # Guardamos en diccionario (estructura ordenada y auditable)
        for idx, voice in enumerate(voices):
            self.voices_dict[idx] = voice.name

        # Set voz inicial si existe
        if self.voices_dict:
            self.current_voice_id = 0
            self.engine_tts.setProperty("voice", voices[0].id)

        self.logger.l(f"Voces detectadas: {len(self.voices_dict)}")
        self.logger.l(f"Listado voces: {self.voices_dict}")

        return self.voices_dict

    # =========================
    # CAMBIAR VOZ (SIGUIENTE)
    # =========================
    def cambia_voz(self):
        if not self.voices_dict:
            self.logger.l("No hay voces cargadas")
            return None

        total = len(self.voices_dict)
        self.current_voice_id = (self.current_voice_id + 1) % total

        voices = self.engine_tts.getProperty("voices")
        nueva = voices[self.current_voice_id]
        self.engine_tts.setProperty("voice", nueva.id)

        self.logger.l(f"Voz cambiada a: {nueva.name}")
        return nueva.name

    # =========================
    # CARGAR COMANDOS DESDE TXT
    # Formato:
    # KEY: "frase1", "frase2"
    # =========================
    def load_commands(self):
        self.logger.l("CARGANDO:" + self.commands_file)
        if not os.path.exists(self.commands_file):
            raise FileNotFoundError(f"Archivo no encontrado: {self.commands_file}")

        self.txt_commands.clear()
        self.commands_dict.clear()

        with open(self.commands_file, "r", encoding="utf-8") as f:
            for index, line in enumerate(f):
                line = line.strip()
                if not line or ":" not in line:
                    continue

                key, phrases = line.split(":", 1)
                key = key.strip().upper()

                frases = []
                for p in phrases.split(","):
                    clean = p.strip().replace('"', "").lower()
                    if clean:
                        frases.append(clean)

                # máximo 16 frases por requisito
                frases = frases[:16]

                self.txt_commands[key] = frases
                self.commands_dict[key] = index

        self.logger.l(f"Keys cargadas en diccionario: {self.commands_dict}")
        self.logger.l(f"Total comandos: {len(self.txt_commands)}")

    # =========================
    # DETECCION DE COMANDOS
    # =========================
    def _buscar_comando(self, texto: str) -> str:
        texto = texto.lower()
        print("ELEMENTOS")
        print(self.txt_commands.items())
        for key, frases in self.txt_commands.items():
            for frase in frases:
                if frase in texto:
                    return key
        return ""

    # =========================
    # LOOP PRINCIPAL
    # =========================
    def run(self):
        self.logger.l("Bot iniciado (loop activo)")

        while True:
            entrada = input(">> ").strip()
            self.logger.l(f"Entrada: {entrada}")

            if not entrada:
                continue

            key = self._buscar_comando(entrada)

            if key == "SALIR":
                self.logger.l("KEY SALIR detectada. Terminando loop.")
                break

            elif key == "CAMBIA_VOZ":
                self.cambia_voz()

            elif key:
                self.logger.l(f"Comando reconocido: {key}")

            else:
                self.logger.l("Sin coincidencias en txt_commands")


# =========================
# MAIN CENTRAL (CONSTANTES)
# =========================
class MainApp:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    LOG_DIR = os.path.join(BASE_DIR, "logs")
    DB_PATH = os.path.join(BASE_DIR, "voicebot.db")
    COMMANDS_FILE = os.path.join(BASE_DIR, "commands.txt")
    SESSION_NAME = "VOICE_SESSION"
    VERSION = "1.0"
    MODE = "VOICE_LOOP"
    AUTHOR = "BasicVoiceBot"
    MAX_PHRASES = 16

    @staticmethod
    def main():
        logger = Logger(
            session_name=MainApp.SESSION_NAME,
            log_dir=MainApp.LOG_DIR,
            db_path=MainApp.DB_PATH
        )

        logger.l("Inicializando sistema")

        bot = BasicVoiceBot(
            logger=logger,
            commands_file=MainApp.COMMANDS_FILE
        )

        # 1. Cargar comandos (KEYS -> diccionario interno)
        bot.load_commands()

        # 2. Buscar voces reales del sistema y guardarlas en voices_dict
        voices = bot.voces_disponibles()

        logger.l(f"Diccionario de voces cargado: {voices}")
        logger.l(f"Diccionario de KEYS cargado: {bot.commands_dict}")

        # 3. Ejecutar asistente
        bot.run()

        logger.l("Sistema finalizado")


if __name__ == "__main__":
    MainApp.main()