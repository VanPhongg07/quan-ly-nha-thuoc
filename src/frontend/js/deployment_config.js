(function () {
  const isLocalHost = ["localhost", "127.0.0.1"].includes(window.location.hostname);
  window.QLNT_API_BASE_URL = isLocalHost ? "" : `${window.location.origin}/api`;
})();
