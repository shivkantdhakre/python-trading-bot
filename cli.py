import os
import sys
import click
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.theme import Theme
from rich.prompt import Prompt, Confirm

# Configure console encoding to prevent crash on Windows legacy command prompts
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

# Load environment variables from .env
load_dotenv()

from bot.client import BinanceFuturesClient, BinanceAPIError
from bot.orders import execute_trading_order
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
    ValidationError
)

# Initialize Rich Console with a premium theme for styling
custom_theme = Theme({
    "info": "cyan",
    "warning": "yellow",
    "error": "red bold",
    "success": "green bold",
    "buy": "bold green",
    "sell": "bold red"
})
console = Console(theme=custom_theme)

def get_client() -> BinanceFuturesClient:
    """Initializes and returns the Binance client using dotenv keys."""
    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")
    
    if not api_key or not api_secret:
        console.print("[error]Configuration Error:[/error] BINANCE_API_KEY and BINANCE_API_SECRET must be set in your .env file.")
        console.print("Please copy [bold].env.example[/bold] to [bold].env[/bold] and fill in your Binance Futures Testnet credentials.")
        sys.exit(1)
        
    return BinanceFuturesClient(api_key, api_secret)

@click.group(invoke_without_command=True)
@click.pass_context
def cli(ctx):
    """
    Simplified Trading Bot CLI for Binance Futures Testnet.
    Run without commands to enter interactive mode.
    """
    if ctx.invoked_subcommand is None:
        ctx.invoke(interactive)

@cli.command()
@click.option('--symbol', '-s', required=True, help='Trading pair symbol (e.g., BTCUSDT)')
@click.option('--side', '-d', required=True, help='Order side (BUY or SELL)')
@click.option('--type', '-t', 'order_type', required=True, help='Order type (MARKET, LIMIT, STOP_MARKET)')
@click.option('--quantity', '-q', required=True, type=float, help='Order quantity')
@click.option('--price', '-p', type=float, help='Order price (required for LIMIT)')
@click.option('--stop-price', '-sp', type=float, help='Stop price (required for STOP_MARKET)')
def place(symbol, side, order_type, quantity, price, stop_price):
    """Place a Futures order using CLI arguments."""
    try:
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        order_type = validate_type(order_type)
        quantity = validate_quantity(quantity)
        price = validate_price(price, order_type)
        stop_price = validate_stop_price(stop_price, order_type)
    except ValidationError as e:
        console.print(f"[error]Input Validation Error:[/error] {e}")
        sys.exit(1)

    client = get_client()
    
    # Request Summary
    summary_table = Table(title="Order Execution Details", show_header=False, title_style="bold cyan")
    summary_table.add_row("Symbol", symbol)
    summary_table.add_row("Side", f"[{side.lower()}]{side}[/{side.lower()}]")
    summary_table.add_row("Type", order_type)
    summary_table.add_row("Quantity", str(quantity))
    if price:
        summary_table.add_row("Price", f"{price} USDT")
    if stop_price:
        summary_table.add_row("Stop Trigger Price", f"{stop_price} USDT")
        
    console.print(summary_table)

    with console.status("[bold yellow]Submitting order to Binance Futures Testnet...", spinner="dots"):
        result = execute_trading_order(client, symbol, side, order_type, quantity, price, stop_price)

    display_order_result(result)

@cli.command()
def info():
    """Fetch and display account balance and active positions."""
    client = get_client()
    with console.status("[bold yellow]Fetching account information...", spinner="dots"):
        try:
            account_info = client.get_account_info()
        except Exception as e:
            console.print(f"[error]Failed to fetch account info:[/error] {e}")
            sys.exit(1)

    # Assets Table
    asset_table = Table(title="Account Balances (USDT-M)", show_lines=True)
    asset_table.add_column("Asset", style="cyan", justify="center")
    asset_table.add_column("Wallet Balance", style="magenta", justify="right")
    asset_table.add_column("Unrealized PNL", style="yellow", justify="right")
    asset_table.add_column("Margin Balance", style="green", justify="right")

    for asset in account_info.get('assets', []):
        balance = float(asset.get('walletBalance', 0))
        pnl = float(asset.get('unrealizedProfit', 0))
        margin = float(asset.get('marginBalance', 0))
        if balance > 0 or margin > 0:
            pnl_style = "green" if pnl >= 0 else "red"
            asset_table.add_row(
                asset.get('asset'),
                f"{balance:.4f}",
                f"[{pnl_style}]{pnl:.4f}[/{pnl_style}]",
                f"{margin:.4f}"
            )

    console.print(asset_table)
    
    # Active Positions Table
    pos_table = Table(title="Active Open Positions", show_lines=True)
    pos_table.add_column("Symbol", style="cyan", justify="center")
    pos_table.add_column("Position Side", style="magenta", justify="center")
    pos_table.add_column("Amount", style="yellow", justify="right")
    pos_table.add_column("Entry Price", style="green", justify="right")
    pos_table.add_column("Mark Price", style="blue", justify="right")
    pos_table.add_column("Unrealized PNL", style="white", justify="right")

    has_positions = False
    for pos in account_info.get('positions', []):
        amt = float(pos.get('positionAmt', 0))
        if amt != 0:
            has_positions = True
            entry = float(pos.get('entryPrice', 0))
            mark_price = float(pos.get('markPrice', 0))
            pnl = float(pos.get('unrealizedProfit', 0))
            pos_side = pos.get('positionSide', 'BOTH')
            pnl_style = "green" if pnl >= 0 else "red"
            amt_style = "green" if amt > 0 else "red"
            
            pos_table.add_row(
                pos.get('symbol'),
                pos_side,
                f"[{amt_style}]{amt:.4f}[/{amt_style}]",
                f"{entry:.4f}",
                f"{mark_price:.4f}",
                f"[{pnl_style}]{pnl:.4f}[/{pnl_style}]"
            )

    if has_positions:
        console.print(pos_table)
    else:
        console.print("[info]No active open positions.[/info]")

@cli.command()
def interactive():
    """Run the interactive trading wizard."""
    console.print(Panel.fit(
        "[bold yellow]Binance Futures Testnet Trading Bot[/bold yellow]\n"
        "Interactive Order Wizard",
        border_style="cyan"
    ))

    # Step 1: Symbol Input
    symbol_input = Prompt.ask("Enter Symbol (e.g. BTCUSDT, ETHUSDT)", default="BTCUSDT")
    try:
        symbol = validate_symbol(symbol_input)
    except ValidationError as e:
        console.print(f"[error]Error:[/error] {e}")
        return

    # Step 2: Fetch current mark price to assist user in input
    client = get_client()
    try:
        with console.status("[yellow]Fetching current mark price...", spinner="dots"):
            current_price = client.get_ticker_price(symbol)
        console.print(f"[info]Current {symbol} Price:[/info] [bold green]{current_price} USDT[/bold green]")
    except Exception as e:
        console.print(f"[warning]Warning: Could not fetch mark price ({e})[/warning]")
        current_price = None

    # Step 3: Select BUY or SELL
    side_input = Prompt.ask("Select Action Side", choices=["BUY", "SELL"], default="BUY")
    side = validate_side(side_input)

    # Step 4: Select Order Type
    type_input = Prompt.ask("Select Order Type", choices=["MARKET", "LIMIT", "STOP_MARKET"], default="MARKET")
    order_type = validate_type(type_input)

    # Step 5: Quantity Input
    qty_default = "0.001" if "BTC" in symbol else "0.1"
    qty_input = Prompt.ask(f"Enter Quantity (default {qty_default})", default=qty_default)
    try:
        quantity = validate_quantity(qty_input)
    except ValidationError as e:
        console.print(f"[error]Error:[/error] {e}")
        return

    # Step 6: Price / Stop Price checks
    price = None
    if order_type == "LIMIT":
        price_default = str(current_price) if current_price else ""
        price_input = Prompt.ask("Enter Limit Price", default=price_default)
        try:
            price = validate_price(price_input, order_type)
        except ValidationError as e:
            console.print(f"[error]Error:[/error] {e}")
            return

    stop_price = None
    if order_type == "STOP_MARKET":
        # Estimate stop default (e.g. 5% offset)
        if current_price:
            stop_est = current_price * 0.95 if side == "SELL" else current_price * 1.05
            stop_default = f"{stop_est:.2f}"
        else:
            stop_default = ""
            
        stop_input = Prompt.ask("Enter Stop Trigger Price", default=stop_default)
        try:
            stop_price = validate_stop_price(stop_input, order_type)
        except ValidationError as e:
            console.print(f"[error]Error:[/error] {e}")
            return

    # Step 7: Confirmation Summary
    summary_table = Table(title="Order Review Details", show_header=False, title_style="bold cyan")
    summary_table.add_row("Symbol", symbol)
    summary_table.add_row("Side", f"[{side.lower()}]{side}[/{side.lower()}]")
    summary_table.add_row("Type", order_type)
    summary_table.add_row("Quantity", str(quantity))
    if price:
        summary_table.add_row("Limit Price", f"{price} USDT")
    if stop_price:
        summary_table.add_row("Stop Trigger Price", f"{stop_price} USDT")
        
    console.print(summary_table)

    confirm = Confirm.ask("Are you sure you want to execute this order?", default=True)
    if not confirm:
        console.print("[warning]Execution aborted.[/warning]")
        return

    with console.status("[bold yellow]Executing order...", spinner="dots"):
        result = execute_trading_order(client, symbol, side, order_type, quantity, price, stop_price)

    display_order_result(result)


def display_order_result(result: dict):
    """Formats and prints trading order execution output."""
    if result['success']:
        resp = result['response']
        details = (
            f"[success]SUCCESS: {result['message']}[/success]\n\n"
            f"[bold]Order ID:[/] {resp['orderId']}\n"
            f"[bold]Status:[/] {resp['status']}\n"
            f"[bold]Executed Quantity:[/] {resp['executedQty']}\n"
            f"[bold]Average Execution Price:[/] {resp['avgPrice']} USDT\n"
        )
        border_style = "green"
        title = "Order Executed Successfully"
    else:
        err = result['error']
        details = (
            f"[error]FAILURE: {result['message']}[/error]\n\n"
            f"[bold]Error Code:[/] {err['code']}\n"
            f"[bold]Error Message:[/] {err['message']}\n"
        )
        border_style = "red"
        title = "Order Execution Failed"

    console.print(Panel(details, title=title, border_style=border_style, expand=False))


if __name__ == '__main__':
    cli()
