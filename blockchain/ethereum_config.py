"""
Ethereum configuration and utilities
"""
import os
from typing import Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()


class EthereumConfig:
    """Ethereum blockchain configuration"""
    
    # Network RPC URLs
    NETWORKS = {
        'local': 'http://localhost:8545',
        'hardhat': 'http://localhost:8545',
        'sepolia': 'https://sepolia.infura.io/v3/YOUR_PROJECT_ID',
        'goerli': 'https://goerli.infura.io/v3/YOUR_PROJECT_ID',
        'mainnet': 'https://mainnet.infura.io/v3/YOUR_PROJECT_ID'
    }
    
    @staticmethod
    def get_rpc_url(network: Optional[str] = None) -> str:
        """
        Get RPC URL for specified network
        
        Args:
            network: Network name (local, sepolia, mainnet, etc.)
            
        Returns:
            RPC URL string
        """
        if network is None:
            network = os.getenv('ETHEREUM_NETWORK', 'local')
        
        # Check environment variable first
        env_url = os.getenv('ETHEREUM_RPC_URL')
        if env_url:
            return env_url
        
        # Fall back to network mapping
        return EthereumConfig.NETWORKS.get(network, EthereumConfig.NETWORKS['local'])
    
    @staticmethod
    def get_private_key() -> Optional[str]:
        """Get private key from environment"""
        return os.getenv('ETHEREUM_PRIVATE_KEY')
    
    @staticmethod
    def get_contract_address() -> Optional[str]:
        """Get contract address from environment"""
        return os.getenv('CONTRACT_ADDRESS')
    
    @staticmethod
    def is_configured() -> bool:
        """Check if Ethereum is configured"""
        rpc_url = EthereumConfig.get_rpc_url()
        return rpc_url is not None and rpc_url != ''
    
    @staticmethod
    def get_config() -> Dict[str, Any]:
        """Get complete Ethereum configuration"""
        return {
            'rpc_url': EthereumConfig.get_rpc_url(),
            'private_key': EthereumConfig.get_private_key(),
            'contract_address': EthereumConfig.get_contract_address(),
            'network': os.getenv('ETHEREUM_NETWORK', 'local'),
            'is_configured': EthereumConfig.is_configured()
        }


