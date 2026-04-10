from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.routers import auth, aws_accounts, collection, dashboard, findings, iam_audit

app = FastAPI(title=settings.app_name)
allowed_origins = [origin.strip() for origin in settings.cors_origins.split(',') if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins or ['http://localhost:5176'],
    allow_credentials=False,
    allow_methods=['*'],
    allow_headers=['*'],
)


@app.on_event('startup')
def on_startup():
    Base.metadata.create_all(bind=engine)


@app.get('/health')
def health():
    return {'status': 'ok'}


app.include_router(auth.router, prefix='/api')
app.include_router(aws_accounts.router, prefix='/api')
app.include_router(collection.router, prefix='/api')
app.include_router(dashboard.router, prefix='/api')
app.include_router(findings.router, prefix='/api')
app.include_router(iam_audit.router, prefix='/api')
