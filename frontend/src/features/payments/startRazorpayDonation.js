import {
  createRazorpayOrder,
  loadRazorpayScript,
  verifyRazorpayPayment,
} from "./razorpayPaymentApi";

export async function startRazorpayDonation({
  payload,
  donorName = "",
  donorEmail = "",
  donorPhone = "",
  onSuccess,
  onError,
}) {
  try {
    const scriptLoaded = await loadRazorpayScript();

    if (!scriptLoaded) {
      throw new Error("Unable to load Razorpay checkout script.");
    }

    const orderData = await createRazorpayOrder(payload);

    if (orderData.fcra_verification_required) {
      if (onError) {
        onError(
          orderData.message ||
            "Your foreign-source donation is pending FCRA verification.",
        );
      }
      return;
    }

    const options = {
      key: orderData.key_id,
      amount: orderData.order.amount,
      currency: orderData.order.currency,
      name: "Charity Transparency Platform",
      description: "Donation Payment",
      order_id: orderData.order.id,
      prefill: {
        name: donorName,
        email: donorEmail,
        contact: donorPhone,
      },
      notes: {
        donation_id: orderData.donation.id,
        transaction_id: orderData.donation.transaction_id,
      },
      theme: {
        color: "#1d4ed8",
      },
      handler: async function (response) {
        const verifiedData = await verifyRazorpayPayment({
          donation_id: orderData.donation.id,
          razorpay_order_id: response.razorpay_order_id,
          razorpay_payment_id: response.razorpay_payment_id,
          razorpay_signature: response.razorpay_signature,
        });

        if (onSuccess) {
          onSuccess(verifiedData);
        }
      },
      modal: {
        ondismiss: function () {
          if (onError) {
            onError("Payment popup closed.");
          }
        },
      },
    };

    const razorpay = new window.Razorpay(options);
    razorpay.open();
  } catch (error) {
    const message =
      error.response?.data?.message ||
      error.response?.data?.detail ||
      error.message ||
      "Unable to start Razorpay payment.";

    if (onError) {
      onError(message);
    }
  }
}
