import argparse
import asyncio
import sys
import logging
from client import MatterPlugClient

# Set up simple logging (configurable)
logging.basicConfig(
    level=logging.WARNING, # Keep it quiet by default, unless error or verbose
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("control")

async def main():
    parser = argparse.ArgumentParser(description="Control a Matter smart plug/switch device.")
    parser.add_argument("--node", type=int, help="The Node ID of the device to control.")
    parser.add_argument("--action", choices=["on", "off", "toggle", "status", "list", "dump"], required=True,
                        help="Action to perform. 'list' lists all paired devices, 'dump' dumps all attributes of a device.")
    parser.add_argument("--endpoint", type=int, default=1, help="The endpoint ID to control (usually 1).")
    parser.add_argument("--url", default="ws://localhost:5580/ws", help="The WebSocket URL of your running Matter Server.")
    parser.add_argument("--verbose", action="store_true", help="Print verbose debug logs.")
    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.INFO)

    if args.action != "list" and args.node is None:
        parser.error("--node is required for action: " + args.action)

    try:
        async with MatterPlugClient(args.url) as client:
            if args.action == "list":
                nodes = client.get_nodes()
                print("\n" + "=" * 60)
                print(f" Paired Matter Nodes (Count: {len(nodes)})")
                print("=" * 60)
                for node in nodes:
                    node_id = getattr(node, 'node_id', 'Unknown')
                    name = getattr(node, 'name', None) or getattr(node, 'product_name', 'Matter Device')
                    vendor = getattr(node, 'vendor_id', 'N/A')
                    product = getattr(node, 'product_id', 'N/A')
                    online = getattr(node, 'available', 'N/A')
                    
                    print(f"Node ID     : {node_id}")
                    print(f"Device Name : {name}")
                    print(f"Vendor ID   : {vendor}")
                    print(f"Product ID  : {product}")
                    print(f"Online      : {online}")
                    print("-" * 60)
                sys.exit(0)

            # Node-specific commands
            node_id = args.node
            endpoint_id = args.endpoint

            if args.action == "on":
                await client.set_power(node_id, True, endpoint_id)
                print(f"Node {node_id} turned ON successfully.")
            elif args.action == "off":
                await client.set_power(node_id, False, endpoint_id)
                print(f"Node {node_id} turned OFF successfully.")
            elif args.action == "toggle":
                await client.toggle_power(node_id, endpoint_id)
                print(f"Node {node_id} toggled successfully.")
            elif args.action == "status":
                status = await client.get_power_status(node_id, endpoint_id)
                status_str = "ON" if status else "OFF"
                print(f"Node {node_id} is currently {status_str}.")
                
                # Fetch target node for real-time power metrics
                nodes = client.get_nodes()
                target_node = next((n for n in nodes if n.node_id == node_id), None)
                if target_node and hasattr(target_node, 'node_data'):
                    attrs = getattr(target_node.node_data, "attributes", {})
                    # Endpoint 1, Cluster 144 (Electrical Power Measurement)
                    # Attribute 4: RMS Voltage (in millivolts)
                    # Attribute 5: RMS Current (in milliamperes)
                    # Attribute 8: Active Power (in milliwatts)
                    voltage_raw = attrs.get(f"{endpoint_id}/144/4")
                    current_raw = attrs.get(f"{endpoint_id}/144/5")
                    power_raw = attrs.get(f"{endpoint_id}/144/8")
                    
                    if voltage_raw is not None or current_raw is not None or power_raw is not None:
                        print("\nReal-time Electrical Metrics:")
                        print("-" * 35)
                        if voltage_raw is not None:
                            val = getattr(voltage_raw, 'value', voltage_raw)
                            print(f"Voltage      : {val / 1000.0:.1f} V")
                        if current_raw is not None:
                            val = getattr(current_raw, 'value', current_raw)
                            print(f"Current      : {val / 1000.0:.3f} A ({val} mA)")
                        if power_raw is not None:
                            val = getattr(power_raw, 'value', power_raw)
                            print(f"Active Power : {val / 1000.0:.2f} W")
                        print("-" * 35)
                        
            elif args.action == "dump":
                nodes = client.get_nodes()
                target_node = next((n for n in nodes if n.node_id == node_id), None)
                if target_node is None:
                    print(f"Error: Node {node_id} not found in paired nodes.")
                    sys.exit(1)
                
                print("\n" + "=" * 60)
                print(f" Raw Attributes Dump for Node {node_id}")
                print("=" * 60)
                node_data = getattr(target_node, "node_data", None)
                attrs = getattr(node_data, "attributes", {}) if node_data else {}
                if not attrs:
                    print("No cached attributes found on this node.")
                else:
                    for path, attr_val in sorted(attrs.items()):
                        val = getattr(attr_val, 'value', attr_val)
                        print(f"Path: {path:<15} | Value: {val}")
                print("=" * 60)

    except Exception as e:
        logger.error(f"Error performing action '{args.action}' on node {args.node}: {e}", exc_info=args.verbose)
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
