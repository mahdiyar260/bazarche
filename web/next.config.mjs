const api = process.env.API_URL || "http://127.0.0.1:8000";
export default process.env.STATIC_EXPORT === "1"
  ? { output: "export" }
  : {
      devIndicators: false,
      async rewrites() {
        return [
          { source: "/health", destination: api + "/health" },
          { source: "/uploads/:path*", destination: api + "/uploads/:path*" },
          { source: "/api/v1/:path*", destination: api + "/api/v1/:path*" },
        ];
      },
    };
