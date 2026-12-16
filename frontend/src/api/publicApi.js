import axiosInstance from "./axiosInstance";
import { API_V1 } from "./apiContract";

export async function getPublicHelpRequests() {
  const response = await axiosInstance.get("/help-requests/public/");
  return response.data;
}

export async function getPublicCharities() {
  const response = await axiosInstance.get("/charities/");
  return response.data;
}

export async function getPublicLedger() {
  const response = await axiosInstance.get(API_V1.routes.publicLedger);
  return response.data;
}
