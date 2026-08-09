from typing import Generic, TypeVar, Optional, Any
from pydantic import BaseModel

T = TypeVar('T')

class StandardResponse(BaseModel, Generic[T]):
    statusCode: int
    error: Optional[str] = None
    message: str
    data: Optional[T] = None