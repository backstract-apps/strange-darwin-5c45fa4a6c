

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

engine = create_engine(
     "sqlite+libsql:///embedded.db",
     connect_args={
         "sync_url": "libsql://coll-babdd07cae2a43658f8346cbed1c0a4e-mayson.aws-ap-south-1.turso.io",
         "auth_token": "eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9.eyJpYXQiOjE3ODAxNTA2NDIsInAiOnsicm9hIjp7Im5zIjpbIjAxOWU3OTNmLTFkMDEtNzE4Mi05ZWU0LWIzMTFmMzUyOWU4YSJdfSwicnciOnsibnMiOlsiMDE5ZTc5M2YtMWQwMS03MTgyLTllZTQtYjMxMWYzNTI5ZThhIl19fSwicmlkIjoiMTM0YThiNTUtNzZmOC00NTczLThkZWItMWQ1ZGRjNjc0ZTE1In0.0Zh9vIrnbWCHITAmMF3-Lr2JydtG1yM2pfUqNewfTndAke3dnp6_RT0adr6_6z_Cz3GubmYXlQwuCwCwNNqLBQ",
     },
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)
Base = declarative_base()

