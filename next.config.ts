import type { NextConfig } from "next";
const nextConfig: NextConfig = {
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
  env: { NEXT_PUBLIC_STATIC_EXPORT: process.env.MORGILLO_STATIC_EXPORT === "1" ? "true" : "false" },
};
export default nextConfig;
