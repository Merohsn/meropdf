# The MeroPDF build pipeline

These are the scripts that build, check and publish MeroPDF Editor, kept here so the next agent can
run the pipeline instead of rebuilding it. They were written while shipping 1.0.5 to 1.0.10 in
December 2026 and every one of them was used on the release that shipped.

Python 3 with Pillow and numpy. No other dependency. Nothing here holds a secret: the GitHub token,
the keystore and its passphrase live outside the repo and are pointed at by `common.py`, which
reads `MEROPDF_TOKEN_FILE`, `MEROPDF_KEYSTORE` and `MEROPDF_STOREPASS` if you want to move them.

## The app

Android, fork of bearcraft-studios/pdfcraft-android, package `com.mero.pdfcraft`, arm64 only, built
by GitHub Actions on `Merohsn/meropdf`. Windows lives in `Merohsn/meropdf-windows` (see the end).

## Shipping a version, start to finish

1. **Set the version** in `apps/pdfcraft-android/android/gradle.properties`:
   `pdfcraft.version=1.0.11` and `pdfcraft.versionCode=1001100`. The APK's versionCode is that number
   times ten plus the ABI digit, arm64 being 2, so 1.0.11 ships as 10011002.
   Keep the file free of a byte-order mark. A BOM at the top silently drops the Gradle heap setting
   and the build dies with an out-of-memory error that names nothing useful.

2. **Icons, if the icon changed.** `python3 tools/icon_from_master.py` composes the five PNGs in
   `apps/pdfcraft-android/android/app/src/main/res/drawable-nodpi/` from his master artwork at
   `assets/app-icon/meropdf-editor-1024.png`. The design and its measured numbers are in that
   script's docstring: his artwork complete and uncropped as a rounded card on a white plate, the
   card at 79.7% of the canvas.

3. **Commit and push to `main`.** The workflow builds whatever is on `main` when it is dispatched.

4. **Dispatch.** `python3 tools/dispatch.py` starts `release.yml` and prints the newest runs. A build
   takes about twelve minutes.

5. **Watch it.** `python3 tools/status.py <run-id>` prints the run's state and each job's steps. If it
   failed, `python3 tools/logs.py <run-id>` prints the compile errors.

6. **Get the APK.** `python3 tools/get_artifact.py <run-id>` downloads the run's artifact, unpacks it
   to `/tmp/art` and prints the APK's path, size and sha256.

7. **Check it before publishing.** `python3 tools/verify_apk.py <apk>` reads the binary manifest and
   the resource table and prints the package, versionName, versionCode, whether the APK carries the
   MeroPDF keystore's certificate, and the icon resources it contains with the size of the card in
   the adaptive foreground layer. Check the version and the icons are the ones you meant to ship;
   this is where a wrong icon or a stale version shows up before the user sees it.

8. **Draw the sheet.** `python3 tools/icon_sheet_from_apk.py <apk> <out.png>` renders the icon set
   from the APK's own resources: the five launcher masks on a light and a dark wallpaper, the splash,
   the status bar, the in-app mark and the Open with row. It is a render, not a device screenshot,
   and it says so on its face.

9. **Publish.** `python3 tools/publish_release.py <version> <apk>` creates the release with the tag
   `mero-<version>` and uploads the APK as `MeroPDF-Editor-<version>-arm64.apk`, whatever the file on disk is
   called: the name a person downloads is the app's, not the fork's. The tag must not start with a `v`. Then download the asset
   once more and compare its sha256 with the file you built: the APKs are about 50 MB, over the
   chat attachment limit, so the release link is how the user gets it.

## What each script is

| file | what it does |
| --- | --- |
| `common.py` | the repo, the token and the keystore paths, and one GitHub API call |
| `dispatch.py` | triggers `release.yml` on `main` and prints the newest runs |
| `status.py` | one run's state and its steps |
| `logs.py` | the compile errors, or the tail, of a finished run's log |
| `get_artifact.py` | downloads and unpacks a run's artifact, prints the APK's size and sha256 |
| `verify_apk.py` | reads the APK's manifest, signature and icon resources |
| `icon_from_master.py` | composes the icon set from his master artwork into the app's resources |
| `icon_sheet_from_apk.py` | renders the icon sheet from the APK's own resources |
| `icon_sheet_lib.py` | the launcher masks and fonts the sheet uses |
| `verify_icons_in_apk.py` | reads the binary resource table and the binary manifest |

## Things that cost time, learned the hard way

- The user judges the icon from his own phone, which draws a squircle. Renders are how he chooses,
  the phone is how he confirms. Never claim a device screenshot you did not take.
- His artwork is used exactly as drawn: complete, uncropped, his own red, nothing redrawn or tinted.
  He has restated that for every icon iteration.
- Launchers differ. A layer that fills the 108 dp canvas reads correctly on a phone that crops to the
  icon box, and as a small picture in a big box on one that does not.
- The APK is arm64 only, for his Galaxy A34.
- A build is about twelve minutes. Do not promise a finish time; give the run and the next check.

## Windows

`Merohsn/meropdf-windows`, built by `.github/workflows/mero-windows.yml`. Release `mero-windows-0.23.1`
shipped an MSI and a portable zip with a SHA256SUMS file. Branch `rename-exe` (commit a17ff3e) is
prepared and not built: it renames `pdfcraft.exe` to `MeroPDFEditor.exe` and starts its version at
1.0.0. It waits on the user confirming the current Windows install.
