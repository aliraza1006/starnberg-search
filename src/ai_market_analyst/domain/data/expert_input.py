from pydantic import BaseModel

class ExpertInput(BaseModel):
    guidelines: str