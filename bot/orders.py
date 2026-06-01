from bot.client import BinanceFuturesClient, BinanceAPIError
from bot.logging_config import logger

def execute_trading_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float = None,
    stop_price: float = None
) -> dict:
    """
    Executes an order placement, logs the outcome, and handles errors.
    Returns a unified dict detailing the result.
    """
    # 1. Prepare request summary for logs and CLI display
    request_summary = {
        'symbol': symbol,
        'side': side,
        'type': order_type,
        'quantity': quantity,
    }
    if price is not None:
        request_summary['price'] = price
    if stop_price is not None:
        request_summary['stopPrice'] = stop_price

    logger.info(f"Initiating order request: {request_summary}")

    try:
        # 2. Place order via client
        response = client.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price
        )
        
        # 3. Parse response details
        # Binance order response fields for Futures USDT-M include:
        # orderId/algoId, status/algoStatus, executedQty, avgPrice, price.
        order_id = response.get('orderId') or response.get('algoId')
        status = response.get('status') or response.get('algoStatus')
        executed_qty = response.get('executedQty', '0.0')
        
        # Get average price, fallback to specified price or stop_price
        avg_price = response.get('avgPrice')
        if not avg_price or float(avg_price) == 0.0:
            avg_price = response.get('price') or (str(stop_price) if stop_price else '0.00')
            
        logger.info(f"Order placed successfully: OrderID={order_id}, Status={status}, ExecutedQty={executed_qty}, AvgPrice={avg_price}")
        
        return {
            'success': True,
            'request': request_summary,
            'response': {
                'orderId': order_id,
                'status': status,
                'executedQty': executed_qty,
                'avgPrice': avg_price,
                'raw': response
            },
            'message': "Order placed successfully."
        }

    except BinanceAPIError as e:
        logger.error(f"Failed to place order (Binance API Error): {e}")
        return {
            'success': False,
            'request': request_summary,
            'error': {
                'code': e.code,
                'message': e.message
            },
            'message': f"Binance API error (code {e.code}): {e.message}"
        }
    except ConnectionError as e:
        logger.error(f"Connection error while placing order: {e}")
        return {
            'success': False,
            'request': request_summary,
            'error': {
                'code': -1,
                'message': str(e)
            },
            'message': f"Network connection error: {e}"
        }
    except Exception as e:
        logger.exception("Unexpected error occurred while placing order.")
        return {
            'success': False,
            'request': request_summary,
            'error': {
                'code': -1,
                'message': str(e)
            },
            'message': f"Unexpected error: {e}"
        }
