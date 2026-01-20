from datetime import timedelta

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from starlette import status

import models, schemas, crud, auth, database
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from typing import Union

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


# Create tables in Postgres
models.Base.metadata.create_all(bind=database.engine)

app = FastAPI()

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(database.get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    username = auth.verify_access_token(token, credentials_exception)
    user = crud.get_user_by_username(db, username=username)
    if user is None:
        raise credentials_exception
    return user


@app.post("/register", response_model=schemas.UserResponse)
def register(user: schemas.UserCreate, db: Session = Depends(database.get_db)):
    db_user = crud.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    return crud.create_user(db=db, user=user)

# @app.post("/login")
# def login(user_credentials: schemas.UserCreate, db: Session = Depends(database.get_db)):
#     user = crud.get_user_by_username(db, username=user_credentials.username)
#     if not user or not auth.verify_password(user_credentials.password, user.hashed_password):
#         raise HTTPException(status_code=401, detail="Invalid username or password")
#     return {"message": "Login successful", "username": user.username}

# @app.post("/login")
# def login(user_credentials: schemas.LoginCredentials, db: Session = Depends(database.get_db)):
#     user = crud.get_user_by_email(db, email=user_credentials.email)
#     if not user or not auth.verify_password(user_credentials.password, user.hashed_password):
#         raise HTTPException(status_code=401, detail="Invalid email or password")
#     return {"message": "Login successful", "username": user.username}

@app.post("/login", response_model=schemas.Token)
def login(user_credentials: schemas.LoginCredentials, db: Session = Depends(database.get_db)):
    user = crud.get_user_by_email(db, email=user_credentials.email)
    if not user or not auth.verify_password(user_credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}


@app.get("/me", response_model=schemas.UserResponse)
def read_users_me(current_user: models.User = Depends(get_current_user)):
    return current_user
