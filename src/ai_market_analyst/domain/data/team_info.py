from pydantic import BaseModel

class TeamInfo(BaseModel):
    data: dict

    def get_id(self) -> str:
        return str(self.data.get('id', 'unknown'))