# Windows 7 to Windows 10 Assistant

The app launches Microsoft's own installer; it does not unpack or patch the
Media Creation Tool, and cannot guarantee every file, application, or driver
will survive an upgrade.

## Build

GitHub Actions compiles x64 and x86 Windows executables using Python 3.8.10
and PyInstaller 5.13.2. Artifacts are named
`Win7ToWin10Assistant-x64` and `Win7ToWin10Assistant-x86`.

Open the repository's **Actions** tab and run **Build Windows EXE**, or push
a change to the Python source/workflow.

## Use

1. Back up important files to an external drive.
2. Select Microsoft's Media Creation Tool EXE, or `setup.exe` from a complete
   extracted Windows installation-media folder.
3. Confirm the backup checkbox and launch Setup.
4. Choose **Upgrade this PC now** if offered.
5. Select **Keep personal files and apps** and verify the choice before install.
   Stop if this option is unavailable; do not choose **Nothing** if preservation
   is required.

The Media Creation Tool is a downloader/installer; manually extracting that
program is not the Windows upgrade process. If using `setup.exe`, leave it
beside the complete media tree, including the `sources` directory.

Windows 10 support ended October 14, 2025.
Microsoft download: https://www.microsoft.com/software-download/windows10
