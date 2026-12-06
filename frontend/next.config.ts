import type { NextConfig } from "next";

const hostedDemo = process.env.NEXT_PUBLIC_STATIC_DEMO === "1";
const nextConfig: NextConfig = {
  /* config options here */
  ...(hostedDemo ? { output: "export" } : { cacheComponents: true, partialPrefetching: true }),
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
