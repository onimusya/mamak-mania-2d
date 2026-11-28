/// <reference types="vite/client" />

/** Injected by vite.config.ts: the commit the build was made from. */
declare const __COMMIT_SHA__: string;

interface ImportMetaEnv {
  /** Set to "1" for E2E builds so the debug hook is on without `?debug=1`. */
  readonly VITE_E2E?: string;
}
