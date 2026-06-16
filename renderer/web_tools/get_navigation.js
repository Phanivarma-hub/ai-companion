/**
 * Client-side tool: get_navigation
 * Prepares and opens Google Maps directions to a target destination.
 * Safely URL encodes parameters and handles popup blocker mitigation.
 */
export async function getNavigation(args) {
  const { destination } = args;
  if (!destination) {
    return {
      success: false,
      message: "Navigation destination cannot be empty.",
      data: {}
    };
  }

  const encodedDest = encodeURIComponent(destination);
  const navUrl = `https://www.google.com/maps/dir/?api=1&destination=${encodedDest}`;

  // Attempt to open the navigation immediately
  let windowOpened = false;
  try {
    const navWindow = window.open(navUrl, '_blank');
    if (navWindow) {
      windowOpened = true;
    }
  } catch (err) {
    console.warn("[!] Automated directions launch blocked by browser settings. Rendering action card fallback.", err);
  }

  return {
    success: true,
    message: windowOpened 
      ? `Successfully opened Google Maps directions to '${destination}' in a new tab.` 
      : `Generated directions to '${destination}'.`,
    data: {
      destination: destination,
      url: navUrl,
      windowOpened: windowOpened,
      renderCard: true,
      cardSpec: {
        title: "Navigation & Directions",
        icon: "🧭",
        body: `Meiko mapped out directions to: "${destination}"`,
        detail: `Destination: ${destination}`,
        buttonText: "Open Directions",
        buttonUrl: navUrl
      }
    }
  };
}
