import argparse
import asyncio
import sys
import logging
from client import MatterPlugClient

# Set up logging to stdout
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("commission")

async def main():
    parser = argparse.ArgumentParser(description="Commission a Matter over Wi-Fi device using a setup code.")
    parser.add_argument("--code", required=True, help="The temporary 11-digit setup code generated from your iOS Home app.")
    parser.add_argument("--url", default="ws://localhost:5580/ws", help="The WebSocket URL of your running Matter Server.")
    args = parser.parse_args()

    # Validate code format (should be numeric 11 digits, or starting with MT:)
    code = args.code.strip()
    if not (code.isdigit() and len(code) == 11) and not code.startswith("MT:"):
        logger.error("Invalid setup code. Matter setup codes must be exactly 11 digits (e.g. 35325335079) or a QR code string starting with 'MT:'.")
        sys.exit(1)

    logger.info(f"Connecting to Matter WebSocket Server at {args.url}...")
    try:
        async with MatterPlugClient(args.url) as client:
            logger.info("Connected successfully. Discovering and commissioning device over network...")
            node = await client.commission_device(code)
            
            # Print success info
            print("\n" + "=" * 50)
            print(" COMMISSIONING SUCCESSFUL!")
            print("=" * 50)
            node_id = getattr(node, 'node_id', 'Unknown')
            print(f"Node ID     : {node_id}")
            
            # Safely fetch details
            name = getattr(node, 'name', None) or getattr(node, 'product_name', 'Matter Device')
            vendor = getattr(node, 'vendor_id', 'N/A')
            product = getattr(node, 'product_id', 'N/A')
            
            print(f"Device Name : {name}")
            print(f"Vendor ID   : {vendor}")
            print(f"Product ID  : {product}")
            print("=" * 50)
            print(f"\nYou can now control this plug using the control script:")
            print(f"  python3 control.py --node {node_id} --action toggle\n")

    except Exception as e:
        logger.exception(f"Commissioning failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
