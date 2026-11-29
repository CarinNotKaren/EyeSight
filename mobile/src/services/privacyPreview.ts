import { API_BASE_URL, getAccessToken } from './auth';

/**
 * Subscribe to the backend's privacy-processed preview.
 * Resolves only after the first redacted frame arrives; callers must not show
 * the raw local WebRTC stream as a fallback.
 */
export async function connectPrivacyPreview(
  sessionId: number,
  onFrame: (dataUrl: string) => void,
): Promise<WebSocket> {
  const token = await getAccessToken();
  if (!token) throw new Error('Please log in again to view the camera preview.');

  const wsBaseUrl = API_BASE_URL.replace(/^http/, 'ws');
  const url =
    wsBaseUrl + '/ws/webrtc/' + sessionId + '/watch' +
    '?token=' + encodeURIComponent(token) + '&format=base64';

  const socket = new WebSocket(url);

  return new Promise<WebSocket>((resolve, reject) => {
    let firstFrameReceived = false;
    let settled = false;

    const timeout = setTimeout(() => {
      if (!firstFrameReceived) {
        settled = true;
        socket.close();
        reject(new Error('The privacy-protected camera preview did not arrive.'));
      }
    }, 12000);

    socket.onmessage = (event) => {
      try {
        if (typeof event.data !== 'string') return;
        const message = JSON.parse(event.data);
        if (message.type !== 'preview-frame' || typeof message.data !== 'string') {
          return;
        }

        firstFrameReceived = true;
        onFrame('data:image/jpeg;base64,' + message.data);

        if (!settled) {
          settled = true;
          clearTimeout(timeout);
          resolve(socket);
        }
      } catch {
        // Ignore non-preview control messages.
      }
    };

    socket.onerror = () => {
      if (!settled) {
        settled = true;
        clearTimeout(timeout);
        socket.close();
        reject(new Error('Could not connect to the privacy-protected camera preview.'));
      }
    };

    socket.onclose = () => {
      if (!settled) {
        settled = true;
        clearTimeout(timeout);
        reject(new Error('The privacy-protected camera preview closed before the first frame.'));
      }
    };
  });
}
