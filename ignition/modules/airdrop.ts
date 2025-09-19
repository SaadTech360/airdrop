import { buildModule } from "@nomicfoundation/hardhat-ignition/modules";

export default buildModule("AirdropModule", (m) => {
  const token = m.contract("Token",["AirToken","ATK"]);
  const drop = m.contract("Airdrop",["0xf867ea1949740f074dbe5d0cdeba26bb2cc618b9329b87c0c7a4f4d6116d1cb0",token]);


  return { drop };
});
