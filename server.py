"""
Web Dashboard Server for Quantum Cryptocurrency Console
Provides REST API and WebSocket support for the web interface
"""
import asyncio
import json
import os
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
from datetime import datetime
import traceback

from aiohttp import web
import aiohttp_cors

# Import core modules
from ..core import QuantumCryptoConsole, get_logger
from ..quantum import QuantumRNG, QuantumKeyDistribution, QuantumCircuits, QuantumBackend
from ..blockchain import Web3Manager, WalletManager, NetworkType
from ..deployment import NetworkManager


# Logger setup
logger = get_logger("web_server")


@dataclass
class APIResponse:
    """Standard API response structure"""
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    output: Optional[List[str]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        result = {"success": self.success}
        if self.data:
            result.update(self.data)
        if self.error:
            result["error"] = self.error
        if self.output:
            result["output"] = self.output
        return result


class WebDashboard:
    """
    Web dashboard server for Quantum Cryptocurrency Console.
    Provides REST API endpoints and WebSocket connections.
    """
    
    def __init__(
        self,
        console: Optional[QuantumCryptoConsole] = None,
        host: str = "0.0.0.0",
        port: int = 8080
    ):
        self.console = console or QuantumCryptoConsole()
        self.host = host
        self.port = port
        self.app = web.Application()
        self.runner = None
        self.site = None
        
        # Component instances
        self._quantum_rng = None
        self._qkd = None
        self._quantum_circuits = None
        self._web3_manager = None
        self._wallet_manager = None
        self._network_manager = None
        
        # Setup routes
        self._setup_routes()
        self._setup_cors()
    
    @property
    def quantum_rng(self) -> QuantumRNG:
        if self._quantum_rng is None:
            backend = QuantumBackend(self.console.config.quantum.default_backend)
            self._quantum_rng = QuantumRNG(backend=backend)
        return self._quantum_rng
    
    @property
    def qkd(self) -> QuantumKeyDistribution:
        if self._qkd is None:
            self._qkd = QuantumKeyDistribution()
        return self._qkd
    
    @property
    def quantum_circuits(self) -> QuantumCircuits:
        if self._quantum_circuits is None:
            self._quantum_circuits = QuantumCircuits()
        return self._quantum_circuits
    
    @property
    def web3_manager(self) -> Web3Manager:
        if self._web3_manager is None:
            network = NetworkType(self.console.config.deployment.default_network)
            self._web3_manager = Web3Manager(network=network)
        return self._web3_manager
    
    @property
    def wallet_manager(self) -> WalletManager:
        if self._wallet_manager is None:
            self._wallet_manager = WalletManager()
        return self._wallet_manager
    
    @property
    def network_manager(self) -> NetworkManager:
        if self._network_manager is None:
            self._network_manager = NetworkManager(config=self.console.config_manager)
        return self._network_manager
    
    def _setup_cors(self):
        """Setup CORS for cross-origin requests"""
        cors = aiohttp_cors.setup(self.app, defaults={
            "*": aiohttp_cors.ResourceOptions(
                allow_credentials=True,
                expose_headers="*",
                allow_headers="*",
            )
        })
        
        # Apply CORS to all routes
        for route in list(self.app.router.routes()):
            cors.add(route)
    
    def _setup_routes(self):
        """Setup API routes"""
        # Static files
        static_path = Path(__file__).parent / "static"
        self.app.router.add_static("/static", static_path)
        
        # Main page
        self.app.router.add_get("/", self._handle_index)
        self.app.router.add_get("/dashboard", self._handle_index)
        
        # API Routes - Quantum
        self.app.router.add_post("/api/quantum/rng", self._api_quantum_rng)
        self.app.router.add_post("/api/quantum/qkd", self._api_quantum_qkd)
        self.app.router.add_post("/api/quantum/grover", self._api_quantum_grover)
        self.app.router.add_post("/api/quantum/hash", self._api_quantum_hash)
        self.app.router.add_get("/api/quantum/info", self._api_quantum_info)
        
        # API Routes - Blockchain
        self.app.router.add_get("/api/blockchain/info", self._api_blockchain_info)
        self.app.router.add_get("/api/blockchain/balance/{address}", self._api_blockchain_balance)
        self.app.router.add_post("/api/blockchain/deploy", self._api_blockchain_deploy)
        self.app.router.add_post("/api/blockchain/verify", self._api_blockchain_verify)
        
        # API Routes - Wallet
        self.app.router.add_post("/api/wallet/create", self._api_wallet_create)
        self.app.router.add_post("/api/wallet/import", self._api_wallet_import)
        self.app.router.add_get("/api/wallet/info", self._api_wallet_info)
        
        # API Routes - Console
        self.app.router.add_post("/api/console/execute", self._api_console_execute)
        
        # API Routes - Testing
        self.app.router.add_post("/api/test/run", self._api_test_run)
        self.app.router.add_post("/api/test/security", self._api_test_security)
        
        # API Routes - Deployment
        self.app.router.add_get("/api/deploy/status", self._api_deploy_status)
        self.app.router.add_get("/api/network/list", self._api_network_list)
        self.app.router.add_post("/api/network/switch", self._api_network_switch)
    
    # ============ Page Handlers ============
    
    async def _handle_index(self, request: web.Request) -> web.Response:
        """Serve the main dashboard page"""
        template_path = Path(__file__).parent / "templates" / "dashboard.html"
        
        if template_path.exists():
            return web.Response(
                text=template_path.read_text(),
                content_type="text/html"
            )
        else:
            return web.Response(
                text="<h1>Dashboard template not found</h1>",
                content_type="text/html",
                status=404
            )
    
    # ============ Quantum API Handlers ============
    
    async def _api_quantum_rng(self, request: web.Request) -> web.Response:
        """Generate quantum random numbers"""
        try:
            data = await request.json()
            bits = data.get("bits", 256)
            
            random_bytes = self.quantum_rng.generate(bits // 8)
            
            logger.info(f"Generated {bits} random bits via web API")
            
            return web.json_response(APIResponse(
                success=True,
                data={
                    "random_hex": random_bytes.hex(),
                    "bits": bits,
                    "bytes": len(random_bytes)
                }
            ).to_dict())
            
        except Exception as e:
            logger.error(f"Quantum RNG error: {e}")
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    async def _api_quantum_qkd(self, request: web.Request) -> web.Response:
        """Simulate quantum key distribution"""
        try:
            data = await request.json()
            protocol = data.get("protocol", "bb84").lower()
            key_length = data.get("key_length", 256)
            
            if protocol == "bb84":
                result = self.qkd.simulate_bb84(key_length)
            elif protocol == "e91":
                result = self.qkd.simulate_e91(key_length)
            else:
                return web.json_response(
                    APIResponse(success=False, error=f"Unknown protocol: {protocol}").to_dict(),
                    status=400
                )
            
            logger.info(f"QKD simulation: {protocol} - {key_length} bits")
            
            return web.json_response(APIResponse(
                success=True,
                data={
                    "protocol": protocol,
                    "key": result["key"].hex() if result["key"] else None,
                    "key_length": result["key_length"],
                    "qber": result["qber"],
                    "secure": result["secure"]
                }
            ).to_dict())
            
        except Exception as e:
            logger.error(f"QKD error: {e}")
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    async def _api_quantum_grover(self, request: web.Request) -> web.Response:
        """Create Grover's search circuit"""
        try:
            data = await request.json()
            qubits = data.get("qubits", 4)
            
            circuit = self.quantum_circuits.create_grovers_search(qubits)
            
            logger.info(f"Created Grover circuit with {qubits} qubits")
            
            return web.json_response(APIResponse(
                success=True,
                data={
                    "qubits": qubits,
                    "depth": circuit.depth(),
                    "gates": sum(circuit.count_ops().values()),
                    "operations": circuit.count_ops()
                }
            ).to_dict())
            
        except Exception as e:
            logger.error(f"Grover circuit error: {e}")
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    async def _api_quantum_hash(self, request: web.Request) -> web.Response:
        """Create quantum hash circuit"""
        try:
            data = await request.json()
            qubits = data.get("qubits", 8)
            
            circuit = self.quantum_circuits.create_quantum_hash(qubits)
            
            # Simulate hash output
            random_bytes = self.quantum_rng.generate(qubits)
            
            logger.info(f"Created quantum hash circuit with {qubits} qubits")
            
            return web.json_response(APIResponse(
                success=True,
                data={
                    "hash": random_bytes.hex(),
                    "qubits": qubits,
                    "depth": circuit.depth(),
                    "gates": sum(circuit.count_ops().values())
                }
            ).to_dict())
            
        except Exception as e:
            logger.error(f"Quantum hash error: {e}")
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    async def _api_quantum_info(self, request: web.Request) -> web.Response:
        """Get quantum backend info"""
        try:
            info = {
                "backend": self.console.config.quantum.default_backend,
                "max_qubits": self.console.config.quantum.max_qubits,
                "shots": self.console.config.quantum.shots
            }
            
            return web.json_response(APIResponse(
                success=True,
                data=info
            ).to_dict())
            
        except Exception as e:
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    # ============ Blockchain API Handlers ============
    
    async def _api_blockchain_info(self, request: web.Request) -> web.Response:
        """Get blockchain network info"""
        try:
            network = request.query.get("network", "ethereum")
            
            # Switch network if needed
            if network != self.console.config.deployment.default_network:
                self._web3_manager = None
                self.console.config.deployment.default_network = network
            
            w3 = self.web3_manager.w3
            
            info = {
                "network": network,
                "connected": w3.is_connected(),
                "chain_id": w3.eth.chain_id,
                "block_number": w3.eth.block_number,
                "gas_price": w3.eth.gas_price
            }
            
            return web.json_response(APIResponse(
                success=True,
                data=info
            ).to_dict())
            
        except Exception as e:
            logger.error(f"Blockchain info error: {e}")
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    async def _api_blockchain_balance(self, request: web.Request) -> web.Response:
        """Get address balance"""
        try:
            address = request.match_info["address"]
            balance = self.web3_manager.get_balance(address)
            w3 = self.web3_manager.w3
            
            return web.json_response(APIResponse(
                success=True,
                data={
                    "address": address,
                    "balance_wei": balance,
                    "balance_ether": float(w3.from_wei(balance, 'ether'))
                }
            ).to_dict())
            
        except Exception as e:
            logger.error(f"Balance check error: {e}")
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    async def _api_blockchain_deploy(self, request: web.Request) -> web.Response:
        """Deploy a contract"""
        try:
            data = await request.json()
            contract_name = data.get("contract_name")
            args = data.get("args", [])
            network = data.get("network", "ethereum")
            
            if not contract_name:
                return web.json_response(
                    APIResponse(success=False, error="Contract name required").to_dict(),
                    status=400
                )
            
            # Deploy using the deployer
            result = await self.console.deployer.deploy(
                contract_name,
                network=network,
                constructor_args=args
            )
            
            logger.log_deployment(contract_name, result["address"], network)
            
            return web.json_response(APIResponse(
                success=True,
                data={
                    "address": result["address"],
                    "tx_hash": result["tx_hash"],
                    "gas_used": result.get("gas_used", 0)
                }
            ).to_dict())
            
        except Exception as e:
            logger.error(f"Deploy error: {e}")
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    async def _api_blockchain_verify(self, request: web.Request) -> web.Response:
        """Verify a deployed contract"""
        try:
            data = await request.json()
            address = data.get("address")
            network = data.get("network", "ethereum")
            
            if not address:
                return web.json_response(
                    APIResponse(success=False, error="Address required").to_dict(),
                    status=400
                )
            
            result = await self.console.verifier.verify(address, network=network)
            
            return web.json_response(APIResponse(
                success=True,
                data={
                    "verified": result["success"],
                    "url": result.get("url", "")
                }
            ).to_dict())
            
        except Exception as e:
            logger.error(f"Verify error: {e}")
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    # ============ Wallet API Handlers ============
    
    async def _api_wallet_create(self, request: web.Request) -> web.Response:
        """Create a new wallet"""
        try:
            wallet = self.wallet_manager.create_wallet()
            
            logger.info(f"Created wallet: {wallet.address}")
            
            return web.json_response(APIResponse(
                success=True,
                data={
                    "wallet": {
                        "address": wallet.address,
                        "private_key": f"0x{wallet.key.hex()}"
                    }
                }
            ).to_dict())
            
        except Exception as e:
            logger.error(f"Wallet create error: {e}")
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    async def _api_wallet_import(self, request: web.Request) -> web.Response:
        """Import an existing wallet"""
        try:
            data = await request.json()
            private_key = data.get("private_key")
            
            if not private_key:
                return web.json_response(
                    APIResponse(success=False, error="Private key required").to_dict(),
                    status=400
                )
            
            if not private_key.startswith("0x"):
                private_key = "0x" + private_key
            
            wallet = self.wallet_manager.import_wallet(private_key)
            
            logger.info(f"Imported wallet: {wallet.address}")
            
            return web.json_response(APIResponse(
                success=True,
                data={
                    "wallet": {
                        "address": wallet.address
                    }
                }
            ).to_dict())
            
        except Exception as e:
            logger.error(f"Wallet import error: {e}")
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    async def _api_wallet_info(self, request: web.Request) -> web.Response:
        """Get wallet info"""
        try:
            default_wallet = self.wallet_manager.default_wallet
            
            if default_wallet:
                balance = self.web3_manager.get_balance(default_wallet.address)
                w3 = self.web3_manager.w3
                
                return web.json_response(APIResponse(
                    success=True,
                    data={
                        "address": default_wallet.address,
                        "balance_wei": balance,
                        "balance_ether": float(w3.from_wei(balance, 'ether'))
                    }
                ).to_dict())
            else:
                return web.json_response(APIResponse(
                    success=True,
                    data={"address": None, "balance": 0}
                ).to_dict())
            
        except Exception as e:
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    # ============ Console API Handlers ============
    
    async def _api_console_execute(self, request: web.Request) -> web.Response:
        """Execute a console command"""
        try:
            data = await request.json()
            command = data.get("command", "")
            
            # Capture output
            output_lines = []
            
            def capture_output(msg, level="INFO"):
                output_lines.append(msg)
            
            self.console.add_output_callback(capture_output)
            self.console.execute(command)
            self.console.output_callbacks.remove(capture_output)
            
            return web.json_response(APIResponse(
                success=True,
                output=output_lines
            ).to_dict())
            
        except Exception as e:
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    # ============ Testing API Handlers ============
    
    async def _api_test_run(self, request: web.Request) -> web.Response:
        """Run tests"""
        try:
            data = await request.json()
            path = data.get("path", "tests/")
            
            results = await self.console.test_framework.run_tests(path)
            
            return web.json_response(APIResponse(
                success=True,
                data=results
            ).to_dict())
            
        except Exception as e:
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    async def _api_test_security(self, request: web.Request) -> web.Response:
        """Run security analysis"""
        try:
            data = await request.json()
            path = data.get("path")
            
            if not path:
                return web.json_response(
                    APIResponse(success=False, error="Path required").to_dict(),
                    status=400
                )
            
            result = self.console.security_analyzer.analyze(path)
            
            return web.json_response(APIResponse(
                success=True,
                data=result
            ).to_dict())
            
        except Exception as e:
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    # ============ Deployment API Handlers ============
    
    async def _api_deploy_status(self, request: web.Request) -> web.Response:
        """Get deployment status"""
        try:
            status = self.console.deployer.get_deployment_status()
            
            return web.json_response(APIResponse(
                success=True,
                data=status
            ).to_dict())
            
        except Exception as e:
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    async def _api_network_list(self, request: web.Request) -> web.Response:
        """List available networks"""
        try:
            networks = self.network_manager.list_networks()
            
            return web.json_response(APIResponse(
                success=True,
                data={"networks": networks}
            ).to_dict())
            
        except Exception as e:
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    async def _api_network_switch(self, request: web.Request) -> web.Response:
        """Switch network"""
        try:
            data = await request.json()
            network = data.get("network")
            
            if not network:
                return web.json_response(
                    APIResponse(success=False, error="Network required").to_dict(),
                    status=400
                )
            
            self.network_manager.switch_network(network)
            self._web3_manager = None
            
            return web.json_response(APIResponse(
                success=True,
                data={"network": network}
            ).to_dict())
            
        except Exception as e:
            return web.json_response(
                APIResponse(success=False, error=str(e)).to_dict(),
                status=500
            )
    
    # ============ Server Control ============
    
    async def start(self):
        """Start the web server"""
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()
        self.site = web.TCPSite(self.runner, self.host, self.port)
        await self.site.start()
        
        logger.info(f"Web dashboard started at http://{self.host}:{self.port}")
        print(f"\n🚀 Web Dashboard running at http://{self.host}:{self.port}")
        print("Press Ctrl+C to stop\n")
    
    async def stop(self):
        """Stop the web server"""
        if self.runner:
            await self.runner.cleanup()
        logger.info("Web dashboard stopped")


def run_server(host: str = "0.0.0.0", port: int = 8080):
    """Run the web server"""
    dashboard = WebDashboard(host=host, port=port)
    
    async def main():
        await dashboard.start()
        
        # Keep running
        try:
            while True:
                await asyncio.sleep(3600)
        except asyncio.CancelledError:
            pass
        finally:
            await dashboard.stop()
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nShutting down...")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Quantum Crypto Console Web Dashboard")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8080, help="Port to bind to")
    
    args = parser.parse_args()
    run_server(host=args.host, port=args.port)