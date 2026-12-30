import { defineConfig, globalIgnores } from 'eslint/config';
import nextVitals from 'eslint-config-next/core-web-vitals';
import nextTs from 'eslint-config-next/typescript';
import prettier from 'eslint-config-prettier/flat';
import testingLibrary from 'eslint-plugin-testing-library';
import playwright from 'eslint-plugin-playwright';

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  prettier,
  {
    rules: {
      // Brand marks and the 3D fallback cutout are tiny static WebPs; next/image
      // is still used everywhere else.
      '@next/next/no-img-element': 'off',
    },
  },
  {
    // Route files stay thin composition wrappers; feature UI lives in
    // colocated _components folders.
    files: ['src/app/**/page.tsx'],
    rules: {
      'max-lines': [
        'error',
        { max: 200, skipBlankLines: false, skipComments: false },
      ],
    },
  },
  {
    files: ['src/app/(dashboard)/**/*.tsx', 'src/app/overlay/**/*.tsx'],
    rules: {
      'max-lines': [
        'error',
        { max: 200, skipBlankLines: false, skipComments: false },
      ],
    },
  },
  {
    files: [
      'src/app/(dashboard)/**/*.test.tsx',
      'src/app/overlay/**/*.test.tsx',
    ],
    rules: { 'max-lines': 'off' },
  },
  {
    files: ['src/**/*.test.{ts,tsx}'],
    ...testingLibrary.configs['flat/react'],
    rules: {
      ...testingLibrary.configs['flat/react'].rules,
      'testing-library/no-debugging-utils': 'error',
      'testing-library/render-result-naming-convention': 'off',
      'testing-library/no-test-id-queries': 'error',
      'testing-library/no-container': 'warn',
      'testing-library/no-node-access': 'warn',
      'testing-library/no-unnecessary-act': 'warn',
      'testing-library/prefer-user-event': 'warn',
    },
  },
  {
    files: ['e2e/**/*.spec.ts'],
    ...playwright.configs['flat/recommended'],
    rules: {
      ...playwright.configs['flat/recommended'].rules,
      'no-restricted-syntax': [
        'error',
        {
          selector: "Property[key.name='waitUntil'][value.value='networkidle']",
          message:
            'Avoid waitUntil networkidle; wait for a specific UI state or response instead.',
        },
        {
          selector: "CallExpression[callee.property.name='waitForTimeout']",
          message:
            'Avoid waitForTimeout; use Playwright web-first assertions instead.',
        },
      ],
    },
  },
  globalIgnores([
    '.next/**',
    'out/**',
    'build/**',
    'coverage/**',
    'next-env.d.ts',
  ]),
]);

export default eslintConfig;
