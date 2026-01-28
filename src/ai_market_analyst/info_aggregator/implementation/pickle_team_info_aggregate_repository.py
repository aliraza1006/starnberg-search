import pickle
from pathlib import Path

import aiofiles
from dependency_injector.wiring import Provide, inject

from ai_market_analyst.info_aggregator.domain.internal_storage import InternalTeamInfoAggregate
from ai_market_analyst.info_aggregator.domain.team_info_aggregate_repository import TeamInfoAggregateRepository


class PickleTeamInfoAggregateRepository(TeamInfoAggregateRepository):
    @inject
    def __init__(self, file_path: str = Provide["tenant_config.provided.team_info_aggregate_file_path"]):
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
