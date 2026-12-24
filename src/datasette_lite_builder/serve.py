from __future__ import annotations

import time
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler
from multiprocessing import Process
from pathlib import Path

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from .build import build_all


def serve_directory(port: int, serve_path: Path) -> None:
    """
    Run the preview server in a child process on all start methods.
    """
    handler = partial(SimpleHTTPRequestHandler, directory=str(serve_path))
    with HTTPServer(("127.0.0.1", port), handler) as server:
        server.serve_forever()


class Rebuilder(FileSystemEventHandler):
    def __init__(
        self,
        serve_path: Path,
        customization_path: Path,
        port: int,
        watch_folders: list[Path],
    ) -> None:
        super().__init__()
        self.p: Process | None = None
        self.serve_path = serve_path
        self.customisation_path = customization_path
        self.port = port
        self.watch_folders = watch_folders

    def stop_server(self) -> None:
        if self.p:
            print("Stopping server")
            self.p.terminate()
            self.p.join()

    def rebuild(self) -> None:
        build_all(self.serve_path, self.customisation_path)
        print("Rebuild complete")

    def start_server(self) -> None:
        if self.p:
            self.stop_server()
        print("Starting Server")
        self.p = Process(target=serve_directory, args=(self.port, self.serve_path))
        self.p.start()

    def on_modified(self, event: FileSystemEvent) -> None:
        if self.should_rebuild(event):
            print("Rebuilding")
            self.rebuild()

    def should_rebuild(self, event: FileSystemEvent) -> bool:
        """
        Override to filter changes before rebuilding.
        """
        return True

    def run(self) -> None:
        self.rebuild()
        self.start_server()

        observer = Observer()
        for folder in self.watch_folders:
            observer.schedule(self, folder, recursive=True)
        observer.start()

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            observer.stop()
            observer.join()
            self.stop_server()
