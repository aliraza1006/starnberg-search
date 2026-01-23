import pickle
import aiofiles
from pathlib import Path

from ai_market_analyst.info_aggregator.domain.team_info_aggregate_repository import TeamInfoAggregateRepository
from ai_market_analyst.info_aggregator.domain.internal_storage import InternalTeamInfoAggregate


class PickleTeamInfoAggregateRepository(TeamInfoAggregateRepository):
    def __init__(self, file_path: str = "team_info_aggregate.pkl"):
        self.file_path = Path(file_path)
        
    async def save(self, aggregate: InternalTeamInfoAggregate) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        
        data = aggregate.model_dump()
        
        async with aiofiles.open(self.file_path, 'wb') as f:
            await f.write(pickle.dumps(data))
    
    async def load(self) -> InternalTeamInfoAggregate:
        if not self.file_path.exists():
            raise FileNotFoundError(f"Aggregate file not found at {self.file_path}")
        
        async with aiofiles.open(self.file_path, 'rb') as f:
            content = await f.read()
            data = pickle.loads(content)
        
        return InternalTeamInfoAggregate(**data)
