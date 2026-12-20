import os
import sys
from pathlib import Path

import config
from utilities.interface import CodeUpdaterInterface
from utilities.logger import Logger


def application_root() -> str:
    """Directory used for keys, logs and other app data.

    Frozen builds use the directory containing the EXE (macOS keeps its
    Application Support location). Source runs use the application folder,
    independent of the shell's current directory.
    """
    if getattr(sys, 'frozen', False):
        if sys.platform == 'darwin':
            return str(Path.home() / 'Library' / 'Application Support' / 'Interactive ASM Cheats Updater')
        return str(Path(sys.executable).resolve().parent)
    return str(Path(__file__).resolve().parents[1])


class GlobalInfo:  # Read-ONLY Property
    def __init__(self, root_path: str, language: str):
        self.root_path = root_path

        self.logger = Logger(root_path)

        self.title = config.localization[language]['title']
        self.hints_map = config.localization[language]['hints_map']
        self.btn_map = config.localization[language]['btn_map']
        self.msg_map = config.localization[language]['msg_map']

        self.wing_length_default = config.preference['wing_length_default']
        self.extra_wing_length_default = config.preference['extra_wing_length_default']
        self.max_shown_address = config.preference['max_shown_address']

        self.code_pattern = config.code_pattern[language]

        self.supported_package_type = ['.xci', '.nsp', '.xcz', '.nsz', '.nup']


def _self_test_path(argv):
    for index, arg in enumerate(argv):
        if arg.startswith('--self-test='):
            return arg.split('=', 1)[1]
        if arg == '--self-test' and index + 1 < len(argv):
            return argv[index + 1]
    return None


def _verify_paths(argv):
    paths = []
    for index, arg in enumerate(argv):
        if arg.startswith('--verify='):
            paths.append(arg.split('=', 1)[1])
        elif arg == '--verify' and index + 1 < len(argv):
            paths.append(argv[index + 1])
    return paths


def main(language: str = 'loc_EN') -> int:
    self_test = _self_test_path(sys.argv[1:])
    if self_test:
        from utilities.self_test import run_self_test
        return run_self_test(self_test, language, _verify_paths(sys.argv[1:]))
    _ = CodeUpdaterInterface(GlobalInfo(application_root(), language))
    return 0
