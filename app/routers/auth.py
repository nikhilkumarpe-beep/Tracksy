from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool
from app.database import get_db
from app.config import settings
from app.models import User, Supplier, Driver, UserRole
from app.schemas import UserCreate, UserLogin, Token, UserOut
from app.auth import get_password_hash, verify_password, create_access_token, get_current_user

router = APIRouter()

@router.post("/register", response_model=UserOut)
async def register(user_in: UserCreate, db: AsyncSession = Depends(get_db)):
    if not settings.TRACKSY_DEMO and user_in.role != UserRole.CUSTOMER:
        raise HTTPException(status_code=403, detail="Staff accounts require provisioning")
    if not settings.TRACKSY_DEMO and user_in.email in {
        "admin@tracksy.io", "driver@demo.com", "supplier@demo.com", "customer@demo.com"
    }:
        raise HTTPException(status_code=400, detail="Reserved demo address")
    if user_in.role == UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Administrator accounts require provisioning")
    result = await db.execute(select(User).where(User.email == user_in.email))
    if result.scalars().first():
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_pass = await run_in_threadpool(get_password_hash, user_in.password)
    new_user = User(
        email=user_in.email,
        hashed_password=hashed_pass,
        full_name=user_in.full_name,
        role=user_in.role,
        company=user_in.company,
        phone=user_in.phone
    )
    db.add(new_user)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Account could not be created") from exc
    
    # Logic for extra tables
    if user_in.role == UserRole.SUPPLIER:
        supplier = Supplier(user_id=new_user.id, company_name=user_in.company)
        db.add(supplier)
    elif user_in.role == UserRole.DRIVER:
        driver = Driver(user_id=new_user.id, license_number="TBD")
        db.add(driver)
        
    await db.commit()
    return new_user

@router.post("/login", response_model=Token)
async def login(user_in: UserLogin, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == user_in.email))
    user = result.scalars().first()
    if not user or not user.is_active or not await run_in_threadpool(verify_password, user_in.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    
    access_token = create_access_token(data={"sub": user.email, "role": user.role})
    return {
        "access_token": access_token, 
        "token_type": "bearer", 
        "role": user.role, 
        "user_id": user.id
    }

@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user
