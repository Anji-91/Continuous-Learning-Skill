const apiBase = import.meta.env.VITE_COS_API_BASE_URL ?? 'http://localhost:8080';
const wsBase =
  import.meta.env.VITE_COS_WS_URL ??
  apiBase.replace(/^http/i, 'ws').replace(/\/$/, '') + '/ws/v1/stream/session-1';

export const cosConfig = {
  apiBase: apiBase.replace(/\/$/, ''),
  wsUrl: wsBase,
};
