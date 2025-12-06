import hre from "hardhat";

async function main() {
  console.log("Deploying LibraryLending contract...");
  
  // Get the contract factory
  const LibraryLending = await hre.ethers.getContractFactory("LibraryLending");
  
  // Deploy with constructor parameters
  const libraryLending = await LibraryLending.deploy(
    14,    // maxBorrowDays
    2,     // maxRenewals
    hre.ethers.parseEther("0.001"), // finePerDay (0.001 ETH)
    5      // maxBooksPerUser
  );
  
  await libraryLending.waitForDeployment();
  
  const address = await libraryLending.getAddress();
  
  console.log("=".repeat(60));
  console.log("Contract deployed successfully!");
  console.log("=".repeat(60));
  console.log("Contract Address:", address);
  console.log("=".repeat(60));
  console.log("\nUpdate your .env file with:");
  console.log(`CONTRACT_ADDRESS=${address}`);
  console.log("=".repeat(60));
}

main()
  .then(() => process.exit(0))
  .catch((error) => {
    console.error(error);
    process.exit(1);
  });

