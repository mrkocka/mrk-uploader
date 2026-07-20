import os
from pathlib import Path
from typing import Callable

import paramiko

from .database import ServerProfile


ProgressCallback = Callable[[int], None]


def build_remote_path(profile: ServerProfile, local_file: Path) -> str:
    remote_dir = profile.remote_path.strip() or f"/home/{profile.user}"
    return f"{remote_dir.rstrip('/')}/{local_file.name}"


def upload_file(profile: ServerProfile, local_file: Path, progress_callback: ProgressCallback) -> str:
    total_size = os.path.getsize(local_file)
    remote_file = build_remote_path(profile, local_file)

    def on_progress(transferred: int, total: int) -> None:
        if total_size <= 0:
            progress_callback(100)
            return
        progress_callback(int((transferred / total_size) * 100))

    transport = paramiko.Transport((profile.ip, profile.port))
    try:
        transport.connect(username=profile.user, password=profile.password)
        sftp = paramiko.SFTPClient.from_transport(transport)
        try:
            remote_dir = remote_file.rsplit("/", 1)[0]
            sftp.stat(remote_dir)
            sftp.put(str(local_file), remote_file, callback=on_progress)
        finally:
            sftp.close()
    finally:
        transport.close()

    return remote_file
