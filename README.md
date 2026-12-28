# Windows 7 to Windows 10 Assistant

The app copies the current Windows user's profile to a chosen backup folder,
then launches Microsoft's own installer. A USB drive is optional: the backup
can be stored on the computer's internal drive.

## Backup behavior and limits

- Choose a folder outside your Windows user profile, such as
  `C:\\Win7ToWin10Backup`.
- The app estimates the profile size and checks available free space before
  copying.
- It copies ordinary and hidden files in the current user's profile, including
  Desktop, Documents, Downloads, Pictures, Music, and Videos.
- It excludes `AppData`, Windows shell junctions, and installed programs.
- A backup on the same physical drive is only a second copy of selected files.
  It does not protect against disk failure, partition damage, or a failed
  upgrade. A separate drive is safer.
- It is not a full system image and does not back up every Windows setting,
  every account, installed application, or driver.

## Keeping files, apps, and drivers during upgrade

To migrate personal files and compatible installed applications, run an
in-place upgrade and select **Keep personal files and apps** in Windows Setup.
If that option is not offered, cancel the installation. Do not select
**Keep personal files only** or **Nothing** if installed applications must be
preserved.

Windows Setup migrates compatible drivers when possible. Some drivers may be
replaced, need reinstalling, or may not work on Windows 10. No tool can
guarantee every application, setting, icon, or driver will remain unchanged.
Desktop files and shortcut files in the user profile are included in the
backup; the Windows upgrade normally migrates compatible user settings too.

## Use

1. Choose a backup folder on the internal drive or another drive.
2. Select Microsoft's Media Creation Tool EXE, or `setup.exe` from complete
   extracted Windows installation media.
3. Click **Back up files and launch Windows Setup**.
4. In Windows Setup, select **Keep personal files and apps**. Cancel if it is
   unavailable, and verify the selection before installing.

The Media Creation Tool is not manually unpacked. If using `setup.exe`, leave
it beside the complete installation media, including the `sources` folder.

## Build

GitHub Actions builds x64 and x86 Windows executables using Python 3.8.10 and
PyInstaller 5.13.2. Open the repository's **Actions** tab to download the
artifacts after the workflow succeeds.

Windows 10 support ended October 14, 2025.
Microsoft download: https://www.microsoft.com/software-download/windows10
