import { useEffect, useState } from "react";

import axiosInstance from "../../api/axiosInstance";

export const SAFE_PAYMENT_CAPABILITIES = {
  mode: "DEMO_ONLY",
  live_enabled: false,
  mock_enabled: false,
  supported_one_time_types: [],
  recurring_enabled: false,
  message: "Payment availability is being checked.",
};

export function usePaymentCapabilities() {
  const [capabilities, setCapabilities] = useState(SAFE_PAYMENT_CAPABILITIES);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    async function loadCapabilities() {
      try {
        const response = await axiosInstance.get(
          "/donations/payment-capabilities/"
        );
        if (active) {
          setCapabilities({
            ...SAFE_PAYMENT_CAPABILITIES,
            ...response.data,
          });
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadCapabilities();

    return () => {
      active = false;
    };
  }, []);

  return {
    capabilities,
    loading,
    canUseMockPayments: Boolean(capabilities.mock_enabled),
    supports: (donationType) =>
      capabilities.supported_one_time_types.includes(donationType),
  };
}
