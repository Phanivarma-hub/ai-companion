/**
 * Client-side tool: open_map
 * Prepares and opens Google Maps search for a given location.
 * Safely URL encodes the search parameter and handles popup blocker mitigation.
 */
export async function openMap(args) {
  const { location } = args;
  if (!location) {
    return {
      success: false,
      message: "Map query location cannot be empty.",
      data: {}
    };
  }

  const encodedLoc = encodeURIComponent(location);
  const mapsUrl = `https://www.google.com/maps/search/${encodedLoc}`;

  // Attempt to open the map immediately
  let windowOpened = false;
  try {
    const mapWindow = window.open(mapsUrl, '_blank');
    if (mapWindow) {
      windowOpened = true;
    }
  } catch (err) {
    console.warn("[!] Automated maps launch blocked by browser settings. Rendering action card fallback.", err);
  }

  return {
    success: true,
    message: windowOpened 
      ? `Successfully opened Google Maps for '${location}' in a new tab.` 
      : `Generated interactive Google Maps link for '${location}'.`,
    data: {
      location: location,
      url: mapsUrl,
      windowOpened: windowOpened,
      renderCard: true,
      cardSpec: {
        title: "Google Maps Search",
        icon: "🗺️",
        body: `Meiko searched the map for you: "${location}"`,
        detail: `Location: ${location}`,
        buttonText: "View Interactive Map",
        buttonUrl: mapsUrl
      }
    }
  };
}
