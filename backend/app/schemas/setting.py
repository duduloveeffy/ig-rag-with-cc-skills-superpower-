# backend/app/schemas/setting.py
from pydantic import BaseModel
from typing import Dict, Any
from datetime import datetime

class SettingUpdate(BaseModel):
    settings: Dict[str, Any]

class SettingResponse(BaseModel):
    key: str
    value: str
    updated_at: datetime

    class Config:
        from_attributes = True