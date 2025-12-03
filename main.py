from fastapi import FastAPI, Depends, HTTPException, Request, Header
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel, Field
from typing import Optional, List, Literal, Any
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.security import OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta, timezone

# Import models
from models import Base, User, Client, ProductionOrder, ComponentPartRelation, EmployeeRoleRelation, PartSupplierRelation

# Auth settings
SECRET_KEY = "change-this-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 8
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

# Database setup (SQLite)
SQLALCHEMY_DATABASE_URL = "sqlite:///./app.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create tables
Base.metadata.create_all(bind=engine)

# Seed an admin user if none exists
with SessionLocal() as db:
    admin = db.query(User).filter(User.username == "admin").first()
    if not admin:
        hashed = pwd_context.hash("admin123")
        admin = User(username="admin", hashed_password=hashed, role="admin")
        db.add(admin)
        db.commit()

# Dependency

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Auth schemas
class Token(BaseModel):
    access_token: str
    token_type: str

class UserRead(BaseModel):
    id: int
    username: str
    role: str
    class Config:
        from_attributes = True

app = FastAPI()

# Mount static files and set up templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

@app.get("/", response_model=dict)
async def root():
    return {"message": "Hello World"}

# Auth helpers
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)) -> Any:
    token = (authorization or "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def require_admin(user: Any = Depends(get_current_user)) -> Any:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return user

@app.post("/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    access_token = create_access_token({"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/me", response_model=UserRead)
def me(current: User = Depends(get_current_user)):
    return current

# Dashboard route
@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

# =========================
# Schemas for new core tables
# =========================

# Client
class ClientCreate(BaseModel):
    ClientID: str = Field(min_length=1, max_length=50)
    ClientName: str = Field(min_length=1, max_length=100)
    ClientType: Literal['整机厂','维修厂','运营商']
    ContactPerson: str = Field(min_length=1, max_length=50)
    ContactPhone: str = Field(min_length=1, max_length=20)
    Email: str = Field(min_length=5, max_length=100)
    CooperationStartDate: Optional[datetime] = None
    QualificationLevel: Literal['S','A','B','C']

class ClientRead(BaseModel):
    ClientID: str
    ClientName: str
    ClientType: str
    ContactPerson: str
    ContactPhone: str
    Email: str
    CooperationStartDate: datetime
    QualificationLevel: str
    CreateTime: datetime
    class Config:
        from_attributes = True

# ProductionOrder
class ProductionOrderCreate(BaseModel):
    OrderID: str = Field(min_length=1, max_length=50)
    ClientID: str = Field(min_length=1, max_length=50)
    OrderType: Literal['机身组件','机翼组件','定制组件']
    OrderStatus: Literal['设计中','生产中','检测中','已交付','已取消']
    OrderTime: Optional[datetime] = None
    RequiredFinishTime: datetime
    ActualFinishTime: Optional[datetime] = None
    OrderAmount: float = Field(gt=0)
    DeliveryAddress: str = Field(min_length=1, max_length=200)
    PaymentStatus: Literal['未付款','部分付款','已付款','逾期未付']
    Priority: int = Field(ge=1, le=5)

class ProductionOrderRead(BaseModel):
    OrderID: str
    ClientID: str
    OrderType: str
    OrderStatus: str
    OrderTime: datetime
    RequiredFinishTime: datetime
    ActualFinishTime: Optional[datetime]
    OrderAmount: float
    DeliveryAddress: str
    PaymentStatus: str
    Priority: int
    class Config:
        from_attributes = True

# ComponentPartRelation
class ComponentPartRelationCreate(BaseModel):
    RelationID: str = Field(min_length=1, max_length=32)
    ComponentID: str = Field(min_length=1, max_length=50)
    PartID: str = Field(min_length=1, max_length=50)
    RequiredQty: int = Field(gt=0)
    AssemblyPosition: Optional[str] = Field(default=None, max_length=100)
    AssemblyProcessRequirement: Optional[str] = None
    QualityStandard: Optional[str] = Field(default=None, max_length=100)
    Remark: Optional[str] = None

class ComponentPartRelationRead(BaseModel):
    RelationID: str
    ComponentID: str
    PartID: str
    RequiredQty: int
    AssemblyPosition: Optional[str]
    AssemblyProcessRequirement: Optional[str]
    QualityStandard: Optional[str]
    Remark: Optional[str]
    class Config:
        from_attributes = True

# EmployeeRoleRelation
class EmployeeRoleRelationCreate(BaseModel):
    RelationID: str = Field(min_length=1, max_length=32)
    EmployeeID: str = Field(min_length=1, max_length=50)
    RoleID: str = Field(min_length=1, max_length=50)
    EffectiveTime: Optional[datetime] = None
    ExpireTime: Optional[datetime] = None

class EmployeeRoleRelationRead(BaseModel):
    RelationID: str
    EmployeeID: str
    RoleID: str
    EffectiveTime: Optional[datetime]
    ExpireTime: Optional[datetime]
    class Config:
        from_attributes = True

# PartSupplierRelation
class PartSupplierRelationCreate(BaseModel):
    RelationID: str = Field(min_length=1, max_length=32)
    PartID: str = Field(min_length=1, max_length=50)
    SupplierID: str = Field(min_length=1, max_length=50)
    SupplyType: Literal['核心','备用']
    SupplyPrice: Optional[float] = Field(default=None)
    SupplyCycle: Optional[str] = Field(default=None, max_length=50)
    CooperationStatus: Optional[str] = Field(default=None, max_length=20)

class PartSupplierRelationRead(BaseModel):
    RelationID: str
    PartID: str
    SupplierID: str
    SupplyType: str
    SupplyPrice: Optional[float]
    SupplyCycle: Optional[str]
    CooperationStatus: Optional[str]
    class Config:
        from_attributes = True

# =========================
# Endpoints: admin add/delete, list/get
# =========================

# Client endpoints
@app.post("/clients", response_model=ClientRead, status_code=201)
def create_client(payload: ClientCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if db.query(Client).filter(Client.ClientID == payload.ClientID).first():
        raise HTTPException(status_code=400, detail="ClientID already exists")
    if db.query(Client).filter(Client.Email == payload.Email).first():
        raise HTTPException(status_code=400, detail="Email already exists")
    create_time = datetime.now(timezone.utc)
    coop_start = payload.CooperationStartDate or create_time
    row = Client(
        ClientID=payload.ClientID,
        ClientName=payload.ClientName,
        ClientType=payload.ClientType,
        ContactPerson=payload.ContactPerson,
        ContactPhone=payload.ContactPhone,
        Email=payload.Email,
        CooperationStartDate=coop_start,
        QualificationLevel=payload.QualificationLevel,
        CreateTime=create_time,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row

@app.get("/clients", response_model=List[ClientRead])
def list_clients(db: Session = Depends(get_db)):
    return db.query(Client).order_by(Client.CreateTime.desc()).all()

@app.get("/clients/{client_id}", response_model=ClientRead)
def get_client(client_id: str, db: Session = Depends(get_db)):
    row = db.query(Client).filter(Client.ClientID == client_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Client not found")
    return row

@app.delete("/clients/{client_id}", status_code=204)
def delete_client(client_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    row = db.query(Client).filter(Client.ClientID == client_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Client not found")
    db.delete(row)
    db.commit()
    return None

# ProductionOrder endpoints
@app.post("/orders", response_model=ProductionOrderRead, status_code=201)
def create_order(payload: ProductionOrderCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if db.query(ProductionOrder).filter(ProductionOrder.OrderID == payload.OrderID).first():
        raise HTTPException(status_code=400, detail="OrderID already exists")
    # Client must exist
    if not db.query(Client).filter(Client.ClientID == payload.ClientID).first():
        raise HTTPException(status_code=400, detail="ClientID not found")
    order_time = payload.OrderTime or datetime.now(timezone.utc)
    row = ProductionOrder(
        OrderID=payload.OrderID,
        ClientID=payload.ClientID,
        OrderType=payload.OrderType,
        OrderStatus=payload.OrderStatus,
        OrderTime=order_time,
        RequiredFinishTime=payload.RequiredFinishTime,
        ActualFinishTime=payload.ActualFinishTime,
        OrderAmount=payload.OrderAmount,
        DeliveryAddress=payload.DeliveryAddress,
        PaymentStatus=payload.PaymentStatus,
        Priority=payload.Priority,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row

@app.get("/orders", response_model=List[ProductionOrderRead])
def list_orders(db: Session = Depends(get_db)):
    return db.query(ProductionOrder).order_by(ProductionOrder.OrderTime.desc()).all()

@app.get("/orders/{order_id}", response_model=ProductionOrderRead)
def get_order(order_id: str, db: Session = Depends(get_db)):
    row = db.query(ProductionOrder).filter(ProductionOrder.OrderID == order_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="ProductionOrder not found")
    return row

@app.delete("/orders/{order_id}", status_code=204)
def delete_order(order_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    row = db.query(ProductionOrder).filter(ProductionOrder.OrderID == order_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="ProductionOrder not found")
    db.delete(row)
    db.commit()
    return None

# ComponentPartRelation endpoints
@app.post("/component-part-relations", response_model=ComponentPartRelationRead, status_code=201)
def create_component_part_relation(payload: ComponentPartRelationCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if db.query(ComponentPartRelation).filter(ComponentPartRelation.RelationID == payload.RelationID).first():
        raise HTTPException(status_code=400, detail="RelationID already exists")
    row = ComponentPartRelation(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row

@app.get("/component-part-relations", response_model=List[ComponentPartRelationRead])
def list_component_part_relations(db: Session = Depends(get_db)):
    return db.query(ComponentPartRelation).order_by(ComponentPartRelation.RelationID.desc()).all()

@app.get("/component-part-relations/{relation_id}", response_model=ComponentPartRelationRead)
def get_component_part_relation(relation_id: str, db: Session = Depends(get_db)):
    row = db.query(ComponentPartRelation).filter(ComponentPartRelation.RelationID == relation_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="ComponentPartRelation not found")
    return row

@app.delete("/component-part-relations/{relation_id}", status_code=204)
def delete_component_part_relation(relation_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    row = db.query(ComponentPartRelation).filter(ComponentPartRelation.RelationID == relation_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="ComponentPartRelation not found")
    db.delete(row)
    db.commit()
    return None

# EmployeeRoleRelation endpoints
@app.post("/employee-role-relations", response_model=EmployeeRoleRelationRead, status_code=201)
def create_employee_role_relation(payload: EmployeeRoleRelationCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if db.query(EmployeeRoleRelation).filter(EmployeeRoleRelation.RelationID == payload.RelationID).first():
        raise HTTPException(status_code=400, detail="RelationID already exists")
    row = EmployeeRoleRelation(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row

@app.get("/employee-role-relations", response_model=List[EmployeeRoleRelationRead])
def list_employee_role_relations(db: Session = Depends(get_db)):
    return db.query(EmployeeRoleRelation).order_by(EmployeeRoleRelation.RelationID.desc()).all()

@app.get("/employee-role-relations/{relation_id}", response_model=EmployeeRoleRelationRead)
def get_employee_role_relation(relation_id: str, db: Session = Depends(get_db)):
    row = db.query(EmployeeRoleRelation).filter(EmployeeRoleRelation.RelationID == relation_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="EmployeeRoleRelation not found")
    return row

@app.delete("/employee-role-relations/{relation_id}", status_code=204)
def delete_employee_role_relation(relation_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    row = db.query(EmployeeRoleRelation).filter(EmployeeRoleRelation.RelationID == relation_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="EmployeeRoleRelation not found")
    db.delete(row)
    db.commit()
    return None

# PartSupplierRelation endpoints
@app.post("/part-supplier-relations", response_model=PartSupplierRelationRead, status_code=201)
def create_part_supplier_relation(payload: PartSupplierRelationCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if db.query(PartSupplierRelation).filter(PartSupplierRelation.RelationID == payload.RelationID).first():
        raise HTTPException(status_code=400, detail="RelationID already exists")
    row = PartSupplierRelation(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row

@app.get("/part-supplier-relations", response_model=List[PartSupplierRelationRead])
def list_part_supplier_relations(db: Session = Depends(get_db)):
    return db.query(PartSupplierRelation).order_by(PartSupplierRelation.RelationID.desc()).all()

@app.get("/part-supplier-relations/{relation_id}", response_model=PartSupplierRelationRead)
def get_part_supplier_relation(relation_id: str, db: Session = Depends(get_db)):
    row = db.query(PartSupplierRelation).filter(PartSupplierRelation.RelationID == relation_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="PartSupplierRelation not found")
    return row

@app.delete("/part-supplier-relations/{relation_id}", status_code=204)
def delete_part_supplier_relation(relation_id: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    row = db.query(PartSupplierRelation).filter(PartSupplierRelation.RelationID == relation_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="PartSupplierRelation not found")
    db.delete(row)
    db.commit()
    return None

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
