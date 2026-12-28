# Windows 7 to Windows 10 Assistant

The app backs up the current Windows user's profile to a different drive, then
launches Microsoft's own installer. It does not unpack or patch the Media
Creation Tool, and it cannot guarantee every file, application, or driver will
survive an upgrade.

## Automatic backup

1. Choose a backup folder on an external USB drive or another drive (not the
   Windows system drive).
2. Select Microsoft's Media Creation Tool EXE, or `setup.exe` from complete
   extracted Windows installation media.
3. Click **Back up files and launch Windows Setup**. The app copies the current
   user's profile before starting Setup.
4. The backup includes the profile's ordinary files and folders (such as
   Desktop, Documents, Downloads, Pictures, Music, and Videos). It excludes
   `AppData`, Windows shell junctions, and installed programs. It is not a
   full disk image or a substitute for a separate verified backup.
5. Keep the external drive connected until the backup finishes. If backup fails,
   the app stops before launching Setup; a partial backup may remain on the
   selected drive.

The destination must be on a different drive from Windows. Ensure it has
enough free space. Cloud-only files that are not downloaded locally may not be
included.

## Build

GitHub Actions compiles x64 and x86 Windows executables using Python 3.8.10
and PyInstaller 5.13.2. Artifacts are named
`Win7ToWin10Assistant-x64` and `Win7ToWin10Assistant-x86`.

Open the repository's **Actions** tab and run **Build Windows EXE**, or push
a change to the Python source/workflow.

## Upgrade

After the backup, choose **Upgrade this PC now** if offered. Select
**Keep personal files and apps** and verify the choice before installing.
Stop if that option is unavailable; do not choose **Nothing** if preservation
is required.

The Media Creation Tool is a downloader/installer; manually extracting that
program is not the Windows upgrade process. If using `setup.exe`, leave it
beside the complete media tree, including the `sources` directory.

Windows 10 support ended October 14, 2025.
Microsoft download: https://www.microsoft.com/software-download/windows10
