import re

class ValidationError(ValueError):
    """Custom exception raised when input validation fails."""
    pass

def validate_symbol(symbol: str) -> str:
    """
    Validates a trading pair symbol.
    Must be a non-empty, uppercase alphanumeric string (3 to 12 chars).
    """
    if not symbol:
        raise ValidationError("Symbol is required and cannot be empty.")
    
    symbol_clean = str(symbol).strip().upper()
    if not re.match(r'^[A-Z0-9]{3,12}$', symbol_clean):
        raise ValidationError(f"Invalid symbol format: '{symbol}'. Must be 3-12 alphanumeric characters (e.g. BTCUSDT).")
    return symbol_clean

def validate_side(side: str) -> str:
    """
    Validates order side. Must be BUY or SELL.
    """
    if not side:
        raise ValidationError("Order side is required.")
    
    side_clean = str(side).strip().upper()
    if side_clean not in ('BUY', 'SELL'):
        raise ValidationError(f"Invalid side: '{side}'. Must be either 'BUY' or 'SELL'.")
    return side_clean

def validate_type(order_type: str) -> str:
    """
    Validates order type. Must be MARKET, LIMIT, or STOP_MARKET.
    """
    if not order_type:
        raise ValidationError("Order type is required.")
        
    type_clean = str(order_type).strip().upper()
    allowed_types = ('MARKET', 'LIMIT', 'STOP_MARKET')
    if type_clean not in allowed_types:
        raise ValidationError(f"Invalid order type: '{order_type}'. Must be one of: {', '.join(allowed_types)}.")
    return type_clean

def validate_quantity(quantity) -> float:
    """
    Validates order quantity. Must be a positive number.
    """
    if quantity is None:
        raise ValidationError("Quantity is required.")
    
    try:
        qty_val = float(quantity)
    except (ValueError, TypeError):
        raise ValidationError(f"Quantity must be a valid number, got '{quantity}'.")
        
    if qty_val <= 0:
        raise ValidationError(f"Quantity must be greater than zero, got {qty_val}.")
    return qty_val

def validate_price(price, order_type: str) -> float | None:
    """
    Validates order price.
    Required and must be a positive number for LIMIT orders.
    Should be None or ignored for other order types.
    """
    order_type_clean = validate_type(order_type)
    
    if order_type_clean == 'LIMIT':
        if price is None or str(price).strip() == "":
            raise ValidationError("Price is required for LIMIT orders.")
        try:
            price_val = float(price)
        except (ValueError, TypeError):
            raise ValidationError(f"Price must be a valid number, got '{price}'.")
        if price_val <= 0:
            raise ValidationError(f"Price must be greater than zero, got {price_val}.")
        return price_val
        
    return None

def validate_stop_price(stop_price, order_type: str) -> float | None:
    """
    Validates stop price.
    Required and must be a positive number for STOP_MARKET orders.
    Should be None or ignored for other order types.
    """
    order_type_clean = validate_type(order_type)
    
    if order_type_clean == 'STOP_MARKET':
        if stop_price is None or str(stop_price).strip() == "":
            raise ValidationError("Stop price is required for STOP_MARKET orders.")
        try:
            stop_price_val = float(stop_price)
        except (ValueError, TypeError):
            raise ValidationError(f"Stop price must be a valid number, got '{stop_price}'.")
        if stop_price_val <= 0:
            raise ValidationError(f"Stop price must be greater than zero, got {stop_price_val}.")
        return stop_price_val
        
    return None
