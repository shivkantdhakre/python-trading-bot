import hmac
import hashlib
import time
import requests
import urllib.parse
from bot.logging_config import logger

class BinanceAPIError(Exception):
    """Exception raised for errors returned by the Binance API."""
    def __init__(self, code, message):
        self.code = code
        self.message = message
        super().__init__(f"Binance API Error {code}: {message}")

class BinanceFuturesClient:
    """
    HTTP client for Binance Futures (USDT-M) Testnet API.
    Handles authentication, request signing, timestamp synchronization, and response parsing.
    """
    def __init__(self, api_key: str, api_secret: str, base_url: str = "https://testnet.binancefuture.com"):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip('/')
        self.time_offset = 0
        
        # Sync time with server at start to avoid signature timestamp errors
        self.sync_time()

    def sync_time(self):
        """
        Synchronizes local time with the Binance server time to prevent
        timestamp validation errors (e.g. error code -1021).
        """
        try:
            logger.info("Synchronizing time with Binance server...")
            start_local = int(time.time() * 1000)
            url = f"{self.base_url}/fapi/v1/time"
            response = requests.get(url, timeout=5)
            response.raise_for_status()
            server_time = response.json()['serverTime']
            end_local = int(time.time() * 1000)
            
            # Account for network roundtrip latency (midpoint estimation)
            latency = (end_local - start_local) // 2
            local_time = start_local + latency
            self.time_offset = server_time - local_time
            logger.info(f"Time synchronized. Offset: {self.time_offset}ms, Estimated Latency: {latency}ms")
        except Exception as e:
            logger.warning(f"Failed to sync time with Binance server: {e}. Using local system time (offset = 0).")
            self.time_offset = 0

    def _get_timestamp(self) -> int:
        """Returns the current timestamp synchronized with server time."""
        return int(time.time() * 1000) + self.time_offset

    def _generate_signature(self, query_string: str) -> str:
        """Generates HMAC-SHA256 signature for signed endpoints."""
        return hmac.new(
            self.api_secret.encode('utf-8'),
            query_string.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

    def _request(self, method: str, path: str, params: dict = None, signed: bool = False) -> dict:
        """
        Performs the HTTP request and handles signatures/exceptions.
        """
        if params is None:
            params = {}
        
        url = f"{self.base_url}{path}"
        headers = {
            'Content-Type': 'application/json',
        }
        
        if signed:
            if not self.api_key or not self.api_secret:
                raise ValueError("API Key and Secret must be provided for signed requests.")
            
            headers['X-MBX-APIKEY'] = self.api_key
            params['timestamp'] = self._get_timestamp()
            
            # Sort params and encode to query string for signing
            query_string = urllib.parse.urlencode(params)
            signature = self._generate_signature(query_string)
            final_url = f"{url}?{query_string}&signature={signature}"
            
            # Log params while masking sensitive information
            masked_params = {k: ("*****" if k in ('api_key', 'signature') else v) for k, v in params.items()}
            logger.info(f"Sending signed {method} request to {path} with params: {masked_params}")
        else:
            final_url = url
            query_string = urllib.parse.urlencode(params)
            if query_string:
                final_url = f"{url}?{query_string}"
            logger.info(f"Sending unsigned {method} request to {path} with params: {params}")

        try:
            response = requests.request(method, final_url, headers=headers, timeout=10)
        except requests.RequestException as e:
            logger.error(f"Network error during {method} {path}: {e}")
            raise ConnectionError(f"Network error when communicating with Binance: {e}")

        logger.debug(f"Response Status Code: {response.status_code}")
        
        try:
            resp_json = response.json()
        except ValueError:
            logger.error(f"Failed to parse JSON response. Status code: {response.status_code}, Body: {response.text}")
            raise BinanceAPIError(-1, f"Failed to parse JSON response. Status code: {response.status_code}")

        logger.debug(f"Response Payload: {resp_json}")

        if not response.ok:
            code = resp_json.get('code', -1)
            msg = resp_json.get('msg', 'Unknown Binance API error.')
            logger.error(f"Binance API failure: code={code}, message='{msg}'")
            raise BinanceAPIError(code, msg)

        return resp_json

    def ping(self) -> bool:
        """Pings the Binance API to verify connectivity."""
        try:
            self._request('GET', '/fapi/v1/ping')
            return True
        except Exception:
            logger.exception("Ping to Binance Futures Testnet failed.")
            return False

    def get_ticker_price(self, symbol: str) -> float:
        """Fetches the latest mark/ticker price for a symbol."""
        res = self._request('GET', '/fapi/v1/ticker/price', {'symbol': symbol})
        return float(res['price'])

    def get_account_info(self) -> dict:
        """Retrieves account balance and positions details."""
        return self._request('GET', '/fapi/v2/account', signed=True)

    def place_order(self, symbol: str, side: str, order_type: str, quantity: float, price: float = None, stop_price: float = None, time_in_force: str = "GTC") -> dict:
        """
        Sends an order placement request.
        Routes MARKET/LIMIT to POST /fapi/v1/order.
        Routes STOP_MARKET to POST /fapi/v1/algoOrder.
        """
        if order_type == 'STOP_MARKET':
            if stop_price is None:
                raise ValueError("Stop price is required for STOP_MARKET orders.")
            params = {
                'symbol': symbol,
                'side': side,
                'type': order_type,
                'quantity': str(quantity),
                'triggerPrice': str(stop_price),
                'algoType': 'CONDITIONAL'
            }
            return self._request('POST', '/fapi/v1/algoOrder', params=params, signed=True)

        params = {
            'symbol': symbol,
            'side': side,
            'type': order_type,
            'quantity': str(quantity)
        }

        if order_type == 'LIMIT':
            if price is None:
                raise ValueError("Price is required for LIMIT orders.")
            params['price'] = str(price)
            params['timeInForce'] = time_in_force

        return self._request('POST', '/fapi/v1/order', params=params, signed=True)
