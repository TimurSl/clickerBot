from pathlib import Path

from dotenv import load_dotenv
import os

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
if not ENV_PATH.exists():
    ENV_PATH = BASE_DIR.parent / ".env"

load_dotenv(dotenv_path=ENV_PATH)

BOT_TOKEN = os.getenv("BOT_TOKEN")
DATABASE_PATH = os.getenv("DATABASE_PATH", "clicker.db")

CLICK_COOLDOWN = int(os.getenv("CLICK_COOLDOWN", 10))
SUPERCLICK_COOLDOWN = int(os.getenv("SUPERCLICK_COOLDOWN", 60))
SUPERCLICK_CHANCE = float(os.getenv("SUPERCLICK_CHANCE", 0.20))

INVITE_INTERVAL = int(os.getenv("INVITE_INTERVAL", 300))
INVITE_TIMEOUT = int(os.getenv("INVITE_TIMEOUT", 30))
INVITE_SUPERCLICK_CHANCE = float(os.getenv("INVITE_SUPERCLICK_CHANCE", 0.30))

INVEST_MIN_HOURS = int(os.getenv("INVEST_MIN_HOURS", 1))
INVEST_MAX_HOURS = int(os.getenv("INVEST_MAX_HOURS", 24))
INVEST_LOSE_CHANCE = float(os.getenv("INVEST_LOSE_CHANCE", 0.20))
INVEST_GROWTH_MIN = float(os.getenv("INVEST_GROWTH_MIN", 1.20))
INVEST_GROWTH_MAX = float(os.getenv("INVEST_GROWTH_MAX", 2.50))

NORMAL_NAME = os.getenv("NORMAL_NAME", "Клик")
FAST_NAME = os.getenv("FAST_NAME", "Быстрый клик")
SUPER_NAME = os.getenv("SUPER_NAME", "Суперклик")
EXP_NAME = os.getenv("EXP_NAME", "Опыт")
