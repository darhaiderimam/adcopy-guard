/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  ...(process.env.DOCKER ? { output: "standalone" } : {}),
};

export default nextConfig;
