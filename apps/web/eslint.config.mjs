import custom from "eslint-config-custom";
import prettier from "eslint-plugin-prettier";
import globals from "globals";

export default [
  ...custom,
  {
    files: ["src/**/*.{js,jsx,ts,tsx}"],
    languageOptions: { globals: { ...globals.browser, ...globals.node } },
    plugins: { prettier },
    rules: { "prettier/prettier": "error" },
  },
];
