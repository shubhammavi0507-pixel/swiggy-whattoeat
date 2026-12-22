import path from "node:path";

const config = {
  devIndicators: false,
  ...(process.env.WTE_STANDALONE === "1"
    ? {
        output: "standalone",
        outputFileTracingRoot: path.resolve(import.meta.dirname, "../.."),
      }
    : {}),
};
export default config;
