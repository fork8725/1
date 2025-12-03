# // filepath: c:\Users\W\Desktop\py\6\models.py
from sqlalchemy import Column, Integer, String, Text, TIMESTAMP, JSON, DECIMAL, CheckConstraint, ForeignKey
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class Item(Base):
    __tablename__ = "items"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(String(255), nullable=True)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="user")

# Remove previous trace/risk demo models from use; new core relational models follow.

# 4.2.1 客户表（Client）
class Client(Base):
    __tablename__ = "client"
    ClientID = Column(String(50), primary_key=True, nullable=False, unique=True)
    ClientName = Column(String(100), nullable=False)
    ClientType = Column(String(20), nullable=False)
    ContactPerson = Column(String(50), nullable=False)
    ContactPhone = Column(String(20), nullable=False)
    Email = Column(String(100), nullable=False, unique=True)
    CooperationStartDate = Column(TIMESTAMP, nullable=False)
    QualificationLevel = Column(String(10), nullable=False)
    CreateTime = Column(TIMESTAMP, nullable=False)

    __table_args__ = (
        CheckConstraint("ClientType IN ('整机厂','维修厂','运营商')", name="chk_clienttype"),
        CheckConstraint("QualificationLevel IN ('S','A','B','C')", name="chk_qualificationlevel"),
    )

# 4.2.2 生产订单表（ProductionOrder）
class ProductionOrder(Base):
    __tablename__ = "productionorder"
    OrderID = Column(String(50), primary_key=True, nullable=False, unique=True)
    ClientID = Column(String(50), ForeignKey("client.ClientID"), nullable=False)
    OrderType = Column(String(30), nullable=False)
    OrderStatus = Column(String(20), nullable=False)
    OrderTime = Column(TIMESTAMP, nullable=False)
    RequiredFinishTime = Column(TIMESTAMP, nullable=False)
    ActualFinishTime = Column(TIMESTAMP, nullable=True)
    OrderAmount = Column(DECIMAL(18, 2), nullable=False)
    DeliveryAddress = Column(String(200), nullable=False)
    PaymentStatus = Column(String(20), nullable=False)
    Priority = Column(Integer, nullable=False)

    __table_args__ = (
        CheckConstraint("OrderType IN ('机身组件','机翼组件','定制组件')", name="chk_ordertype"),
        CheckConstraint("OrderStatus IN ('设计中','生产中','检测中','已交付','已取消')", name="chk_orderstatus"),
        CheckConstraint("OrderAmount > 0", name="chk_orderamount_positive"),
        CheckConstraint("Priority BETWEEN 1 AND 5", name="chk_priority_range"),
        CheckConstraint("PaymentStatus IN ('未付款','部分付款','已付款','逾期未付')", name="chk_paymentstatus"),
    )

# 4.2.3 组件零件关联表（ComponentPartRelation）
class ComponentPartRelation(Base):
    __tablename__ = "componentpartrelation"
    RelationID = Column(String(32), primary_key=True, nullable=False, unique=True)
    ComponentID = Column(String(50), nullable=False)
    PartID = Column(String(50), nullable=False)
    RequiredQty = Column(Integer, nullable=False)
    AssemblyPosition = Column(String(100), nullable=True)
    AssemblyProcessRequirement = Column(Text, nullable=True)
    QualityStandard = Column(String(100), nullable=True)
    Remark = Column(Text, nullable=True)

    __table_args__ = (
        CheckConstraint("RequiredQty > 0", name="chk_requiredqty_positive"),
    )

# 员工角色关联表（EmployeeRoleRelation）
class EmployeeRoleRelation(Base):
    __tablename__ = "employeerolerelation"
    RelationID = Column(String(32), primary_key=True, nullable=False, unique=True)
    EmployeeID = Column(String(50), nullable=False)
    RoleID = Column(String(50), nullable=False)
    EffectiveTime = Column(TIMESTAMP, nullable=True)
    ExpireTime = Column(TIMESTAMP, nullable=True)

# 零件供应商关联表（PartSupplierRelation）
class PartSupplierRelation(Base):
    __tablename__ = "partsupplierrelation"
    RelationID = Column(String(32), primary_key=True, nullable=False, unique=True)
    PartID = Column(String(50), nullable=False)
    SupplierID = Column(String(50), nullable=False)
    SupplyType = Column(String(10), nullable=False)
    SupplyPrice = Column(DECIMAL(18, 2), nullable=True)
    SupplyCycle = Column(String(50), nullable=True)
    CooperationStatus = Column(String(20), nullable=True)

    __table_args__ = (
        CheckConstraint("SupplyType IN ('核心','备用')", name="chk_supplytype"),
    )
