import json
import urllib.parse
import hmac
import hashlib
import time
import requests
from exchanges.base import Exchange


class Binance(Exchange):
    def __init__(self, api_key: str, api_secret: str):
        super().__init__(api_key, api_secret)
        # self.base_url = "https://api.binance.com"
        # self.base_url = "https://fapi.binance.com"
        self.base_url = "https://papi.binance.com"
        
        self.balance_total = 0.0
        self.long_total = 0.0
        self.short_total = 0.0
        self.spot_long = 0.0
        self.spot_short = 0.0
        self.cm_long = 0.0
        self.cm_short = 0.0
        self.um_long = 0.0
        self.um_short = 0.0

    def fetch_wallet_balance(self) -> list:
        base_url="https://api.binance.com"
        endpoint = "/sapi/v1/asset/wallet/balance"
        timestamp = self._get_timestamp()
        params = {
            "timestamp": timestamp,
            "quoteAsset": "USDT"
        }
        params["signature"] = self._generate_signature(params)
        headers = {"X-MBX-APIKEY": self.api_key}
        response = self._make_request("GET", endpoint, params, headers, base_url=base_url)

        self.balance_total = sum(float(w['balance']) for w in response if w.get('activate'))
        
        print(f"Binance Total Balance (USD): {self.balance_total}")

        # print(f"fetch_wallet_balance Binance API Response: {response}")  # 调试输出完整响应

        return response

    def fetch_balances(self) -> list:
        endpoint = "/api/v3/account"
        timestamp = self._get_timestamp()
        params = {"timestamp": timestamp}
        params["signature"] = self._generate_signature(params)
        headers = {"X-MBX-APIKEY": self.api_key}
        response = self._make_request("GET", endpoint, params, headers)

        print(f"fetch_balances Binance API Response: {response}")  # 调试输出完整响应

        # balances = response.get("balances", [])
        # 过滤余额大于 0 的资产
        # return [b for b in balances if float(b.get("free", 0)) + float(b.get("locked", 0)) > 0]

        return response

    def fetch_balance(self) -> list:
        endpoint = "/papi/v1/balance"
        timestamp = self._get_timestamp()
        params = {"timestamp": timestamp}
        params["signature"] = self._generate_signature(params)
        headers = {"X-MBX-APIKEY": self.api_key}
        response = self._make_request("GET", endpoint, params, headers)

        if not isinstance(response, list):
            print(f"fetch_balance Binance API Response: {response}")
            return response

        stablecoin_assets = {
            "USDT", "USDC", "BUSD", "FDUSD",
            "TUSD", "DAI", "USDP", "USD1",
        }

        balances = [
            balance for balance in response
            if (balance.get("asset") or "").upper() not in stablecoin_assets
            and float(balance.get("totalWalletBalance", 0) or 0) != 0
        ]

        if balances:
            symbols = sorted({
                f"{balance['asset'].upper()}USDT"
                for balance in balances
            })
            ticker_response = requests.get(
                "https://api.binance.com/api/v3/ticker/price",
                params={"symbols": json.dumps(symbols, separators=(",", ":"))},
                timeout=10,
            )
            ticker_response.raise_for_status()
            prices = {
                ticker["symbol"]: float(ticker["price"])
                for ticker in ticker_response.json()
            }

            self.spot_long = 0.0
            self.spot_short = 0.0

            for balance in balances:
                symbol = f"{balance['asset'].upper()}USDT"
                price = prices[symbol]
                balance["usdtPrice"] = price
                balance["usdtValue"] = (
                    float(balance.get("totalWalletBalance", 0) or 0) * price
                )

                if balance["usdtValue"] > 0:
                    self.spot_long += balance["usdtValue"]
                elif balance["usdtValue"] < 0:
                    self.spot_short += balance["usdtValue"]

        # print(f"fetch_balance Binance API Response: {balances}")
        # print(f"Binance Spot Long Total Value: {self.spot_long}")
        # print(f"Binance Spot Short Total Value: {self.spot_short}")

        return response

    def fetch_cm_position_risk(self) -> list:
        endpoint = "/papi/v1/cm/positionRisk"
        timestamp = self._get_timestamp()
        params = {"timestamp": timestamp}
        params["signature"] = self._generate_signature(params)
        headers = {"X-MBX-APIKEY": self.api_key}
        response = self._make_request("GET", endpoint, params, headers)

        self.cm_long = 0.0
        self.cm_short = 0.0

        for position in response:
            position_value = float(position.get("notionalValue", 0) or 0) * float(
                position.get("markPrice", 0) or 0
            )
            if float(position.get("positionAmt", 0) or 0) > 0:
                self.cm_long += position_value
            elif float(position.get("positionAmt", 0) or 0) < 0:
                self.cm_short += position_value

        # print(json.dumps(response, ensure_ascii=False, indent=2))

        # print(f"Binance CM Long Total Value: {self.cm_long}")
        # print(f"Binance CM Short Total Value: {self.cm_short}")

        return response

    def fetch_um_position_risk(self) -> list:
        endpoint = "/papi/v1/um/positionRisk"
        timestamp = self._get_timestamp()
        params = {"timestamp": timestamp}
        params["signature"] = self._generate_signature(params)
        headers = {"X-MBX-APIKEY": self.api_key}
        response = self._make_request("GET", endpoint, params, headers)

        self.um_long = 0.0
        self.um_short = 0.0
        if isinstance(response, list):
            for position in response:
                position_amt = float(position.get("positionAmt", 0) or 0)
                notional = abs(float(position.get("notional", 0) or 0))
                if position_amt > 0:
                    self.um_long += notional
                elif position_amt < 0:
                    self.um_short += notional

        # print(json.dumps(response, ensure_ascii=False, indent=2))

        # print(f"UM Long Notional: {self.um_long}, UM Short Notional: {self.um_short}")

        return response

    def calculate_position_totals(self):
        self.fetch_balance()
        self.fetch_cm_position_risk()
        self.fetch_um_position_risk()

        self.long_total = int(self.spot_long + self.cm_long + self.um_long)
        self.short_total = int(self.spot_short + self.cm_short + self.um_short)

        # print(f"Binance Total Long Value: {self.long_total}")
        # print(f"Binance Total Short Value: {self.short_total}")

        return {
            "long_total": self.long_total,
            "short_total": self.short_total
        }

    def _make_request(self, method, endpoint, params, headers, *, base_url=None):
        url = f"{base_url if base_url is not None else self.base_url}{endpoint}"
        try:
            response = requests.request(method, url, params=params, headers=headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            print(f"HTTP Error: {e}, Response: {response.text}")
            raise
        except requests.exceptions.RequestException as e:
            print(f"Request Error: {e}")
            raise

    def _generate_signature(self, params: dict) -> str:
        query_string = urllib.parse.urlencode(params)
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

    def _get_timestamp(self):
        return int(time.time() * 1000)