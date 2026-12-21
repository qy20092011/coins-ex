import base64
import hmac
import hashlib
import time
import requests
from .base import Exchange


class Bitget(Exchange):
    def __init__(self, api_key: str, api_secret: str, passphrase: str):
        super().__init__(api_key, api_secret, passphrase)
        self.base_url = "https://api.bitget.com"
        self.balance_total = 0.0
        self.long_total = 0.0
        self.short_total = 0.0
        self.spot_long = 0.0
        self.spot_short = 0.0
        self.pos_long = 0.0
        self.pos_short = 0.0

    def fetch_account_assets(self, asset_type: str = "") -> list:
        endpoint = "/api/v3/account/assets"
        timestamp = self._get_timestamp()
        params = f"?assetType={asset_type}" if asset_type else ""
        signature = self._generate_signature(timestamp, "GET", endpoint + params, "")
        headers = {
            "ACCESS-KEY": self.api_key,
            "ACCESS-SIGN": signature,
            "ACCESS-TIMESTAMP": str(timestamp),
            "ACCESS-PASSPHRASE": self.passphrase,
            "Content-Type": "application/json",
        }
        query_params = {"assetType": asset_type} if asset_type else {}
        response = self._make_request("GET", endpoint, headers=headers, params=query_params)
        # print(f"fetch_account_assets Bitget API Response: {response}")

        data = response.get("data", {})
        self.balance_total = float(data.get("accountEquity", 0))
        # print(f"Bitget Total Account Assets (USD): {self.balance_total}")

        assets = data.get("assets", [])

        stablecoin_assets = {
            "USDT", "USDC", "BUSD", "FDUSD",
            "TUSD", "DAI", "USDP", "USD1",
        }

        balances = [
            balance for balance in assets
            if (balance.get("coin") or "").upper() not in stablecoin_assets
        ]

        # print(f"Filtered Balances (excluding stablecoins): {balances}")

        self.spot_long = 0.0
        self.spot_short = 0.0
        
        for balance in balances:
            if float(balance.get("equity", 0)) > 0:
                self.spot_long += float(balance.get("usdValue", 0))
            elif float(balance.get("equity", 0)) < 0:
                self.spot_short += float(balance.get("usdValue", 0))

        # print(f"Bitget Spot Long Value: {self.spot_long}")
        # print(f"Bitget Spot Short Value: {self.spot_short}")

        return data

    def get_position_list(self, category: str = "", symbol: str = None, posSide: str = None) -> list:
        """
            category: 
                USDT-FUTURES USDT合约
                COIN-FUTURES 币本位合约
                USDC-FUTURES USDC合约
        """
        endpoint = "/api/v3/position/current-position"
        timestamp = self._get_timestamp()
        params = f"?category={category}" if category else ""
        signature = self._generate_signature(timestamp, "GET", endpoint + params, "")
        headers = {
            "ACCESS-KEY": self.api_key,
            "ACCESS-SIGN": signature,
            "ACCESS-TIMESTAMP": str(timestamp),
            "ACCESS-PASSPHRASE": self.passphrase,
            "Content-Type": "application/json",
        }
        query_params = {"category": category} if category else {}
        response = self._make_request("GET", endpoint, headers=headers, params=query_params)
        # print(f"get_position_list Bitget API Response: {response}")

        return response

    def calculate_position_totals(self):
        self.fetch_account_assets()

        cm = self.get_position_list(category="COIN-FUTURES")
        cm_list = cm.get("data", {}).get("list", [])
        self.cm_long = 0.0
        self.cm_short = 0.0
        if isinstance(cm_list, list):
            for position in cm_list:
                side = position.get("posSide", '')
                notional = abs(float(position.get("total", 0) or 0))
                if side == "long":
                    self.cm_long += notional
                elif side == "short":
                    self.cm_short += notional

        um = self.get_position_list(category="USDT-FUTURES")
        um_list = um.get("data", {}).get("list", [])
        self.um_long = 0.0
        self.um_short = 0.0
        if isinstance(um_list, list):
            for position in um_list:
                side = position.get("posSide", '')
                notional = abs(float(position.get("total", 0) or 0) * float(position.get("markPrice", 0) or 0))
                if side == "long":
                    self.um_long += notional
                elif side == "short":
                    self.um_short += notional

        self.long_total = int(self.spot_long + self.um_long + self.cm_long)
        self.short_total = -int(self.spot_short + self.um_short + self.cm_short)

        print(f"Bitget Total Long Value: {self.long_total}")
        print(f"Bitget Total Short Value: {self.short_total}")

        return {
            "long_total": self.long_total,
            "short_total": self.short_total
        }

    def _make_request(self, method, endpoint, headers, params=None, body=None):
        url = f"{self.base_url}{endpoint}"
        try:
            response = requests.request(method, url, headers=headers, params=params, json=body)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            print(f"HTTP Error: {e}, Response: {response.text}")
            raise
        except requests.exceptions.RequestException as e:
            print(f"Request Error: {e}")
            raise

    def _generate_signature(self, timestamp: int, method: str, endpoint: str, body: str) -> str:
        message = f"{timestamp}{method}{endpoint}{body}"
        mac = hmac.new(
            self.api_secret.encode("utf-8"),
            message.encode("utf-8"),
            hashlib.sha256
        )
        return base64.b64encode(mac.digest()).decode("utf-8")

    def _get_timestamp(self) -> int:
        return int(time.time() * 1000)