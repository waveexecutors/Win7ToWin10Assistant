#!/usr/bin/env python3
"""Windows 7 -> Windows 10 upgrade launcher with a user-profile backup."""
import ctypes
import hashlib
import logging
import os
import shutil
import subprocess
import sys
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
import webbrowser

APP_NAME = "Windows 7 to Windows 10 Assistant"
MICROSOFT_DOWNLOAD_URL = "https://www.microsoft.com/software-download/windows10"
PROFILE_EXCLUDES = {
    "appdata", "application data", "local settings", "cookies", "recent",
    "sendto", "start menu", "templates", "printHood".lower(), "netHood".lower(),
}


def app_data_dir():
    base = os.environ.get("LOCALAPPDATA")
    root = Path(base) if base else Path.home() / "AppData" / "Local"
    folder = root / "Win7ToWin10Assistant"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


APP_DIR = app_data_dir()
logging.basicConfig(filename=str(APP_DIR / "assistant.log"), level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")


def windows_version_text():
    if os.name != "nt":
        return "Not running on Windows"
    v = sys.getwindowsversion()
    labels = {(6, 1): "Windows 7", (6, 2): "Windows 8",
              (6, 3): "Windows 8.1", (10, 0): "Windows 10/11"}
    return "{} ({}.{} build {})".format(labels.get((v.major, v.minor), "Windows"),
                                         v.major, v.minor, v.build)


def system_drive():
    return os.path.splitdrive(os.environ.get("SystemDrive", "C:"))[0].lower()


def system_drive_free_space():
    if os.name != "nt":
        return "Unavailable"
    drive = os.environ.get("SystemDrive", "C:") + "\\"
    try:
        return "{:.1f} GB free on {}".format(shutil.disk_usage(drive).free / 1024**3, drive)
    except OSError:
        return "Could not read system-drive free space"


def is_windows_executable(path):
    try:
        with path.open("rb") as stream:
            return stream.read(2) == b"MZ"
    except OSError:
        return False

def verify_microsoft_signature(path):
    """Fail closed unless Windows PowerShell validates a Microsoft Authenticode signature."""
    if os.name != "nt":
        raise RuntimeError("Signature verification is available only on Windows.")
    powershell = shutil.which("powershell.exe") or shutil.which("powershell")
    if not powershell:
        raise RuntimeError(
            "PowerShell was not found, so the installer's publisher cannot be verified. "
            "Nothing was launched. Install a supported Windows PowerShell version and try again."
        )
    script = (
        "$p = $args[0]; "
        "if (-not (Get-Command Get-AuthenticodeSignature -ErrorAction SilentlyContinue)) "
        "{ Write-Output 'UNAVAILABLE|'; exit 3 }; "
        "$s = Get-AuthenticodeSignature -LiteralPath $p; "
        "$subject = ''; if ($s.SignerCertificate) { $subject = $s.SignerCertificate.Subject }; "
        "Write-Output ($s.Status.ToString() + '|' + $subject)"
    )
    try:
        output = subprocess.check_output(
            [powershell, "-NoProfile", "-NonInteractive", "-Command", script, str(path)],
            stderr=subprocess.STDOUT, universal_newlines=True,
            timeout=30
        ).strip()
    except Exception as exc:
        raise RuntimeError(
            "Windows could not verify the installer's digital signature. "
            "Nothing was launched. Details: {}".format(exc)
        )
    status, separator, subject = output.partition("|")
    trusted_publisher = ("CN=Microsoft Corporation" in subject or
                         "CN=Microsoft Windows" in subject)
    if status != "Valid" or not separator or not trusted_publisher:
        raise RuntimeError(
            "The selected file does not have a valid Microsoft digital signature. "
            "Do not run it. Download Windows installation media directly from Microsoft's website."
        )


def estimate_profile_size(profile):
    """Estimate bytes copied, excluding AppData and Windows shell junctions."""
    total = 0
    for current, dirs, files in os.walk(str(profile), topdown=True):
        dirs[:] = [name for name in dirs
                   if name.lower() not in PROFILE_EXCLUDES
                   and not (Path(current) / name).is_symlink()]
        for name in files:
            path = Path(current) / name
            try:
                if not path.is_symlink():
                    total += path.stat().st_size
            except OSError:
                continue
    return total


def backup_user_profile(destination):
    """Copy the current user's profile to a chosen folder, including same-drive destinations."""
    profile = Path.home().resolve()
    destination = Path(destination).resolve()
    if not profile.is_dir():
        raise RuntimeError("Could not locate the current Windows user profile.")
    try:
        destination.relative_to(profile)
        raise RuntimeError("Choose a backup folder outside your Windows user profile.")
    except ValueError:
        pass
    if destination == Path(destination.anchor):
        raise RuntimeError("Choose a named backup folder, not the drive root itself.")
    windows_dir = Path(os.environ.get("WINDIR", r"C:\\Windows")).resolve()
    try:
        destination.relative_to(windows_dir)
        raise RuntimeError("Do not store the backup inside the Windows system folder.")
    except ValueError:
        pass
    destination.mkdir(parents=True, exist_ok=True)
    required = estimate_profile_size(profile)
    free = shutil.disk_usage(str(destination)).free
    if free < int(required * 1.05) + 100 * 1024 * 1024:
        raise RuntimeError("Not enough free space. Estimated need: {:.1f} GB; available: {:.1f} GB.".format(
            required / 1024**3, free / 1024**3))
    target = destination / ("Win7ToWin10Backup_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
    target.mkdir(parents=True, exist_ok=False)

    def ignore_profile(directory, names):
        ignored = []
        for name in names:
            lower = name.lower()
            full = Path(directory) / name
            if lower in PROFILE_EXCLUDES or lower.startswith("ntuser.dat") or lower == "ntuser.ini":
                ignored.append(name)
            else:
                try:
                    if full.is_symlink():
                        ignored.append(name)
                except OSError:
                    ignored.append(name)
        return ignored

    try:
        shutil.copytree(str(profile), str(target / profile.name),
                        symlinks=True, ignore=ignore_profile)
    except Exception:
        logging.exception("Profile backup failed; partial backup remains at %s", target)
        raise
    count = 0
    for _root, _dirs, files in os.walk(str(target)):
        count += len(files)
    if count == 0:
        raise RuntimeError("The backup contains no files. The upgrade was not started.")
    logging.info("Profile backup completed at %s (%s files)", target, count)
    return target, count


def launch_as_admin(executable, working_directory):
    if os.name != "nt":
        raise RuntimeError("This launcher can only start Windows installers on Windows.")
    shell32 = ctypes.windll.shell32
    shell32.ShellExecuteW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p,
        ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_int]
    shell32.ShellExecuteW.restype = ctypes.c_void_p
    result = shell32.ShellExecuteW(None, "runas", str(executable), None,
                                   str(working_directory), 1)
    code = int(result) if result is not None else 0
    if code <= 32:
        raise OSError("Windows could not start the installer (ShellExecute error {}).".format(code))


class UpgradeAssistant:
    def __init__(self, root):
        self.root = root
        root.title(APP_NAME)
        root.geometry("780x760")
        root.minsize(700, 700)
        self.selected_file = tk.StringVar(value="No installer selected")
        self.backup_destination = tk.StringVar(value="No backup folder selected")
        self.status = tk.StringVar(value="Choose a backup folder on this PC and Microsoft's installer.")
        self.build_ui()
        self.refresh_button()

    def build_ui(self):
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="Windows 7 → Windows 10",
                  font=("Segoe UI", 19, "bold")).pack(anchor="w")
        ttk.Label(outer, text="Back up your user files first, then launch Microsoft's own installer.",
                  wraplength=700).pack(anchor="w", pady=(5, 14))
        info = ttk.LabelFrame(outer, text="Computer information", padding=12)
        info.pack(fill="x", pady=(0, 12))
        ttk.Label(info, text="Detected system: " + windows_version_text()).pack(anchor="w")
        ttk.Label(info, text="System drive: " + system_drive_free_space()).pack(anchor="w", pady=(4, 0))

        backup = ttk.LabelFrame(outer, text="1. Automatic personal-file backup", padding=12)
        backup.pack(fill="x", pady=(0, 12))
        ttk.Label(backup, text="No USB is required. Choose a folder on this PC (for example, C:\\Win7ToWin10Backup). The app copies your user-profile files, including Desktop, Documents, Downloads, Pictures, Music, Videos, and hidden files.",
                  wraplength=710).pack(anchor="w")
        ttk.Label(backup, text="AppData and Windows shell junctions are excluded. Installed programs and drivers are not part of this backup. A same-drive backup does NOT protect against disk failure or a failed Windows upgrade.",
                  wraplength=710).pack(anchor="w", pady=(5, 0))
        brow = ttk.Frame(backup)
        brow.pack(fill="x", pady=(9, 0))
        ttk.Label(brow, textvariable=self.backup_destination, wraplength=520).pack(
            side="left", fill="x", expand=True, padx=(0, 10))
        ttk.Button(brow, text="Choose backup folder…", command=self.choose_backup).pack(side="right")

        installer = ttk.LabelFrame(outer, text="2. Windows installation file", padding=12)
        installer.pack(fill="x", pady=(0, 12))
        ttk.Label(installer, text="Choose Microsoft's MediaCreationTool*.exe or setup.exe from complete extracted installation media.",
                  wraplength=690).pack(anchor="w")
        irow = ttk.Frame(installer)
        irow.pack(fill="x", pady=(9, 0))
        ttk.Label(irow, textvariable=self.selected_file, wraplength=520).pack(
            side="left", fill="x", expand=True, padx=(0, 10))
        ttk.Button(irow, text="Browse…", command=self.choose_file).pack(side="right")
        ttk.Label(installer, text="To migrate programs and drivers, run an in-place upgrade and choose 'Keep personal files and apps'. Windows Setup migrates only compatible apps/drivers; this cannot be guaranteed. If that option is missing, cancel Setup.",
                  wraplength=710).pack(anchor="w", pady=(8, 0))
        ttk.Label(installer, text="The Media Creation Tool is not manually unpacked. If using setup.exe, keep it beside the complete installation media, including the sources folder.",
                  wraplength=710).pack(anchor="w", pady=(5, 0))

        actions = ttk.Frame(outer)
        actions.pack(fill="x", pady=(2, 8))
        self.launch_button = ttk.Button(actions, text="Back up files and launch Windows Setup",
                                        command=self.backup_and_launch)
        self.launch_button.pack(side="left", fill="x", expand=True)
        ttk.Button(actions, text="Microsoft download page",
                   command=lambda: webbrowser.open(MICROSOFT_DOWNLOAD_URL)).pack(side="left", padx=(8, 0))
        ttk.Separator(outer).pack(fill="x", pady=(10, 8))
        ttk.Label(outer, textvariable=self.status, wraplength=700).pack(anchor="w")
        ttk.Label(outer, text="IMPORTANT: In Windows Setup, select 'Keep personal files and apps'. This is intended to migrate personal files and compatible installed apps. Drivers may be migrated or replaced by compatible versions. If the option is unavailable, cancel; do not continue with 'Keep personal files only' or 'Nothing'.",
                  wraplength=710).pack(anchor="w", pady=(12, 0))
        ttk.Label(outer, text="Windows 10 support ended October 14, 2025; it no longer receives regular security updates.",
                  wraplength=700).pack(anchor="w", pady=(10, 0))

    def refresh_button(self):
        ready = (self.selected_file.get() != "No installer selected" and
                 self.backup_destination.get() != "No backup drive selected")
        self.launch_button.configure(state="normal" if ready else "disabled")

    def choose_backup(self):
        chosen = filedialog.askdirectory(parent=self.root, title="Choose a backup folder on this PC (or another drive)")
        if chosen:
            self.backup_destination.set(chosen)
            self.refresh_button()

    def choose_file(self):
        chosen = filedialog.askopenfilename(parent=self.root,
            title="Select Windows 10 installer",
            filetypes=[("Windows executable", "*.exe"), ("All files", "*.*")])
        if not chosen:
            return
        path = Path(chosen)
        if path.suffix.lower() != ".exe" or not is_windows_executable(path):
            messagebox.showerror(APP_NAME, "That file does not appear to be a valid Windows .exe.", parent=self.root)
            return
        self.selected_file.set(str(path))
        self.refresh_button()

    def backup_and_launch(self):
        source = Path(self.selected_file.get())
        destination = Path(self.backup_destination.get())
        if not source.is_file() or not is_windows_executable(source):
            messagebox.showerror(APP_NAME, "The selected installer is no longer available.", parent=self.root)
            return
        installer_name = source.name.lower()
        is_setup = installer_name == "setup.exe"
        is_mct = installer_name.startswith("mediacreationtool") and installer_name.endswith(".exe")
        if not is_setup and not is_mct:
            messagebox.showerror(
                APP_NAME,
                "Only setup.exe from complete Windows installation media or Microsoft's "
                "MediaCreationTool*.exe is accepted. Other executables are blocked.",
                parent=self.root
            )
            return
        if is_setup and not (source.parent / "sources").is_dir():
            messagebox.showerror(
                APP_NAME,
                "The required adjacent 'sources' folder was not found. Select setup.exe "
                "from complete Windows installation media.",
                parent=self.root
            )
            return
        try:
            verify_microsoft_signature(source)
        except Exception as exc:
            logging.warning("Installer signature verification blocked launch: %s", exc)
            messagebox.showerror(APP_NAME, str(exc), parent=self.root)
            return
        try:
            resolved_destination = destination.resolve()
            profile = Path.home().resolve()
            try:
                resolved_destination.relative_to(profile)
                messagebox.showerror(APP_NAME, "Choose a backup folder outside your user profile (for example, C:\\Win7ToWin10Backup).", parent=self.root)
                return
            except ValueError:
                pass
            if not os.path.splitdrive(str(resolved_destination))[0]:
                messagebox.showerror(APP_NAME, "Choose a valid folder with enough free space.", parent=self.root)
                return
        except OSError as exc:
            messagebox.showerror(APP_NAME, "Could not check the backup folder: {}".format(exc), parent=self.root)
            return

        same_drive = os.path.splitdrive(str(resolved_destination))[0].lower() == system_drive()
        warning = ("The app will copy your Windows user-profile files to this folder:\n{}\n\n".format(resolved_destination)
                   + "This backup excludes AppData and installed programs. "
                   + ("It is on the SAME drive as Windows, so it is not protection against drive failure or upgrade damage. " if same_drive else "")
                   + "It is not a full system image. Continue?")
        if not messagebox.askyesno(APP_NAME, warning, parent=self.root):
            return

        self.launch_button.configure(state="disabled")
        self.status.set("Backing up your user files. Do not close the app…")
        self.root.update_idletasks()
        try:
            backup_path, count = backup_user_profile(destination)
            self.status.set("Backup complete: {} files. Preparing Windows Setup…".format(count))
            if is_setup:
                target, cwd = source, source.parent
            else:
                staging = APP_DIR / "Staging"
                staging.mkdir(parents=True, exist_ok=True)
                target = staging / source.name
                if source.resolve() != target.resolve():
                    shutil.copy2(str(source), str(target))
                cwd = staging
            digest = hashlib.sha256()
            with target.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            logging.info("Launching %s SHA256=%s", target, digest.hexdigest())
            launch_as_admin(target, cwd)
            self.status.set("Backup saved to {}. Windows Setup started.".format(backup_path))
            messagebox.showinfo(APP_NAME,
                "Backup completed ({} files) at:\n{}\n\nIn Setup, choose 'Keep personal files and apps'. This migrates compatible apps and files; drivers may be migrated or replaced. Cancel if the option is unavailable.".format(count, backup_path),
                parent=self.root)
        except Exception as exc:
            logging.exception("Backup or installer launch failed")
            self.status.set("Stopped: {}".format(exc))
            messagebox.showerror(APP_NAME,
                "The backup or installer launch failed. Windows Setup was not intentionally continued.\n\n{}\n\nIf a partial backup exists, it is here:\n{}".format(exc, destination),
                parent=self.root)
        finally:
            self.refresh_button()


def main():
    if os.name != "nt":
        print("This program is intended for Windows 7 or later.")
        return 1
    root = tk.Tk()
    UpgradeAssistant(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
