# MRK Uploader

MRK Uploader is a small Linux desktop application for uploading `.zip` and `.rar` files to remote servers over SSH/SFTP.

The application is built with Python, Tkinter, SQLite, and Paramiko.

## Features

- Save reusable server profiles
- Upload `.zip` and `.rar` archives over SFTP
- Track upload progress
- Edit and delete saved profiles
- Store application data outside the source directory

## Security warning

The current version stores server passwords in the local SQLite database in plain text.

This keeps the workflow simple for the first release, but it also means the app should only be used on trusted local machines. Do not use this version on shared, public, or untrusted computers.

The local database is ignored by Git and must not be committed or shared.

Future versions may add SSH key authentication or system keyring support.

The local database is created in the project directory:

```text
servers.db
```

Do not commit local database files to GitHub.

## Requirements

- Python 3.10+
- Tkinter
- Paramiko

On Ubuntu/Linux Mint:

```bash
sudo apt update
sudo apt install python3-full python3-venv python3-tk
```

## Run from source

```bash
python3 -m venv --copies .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
python3 main.py
```

## Build a Linux executable

```bash
source .venv/bin/activate
python3 -m PyInstaller --onefile --windowed --paths src --name mrk-uploader main.py
```

The executable will be created at:

```text
dist/mrk-uploader
```

## Project structure

```text
src/mrk_uploader/app.py       Tkinter user interface
src/mrk_uploader/database.py  SQLite server profile storage
src/mrk_uploader/uploader.py  SFTP upload logic
src/mrk_uploader/paths.py     User data and asset paths
main.py                       Application entry point
```
