import asyncio
import logging
import aiohttp
from matter_server.client import MatterClient
from chip.clusters import Objects as Clusters

logger = logging.getLogger(__name__)

class MatterPlugClient:
    """
    A helper client class to connect to a running Home Assistant Matter Server
    and control Matter devices (specifically smart plugs/switches).
    """
    def __init__(self, server_url: str = "ws://localhost:5580/ws"):
        self.server_url = server_url
        self.session = None
        self.client = None
        self.listen_task = None
        self._init_ready = asyncio.Event()

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        self.client = MatterClient(self.server_url, self.session)
        await self.client.connect()
        # Start listening to synchronize the local client nodes cache
        self.listen_task = asyncio.create_task(self.client.start_listening(self._init_ready))
        await self._init_ready.wait()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.listen_task:
            self.listen_task.cancel()
            try:
                await self.listen_task
            except asyncio.CancelledError:
                pass
        if self.client:
            await self.client.disconnect()
        if self.session:
            await self.session.close()

    def get_nodes(self):
        """Retrieve all currently commissioned nodes from cache."""
        return self.client.get_nodes()

    async def commission_device(self, pairing_code: str):
        """
        Commission a device that is already on the local network (network-only commissioning).
        
        :param pairing_code: The 11-digit setup code from the iOS Apple Home app.
        """
        logger.info(f"Commissioning device with setup code: {pairing_code}...")
        # Since the device is already on the Wi-Fi network, network_only=True is required
        node = await self.client.commission_with_code(pairing_code, network_only=True)
        return node

    async def set_power(self, node_id: int, state: bool, endpoint_id: int = 1):
        """
        Turn the smart plug ON (state=True) or OFF (state=False).
        
        :param node_id: The ID of the node to control.
        :param state: True to turn ON, False to turn OFF.
        :param endpoint_id: The endpoint ID containing the OnOff cluster (usually 1).
        """
        command = Clusters.OnOff.Commands.On() if state else Clusters.OnOff.Commands.Off()
        logger.info(f"Sending {'ON' if state else 'OFF'} command to node {node_id}, endpoint {endpoint_id}...")
        await self.client.send_device_command(
            node_id=node_id,
            endpoint_id=endpoint_id,
            command=command
        )

    async def toggle_power(self, node_id: int, endpoint_id: int = 1):
        """
        Toggle the smart plug's power state.
        
        :param node_id: The ID of the node to control.
        :param endpoint_id: The endpoint ID containing the OnOff cluster (usually 1).
        """
        logger.info(f"Sending TOGGLE command to node {node_id}, endpoint {endpoint_id}...")
        await self.client.send_device_command(
            node_id=node_id,
            endpoint_id=endpoint_id,
            command=Clusters.OnOff.Commands.Toggle()
        )

    async def get_power_status(self, node_id: int, endpoint_id: int = 1) -> bool:
        """
        Read the current ON/OFF status of the smart plug.
        
        :param node_id: The ID of the node to check.
        :param endpoint_id: The endpoint ID containing the OnOff cluster (usually 1).
        :return: True if ON, False if OFF.
        """
        attr_path = f"{endpoint_id}/6/0" # Endpoint/OnOff Cluster (6)/OnOff Attribute (0)
        logger.info(f"Reading attribute {attr_path} for node {node_id}...")
        res = await self.client.read_attribute(node_id, attr_path)
        
        # Robust parsing since read_attribute returns either the value directly
        # or a dictionary mapping the path to the value.
        if isinstance(res, dict):
            val = res.get(attr_path)
            if val is None:
                # In some versions it could return a dict keyed by str(attr_path) or list of results
                val = next(iter(res.values())) if res else None
        else:
            val = res

        if val is None:
            raise ValueError(f"Could not read power status for node {node_id} from response: {res}")
            
        return bool(val)
