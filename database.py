
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv()

# getting db link from .env file
db_url = os.environ["DATABASE_URL"]

engine = create_engine(db_url, pool_pre_ping=True)
session_local = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass




# helper to open and close db session for each request
def get_db():
    db = session_local()
    try:
        yield db
    finally:
        db.close()