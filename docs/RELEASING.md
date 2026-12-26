# Releasing

## Artifacts

Release archives contain `bloodmcp`, `bloodmcp-fetch`, `LICENSE`, `NOTICE`, `README.md`:

| Platform | Artifact | Built by |
|---|---|---|
| Linux x86_64 | `bloodmcp-linux-x86_64.tar.gz` | `scripts/package-release.sh linux x86_64 <bin-dir> release` (static musl build: `blood build --target x86_64-unknown-linux-musl`) |
| Linux arm64 | `bloodmcp-linux-arm64.tar.gz` | CI `release.yml` on `ubuntu-24.04-arm` |
| macOS arm64 | `bloodmcp-macos-arm64.tar.gz` | CI `release.yml` on `macos-14` |
| Windows x86_64 | `bloodmcp-windows-x86_64.zip` | `scripts/package-release.ps1 -Os windows -Arch x86_64 -BinDir dist -OutDir release` |

`SHA256SUMS.txt` lists `<sha256>  <artifact>` for every archive. `install.sh` and `install.ps1`
are uploaded next to the archives so the one-line installers work.

## Steps

1. Update the version in `npm/package.json`, `packaging/server.json` and
   `packaging/homebrew/bloodmcp.rb` (and the `serverInfo` versions if desired).
2. Commit, tag `vX.Y.Z`, push the tag. `.github/workflows/release.yml` builds all four
   platforms, merges `SHA256SUMS.txt`, and creates the GitHub release with the archives,
   checksums and installers.
3. Fill the `sha256` values in `packaging/homebrew/bloodmcp.rb` from `SHA256SUMS.txt` and
   publish the formula in a tap repository (`bloodmcp/homebrew-tap`, `Formula/bloodmcp.rb`).
4. Publish the npm shim: `cd npm && npm publish` (the shim downloads the release archive for
   the user's platform from `BLOODMCP_BASE_URL` or the GitHub latest-release URL).
5. Publish the MCP Registry entry: update `packaging/server.json` with the real GitHub
   namespace (`io.github.<owner>/bloodmcp`) and run `mcp-publisher publish`.
6. Docker image: `docker build -f packaging/Dockerfile -t bloodmcp .` from the repo root with
   the Linux x86_64 binaries in `dist/linux-x64/`.

## Local dry run (no GitHub release)

```sh
# Linux/macOS
sh scripts/package-release.sh linux x86_64 dist release
cp packaging/install.sh release/
(cd release && python3 -m http.server 8801)
BLOODMCP_BASE_URL=http://127.0.0.1:8801 sh -c 'curl -fsSL http://127.0.0.1:8801/install.sh | sh'

# Windows
.\scripts\package-release.ps1 -Os windows -Arch x86_64 -BinDir dist -OutDir release
Copy-Item packaging\install.ps1 release\
# serve release/ on http://127.0.0.1:8802, then:
$env:BLOODMCP_BASE_URL = "http://127.0.0.1:8802"
Invoke-RestMethod http://127.0.0.1:8802/install.ps1 | Invoke-Expression
```

The npm shim can be tested the same way:
`BLOODMCP_BASE_URL=http://127.0.0.1:8801 BLOODMCP_INSTALL_DIR=/tmp/bm node npm/bin/blood-mcp.js install`.

## Code signing

See [SIGNING.md](SIGNING.md). The Windows release job signs automatically once the SignPath
Foundation project is configured (`SIGNPATH_ORGANIZATION_ID` variable + `SIGNPATH_API_TOKEN`
secret); otherwise it publishes the unsigned archive. macOS notarization needs an Apple
Developer ID and is not wired into the workflow yet.

## Before publishing

- Replace the `bloodmcp/bloodmcp` GitHub namespace placeholders in `packaging/server.json`,
  `packaging/homebrew/bloodmcp.rb`, `npm/package.json` and the default URLs in
  `packaging/install.sh` / `install.ps1` / `npm/bin/blood-mcp.js` with the real repository.
- Verify the CI workflow is green on GitHub (Linux x64, macOS arm64, Windows x64) and that
  the release workflow produced all four archives.
- Smoke-test the published installers on each platform.
