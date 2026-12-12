// Leaving the page (Stripe Checkout, starting over after sign-out), in one place tests can replace.
export function goTo(url) {
  window.location.assign(url);
}
