import asyncio
import os
import json
import logging
from orchestrator import ContentOrchestrator

# Setup logging to console
logging.basicConfig(level=logging.INFO)

async def main():
    # Manual .env loading
    try:
        with open(".env", "r") as f:
            for line in f:
                if "=" in line and not line.startswith("#"):
                    key, value = line.strip().split("=", 1)
                    os.environ[key] = value
    except Exception:
        pass

    orch = ContentOrchestrator()
    data = await orch.generate_user_world_data("itsTarH")
    print("\n--- GENERATED DATA ---")
    print(json.dumps(data, indent=2))
    print("----------------------\n")

if __name__ == "__main__":
    asyncio.run(main())
