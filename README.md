# mmoud personal apps

A personal, public AltStore Classic source for independently built open-source iPhone apps.

- **App page:** https://mmoud.github.io/altstore-source/
- **Add this source:** https://mmoud.github.io/altstore-source/source.json
- **Raw source fallback:** https://raw.githubusercontent.com/mmoud/altstore-source/main/docs/source.json
- **IPA downloads:** https://github.com/mmoud/altstore-source/releases

Add the source URL once in AltStore Classic's Sources screen. Install apps from the collection; AltStore signs each IPA using your Apple Account. Free-account signatures need refreshing before their seven-day expiry. There is no need to rebuild an unchanged app for a signature refresh.

## OpenScreens 1.3.0 (5)

- Original project and author: [burakgon/OpenScreens](https://github.com/burakgon/OpenScreens), Burak Goncu.
- Source: tag `v1.3.0`, commit `49db085c716ae650440c87eb953eda778aeff715`.
- Built with Xcode 27.2 (`27B52`), iPhoneOS 27.2 SDK, Release configuration, physical-device `arm64`.
- Requires iOS/iPadOS 26+. Includes iPhone and iPad device families.
- GUI build: choose **OpenScreens iOS → Any iOS Device (arm64)**, set user-defined target build setting `CODE_SIGNING_ALLOWED = NO`, then **Product → Archive**.
- GUI packaging: Organizer → **Show in Finder → Show Package Contents → Products/Applications**. Copy `OpenScreens.app` into a folder named `Payload`, compress that folder, and rename the ZIP to `.ipa`.
- No application source code was changed. Xcode updated project bookkeeping and added the unsigned-build setting. The dependency lock used by the build is in `provenance/OpenScreens-Package.resolved`.
- This IPA is unsigned. AltStore must sign it before it can run. It carries no iCloud entitlement; the optional iCloud library sync is unavailable, and the app supports a local library.
- ZIP integrity, bundle identifier, version, minimum OS, arm64 platform, and permission metadata were checked. Physical-device installation and remote-control operation have **not yet been validated** for this IPA.
- The source build produced compiler warnings in upstream dependencies; it produced an iOS App Archive successfully.

The repository is an independent distribution, not an official OpenScreens release channel. The authors retain their copyrights. [License notices](licenses) accompany the IPA release.

## Add another IPA

1. Add its bundle ID and listing details to `catalog.json`: original developer, description, icon URL and optional screenshots. Use the OpenScreens entry as the example. Commit that change.
2. In **GitHub → Releases → Draft a new release**, choose a new tag and attach the IPA **before** publishing. The release workflow reads metadata and permissions, then updates the same source URL automatically. For an update to an already listed app, the existing catalogue entry is reused.
3. Wait for the **Update AltStore source from a release** workflow and Pages deployment to finish. Newest published versions appear first.

Alternatively, with Python 3.12+ and authenticated GitHub CLI, run from a clean checkout:

```sh
python3 scripts/publish-ipa.py /path/to/MyApp.ipa --tag myapp-1.0.0-1
```

The tool checks the IPA without executing its contents, publishes the IPA and SHA-256 asset, and updates the feed. It refuses to overwrite an existing release. It never requests an Apple Account or signing credential. DER-only entitlement signatures need a separate macOS permissions review before publishing.

For existing IPA releases, hosting requires no Xcode. Apps that publish source code only still need a one-time build, and another build when you choose to update to a newer app version.

## Layout

- `docs/`: GitHub Pages site and generated `source.json`.
- `catalog.json`: original-author metadata for each app.
- `scripts/catalog.py`: reads actual IPA bundle metadata, privacy strings and XML entitlements.
- `docs/checksums.json`: SHA-256 and byte size for each release download.
- `.github/workflows/update-source.yml`: refreshes known app listings when a stable release is published.

Only intentionally published app/catalogue files belong here. Local provisioning state, signing profiles, certificates and private setup files are not part of this repository.
