export interface RazorpayOrder {
  key_id: string;
  order_id: string;
  amount: number;
  currency: string;
  purpose: string;
  credits: number;
}

export interface RazorpayCheckoutResult {
  razorpay_order_id: string;
  razorpay_payment_id: string;
  razorpay_signature: string;
}

interface RazorpayOptions {
  key: string;
  amount: number;
  currency: string;
  name: string;
  image?: string;
  description: string;
  order_id: string;
  theme?: { color: string };
  prefill?: { name?: string; email?: string };
  handler: (result: RazorpayCheckoutResult) => void | Promise<void>;
  onPaymentFailed?: (error: any) => void;
  modal?: { ondismiss?: () => void };
}

interface RazorpayInstance {
  open: () => void;
  on: (event: string, handler: (response: any) => void) => void;
}

declare global {
  interface Window {
    Razorpay?: new (options: RazorpayOptions) => RazorpayInstance;
  }
}

export async function loadRazorpayCheckout(): Promise<boolean> {
  if (typeof window === "undefined") return false;
  if (window.Razorpay) return true;

  const existingScript = document.querySelector<HTMLScriptElement>(
    'script[src="https://checkout.razorpay.com/v1/checkout.js"]'
  );
  if (existingScript) {
    return new Promise((resolve) => {
      existingScript.addEventListener("load", () => resolve(Boolean(window.Razorpay)), { once: true });
      existingScript.addEventListener("error", () => resolve(false), { once: true });
    });
  }

  return new Promise((resolve) => {
    const script = document.createElement("script");
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.async = true;
    script.onload = () => resolve(Boolean(window.Razorpay));
    script.onerror = () => resolve(false);
    document.body.appendChild(script);
  });
}

export function openRazorpayCheckout(options: RazorpayOptions): void {
  if (!window.Razorpay) throw new Error("Razorpay Checkout could not be loaded.");
  const { onPaymentFailed, ...checkoutOptions } = options;
  const checkout = new window.Razorpay(checkoutOptions);
  checkout.on("payment.failed", (event) => {
    console.warn("Razorpay payment failed:", event?.error?.code || "unknown");
    onPaymentFailed?.(event?.error);
  });
  checkout.open();
}
