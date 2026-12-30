const api = process.env.API_URL || "http://127.0.0.1:8000";
export default {
  devIndicators: false,
  async rewrites() {
    return [
      { source: "/backend/health", destination: api + "/health" },
      { source: "/backend/:path*", destination: api + "/api/v1/:path*" },
    ];
  },
};
