import os
import time
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

# Configuración de la base de datos (leída de variables de entorno)
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")

# SQLAlchemy 1.4+ requiere 'postgresql://' en lugar de 'postgres://' (que es lo que suele devolver Neon/Supabase)
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Modelo de Base de Datos para Transacciones Financieras
class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True, index=True)
    client = Column(String, index=True)
    amount = Column(Float)
    cac = Column(Float)  # Coste de Adquisición de Cliente (ADE)
    ltv = Column(Float)  # Lifetime Value estimado (ADE)

# Intentar crear las tablas (reintenta por si la BD tarda en arrancar)
for i in range(5):
    try:
        Base.metadata.create_all(bind=engine)
        break
    except Exception:
        time.sleep(2)

# Esquemas de entrada de datos (Pydantic)
class TransactionCreate(BaseModel):
    client: str
    amount: float
    cac: float
    ltv: float

app = FastAPI(title="SaaS Business Metrics API", version="1.0")

# Dependency para la sesión de base de datos
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# 1. Endpoint de salud (Health Check)
@app.get("/health")
def health_check():
    return {"status": "healthy", "timestamp": time.time()}

# 2. Endpoint para crear una transacción
@app.post("/transactions")
def create_transaction(tx: TransactionCreate, db: Session = Depends(get_db)):
    db_tx = Transaction(client=tx.client, amount=tx.amount, cac=tx.cac, ltv=tx.ltv)
    db.add(db_tx)
    db.commit()
    db.refresh(db_tx)
    return {"message": "Transacción guardada", "transaction_id": db_tx.id}

# 3. Endpoint analítico (ADE Metrics)
@app.get("/metrics")
def get_business_metrics(db: Session = Depends(get_db)):
    txs = db.query(Transaction).all()
    if not txs:
        return {"message": "No hay transacciones registradas todavía."}
    
    total_revenue = sum(t.amount for t in txs)
    avg_cac = sum(t.cac for t in txs) / len(txs)
    avg_ltv = sum(t.ltv for t in txs) / len(txs)
    
    # Ratio LTV/CAC (Clave para inversores y salud financiera del SaaS)
    ltv_to_cac_ratio = avg_ltv / avg_cac if avg_cac > 0 else 0
    
    return {
        "num_transactions": len(txs),
        "total_revenue": total_revenue,
        "average_cac": round(avg_cac, 2),
        "average_ltv": round(avg_ltv, 2),
        "ltv_to_cac_ratio": round(ltv_to_cac_ratio, 2),
        "health_status": "Excellent" if ltv_to_cac_ratio >= 3 else "Needs optimization (Target: LTV/CAC > 3)"
    }