import axiosInstance from "../../api/axiosInstance";

export async function createRazorpayOrder(payload) {
  const response = await axiosInstance.post("/donations/razorpay/order/", payload);
  return response.data;
}

export async function verifyRazorpayPayment(payload) {
  const response = await axiosInstance.post("/donations/razorpay/verify/", payload);
  return response.data;
}

export function loadRazorpayScript() {
  return new Promise((resolve) => {
    const existingScript = document.querySelector(
      'script[src="https://checkout.razorpay.com/v1/checkout.js"]'
    );

    if (existingScript) {
      resolve(true);
      return;
    }

    const script = document.createElement("script");
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.onload = () => resolve(true);
    script.onerror = () => resolve(false);

    document.body.appendChild(script);
  });
}