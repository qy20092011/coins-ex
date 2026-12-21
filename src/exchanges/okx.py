import base64
import hmac
import hashlib
import datetime
import requests
from .base import Exchange


class OKX(Exchange):
    def __init__(self, api_key: str, api_secret: str, passphrase: str):
        super().__init__(api_key, api_secret, passphrase)
        self.base_url = "https://www.okx.com"
        self.balance_total = 0.0
        self.long_total = 0.0
        self.short_total = 0.0
        self.spot_long = 0.0
        self.spot_short = 0.0
        self.pos_long = 0.0
        self.pos_short = 0.0

    def fetch_account_balance(self, ccy: str = "") -> list:
        endpoint = "/api/v5/account/balance"
        timestamp = self._get_iso_timestamp()
        params = f"?ccy={ccy}" if ccy else ""
        signature = self._generate_signature(timestamp, "GET", endpoint + params, "")
        headers = {
            "OK-ACCESS-KEY": self.api_key,
            "OK-ACCESS-SIGN": signature,
            "OK-ACCESS-TIMESTAMP": timestamp,
            "OK-ACCESS-PASSPHRASE": self.passphrase,
            "Content-Type": "application/json",
        }
        query_params = {"ccy": ccy} if ccy else {}
        response = self._make_request("GET", endpoint, headers=headers, params=query_params)

        data = response.get("data", [])
        self.balance_total = sum(float(d.get("totalEq", 0)) for d in data)
        # print(f"OKX Total Balance (USD): {self.balance_total}")

        details = data[0].get("details", []) if data else []

        stablecoin_assets = {
            "USDT", "USDC", "BUSD", "FDUSD",
            "TUSD", "DAI", "USDP", "USD1",
        }

        if isinstance(details, list):
            details = [
                balance for balance in details
                if (balance.get("ccy") or "").upper() not in stablecoin_assets
                and float(balance.get("eqUsd", 0) or 0) != 0
            ]

        self.spot_long = 0.0
        self.spot_short = 0.0

        for balance in details:
            if float(balance["cashBal"]) > 0:
                self.spot_long += float(balance["eqUsd"])
            elif float(balance["cashBal"]) < 0:
                self.spot_short += float(balance["eqUsd"])

        # print(f"fetch_account_balance OKX API Response: {details}")
        # print(f"OKX Spot Long Total Value: {self.spot_long}")
        # print(f"OKX Spot Short Total Value: {self.spot_short}")

        return response

    def fetch_account_positions(self, inst_type: str = "") -> list:
        endpoint = "/api/v5/account/positions"
        timestamp = self._get_iso_timestamp()
        params = f"?instType={inst_type}" if inst_type else ""
        signature = self._generate_signature(timestamp, "GET", endpoint + params, "")
        headers = {
            "OK-ACCESS-KEY": self.api_key,
            "OK-ACCESS-SIGN": signature,
            "OK-ACCESS-TIMESTAMP": timestamp,
            "OK-ACCESS-PASSPHRASE": self.passphrase,
            "Content-Type": "application/json",
        }
        query_params = {"instType": inst_type} if inst_type else {}
        response = self._make_request("GET", endpoint, headers=headers, params=query_params)
        # print(f"fetch_account_positions OKX API Response: {response}")

        positions = response.get("data", [])

        self.pos_long = 0.0
        self.pos_short = 0.0

        for position in positions:
            if float(position.get("pos", 0) or 0) > 0:
                self.pos_long += float(position.get("notionalUsd", 0) or 0)
            elif float(position.get("pos", 0) or 0) < 0:
                self.pos_short += float(position.get("notionalUsd", 0) or 0)

        return response.get("data", [])

    def calculate_position_totals(self):
        self.fetch_account_balance()
        self.fetch_account_positions()
    
        self.long_total = int(self.spot_long + self.pos_long)
        self.short_total = -int(self.spot_short + self.pos_short)

        # print(f"OKX Total Long Value: {self.long_total}")
        # print(f"OKX Total Short Value: {self.short_total}")

        return {
            "long_total": self.long_total,
            "short_total": self.short_total
        }

    def fetch_position_risk(self, inst_type: str = "") -> list:
        endpoint = "/api/v5/account/account-position-risk"
        timestamp = self._get_iso_timestamp()
        params = f"?instType={inst_type}" if inst_type else ""
        signature = self._generate_signature(timestamp, "GET", endpoint + params, "")
        headers = {
            "OK-ACCESS-KEY": self.api_key,
            "OK-ACCESS-SIGN": signature,
            "OK-ACCESS-TIMESTAMP": timestamp,
            "OK-ACCESS-PASSPHRASE": self.passphrase,
            "Content-Type": "application/json",
        }
        query_params = {"instType": inst_type} if inst_type else {}
        response = self._make_request("GET", endpoint, headers=headers, params=query_params)
        # print(f"fetch_position_risk OKX API Response: {response}")
        return response.get("data", [])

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

    def _get_iso_timestamp(self) -> str:
        return datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"

    def _generate_signature(self, timestamp: str, method: str, endpoint: str, body: str) -> str:
        message = f"{timestamp}{method}{endpoint}{body}"
        mac = hmac.new(
            self.api_secret.encode("utf-8"),
            message.encode("utf-8"),
            hashlib.sha256
        )
        return base64.b64encode(mac.digest()).decode("utf-8")