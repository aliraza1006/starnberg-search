from pydantic import BaseModel

class TeamInfo(BaseModel):
    data: dict

    def get_id(self) -> str:
        return self.data.get('id', 'unknown')