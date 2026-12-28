export const QUOTE_CONFIRMATION_PATH = "/cotizacion-enviada/";
const KEY = "morgillo:quote-confirmation";

/** A short-lived receipt for this tab, with no customer or equipment data. */
export function prepareQuoteConfirmation(): boolean {
  try {
    sessionStorage.setItem(KEY, JSON.stringify({ confirmedAt: Date.now() }));
    return true;
  } catch {
    // The existing success dialog remains available when storage is blocked.
    return false;
  }
}
