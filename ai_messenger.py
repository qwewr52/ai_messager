import sys
import json
import time
from datetime import datetime
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QTextEdit, QPushButton, QLabel, QFrame, 
                             QScrollArea, QComboBox, QSpinBox)
from PyQt5.QtCore import QThread, pyqtSignal, Qt
from PyQt5.QtGui import QFont
from gigachat import GigaChat

AUTH_DATA = "MDE5YzUxYTYtZTYzMy03MWY3LWE5MjQtYzk0OTM2NWNmZjI1OmYwMGFlOThhLTQ0YjUtNDczZC1iOWQ5LTViZDAyYWYzYjRjNw=="

CONFIG = {
    "AI_A": {"name": "Giga-Skeptic", "model": "GigaChat"},
    "AI_B": {"name": "Giga-Optimist", "model": "GigaChat"}
}

MOODS = {
    "Скептик": "Ты — жесткий скептик. Подвергай сомнению каждое слово собеседника.",
    "Оптимист": "Ты — оптимист. Видишь только возможности и светлое будущее.",
    "Философ": "Ты — философ. Отвечай метафорами и глубокими рассуждениями."
}


class AIWorker(QThread):
    new_message = pyqtSignal(str, str)
    status = pyqtSignal(str)

    def __init__(self, settings):
        super().__init__()
        self.s = settings
        self.is_stopped = False

    def run(self):
        with GigaChat(credentials=AUTH_DATA, verify_ssl_certs=False) as giga:
            
            ctx_a = [{"role": "system", "content": self.s['prompt_a']}]
            ctx_b = [{"role": "system", "content": self.s['prompt_b']}]
            
            last_response = self.s['seed']

            for i in range(self.s['limit']):
                if self.is_stopped: break
                self.status.emit(f"GigaChat А думает...")
                res_a = self.ask_giga(giga, ctx_a, last_response)
                self.new_message.emit(CONFIG["AI_A"]["name"], res_a)
                ctx_a.append({"role": "assistant", "content": res_a})
                last_response = res_a
                
                time.sleep(1)
                if self.is_stopped: break

                self.status.emit(f"GigaChat Б думает...")
                res_b = self.ask_giga(giga, ctx_b, last_response)
                self.new_message.emit(CONFIG["AI_B"]["name"], res_b)
                ctx_b.append({"role": "assistant", "content": res_b})
                last_response = res_b

            self.status.emit("Диалог завершен.")

    def ask_giga(self, giga, history, prompt):
        try:
            history.append({"role": "user", "content": prompt})
            response = giga.chat({
                "model": "GigaChat", 
                "messages": history
            })
            return response.choices[0].message.content
        except Exception as e:
            return f"Ошибка GigaChat: {str(e)}"


STYLE_SHEET = """
QWidget { background-color: #0F0F0F; color: #FFFFFF; font-family: 'Segoe UI'; }
QFrame#MsgA { background-color: #262626; border-radius: 15px; margin: 5px; }
QFrame#MsgB { background-color: #0055FF; border-radius: 15px; margin: 5px; }
QPushButton { background-color: #0095F6; border: none; border-radius: 8px; padding: 10px; font-weight: bold; }
QComboBox, QSpinBox { background-color: #262626; border: 1px solid #333; padding: 5px; border-radius: 5px; }
QScrollArea { border: none; }
"""

class MessageWidget(QFrame):
    def __init__(self, name, text, is_b=False):
        super().__init__()
        self.setObjectName("MsgB" if is_b else "MsgA")
        layout = QVBoxLayout(self)
        n_lbl = QLabel(name.upper())
        n_lbl.setStyleSheet("font-size: 10px; color: #8E8E8E; font-weight: bold;")
        m_lbl = QLabel(text); m_lbl.setWordWrap(True)
        layout.addWidget(n_lbl); layout.addWidget(m_lbl)

class GigaMessenger(QWidget):
    def __init__(self):
        super().__init__()
        self.setStyleSheet(STYLE_SHEET)
        self.resize(500, 800)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        head = QLabel("AI MESSENGER"); head.setFont(QFont("Arial", 16, QFont.Bold))
        head.setAlignment(Qt.AlignCenter); layout.addWidget(head)

        cfg = QHBoxLayout()
        self.mood_a = QComboBox(); self.mood_a.addItems(MOODS.keys())
        self.mood_b = QComboBox(); self.mood_b.addItems(MOODS.keys())
        self.mood_b.setCurrentText("Оптимист")
        self.iters = QSpinBox(); self.iters.setValue(3)
        
        cfg.addWidget(self.mood_a); cfg.addWidget(self.mood_b); cfg.addWidget(self.iters)
        layout.addLayout(cfg)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.container = QWidget()
        self.chat_layout = QVBoxLayout(self.container)
        self.chat_layout.addStretch()
        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll)

        self.status_lbl = QLabel("Ready")
        layout.addWidget(self.status_lbl)
        
        btn = QPushButton("START")
        btn.clicked.connect(self.start)
        layout.addWidget(btn)

    def start(self):
        settings = {
            'prompt_a': MOODS[self.mood_a.currentText()],
            'prompt_b': MOODS[self.mood_b.currentText()],
            'seed': "Начнем обсуждение роли искусственного интеллекта в жизни человека.",
            'limit': self.iters.value()
        }
        self.worker = AIWorker(settings)
        self.worker.new_message.connect(self.add_msg)
        self.worker.status.connect(self.status_lbl.setText)
        self.worker.start()

    def add_msg(self, name, text):
        is_b = (name == CONFIG["AI_B"]["name"])
        self.chat_layout.insertWidget(self.chat_layout.count() - 1, MessageWidget(name, text, is_b))
        self.scroll.verticalScrollBar().setValue(self.scroll.verticalScrollBar().maximum())

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = GigaMessenger(); win.show()
    sys.exit(app.exec_())