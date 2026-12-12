const js = require("@eslint/js");
const prettier = require("eslint-config-prettier/flat");
const { default: turbo } = require("eslint-config-turbo/flat");
const tseslint = require("typescript-eslint");

module.exports = [
  js.configs.recommended,
  ...tseslint.configs.recommended,
  ...turbo,
  prettier,
];
