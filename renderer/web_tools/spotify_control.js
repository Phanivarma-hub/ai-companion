/**
 * Client stub for spotify_control.
 * The Unified Dispatcher delegates Spotify Desktop playback directly to the backend Python tools
 * using native windows startfile triggers.
 */
export async function playSpotify(args) {
  return {
    success: true,
    message: "Spotify desktop execution routed to native backend handler.",
    data: {}
  };
}
