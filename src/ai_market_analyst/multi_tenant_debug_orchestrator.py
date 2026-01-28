import asyncio
import json
import logging
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Dict, Optional

import dotenv

logger = logging.getLogger(__name__)


def _run_tenant_in_process(tenant_id: str, interactive: bool = False) -> Dict[str, Any]:
    """
    Run the pipeline for a single tenant in a separate process.
    
    This function is the entry point for each worker process.
    Each process initializes its own container with proper wiring.
    """
    try:
        logging.basicConfig(
            level=logging.INFO,
            format=f'%(asctime)s - [{tenant_id}] - %(levelname)s - %(message)s'
        )

        from ai_market_analyst.dependency_injector import get_tenant_container
        container = get_tenant_container(tenant_id)
        container.wire(
            modules=["ai_market_analyst.run_in_process"],
            packages=["ai_market_analyst"]
        )
        from ai_market_analyst.run_in_process import run_in_process
        newsletters = asyncio.run(run_in_process(interactive=interactive))
        return {"tenant_id": tenant_id, "newsletters": len(newsletters), "success": True}
    except Exception as e:
        return {"tenant_id": tenant_id, "error": str(e), "success": False}


class MultiTenantOrchestrator:
    """
    Orchestrator that runs the market analyst pipeline for multiple tenants.
    
    Each tenant runs in a separate process for:
    - True parallelism (multiprocessing, not just async)
    - Complete isolation (each process has its own container wiring)
    - No cross-tenant contamination
    """
    
    def __init__(self):
        from ai_market_analyst.multi_tenant.tenant_registry import get_tenant_registry
        self._registry = get_tenant_registry()
    
    def run_for_tenant(self, tenant_id: str, interactive: bool = False) -> Dict[str, Any]:
        """
        Run the pipeline for a specific tenant in a separate process.
        
        This spawns a new process to ensure complete isolation.
        """
        if not self._registry.has_tenant(tenant_id):
            raise ValueError(f"Unknown tenant: {tenant_id}")
        
        return _run_tenant_in_process(tenant_id, interactive)
    
    def run_for_all_tenants(self, max_workers: Optional[int] = None) -> Dict[str, Dict[str, Any]]:
        """
        Run the pipeline for all configured tenants in parallel processes.
        
        Args:
            max_workers: Maximum number of parallel processes (defaults to CPU count)
        """
        tenant_ids = self._registry.get_tenant_ids()
        
        if not tenant_ids:
            logger.warning("No tenants configured. Check tenants.yml file.")
            return {}
        
        logger.info(f"Running pipeline for {len(tenant_ids)} tenants in parallel processes: {tenant_ids}")
        
        results = {}
        
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(_run_tenant_in_process, tid, False): tid
                for tid in tenant_ids
            }
            
            for future in futures:
                tenant_id = futures[future]
                try:
                    result = future.result()
                    results[tenant_id] = result
                except Exception as e:
                    logger.error(f"Tenant {tenant_id} process failed: {e}")
                    results[tenant_id] = {"tenant_id": tenant_id, "error": str(e), "success": False}
        
        return results


def main():
    """Entry point for multi-tenant orchestrator."""
    # Use 'spawn' for clean process isolation (required on macOS)
    multiprocessing.set_start_method('spawn', force=True)
    
    # logging.basicConfig(
    #     level=logging.INFO,
    #     format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    # )
    
    dotenv.load_dotenv()
    
    import argparse

    from ai_market_analyst.multi_tenant.tenant_registry import get_tenant_registry
    
    parser = argparse.ArgumentParser(description="Multi-tenant Market Analyst Pipeline")
    parser.add_argument(
        "--tenant", "-t",
        help="Run for specific tenant ID (runs all tenants if not specified)"
    )
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Interactive mode with pauses between steps (single tenant only)"
    )
    parser.add_argument(
        "--list", "-l",
        action="store_true",
        help="List all configured tenants and exit"
    )
    parser.add_argument(
        "--workers", "-w",
        type=int,
        default=None,
        help="Maximum number of parallel workers (defaults to CPU count)"
    )
    args = parser.parse_args()
    
    registry = get_tenant_registry()
    
    if args.list:
        tenants = registry.get_all_tenants()
        if not tenants:
            print("No tenants configured. Check tenants.yml file.")
        else:
            print(f"Configured tenants ({len(tenants)}):")
            for t in tenants:
                print(f"  - {t.tenant_id}: {t.name}")
                print(f"      team_info: {t.team_info_file_path}")
                print(f"      knowledge_base: {t.knowledge_base_file_path}")
                print(f"      emails: {t.emails_folder_path}")
        return
    
    orchestrator = MultiTenantOrchestrator()
    
    if args.tenant:
        if not registry.has_tenant(args.tenant):
            print(f"Unknown tenant: {args.tenant}")
            print(f"Available tenants: {registry.get_tenant_ids()}")
            return
        result = orchestrator.run_for_tenant(args.tenant, interactive=args.interactive)
        print("\nResult:")
        print(json.dumps(result, indent=2))
    else:
        results = orchestrator.run_for_all_tenants(max_workers=args.workers)
        print("\nResults:")
        print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
