import os
import sys
from dotenv import load_dotenv

# Add the parent directory of 'exchanges' to the Python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from exchanges.binance import Binance
from exchanges.okx import OKX
from exchanges.bybit import Bybit
from exchanges.bitget import Bitget
from exchanges.hyperliquid import Hyper

# 加载 .env 文件中的环境变量
load_dotenv()

def test_binance():
    try:
        binance = Binance(api_key=os.getenv('BINANCE_API_KEY'), api_secret=os.getenv('BINANCE_API_SECRET'))

        test = binance.calculate_position_totals()

        print(f"Test Results: {test}")

    except Exception as e:
        print(f"Error testing Binance: {e}")

def test_okx():
    try:
        okx = OKX(api_key=os.getenv('OKX_API_KEY'), api_secret=os.getenv('OKX_API_SECRET'), passphrase=os.getenv('OKX_PASSPHRASE'))

        test = okx.calculate_position_totals()

        print(f"Test Results: {test}")

    except Exception as e:
        print(f"Error testing OKX: {e}")

def test_bybit():
    try:
        bybit = Bybit(api_key=os.getenv('BYBIT_API_KEY_TEST'), api_secret=os.getenv('BYBIT_API_SECRET_TEST'))

        test = bybit.calculate_position_totals()

        print(f"Test Results: {test}")

    except Exception as e:
        print(f"Error testing BYBIT: {e}")

def test_bitget():
    try:
        bitget = Bitget(api_key=os.getenv('BITGET_API_KEY'), api_secret=os.getenv('BITGET_API_SECRET'), passphrase=os.getenv('BITGET_PASSPHRASE'))

        test = bitget.calculate_position_totals()

        print(f"Test Results: {test}")

    except Exception as e:
        print(f"Error testing BITGET: {e}")

def test_hyper():
    try:
        hyper = Hyper(api_key=os.getenv('HYPER_API_KEY'), api_secret=os.getenv('HYPER_API_SECRET'))
        test = hyper.calculate_position_totals()
        print(f"Test Results: {test}")
    except Exception as e:
        print(f"Error testing Hyperliquid: {e}")

if __name__ == "__main__":
    # test_binance()
    test_okx()
    # test_bybit()
    # test_bitget()
    # test_hyper()
