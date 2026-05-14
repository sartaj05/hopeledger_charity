import axiosInstance from "./axiosInstance";

export async function getPublicHelpRequests() {
  const response = await axiosInstance.get("/help-requests/public/");
  return response.data;
}

export async function getPublicCharities() {
  const response = await axiosInstance.get("/charities/");
  return response.data;
}

export async function getPublicLedger() {
  const response = await axiosInstance.get("/donations/ledger/");
  return response.data;
}