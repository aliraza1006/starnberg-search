from pydantic import BaseModel
from typing import List

class Topic(BaseModel):
    name: str
