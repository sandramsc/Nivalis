import logging
import os

from dotenv import load_dotenv
from holiday.bot import HolidayBot
from holiday.config import Config

if __name__ == "__main__":
    load_dotenv()
    logging.basicConfig(level=logging.INFO)
    HolidayBot(Config.from_env()).run(
        os.environ["DISCORD_TOKEN"],
        log_handler=None
    )