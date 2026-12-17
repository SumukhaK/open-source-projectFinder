import { createRequire } from 'node:module';
import { dirname, resolve } from 'node:path';

// package.json overrides @expo/fingerprint's minimatch to 11.x, the first major
// without GHSA-g3hv-75wg-m249 / GHSA-c859-jr93-m5j4, while Expo 57 still
// declares minimatch ^10. Remove the override and this test once Expo's own
// fingerprint depends on a patched minimatch.
const expoRequire = createRequire(require.resolve('expo/package.json'));
const fingerprintPath = expoRequire.resolve('@expo/fingerprint/package.json');
const fingerprintRequire = createRequire(fingerprintPath);
const { version } = fingerprintRequire('minimatch/package.json') as { version: string };
const { isIgnoredPath } = fingerprintRequire(
  resolve(dirname(fingerprintPath), 'build/utils/Path.js')
) as { isIgnoredPath: (filePath: string, ignorePaths: string[]) => boolean };

describe('@expo/fingerprint minimatch override', () => {
  it('resolves a minimatch release outside both advisories', () => {
    const [major, minor, patch] = version.split('.').map(Number);
    expect(major).toBe(11);
    expect(minor > 0 || patch >= 8).toBe(true);
  });

  it('still matches the ignore patterns fingerprint uses', () => {
    const ignore = ['android/build/**/*', '**/node_modules/**/*'];
    expect(isIgnoredPath('android/build/outputs/app.apk', ignore)).toBe(true);
    expect(isIgnoredPath('packages/a/node_modules/b/index.js', ignore)).toBe(true);
    expect(isIgnoredPath('.hidden/node_modules/x/y.js', ignore)).toBe(true);
    expect(isIgnoredPath('src/app.tsx', ignore)).toBe(false);
    expect(isIgnoredPath('ios/Podfile.lock', [...ignore, 'ios/**/*', '!ios/Podfile.lock'])).toBe(false);
  });
});
