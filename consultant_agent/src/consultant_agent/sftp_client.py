from __future__ import annotations

import io
import os
import socket
from contextlib import contextmanager
from typing import Iterator, Optional

import paramiko

from .retry import retry_with_backoff


class SFTPConnection:
    def __init__(self, host: str, port: int, user: str, key_path: str):
        self.host = host
        self.port = port
        self.user = user
        self.key_path = os.path.expanduser(key_path)
        self._client: Optional[paramiko.SSHClient] = None
        self._sftp: Optional[paramiko.SFTPClient] = None

    def connect(self) -> None:
        pkey = None
        try:
            pkey = paramiko.Ed25519Key.from_private_key_file(self.key_path)
        except Exception:
            try:
                pkey = paramiko.RSAKey.from_private_key_file(self.key_path)
            except Exception:
                pass
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect(self.host, port=self.port, username=self.user, pkey=pkey, timeout=10)
        self._client = client
        self._sftp = client.open_sftp()

    def close(self) -> None:
        if self._sftp:
            self._sftp.close()
        if self._client:
            self._client.close()
        self._sftp = None
        self._client = None

    @property
    def sftp(self) -> paramiko.SFTPClient:
        assert self._sftp is not None, "SFTP not connected"
        return self._sftp

    def put_atomic(self, data: bytes, remote_path: str) -> None:
        tmp_path = remote_path + ".part"
        fobj = io.BytesIO(data)
        self.sftp.putfo(fobj, tmp_path)
        self.sftp.rename(tmp_path, remote_path)

    def read_bytes(self, remote_path: str) -> bytes:
        with self.sftp.file(remote_path, "rb") as f:
            return f.read()

    def exists(self, remote_path: str) -> bool:
        try:
            self.sftp.stat(remote_path)
            return True
        except FileNotFoundError:
            return False


@contextmanager
def sftp_connect_with_retry(host: str, port: int, user: str, key_path: str, retries: int, base: float, max_backoff: float) -> Iterator[SFTPConnection]:
    conn = SFTPConnection(host, port, user, key_path)

    connect = retry_with_backoff(
        retries=retries,
        base=base,
        max_backoff=max_backoff,
        exceptions=(paramiko.SSHException, socket.timeout, TimeoutError, OSError),
    )(conn.connect)

    connect()
    try:
        yield conn
    finally:
        conn.close()

