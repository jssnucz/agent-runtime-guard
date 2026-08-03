import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Docker 部署：输出 standalone 自包含产物（见 Dockerfile runner 阶段）
  output: "standalone",
};

export default nextConfig;
