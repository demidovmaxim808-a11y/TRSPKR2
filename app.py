from fastapi import FastAPI, HTTPException, status, Response, Cookie, Header, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import Optional, List
import uuid
import time
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from datetime import datetime

app = FastAPI(title="Контрольная работа №2", description="FastAPI приложение для КР2")

# ==================== КОРНЕВОЙ МАРШРУТ ====================
@app.get("/")
async def root():
    """Главная страница"""
    return {
        "message": "FastAPI Контрольная работа №2",
        "status": "running",
        "endpoints": {
            "3.1": "/create_user (POST) - Создание пользователя",
            "3.2": "/product/{product_id} (GET) - Получение товара по ID",
            "3.2": "/products/search (GET) - Поиск товаров",
            "5.1": "/login51 (POST) - Базовая аутентификация",
            "5.1": "/user (GET) - Защищенный маршрут",
            "5.2": "/login52 (POST) - Аутентификация с подписью",
            "5.2": "/profile (GET) - Защищенный маршрут с подписью",
            "5.3": "/login53 (POST) - Сессия с динамическим временем",
            "5.3": "/profile53 (GET) - Динамическое продление сессии",
            "5.4": "/headers (GET) - Получение заголовков",
            "5.4": "/info (GET) - Информация с заголовками",
            "docs": "/docs - Swagger документация"
        }
    }

# ==================== ЗАДАНИЕ 3.1 ====================
# Модель пользователя с валидацией
class UserCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Имя пользователя")
    email: EmailStr = Field(..., description="Email пользователя")
    age: Optional[int] = Field(None, ge=1, le=150, description="Возраст (опционально, положительное число)")
    is_subscribed: Optional[bool] = Field(False, description="Подписка на рассылку")

@app.post("/create_user", status_code=status.HTTP_200_OK)
async def create_user(user: UserCreate):
    """Создание пользователя с валидацией данных"""
    return user.model_dump()

# ==================== ЗАДАНИЕ 3.2 ====================
# Тестовые данные товаров
sample_products = [
    {"product_id": 123, "name": "Smartphone", "category": "Electronics", "price": 599.99},
    {"product_id": 456, "name": "Phone Case", "category": "Accessories", "price": 19.99},
    {"product_id": 789, "name": "Iphone", "category": "Electronics", "price": 1299.99},
    {"product_id": 101, "name": "Headphones", "category": "Accessories", "price": 99.99},
    {"product_id": 202, "name": "Smartwatch", "category": "Electronics", "price": 299.99}
]

# GET /product/{product_id}
@app.get("/product/{product_id}")
async def get_product(product_id: int):
    """Получение товара по ID"""
    for product in sample_products:
        if product["product_id"] == product_id:
            return product
    raise HTTPException(status_code=404, detail="Product not found")

# GET /products/search
@app.get("/products/search")
async def search_products(
    keyword: str,
    category: Optional[str] = None,
    limit: int = 10
):
    """Поиск товаров по ключевому слову и категории"""
    results = []
    for product in sample_products:
        # Проверка по ключевому слову (регистронезависимо)
        if keyword.lower() in product["name"].lower():
            # Проверка по категории (если указана)
            if category is None or product["category"].lower() == category.lower():
                results.append(product)
    
    # Ограничение количества результатов
    return results[:limit]

# ==================== ЗАДАНИЕ 5.1 ====================
# Хранилище сессий (в памяти)
sessions = {}

# Модель для логина
class LoginData(BaseModel):
    username: str
    password: str

# POST /login (базовая версия)
@app.post("/login51")
async def login_basic(login_data: LoginData, response: Response):
    """Базовая аутентификация с cookie (Задание 5.1)"""
    # Простая проверка (в реальном приложении используйте базу данных)
    if login_data.username == "user" and login_data.password == "password":
        session_token = str(uuid.uuid4())
        sessions[session_token] = {
            "username": login_data.username,
            "user_id": str(uuid.uuid4())
        }
        
        response.set_cookie(
            key="session_token",
            value=session_token,
            httponly=True,
            max_age=3600,
            secure=False  # Для тестирования
        )
        return {"message": "Login successful"}
    
    raise HTTPException(status_code=401, detail="Invalid credentials")

# GET /user
@app.get("/user")
async def get_user(session_token: Optional[str] = Cookie(None)):
    """Защищенный маршрут с проверкой cookie (Задание 5.1)"""
    if not session_token or session_token not in sessions:
        raise HTTPException(status_code=401, detail={"message": "Unauthorized"})
    
    return {
        "message": "Profile info",
        "username": sessions[session_token]["username"],
        "user_id": sessions[session_token]["user_id"]
    }

# ==================== ЗАДАНИЕ 5.2 ====================
# Секретный ключ для подписи
SECRET_KEY = "your-secret-key-change-in-production"
serializer = URLSafeTimedSerializer(SECRET_KEY)

# POST /login (с подписью)
@app.post("/login52")
async def login_signed(login_data: LoginData, response: Response):
    """Аутентификация с подписанной cookie (Задание 5.2)"""
    if login_data.username == "user" and login_data.password == "password":
        user_id = str(uuid.uuid4())
        # Создаем подписанный токен
        signed_token = serializer.dumps(user_id)
        
        response.set_cookie(
            key="session_token",
            value=signed_token,
            httponly=True,
            max_age=3600,
            secure=False
        )
        return {"message": "Login successful", "user_id": user_id}
    
    raise HTTPException(status_code=401, detail="Invalid credentials")

# GET /profile
@app.get("/profile")
async def get_profile(session_token: Optional[str] = Cookie(None)):
    """Защищенный маршрут с проверкой подписи (Задание 5.2)"""
    if not session_token:
        raise HTTPException(status_code=401, detail={"message": "Unauthorized"})
    
    try:
        user_id = serializer.loads(session_token, max_age=3600)
        return {
            "message": "Profile info",
            "user_id": user_id,
            "timestamp": datetime.now().isoformat()
        }
    except BadSignature:
        raise HTTPException(status_code=401, detail={"message": "Invalid session"})
    except SignatureExpired:
        raise HTTPException(status_code=401, detail={"message": "Session expired"})

# ==================== ЗАДАНИЕ 5.3 ====================
# Хранилище сессий с временем активности
sessions_with_time = {}

# Модель для подписанной сессии
class SignedSessionData(BaseModel):
    user_id: str
    last_activity: int  # Unix timestamp

# POST /login53 (сессия с динамическим временем жизни)
@app.post("/login53")
async def login_dynamic(login_data: LoginData, response: Response):
    """Аутентификация с динамическим временем жизни сессии (Задание 5.3)"""
    if login_data.username == "user" and login_data.password == "password":
        user_id = str(uuid.uuid4())
        current_time = int(time.time())
        
        # Данные для подписи
        session_data = SignedSessionData(
            user_id=user_id,
            last_activity=current_time
        )
        
        # Формируем строку для подписи: user_id.timestamp
        data_to_sign = f"{user_id}.{current_time}"
        signature = serializer.dumps(data_to_sign)
        
        response.set_cookie(
            key="session_token",
            value=signature,
            httponly=True,
            max_age=300,  # 5 минут
            secure=False
        )
        
        # Сохраняем информацию о сессии
        sessions_with_time[signature] = {
            "user_id": user_id,
            "last_activity": current_time
        }
        
        return {"message": "Login successful", "user_id": user_id}
    
    raise HTTPException(status_code=401, detail="Invalid credentials")

# Функция проверки и обновления сессии
def validate_and_refresh_session(session_token: str, response: Response):
    """Проверка сессии с динамическим продлением (Задание 5.3)"""
    if not session_token or session_token not in sessions_with_time:
        return None, "Session expired"
    
    current_time = int(time.time())
    last_activity = sessions_with_time[session_token]["last_activity"]
    time_diff = current_time - last_activity
    
    # Если прошло больше 5 минут - сессия истекла
    if time_diff > 300:
        del sessions_with_time[session_token]
        return None, "Session expired"
    
    # Если прошло больше 3 минут - обновляем время
    if time_diff >= 180:
        new_time = current_time
        sessions_with_time[session_token]["last_activity"] = new_time
        
        # Обновляем подпись в cookie
        user_id = sessions_with_time[session_token]["user_id"]
        data_to_sign = f"{user_id}.{new_time}"
        new_signature = serializer.dumps(data_to_sign)
        
        response.set_cookie(
            key="session_token",
            value=new_signature,
            httponly=True,
            max_age=300,
            secure=False
        )
        
        # Обновляем ключ в хранилище
        sessions_with_time[new_signature] = sessions_with_time.pop(session_token)
        return sessions_with_time[new_signature], None
    
    return sessions_with_time[session_token], None

# GET /profile53
@app.get("/profile53")
async def get_profile_dynamic(
    response: Response,
    session_token: Optional[str] = Cookie(None)
):
    """Защищенный маршрут с динамическим продлением сессии (Задание 5.3)"""
    if not session_token:
        raise HTTPException(status_code=401, detail={"message": "Session expired"})
    
    # Проверяем подпись
    try:
        data = serializer.loads(session_token, max_age=300)
        parts = data.split('.')
        if len(parts) != 2:
            raise HTTPException(status_code=401, detail={"message": "Invalid session"})
        
        user_id, timestamp = parts[0], int(parts[1])
        
        # Проверяем, что сессия существует
        if session_token not in sessions_with_time:
            raise HTTPException(status_code=401, detail={"message": "Session expired"})
        
        current_time = int(time.time())
        time_diff = current_time - timestamp
        
        # Проверка на истечение времени
        if time_diff > 300:
            if session_token in sessions_with_time:
                del sessions_with_time[session_token]
            raise HTTPException(status_code=401, detail={"message": "Session expired"})
        
        # Обновление сессии (если прошло 3-5 минут)
        if time_diff >= 180:
            new_timestamp = current_time
            new_data = f"{user_id}.{new_timestamp}"
            new_signature = serializer.dumps(new_data)
            
            response.set_cookie(
                key="session_token",
                value=new_signature,
                httponly=True,
                max_age=300,
                secure=False
            )
            
            # Обновляем хранилище
            if session_token in sessions_with_time:
                del sessions_with_time[session_token]
            sessions_with_time[new_signature] = {
                "user_id": user_id,
                "last_activity": new_timestamp
            }
            
            return {
                "message": "Profile info (session renewed)",
                "user_id": user_id,
                "last_activity": new_timestamp,
                "time_since_last": time_diff
            }
        
        return {
            "message": "Profile info",
            "user_id": user_id,
            "last_activity": timestamp,
            "time_since_last": time_diff
        }
        
    except (BadSignature, SignatureExpired):
        if session_token in sessions_with_time:
            del sessions_with_time[session_token]
        raise HTTPException(status_code=401, detail={"message": "Invalid session"})

# ==================== ЗАДАНИЕ 5.4 ====================
# Модель для заголовков
class CommonHeaders(BaseModel):
    user_agent: str = Header(..., alias="User-Agent")
    accept_language: str = Header(..., alias="Accept-Language")
    
    @field_validator("accept_language")
    @classmethod
    def validate_accept_language(cls, v: str) -> str:
        """Валидация формата Accept-Language"""
        # Простая проверка на наличие допустимых символов
        import re
        if not re.match(r'^[a-zA-Z\-;=0-9.,]+$', v):
            raise ValueError("Invalid Accept-Language format")
        return v

# GET /headers
@app.get("/headers")
async def get_headers(headers: CommonHeaders = Depends()):
    """Возвращает заголовки User-Agent и Accept-Language (Задание 5.4)"""
    return {
        "User-Agent": headers.user_agent,
        "Accept-Language": headers.accept_language
    }

# GET /info
@app.get("/info")
async def get_info(
    response: Response,
    headers: CommonHeaders = Depends()
):
    """Возвращает заголовки с дополнительным полем message и X-Server-Time (Задание 5.4)"""
    # Добавляем заголовок X-Server-Time
    response.headers["X-Server-Time"] = datetime.now().isoformat()
    
    return {
        "message": "Добро пожаловать! Ваши заголовки успешно обработаны.",
        "headers": {
            "User-Agent": headers.user_agent,
            "Accept-Language": headers.accept_language
        }
    }

# ==================== ЗАПУСК ====================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="localhost", port=8000)