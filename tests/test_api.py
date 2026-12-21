from typing import Any
import requests


def request_asset_all(base_url: str = "http://127.0.0.1:8000") -> dict[str, Any]:
    """Request the aggregated asset data from the main API."""
    response = requests.get(f"{base_url.rstrip('/')}/asset/all", timeout=10)
    response.raise_for_status()
    return response.json()

if __name__ == "__main__":
    test = request_asset_all()
    print(f"Aggregated Asset Data: {test}")
