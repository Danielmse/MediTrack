import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Pin the workspace root; otherwise Next infers it from a stray parent lockfile.
  turbopack: { root: import.meta.dirname },
};

export default nextConfig;
