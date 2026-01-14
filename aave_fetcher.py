"""
Aave Protocol Data Fetcher

Fetches health factor and account data from Aave V3 using the Aave API.
"""

import requests
from typing import Dict, Any, Optional
from config import WALLET_ADDRESS, DEFAULT_CHAIN


# Aave API endpoints (no auth required)
AAVE_API_BASE = "https://aave-api-v2.aave.com"

# Chain IDs for Aave
CHAIN_IDS = {
    "ethereum": 1,
    "polygon": 137,
    "arbitrum": 42161,
    "optimism": 10,
    "avalanche": 43114,
    "base": 8453,
}

# Alternative: Use on-chain RPC calls via public nodes
RPC_ENDPOINTS = {
    "base": "https://mainnet.base.org",
    "ethereum": "https://eth.llamarpc.com",
    "polygon": "https://polygon.llamarpc.com",
    "arbitrum": "https://arbitrum.llamarpc.com",
    "optimism": "https://optimism.llamarpc.com",
}

# Aave V3 Pool Data Provider addresses
POOL_DATA_PROVIDER = {
    "base": "0x2d8A3C5677189723C4cB8873CfC9C8976FDF38Ac",
    "ethereum": "0x7B4EB56E7CD4b454BA8ff71E4518426369a138a3",
    "polygon": "0x69FA688f1Dc47d4B5d8029D5a35FB7a548310654",
    "arbitrum": "0x69FA688f1Dc47d4B5d8029D5a35FB7a548310654",
    "optimism": "0x69FA688f1Dc47d4B5d8029D5a35FB7a548310654",
}

# Aave V3 Pool addresses
AAVE_POOL = {
    "base": "0xA238Dd80C259a72e81d7e4664a9801593F98d1c5",
    "ethereum": "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2",
    "polygon": "0x794a61358D6845594F94dc1DB02A252b5b4814aD",
    "arbitrum": "0x794a61358D6845594F94dc1DB02A252b5b4814aD",
    "optimism": "0x794a61358D6845594F94dc1DB02A252b5b4814aD",
}


def fetch_aave_data(wallet_address: str = None, chain: str = None) -> Dict[str, Any]:
    """
    Fetch Aave account data for a wallet address using RPC calls.
    
    Args:
        wallet_address: Ethereum address to query
        chain: Network to query (base, ethereum, polygon, etc.)
    
    Returns:
        Dictionary with health factor, collateral, debt, and other metrics
    """
    wallet = (wallet_address or WALLET_ADDRESS).lower()
    network = chain or DEFAULT_CHAIN
    
    rpc_url = RPC_ENDPOINTS.get(network)
    pool_address = AAVE_POOL.get(network)
    
    if not rpc_url or not pool_address:
        return {"error": f"Unsupported chain: {network}"}
    
    try:
        # Call getUserAccountData on Aave Pool contract
        # Function signature: getUserAccountData(address user)
        # Returns: (totalCollateralBase, totalDebtBase, availableBorrowsBase, 
        #           currentLiquidationThreshold, ltv, healthFactor)
        
        # Encode the function call
        # keccak256("getUserAccountData(address)") = 0xbf92857c
        function_selector = "0xbf92857c"
        # Pad wallet address to 32 bytes
        padded_address = wallet[2:].zfill(64)
        call_data = function_selector + padded_address
        
        payload = {
            "jsonrpc": "2.0",
            "method": "eth_call",
            "params": [{
                "to": pool_address,
                "data": call_data
            }, "latest"],
            "id": 1
        }
        
        response = requests.post(
            rpc_url,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        response.raise_for_status()
        result = response.json()
        
        if "error" in result:
            return {"error": result["error"].get("message", "RPC error")}
        
        # Parse the hex response
        data_hex = result.get("result", "0x")
        
        if data_hex == "0x" or len(data_hex) < 386:  # 2 + 6*64 = minimum expected
            return {
                "health_factor": None,
                "total_collateral_usd": 0,
                "total_debt_usd": 0,
                "net_worth_usd": 0,
                "assets": [],
                "chain": network,
                "status": "no_position"
            }
        
        # Parse the 6 uint256 values returned
        # Each value is 64 hex chars (32 bytes)
        hex_data = data_hex[2:]  # Remove 0x prefix
        
        total_collateral_base = int(hex_data[0:64], 16)
        total_debt_base = int(hex_data[64:128], 16)
        available_borrows_base = int(hex_data[128:192], 16)
        current_liq_threshold = int(hex_data[192:256], 16)
        ltv = int(hex_data[256:320], 16)
        health_factor_raw = int(hex_data[320:384], 16)
        
        # Values are in 8 decimals for USD values
        total_collateral_usd = total_collateral_base / 1e8
        total_debt_usd = total_debt_base / 1e8
        available_borrows_usd = available_borrows_base / 1e8
        
        # Health factor is in 18 decimals
        if total_debt_base > 0:
            health_factor = health_factor_raw / 1e18
        elif total_collateral_base > 0:
            health_factor = float('inf')  # No debt = infinite health factor
        else:
            health_factor = None
        
        return {
            "health_factor": health_factor,
            "total_collateral_usd": total_collateral_usd,
            "total_debt_usd": total_debt_usd,
            "available_borrows_usd": available_borrows_usd,
            "net_worth_usd": total_collateral_usd - total_debt_usd,
            "liquidation_threshold": current_liq_threshold / 100,  # Convert to percentage
            "ltv": ltv / 100,  # Convert to percentage
            "assets": [],  # Would need additional calls to get asset breakdown
            "chain": network,
            "status": "active" if total_collateral_base > 0 else "no_position"
        }
        
    except requests.exceptions.RequestException as e:
        return {"error": f"Network error: {str(e)}"}
    except Exception as e:
        return {"error": f"Parsing error: {str(e)}"}


def get_health_status(health_factor: Optional[float]) -> tuple:
    """
    Get the status category and color for a health factor.
    
    Returns:
        Tuple of (status_text, color_hex, emoji)
    """
    if health_factor is None:
        return ("No Position", "#888888", "⚪")
    elif health_factor == float('inf'):
        return ("No Debt", "#00FF88", "✨")
    elif health_factor >= 2.0:
        return ("Safe", "#00FF88", "🟢")
    elif health_factor >= 1.5:
        return ("Caution", "#FFD700", "🟡")
    elif health_factor >= 1.1:
        return ("Warning", "#FF8C00", "🟠")
    else:
        return ("Danger", "#FF4444", "🔴")


if __name__ == "__main__":
    # Test the fetcher
    print("Fetching Aave data from Base network...")
    result = fetch_aave_data()
    
    if "error" in result:
        print(f"Error: {result['error']}")
    else:
        hf = result.get('health_factor')
        if hf is None:
            print("Health Factor: N/A (no position)")
        elif hf == float('inf'):
            print("Health Factor: ∞ (no debt)")
        else:
            print(f"Health Factor: {hf:.4f}")
        
        print(f"Total Collateral: ${result['total_collateral_usd']:,.2f}")
        print(f"Total Debt: ${result['total_debt_usd']:,.2f}")
        print(f"Net Worth: ${result['net_worth_usd']:,.2f}")
        print(f"Available to Borrow: ${result.get('available_borrows_usd', 0):,.2f}")
        print(f"LTV: {result.get('ltv', 0):.1f}%")
        print(f"Liquidation Threshold: {result.get('liquidation_threshold', 0):.1f}%")
        print(f"Status: {result['status']}")
        print(f"Chain: {result['chain']}")
