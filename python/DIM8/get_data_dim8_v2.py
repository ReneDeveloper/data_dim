#get_data_dim8_v2.py

# data_dim8_voice_v2.py

import os
import datetime
from typing import Dict, List

import pyttsx3
import speech_recognition as sr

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


class DimensionValue(Base):
    __tablename__ = "dimension_values"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_name = Column(String(100), nullable=False)
    dimension_name = Column(String(100), nullable=False)
    level_name = Column(String(100), nullable=False)
    value = Column(String(1000), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.now)


# =========================
# LOGGER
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

        with open(self.log_full_path, "a", encoding="utf-8") as f:
            f.write(formatted + "\n")

        session = self.Session()
        try:
            session.add(LogModel(session_name=self.session_name, message=message))
            session.commit()
        finally:
            session.close()

        print(formatted)


# =========================
# VOICE LISTENER
# =========================
class VoiceListener:
    def __init__(self, logger: Logger):
        self.logger = logger
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()

        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source)

    def escuchar(self) -> str:
        with self.microphone as source:
            self.logger.l("Escuchando...")
            audio = self.recognizer.listen(source)

        try:
            texto = self.recognizer.recognize_google(audio, language="es-CL")
            self.logger.l(f"Reconocido: {texto}")
            return texto.lower()

        except:
            return ""


# =========================
# DIMENSION BASE (8)
# =========================
class DimCuerpoColor:
    NAME = "DIM_CUERPO_COLOR"

    # 8 niveles (estructura fija)
    LEVELS = [
        "cabeza_blanco",
        "brazo_derecho_rojo",
        "pierna_derecha_rojo",
        "brazo_izquierdo_azul",
        "pierna_izquierda_azul",
        "cintura_blanco",
        "pies_negro",
        "tierra_negro"
    ]


# =========================
# BASIC VOICE BOT V2
# =========================
class BasicVoiceBotV2:
    def __init__(self, logger: Logger, commands_file: str):
        self.logger = logger
        self.commands_file = commands_file

        self.engine_tts = pyttsx3.init()
        self.listener = VoiceListener(logger)

        self.txt_commands: Dict[str, List[str]] = {}
        self.commands_dict: Dict[str, int] = {}

    # =========================
    # TTS
    # =========================
    def speak(self, text: str):
        self.logger.l(f"TTS: {text}")
        self.engine_tts.say(text)
        self.engine_tts.runAndWait()

    # =========================
    # COMANDOS
    # =========================
    def load_commands(self):
        if not os.path.exists(self.commands_file):
            return

        with open(self.commands_file, "r", encoding="utf-8") as f:
            for index, line in enumerate(f):
                line = line.strip()
                if not line or ":" not in line:
                    continue

                key, phrases = line.split(":", 1)
                key = key.strip().upper()

                frases = [p.strip().replace('"', "").lower() for p in phrases.split(",") if p.strip()]
                self.txt_commands[key] = frases[:16]
                self.commands_dict[key] = index

    def _buscar_comando(self, texto: str) -> str:
        for key, frases in self.txt_commands.items():
            for frase in frases:
                if frase in texto:
                    return key
        return ""

    # =========================
    # GUARDAR DIMENSION
    # =========================
    def guardar_valor(self, dimension, level, value):
        session = self.logger.Session()
        try:
            session.add(DimensionValue(
                session_name=self.logger.session_name,
                dimension_name=dimension,
                level_name=level,
                value=value
            ))
            session.commit()
        finally:
            session.close()

    # =========================
    # FLUJO DIMENSION 8
    # =========================
    def flujo_dimension(self):
        dimension = DimCuerpoColor.NAME

        self.speak("Dime el nombre del concepto para la dimensión")
        nombre = self.listener.escuchar()

        if not nombre:
            self.speak("No se entendió el concepto")
            return

        self.logger.l(f"Dimension conceptual: {nombre}")

        # recorrer 8 niveles
        for level in DimCuerpoColor.LEVELS:
            self.speak(f"Define valor para {level}")
            valor = self.listener.escuchar()

            if not valor:
                valor = "NULL"

            self.guardar_valor(dimension, level, valor)
            self.logger.l(f"Guardado {level} = {valor}")

        self.speak("Dimensión completada")

    # =========================
    # LOOP
    # =========================
    def run(self):
        self.logger.l("Bot V2 iniciado")

        while True:
            entrada = self.listener.escuchar()

            if not entrada:
                continue

            key = self._buscar_comando(entrada)

            if key == "SALIR":
                self.speak("Apagando sistema")
                break

            elif key == "DIMENSION":
                self.flujo_dimension()

            else:
                self.logger.l("Sin comando")


# =========================
# MAIN
# =========================
class MainApp:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    LOG_DIR = os.path.join(BASE_DIR, "logs")
    DB_PATH = os.path.join(BASE_DIR, "voicebot_v2.db")
    COMMANDS_FILE = os.path.join(BASE_DIR, "commands.txt")

    SESSION_NAME = "VOICE_DIM8"

    @staticmethod
    def main():
        logger = Logger(
            session_name=MainApp.SESSION_NAME,
            log_dir=MainApp.LOG_DIR,
            db_path=MainApp.DB_PATH
        )

        bot = BasicVoiceBotV2(
            logger=logger,
            commands_file=MainApp.COMMANDS_FILE
        )

        bot.load_commands()
        bot.run()


if __name__ == "__main__":
    MainApp.main()