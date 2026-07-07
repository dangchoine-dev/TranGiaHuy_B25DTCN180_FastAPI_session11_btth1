from fastapi import FastAPI, HTTPException, Depends, Request, status
from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime

DATABASE_URL = "mysql+pymysql://root:password@localhost:3306/parking_db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

app = FastAPI()

class ParkingSlotModel(Base):
    __tablename__ = "parking_slots"

    id = Column(Integer, primary_key=True, index=True)
    slot_code = Column(String(50), unique=True, nullable=False)
    zone_name = Column(String(255), nullable=False)
    max_weight = Column(Integer, nullable=False)
    is_available = Column(Boolean, default=True)

Base.metadata.create_all(bind=engine)

class ParkingSlot(BaseModel):
    slot_code: str
    zone_name: str = Field(..., min_length=3)
    max_weight: int = Field(..., gt=0)

class BaseResponse(BaseModel):
    status_code: int
    message: str
    data: Optional[Any]
    error: Optional[str]
    timestamp: str
    path: str

def create_response(request: Request, status_code: int, message: str, data=None, error=None):
    return BaseResponse(
        status_code=status_code,
        message=message,
        data=data,
        error=error,
        timestamp=datetime.now().isoformat(),
        path=request.url.path
    )

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/parking-slots", status_code=status.HTTP_201_CREATED)
def create_slot(request: Request, slot: ParkingSlot, db: Session = Depends(get_db)):
    new_slot = ParkingSlotModel(
        slot_code=slot.slot_code,
        zone_name=slot.zone_name,
        max_weight=slot.max_weight
    )
    try:
        db.add(new_slot)
        db.commit()
        db.refresh(new_slot)
        return create_response(
            request,
            status.HTTP_201_CREATED,
            "Thêm vị trí đỗ xe thành công",
            new_slot
        )
    except:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Slot code already exists"
        )
@app.get("/parking-slots")
def get_slots(request: Request, db: Session = Depends(get_db)):
    slots = db.query(ParkingSlotModel).all()
    return create_response(
        request,
        status.HTTP_200_OK,
        "Lấy danh sách thành công",
        slots
    )
@app.get("/parking-slots/{slot_id}")
def get_slot(request: Request, slot_id: int, db: Session = Depends(get_db)):
    slot = db.query(ParkingSlotModel).filter(ParkingSlotModel.id == slot_id).first()

    if not slot:
        raise HTTPException(
            status_code=404,
            detail="Parking slot not found"
        )

    return create_response(
        request,
        status.HTTP_200_OK,
        "Lấy chi tiết thành công",
        slot
    )