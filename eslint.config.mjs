import next from "eslint-config-next/core-web-vitals";
import ts from "eslint-config-next/typescript";
const config = [
  ...next,
  ...ts,
  { settings: { react: { version: "19.2" }, next: { rootDir: "apps/web/" } } },
  { ignores: ["**/.next/**", "**/next-env.d.ts"] },
];
export default config;
