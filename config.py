
import os

BOT_TOKEN = os.environ["BOT_TOKEN"]
OWNER_ID = int(os.environ["OWNER_ID"])
OWNER_USERNAME = os.getenv("OWNER_USERNAME", "Tkgmama21")

DATABASE_PATH = os.getenv(
    "DATABASE_PATH", "/var/data/vortex.db"
)
