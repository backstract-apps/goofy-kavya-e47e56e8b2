

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

engine = create_engine(
     "sqlite+libsql:///embedded.db",
     connect_args={
         "sync_url": "libsql://coll-6b28e45fbf474953aa5b9204c632fba9-mayson.aws-ap-south-1.turso.io",
         "auth_token": "eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9.eyJpYXQiOjE3ODEzNDQ5MzAsInAiOnsicm9hIjp7Im5zIjpbIjAxOWVjMDZlLTgxMDEtNzBiMC04MWIyLTg5ZjQzZjY2Y2IzZCJdfSwicnciOnsibnMiOlsiMDE5ZWMwNmUtODEwMS03MGIwLTgxYjItODlmNDNmNjZjYjNkIl19fSwicmlkIjoiNTA2MGZjNGMtNzE5ZC00OGYwLWE4MzItZWNhZmE2NjljMjhkIn0.lo941UYh86dLUVZHAHmI1AFNgCb2fMf5Hv30i-zc1gK7bFevSQSmonN8g3zG1dmC4vUCqUEkMg6Y6yZuUtSJAg",
     },
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)
Base = declarative_base()

