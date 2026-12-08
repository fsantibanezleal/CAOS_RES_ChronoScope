# Web runtime and dependency validation

The application uses exact direct dependency versions and the committed npm lockfile. Run `npm ci` from `frontend` to reproduce them. The supported Node ranges are `^22.22.0`, `^24.15.0` and `>=26.0.0`, reflecting the installed router's actual minimum. The December 2026 dependency update was built and unit-tested with Node 22.22.3, matching the CI major version; this does not assert coverage of every supported Node patch.

The current runtime includes React 19.3.1, React Router 8.5.3, ONNX Runtime Web 1.31.1, Lucide 1.88.0 and Zustand 5.1.0. Vite 8.4.1 and Vitest 5.1.2 provide build and unit-test tooling. These are browser implementation versions, not the versions used to produce archived offline studies.

Two newer major releases are deliberately incompatible with the declared toolchain. OpenAPI TypeScript 7.13.0 requires TypeScript 5, so TypeScript remains 5.9.3 without forced peer resolution. jsdom 31.0.1 requires Node 22.22.2 or 24.15.0 on those major lines; jsdom remains 29.1.1 to retain support for Node 22.22.0 and 22.22.1. Node type definitions stay on the Node 22 line used by CI. These are compatibility decisions, not claims that every registry package is at its latest major.

Contract generation uses the shared template's byte-bound Redocly adaptation with minimatch 11.0.10. The original and adapted vendor hashes remain fixed; modified source, linked writable dependencies and the superseded dependency are refused. `npm audit` reports no known vulnerabilities for this resolved application tree at the update check. That result is time-dependent and is not a general security guarantee.

Run `npm test`, `npm run build`, and the complete `npm run gate` before release. Unit tests for the asynchronous model hook use mocks, so their success does not establish real browser inference. Release validation must separately execute the production WASM model, compare numerical outputs against the retained reference, check asset hashes and inspect the rendered application in both languages and themes. Shared-shell publication and template adoption remain separate release gates.

Primary package metadata: [TypeScript](https://registry.npmjs.org/typescript/7.0.2), [OpenAPI TypeScript](https://registry.npmjs.org/openapi-typescript/7.13.0), [jsdom](https://registry.npmjs.org/jsdom/31.0.1), [ONNX Runtime Web](https://registry.npmjs.org/onnxruntime-web/1.31.1), and [minimatch](https://registry.npmjs.org/minimatch/11.0.10).
