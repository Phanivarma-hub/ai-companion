/**
 * Client stub for google_search.
 * The Unified Dispatcher delegates searches directly to the FastAPI backend proxy
 * to secure Serper API credentials.
 */
export async function googleSearch(args) {
  return {
    success: true,
    message: "Search request routed to secure backend API proxy.",
    data: {}
  };
}
