from datetime import date
from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from pydantic import BaseModel, Field
from typing import Literal, List

app = FastAPI(title="Reservas de Restaurant", version="1.0")

SECRET_KEY = "admin"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

ESTADO_RESERVA = Literal["disponible", "reservado"]

reservas = []

class Reserva(BaseModel):
    id: int = Field(..., gt=0, description="Identificador de la reserva")
    nombre_cliente: str = Field(..., min_length=3, description="Nombre del cliente")
    dia_semana: str = Field(..., description="Día de la semana")
    hora: int = Field(..., ge=0, le=22, description="Hora de la reserva (0-22)")
    estado: ESTADO_RESERVA = Field(default="disponible")
    num_personas: int = Field(..., ge=1, le=10, description="Número de personas")

    @staticmethod
    def validar_dia_semana(dia_semana):
        if dia_semana.lower() == "domingo":
            raise ValueError("No se pueden reservar citas en domingo.")

    def model_post_init(self, __context):
        self.validar_dia_semana(self.dia_semana)
security = HTTPBearer()

def verificar_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Token inválido")

def buscar_reserva_por_id(reserva_id: int):
    for r in reservas:
        if r["id"] == reserva_id:
            return r
    return None

@app.get("/reservas", response_model=List[Reserva], tags=["Reservas"])
async def listar_reservas(disponibles_only: bool = Query(False), token: dict = Depends(verificar_token)):
    """Lista todas las reservas, opcionalmente solo las disponibles. Protegido por JWT."""
    if disponibles_only:
        return [r for r in reservas if r["estado"] == "disponible"]
    return reservas

@app.post("/reservas", response_model=Reserva, tags=["Reservas"])
async def crear_reserva(reserva: Reserva):
    """Crea una nueva reserva. No permite domingo."""
    try:
        Reserva.validar_dia_semana(reserva.dia_semana)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if buscar_reserva_por_id(reserva.id):
        raise HTTPException(status_code=400, detail="ID de reserva ya existe")
    reservas.append(reserva.dict())
    return reserva

@app.get("/reservas/{reserva_id}", response_model=Reserva, tags=["Reservas"])
async def obtener_reserva(reserva_id: int):
    """Obtiene una reserva por su ID."""
    reserva = buscar_reserva_por_id(reserva_id)
    if not reserva:
        raise HTTPException(status_code=404, detail="Reserva no encontrada")
    return reserva

@app.put("/reservas/{reserva_id}", response_model=Reserva, tags=["Reservas"])
async def cancelar_reserva(reserva_id: int, token: dict = Depends(verificar_token)):
    """Cancela una reserva (cambia estado a disponible). Protegido por JWT."""
    reserva = buscar_reserva_por_id(reserva_id)
    if not reserva:
        raise HTTPException(status_code=404, detail="Reserva no encontrada")
    reserva["estado"] = "disponible"
    return reserva

@app.post("/token")
async def login():
    payload = {"user": "admin"}
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return {"access_token": token}

@app.post("/reservas/{reserva_id}/confirmar", response_model=Reserva, tags=["Reservas"])
async def confirmar_reserva(reserva_id: int):
    """Confirma una reserva existente."""
    reserva = buscar_reserva_por_id(reserva_id)
    if not reserva:
        raise HTTPException(status_code=404, detail="Reserva no encontrada")
    reserva["estado"] = "reservado"
    return reserva

@app.delete("/reservas/{reserva_id}", response_model=Reserva, tags=["Reservas"])
async def cancelar_reserva(reserva_id: int):
    """Cancela una reserva existente."""
    reserva = buscar_reserva_por_id(reserva_id)
    if not reserva:
        raise HTTPException(status_code=404, detail="Reserva no encontrada")
    reservas.remove(reserva)
    return reserva  



