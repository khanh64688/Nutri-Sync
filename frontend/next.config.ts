import type { NextConfig } from "next";

const backendOrigin = new URL(process.env.BACKEND_ORIGIN ?? "http://127.0.0.1:8000");
const proxyTimeout = Number(process.env.BACKEND_PROXY_TIMEOUT_MS ?? "120000");

if (
  !["http:", "https:"].includes(backendOrigin.protocol) ||
  backendOrigin.username || backendOrigin.password ||
  backendOrigin.pathname !== "/" || backendOrigin.search || backendOrigin.hash
) {
  throw new Error("BACKEND_ORIGIN must be an HTTP(S) origin without a path or credentials.");
}

if (!Number.isSafeInteger(proxyTimeout) || proxyTimeout <= 0 || proxyTimeout > 2_147_483_647) {
  throw new Error("BACKEND_PROXY_TIMEOUT_MS must be a positive integer within the timer range.");
}

const nextConfig: NextConfig = {
  output: process.env.NEXT_STANDALONE === "1" ? "standalone" : undefined,
  // Keep shared agent guidance in the repository root AGENTS.md.
  agentRules: false,
  experimental: {
    agentUpgrade: false,
    // The backend accepts a 15 MB image plus multipart framing.
    proxyClientMaxBodySize: 16 * 1024 * 1024,
    proxyTimeout,
  },
  async rewrites() {
    return [
      {
        source: "/api/v1/:path*",
        destination: `${backendOrigin.origin}/api/v1/:path*`,
      },
    ];
  },
};

export default nextConfig;
