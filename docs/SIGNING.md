# Code signing

Unsigned binaries trigger OS security gates:

- **Windows Smart App Control** blocks unsigned executables outright (no "run anyway" option).
- **Windows SmartScreen** warns on unsigned downloads ("Windows protected your PC").
- **macOS Gatekeeper** blocks/quarantines unsigned, unnotarized downloads.

Signing tools such as `osslsigncode`, `jsign` or Apple's `rcodesign` are open source, but they
only apply a signature — the trust comes from the certificate. A self-signed certificate does
**not** satisfy Smart App Control, SmartScreen or Gatekeeper.

## Windows: SignPath Foundation (free for open source)

[SignPath Foundation](https://signpath.org/) provides free Authenticode code signing for
qualifying open-source projects. The certificate is a real OV certificate issued to the
SignPath Foundation; the private key lives in SignPath's HSM and signing happens in CI through
the GitHub connector (no key material in this repository). Signed binaries pass Smart App
Control and SmartScreen.

### One-time setup (project owner)

1. Make the GitHub repository public and push the code.
2. Apply at <https://signpath.org/apply> with the repository URL and license (MIT).
3. In SignPath, create:
   - project slug `bloodmcp`
   - signing policy slug `release-signing` (release builds from tags)
   - artifact configuration slug `windows-zip` using
     [`packaging/signpath/artifact-configuration.xml`](../packaging/signpath/artifact-configuration.xml)
4. In the GitHub repository settings:
   - add variable `SIGNPATH_ORGANIZATION_ID` (SignPath organization ID)
   - add secret `SIGNPATH_API_TOKEN` (API token for a user with submitter permission)
5. Install the [SignPath GitHub App](https://github.com/apps/signpath) if requested during
   onboarding.

The Windows job in `.github/workflows/release.yml` then signs
`bloodmcp-windows-x86_64.zip` automatically on every `v*` tag, replaces the unsigned archive
with the signed one, and refreshes `SHA256SUMS.txt`. Without the variable the job skips signing
and publishes the unsigned archive.

### Verify a signed build

```powershell
Get-AuthenticodeSignature .\bloodmcp.exe | Format-List Status, SignerCertificate
# or
signtool verify /pa /v bloodmcp.exe
```

## Alternatives

| Option | Cost | Notes |
|---|---|---|
| SignPath Foundation | free for OSS | OV certificate, CI signing via GitHub action, HSM-held key |
| [Certum Open Source Code Signing](https://certum.eu/en/cert_offer_en_open_source_cs) | discounted (~€69) | cloud certificate, identity verification required |
| Azure Trusted Signing | ~$10/month | Microsoft service, identity validation required |
| OV / EV certificate | ~$200–400/year | classic option, hardware token or cloud HSM |

Any of these can be used with `signtool` (Windows SDK), `osslsigncode` or `jsign` in the
release workflow instead of SignPath; the workflow step is the only thing that changes.

## macOS

Gatekeeper requires an Apple Developer ID signature and notarization:

- Apple Developer Program (~$99/year), Developer ID Application certificate.
- Sign with `codesign` (or the open-source `rcodesign`), then notarize with `notarytool`
  (or `rcodesign notary-submit`).
- There is no free notarization path.

Until then, macOS users can allow the binary in System Settings → Privacy & Security, or use
the npm shim.

## Linux

Linux does not gate execution on signatures. Release archives are covered by
`SHA256SUMS.txt`; a GPG or minisign signature over `SHA256SUMS.txt` can be added later.
