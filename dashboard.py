"""
Dashboard Image Generator - Playwright Version

Creates stunning visual dashboards using HTML/CSS rendered to PNG via Playwright.
Playwright provides pixel-perfect screenshots with exact dimensions.
"""

from playwright.sync_api import sync_playwright
from datetime import datetime
from typing import Dict, Any, Optional
import os
import tempfile


def get_health_color(health_factor: Optional[float]) -> str:
    """Get hex color based on health factor."""
    if health_factor is None:
        return "#888888"
    elif health_factor == float('inf'):
        return "#00ff88"
    elif health_factor >= 2.0:
        return "#00ff88"  # Green
    elif health_factor >= 1.5:
        return "#ffd700"  # Yellow
    elif health_factor >= 1.1:
        return "#ff8c00"  # Orange
    else:
        return "#ff4444"  # Red


def get_status_text(health_factor: Optional[float]) -> str:
    """Get status text for health factor."""
    if health_factor is None:
        return "NO POSITION"
    elif health_factor == float('inf'):
        return "NO DEBT ✨"
    elif health_factor >= 2.0:
        return "SAFE 🟢"
    elif health_factor >= 1.5:
        return "CAUTION 🟡"
    elif health_factor >= 1.1:
        return "WARNING 🟠"
    else:
        return "DANGER 🔴"


def format_number(value: float) -> str:
    """Format number with K/M suffix."""
    if abs(value) >= 1_000_000:
        return f"${value/1_000_000:.2f}M"
    elif abs(value) >= 1_000:
        return f"${value/1_000:.2f}K"
    else:
        return f"${value:.2f}"


def calculate_liquidation_price(data: Dict[str, Any], btc_price: float) -> Optional[float]:
    """Calculate BTC price at which liquidation would occur."""
    collateral = data.get("total_collateral_usd", 0)
    debt = data.get("total_debt_usd", 0)
    liq_threshold = data.get("liquidation_threshold", 80) / 100
    
    if collateral <= 0 or debt <= 0 or liq_threshold <= 0:
        return None
    
    price_ratio = debt / (collateral * liq_threshold)
    
    if price_ratio >= 1:
        return None
    
    return btc_price * price_ratio


def get_btc_price() -> float:
    """Fetch current BTC price from CoinGecko."""
    import requests
    try:
        response = requests.get(
            "https://api.coingecko.com/api/v3/simple/price",
            params={"ids": "bitcoin", "vs_currencies": "usd"},
            timeout=10
        )
        response.raise_for_status()
        return response.json()["bitcoin"]["usd"]
    except:
        return 100000


def generate_dashboard_html(data: Dict[str, Any], wallet_address: str = None) -> str:
    """Generate the HTML for the dashboard."""
    
    health_factor = data.get("health_factor")
    hf_color = get_health_color(health_factor)
    status_text = get_status_text(health_factor)
    chain = data.get("chain", "base").upper()
    
    if health_factor is None:
        hf_display = "N/A"
    elif health_factor == float('inf'):
        hf_display = "∞"
    else:
        hf_display = f"{health_factor:.2f}"
    
    btc_price = get_btc_price()
    liq_price = calculate_liquidation_price(data, btc_price)
    
    if liq_price:
        liq_display = f"${liq_price:,.0f}"
        price_drop = ((btc_price - liq_price) / btc_price) * 100
        liq_subtitle = f"BTC must drop {price_drop:.1f}%"
    else:
        liq_display = "N/A"
        liq_subtitle = "No liquidation risk"
    
    if wallet_address:
        short_wallet = f"{wallet_address[:6]}...{wallet_address[-4:]}"
    else:
        short_wallet = "Unknown"
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    
    # Dimensions - exact match with screenshot
    WIDTH = 800
    HEIGHT = 480
    
    html = f'''<!DOCTYPE html>
<html>
<head>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        html, body {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 50%, #16213e 100%);
            width: {WIDTH}px;
            height: {HEIGHT}px;
            color: white;
        }}
        
        .container {{
            display: flex;
            flex-direction: column;
            height: 100%;
            width: 100%;
            padding: 24px;
        }}
        
        .header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 24px;
        }}
        
        .logo {{
            display: flex;
            align-items: center;
            gap: 12px;
            font-size: 20px;
            font-weight: 600;
            color: #e0e0e0;
        }}
        
        .logo span {{
            font-size: 28px;
        }}
        
        .chain-badge {{
            background: linear-gradient(135deg, #0052ff 0%, #3b7dff 100%);
            padding: 10px 24px;
            border-radius: 24px;
            font-size: 14px;
            font-weight: 600;
            letter-spacing: 1px;
        }}
        
        .main-card {{
            background: rgba(255, 255, 255, 0.05);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 24px;
            padding: 32px 40px;
            display: flex;
            align-items: center;
            gap: 60px;
            flex: 1;
        }}
        
        .health-display {{
            text-align: center;
            min-width: 220px;
        }}
        
        .health-value {{
            font-size: 80px;
            font-weight: 800;
            color: {hf_color};
            line-height: 1;
            text-shadow: 0 0 60px {hf_color}40;
        }}
        
        .health-label {{
            font-size: 14px;
            color: #888;
            margin-top: 12px;
            letter-spacing: 3px;
        }}
        
        .status-badge {{
            display: inline-block;
            margin-top: 16px;
            padding: 8px 20px;
            background: {hf_color}20;
            border: 1px solid {hf_color}40;
            border-radius: 24px;
            font-size: 13px;
            font-weight: 600;
            color: {hf_color};
        }}
        
        .metrics {{
            display: flex;
            flex-direction: column;
            gap: 20px;
            flex: 1;
        }}
        
        .metric-row {{
            display: flex;
            gap: 20px;
        }}
        
        .metric {{
            flex: 1;
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(255, 255, 255, 0.06);
            border-radius: 16px;
            padding: 20px 24px;
        }}
        
        .metric-label {{
            font-size: 11px;
            color: #666;
            letter-spacing: 1.5px;
            margin-bottom: 8px;
        }}
        
        .metric-value {{
            font-size: 28px;
            font-weight: 700;
        }}
        
        .metric-subtitle {{
            font-size: 12px;
            color: #666;
            margin-top: 6px;
        }}
        
        .collateral {{ color: #00d68f; }}
        .debt {{ color: #ff6b6b; }}
        .networth {{ color: #4dabf7; }}
        .liquidation {{ color: #ffd43b; }}
        
        .footer {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-top: 20px;
            padding-top: 16px;
            border-top: 1px solid rgba(255, 255, 255, 0.08);
        }}
        
        .wallet {{
            font-size: 13px;
            color: #666;
        }}
        
        .btc-current {{
            font-size: 13px;
            color: #888;
            background: rgba(255, 255, 255, 0.06);
            padding: 8px 16px;
            border-radius: 12px;
        }}
        
        .timestamp {{
            font-size: 13px;
            color: #555;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div class="logo">
                <span>⚡</span> AAVE HEALTH MONITOR
            </div>
            <div class="chain-badge">{chain}</div>
        </div>
        
        <div class="main-card">
            <div class="health-display">
                <div class="health-value">{hf_display}</div>
                <div class="health-label">HEALTH FACTOR</div>
                <div class="status-badge">{status_text}</div>
            </div>
            
            <div class="metrics">
                <div class="metric-row">
                    <div class="metric">
                        <div class="metric-label">COLLATERAL</div>
                        <div class="metric-value collateral">{format_number(data.get("total_collateral_usd", 0))}</div>
                    </div>
                    <div class="metric">
                        <div class="metric-label">DEBT</div>
                        <div class="metric-value debt">{format_number(data.get("total_debt_usd", 0))}</div>
                    </div>
                </div>
                <div class="metric-row">
                    <div class="metric">
                        <div class="metric-label">NET WORTH</div>
                        <div class="metric-value networth">{format_number(data.get("net_worth_usd", 0))}</div>
                    </div>
                    <div class="metric">
                        <div class="metric-label">LIQUIDATION PRICE</div>
                        <div class="metric-value liquidation">{liq_display}</div>
                        <div class="metric-subtitle">{liq_subtitle}</div>
                    </div>
                </div>
            </div>
        </div>
        
        <div class="footer">
            <div class="wallet">🔗 {short_wallet}</div>
            <div class="btc-current">BTC: ${btc_price:,.0f}</div>
            <div class="timestamp">{timestamp}</div>
        </div>
    </div>
</body>
</html>'''
    return html, WIDTH, HEIGHT


def generate_dashboard(data: Dict[str, Any], wallet_address: str = None) -> str:
    """
    Generate a dashboard image from Aave data using Playwright.
    
    Returns the path to the generated PNG file.
    """
    html, width, height = generate_dashboard_html(data, wallet_address)
    
    output_path = os.path.join(tempfile.gettempdir(), "aave_dashboard.png")
    
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height})
        page.set_content(html)
        page.wait_for_timeout(500)  # Wait for fonts to load
        page.screenshot(path=output_path, clip={"x": 0, "y": 0, "width": width, "height": height})
        browser.close()
    
    return output_path


def save_dashboard(data: Dict[str, Any], filename: str = "dashboard.png", 
                   wallet_address: str = None) -> str:
    """Generate and save a dashboard image to a specific path."""
    html, width, height = generate_dashboard_html(data, wallet_address)
    
    output_path = os.path.abspath(filename)
    
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height})
        page.set_content(html)
        page.wait_for_timeout(500)
        page.screenshot(path=output_path, clip={"x": 0, "y": 0, "width": width, "height": height})
        browser.close()
    
    return output_path


async def async_generate_dashboard(data: Dict[str, Any], wallet_address: str = None) -> str:
    """
    Async version of generate_dashboard for use in async contexts.
    Uses asyncio.to_thread to run sync Playwright in a thread pool.
    """
    import asyncio
    return await asyncio.to_thread(generate_dashboard, data, wallet_address)


if __name__ == "__main__":
    sample_data = {
        "health_factor": 1.58,
        "total_collateral_usd": 382630.00,
        "total_debt_usd": 189460.00,
        "net_worth_usd": 193170.00,
        "liquidation_threshold": 78,
        "chain": "base",
    }
    
    output_file = save_dashboard(sample_data, "test_dashboard.png", 
                                  "0x0213FC07b5f7236485dAc37065da10EF830e4B3E")
    print(f"✅ Dashboard saved to {output_file}")
