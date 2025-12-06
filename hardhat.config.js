import "@nomicfoundation/hardhat-ethers";

export default {
  solidity: {
    version: "0.8.19",
    settings: {
      optimizer: {
        enabled: true,
        runs: 200
      }
    }
  },
  paths: {
    sources: "./blockchain/contracts",
    artifacts: "./artifacts",
    cache: "./cache"
  }
};

